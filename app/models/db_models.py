import enum
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime, ForeignKey,
    Enum as SAEnum, ARRAY, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship

from app.database import Base


class JobStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"


class SuggestionStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    auto_rejected = "auto_rejected"  # rejected by the mismatch guard, not a human


class Image(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True)
    filename = Column(String, nullable=False, unique=True)
    filepath = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    metadata_row = relationship("ImageMetadata", back_populates="image", uselist=False)
    vector_row = relationship("ImageVector", back_populates="image", uselist=False)


class ImageMetadata(Base):
    __tablename__ = "image_metadata"

    id = Column(Integer, primary_key=True)
    image_id = Column(Integer, ForeignKey("images.id"), nullable=False, unique=True)
    subject = Column(String, nullable=False)
    category = Column(String, nullable=False, index=True)
    attributes = Column(ARRAY(String), default=list)
    caption = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False)
    flagged_low_confidence = Column(Integer, default=0)  # 0/1 boolean flag
    vision_cost_usd = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    image = relationship("Image", back_populates="metadata_row")


class ImageVector(Base):
    __tablename__ = "image_vectors"

    id = Column(Integer, primary_key=True)
    image_id = Column(Integer, ForeignKey("images.id"), nullable=False, unique=True)
    embedding = Column(ARRAY(Float), nullable=False)
    embedding_cost_usd = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    image = relationship("Image", back_populates="vector_row")


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    vector_row = relationship("PostVector", back_populates="post", uselist=False)


class PostVector(Base):
    __tablename__ = "post_vectors"

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False, unique=True)
    embedding = Column(ARRAY(Float), nullable=False)
    embedding_cost_usd = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    post = relationship("Post", back_populates="vector_row")


class Suggestion(Base):
    __tablename__ = "suggestions"
    __table_args__ = (
        UniqueConstraint("post_id", "image_id", name="uq_post_image"),
        Index("ix_suggestions_post_status", "post_id", "status"),
    )

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    image_id = Column(Integer, ForeignKey("images.id"), nullable=True)  # null when "no confident match"
    similarity_score = Column(Float, nullable=True)
    status = Column(SAEnum(SuggestionStatus), default=SuggestionStatus.pending, nullable=False)
    reason = Column(Text, nullable=True)  # human-readable explanation, esp. for rejections
    created_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime, nullable=True)


class BatchJob(Base):
    __tablename__ = "batch_jobs"

    id = Column(Integer, primary_key=True)
    job_type = Column(String, nullable=False)  # "vision_tagging" | "embedding"
    status = Column(SAEnum(JobStatus), default=JobStatus.pending, nullable=False)
    total_items = Column(Integer, default=0)
    processed_items = Column(Integer, default=0)
    failed_items = Column(Integer, default=0)
    retries = Column(Integer, default=0)
    error_log = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
