from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.batch import run_vision_tagging_job, run_embedding_job
from app.models.db_models import Image, ImageMetadata

router = APIRouter(prefix="/images", tags=["images"])

IMAGE_DIR = Path("data/images")


@router.post("/process-batch")
def process_batch(db: Session = Depends(get_db)):
    """Run the vision tagging batch job over data/images/, then embed everything.
    Synchronous for simplicity in this capstone; a real production system
    would enqueue this onto a worker queue.
    """
    if not IMAGE_DIR.exists():
        raise HTTPException(status_code=400, detail=f"{IMAGE_DIR} does not exist")

    tagging_job = run_vision_tagging_job(db, IMAGE_DIR)
    embedding_job = run_embedding_job(db)

    return {
        "tagging_job": {
            "id": tagging_job.id,
            "status": tagging_job.status,
            "total": tagging_job.total_items,
            "processed": tagging_job.processed_items,
            "failed": tagging_job.failed_items,
        },
        "embedding_job": {
            "id": embedding_job.id,
            "status": embedding_job.status,
            "total": embedding_job.total_items,
            "processed": embedding_job.processed_items,
            "failed": embedding_job.failed_items,
        },
    }


@router.get("")
def list_images(db: Session = Depends(get_db)):
    rows = db.query(Image).join(ImageMetadata).all()
    return [
        {
            "id": img.id,
            "filename": img.filename,
            "subject": img.metadata_row.subject,
            "category": img.metadata_row.category,
            "confidence": img.metadata_row.confidence,
            "flagged_low_confidence": bool(img.metadata_row.flagged_low_confidence),
        }
        for img in rows
    ]


@router.get("/costs")
def cost_summary(db: Session = Depends(get_db)):
    """Per-call cost log, aggregated. Satisfies probe 6."""
    from app.models.db_models import ImageVector
    vision_total = db.query(ImageMetadata).with_entities(
        ImageMetadata.vision_cost_usd
    ).all()
    embed_total = db.query(ImageVector).with_entities(
        ImageVector.embedding_cost_usd
    ).all()
    return {
        "vision_calls": len(vision_total),
        "vision_cost_usd": sum(c[0] for c in vision_total),
        "embedding_calls": len(embed_total),
        "embedding_cost_usd": sum(c[0] for c in embed_total),
    }
