from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import Post, PostVector, Image, ImageMetadata, ImageVector, Suggestion, SuggestionStatus
from app.models.schemas import PostCreate, PostOut
from app.embeddings import embed_text
from app.matching import rank_candidates, apply_mismatch_guard, infer_expected_category

router = APIRouter(prefix="/posts", tags=["posts"])


@router.post("", response_model=PostOut)
def create_post(payload: PostCreate, db: Session = Depends(get_db)):
    post = Post(title=payload.title, body=payload.body)
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@router.get("/{post_id}/images")
def suggest_images(post_id: int, db: Session = Depends(get_db)):
    """Core matching endpoint. Ranks candidate images for a post and runs
    the mismatch guard before returning a suggestion. Probes 2-4 hit this.
    """
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    if not post.vector_row:
        vector, cost = embed_text(f"{post.title}\n{post.body}")
        db.add(PostVector(post_id=post.id, embedding=vector, embedding_cost_usd=cost))
        db.commit()
        db.refresh(post)

    rows = (
        db.query(Image, ImageMetadata, ImageVector)
        .join(ImageMetadata, Image.id == ImageMetadata.image_id)
        .join(ImageVector, Image.id == ImageVector.image_id)
        .all()
    )
    image_rows = [
        (img.id, img.filename, meta.category, meta.subject, meta.confidence, vec.embedding)
        for img, meta, vec in rows
    ]

    if not image_rows:
        raise HTTPException(status_code=400, detail="No processed images available. Run /images/process-batch first.")

    candidates = rank_candidates(post.vector_row.embedding, image_rows)

    known_categories = list({r[2] for r in image_rows})
    expected_category = infer_expected_category(post.title, post.body, known_categories)

    guard_result = apply_mismatch_guard(expected_category, candidates)

    existing = db.query(Suggestion).filter(Suggestion.post_id == post.id).first()
    if existing:
        db.delete(existing)
        db.commit()

    suggestion = Suggestion(
        post_id=post.id,
        image_id=guard_result.chosen.image_id if guard_result.chosen else None,
        similarity_score=guard_result.chosen.similarity if guard_result.chosen else (
            candidates[0].similarity if candidates else None
        ),
        status=SuggestionStatus.pending if guard_result.accepted else SuggestionStatus.auto_rejected,
        reason=guard_result.reason,
    )
    db.add(suggestion)
    db.commit()
    db.refresh(suggestion)

    return {
        "post_id": post.id,
        "accepted": guard_result.accepted,
        "reason": guard_result.reason,
        "suggested_image": (
            {"image_id": guard_result.chosen.image_id, "filename": guard_result.chosen.filename,
             "similarity": guard_result.chosen.similarity}
            if guard_result.chosen else None
        ),
        "ranked_candidates": [
            {"image_id": c.image_id, "filename": c.filename, "category": c.category,
             "subject": c.subject, "similarity": round(c.similarity, 4)}
            for c in candidates[:5]
        ],
    }
