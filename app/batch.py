"""Background batch processing for vision tagging and embedding generation.

Vision and embedding calls are slow and run in bulk, so they never block a
request — they run as a tracked batch job with progress, retries, and a
per-call cost total, matching FlyRank's batch-classification pattern.
"""
import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.db_models import Image, ImageMetadata, ImageVector, Post, PostVector, BatchJob, JobStatus
from app.vision import tag_image
from app.embeddings import embed_text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("batch")


def run_vision_tagging_job(db: Session, image_dir: Path) -> BatchJob:
    image_paths = sorted(
        [p for p in image_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
    )

    job = BatchJob(job_type="vision_tagging", status=JobStatus.running,
                    total_items=len(image_paths), started_at=datetime.utcnow())
    db.add(job)
    db.commit()
    db.refresh(job)

    errors = []
    for path in image_paths:
        try:
            existing = db.query(Image).filter(Image.filename == path.name).first()
            if existing and existing.metadata_row:
                job.processed_items += 1
                continue

            image_row = existing or Image(filename=path.name, filepath=str(path))
            if not existing:
                db.add(image_row)
                db.flush()

            validated, flagged, cost, error = tag_image(path)

            if validated is None:
                job.failed_items += 1
                errors.append(f"{path.name}: {error}")
                logger.error(f"Permanently failed to tag {path.name}: {error}")
                db.commit()
                continue

            meta = ImageMetadata(
                image_id=image_row.id,
                subject=validated.subject,
                category=validated.category,
                attributes=validated.attributes,
                caption=validated.caption,
                confidence=validated.confidence,
                flagged_low_confidence=1 if flagged else 0,
                vision_cost_usd=cost,
            )
            db.add(meta)
            job.processed_items += 1
            db.commit()

        except Exception as e:
            job.failed_items += 1
            job.retries += 1
            errors.append(f"{path.name}: {e}")
            logger.exception(f"Unexpected error tagging {path.name}")
            db.rollback()

    job.status = JobStatus.done if job.failed_items == 0 else JobStatus.done
    job.error_log = "\n".join(errors) if errors else None
    job.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return job


def run_embedding_job(db: Session) -> BatchJob:
    images_needing_embeddings = (
        db.query(Image)
        .join(ImageMetadata)
        .outerjoin(ImageVector)
        .filter(ImageVector.id.is_(None))
        .all()
    )
    posts_needing_embeddings = (
        db.query(Post)
        .outerjoin(PostVector)
        .filter(PostVector.id.is_(None))
        .all()
    )

    total = len(images_needing_embeddings) + len(posts_needing_embeddings)
    job = BatchJob(job_type="embedding", status=JobStatus.running,
                    total_items=total, started_at=datetime.utcnow())
    db.add(job)
    db.commit()
    db.refresh(job)

    errors = []

    for image in images_needing_embeddings:
        try:
            caption = image.metadata_row.caption
            vector, cost = embed_text(caption)
            db.add(ImageVector(image_id=image.id, embedding=vector, embedding_cost_usd=cost))
            job.processed_items += 1
            db.commit()
        except Exception as e:
            job.failed_items += 1
            errors.append(f"image {image.id}: {e}")
            db.rollback()

    for post in posts_needing_embeddings:
        try:
            text = f"{post.title}\n{post.body}"
            vector, cost = embed_text(text)
            db.add(PostVector(post_id=post.id, embedding=vector, embedding_cost_usd=cost))
            job.processed_items += 1
            db.commit()
        except Exception as e:
            job.failed_items += 1
            errors.append(f"post {post.id}: {e}")
            db.rollback()

    job.status = JobStatus.done
    job.error_log = "\n".join(errors) if errors else None
    job.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return job
