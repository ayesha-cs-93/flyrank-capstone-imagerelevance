from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.db_models import Suggestion, SuggestionStatus
from app.models.schemas import ReviewDecision

router = APIRouter(prefix="/review", tags=["review"])


@router.get("")
def list_pending(db: Session = Depends(get_db)):
    rows = db.query(Suggestion).filter(Suggestion.status == SuggestionStatus.pending).all()
    return [
        {"id": s.id, "post_id": s.post_id, "image_id": s.image_id,
         "similarity_score": s.similarity_score, "reason": s.reason}
        for s in rows
    ]


@router.post("/{suggestion_id}")
def review_suggestion(suggestion_id: int, payload: ReviewDecision, db: Session = Depends(get_db)):
    suggestion = db.query(Suggestion).filter(Suggestion.id == suggestion_id).first()
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")

    suggestion.status = SuggestionStatus.approved if payload.decision == "approve" else SuggestionStatus.rejected
    suggestion.reviewed_at = datetime.utcnow()
    db.commit()
    db.refresh(suggestion)

    return {"id": suggestion.id, "status": suggestion.status, "reviewed_at": suggestion.reviewed_at}
