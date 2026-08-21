from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class VisionTagOutput(BaseModel):
    """Strict schema the Gemini Flash vision response must match.
    Anything that fails this validation is retried, then flagged — never trusted as-is.
    """
    subject: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    attributes: List[str] = Field(default_factory=list)
    caption: str = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)

    @field_validator("subject", "category", "caption")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field cannot be blank")
        return v.strip()


class PostCreate(BaseModel):
    title: str
    body: str


class PostOut(BaseModel):
    id: int
    title: str
    body: str

    class Config:
        from_attributes = True


class SuggestionOut(BaseModel):
    post_id: int
    image_id: Optional[int]
    filename: Optional[str] = None
    similarity_score: Optional[float]
    status: str
    reason: Optional[str]

    class Config:
        from_attributes = True


class ReviewDecision(BaseModel):
    decision: str  # "approve" | "reject"

    @field_validator("decision")
    @classmethod
    def valid_decision(cls, v: str) -> str:
        if v not in ("approve", "reject"):
            raise ValueError("decision must be 'approve' or 'reject'")
        return v
