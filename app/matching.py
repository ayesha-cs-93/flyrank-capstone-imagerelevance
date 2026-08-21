"""Semantic matching + the mismatch guard.

The guard is the production-critical piece: it decides whether the
best-ranked candidate is actually good enough to suggest, or whether the
system should say "no confident match" instead of guessing.
"""
from dataclasses import dataclass
from typing import List, Optional

import numpy as np

from app.config import settings


def cosine_similarity(a: List[float], b: List[float]) -> float:
    a, b = np.array(a), np.array(b)
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


@dataclass
class Candidate:
    image_id: int
    filename: str
    category: str
    subject: str
    confidence: float
    similarity: float


@dataclass
class GuardResult:
    accepted: bool
    reason: str
    chosen: Optional[Candidate] = None


def rank_candidates(post_embedding: List[float], image_rows: list) -> List[Candidate]:
    """image_rows: list of (image_id, filename, category, subject, confidence, embedding)."""
    candidates = []
    for image_id, filename, category, subject, confidence, embedding in image_rows:
        sim = cosine_similarity(post_embedding, embedding)
        candidates.append(Candidate(
            image_id=image_id, filename=filename, category=category,
            subject=subject, confidence=confidence, similarity=sim,
        ))
    candidates.sort(key=lambda c: c.similarity, reverse=True)
    return candidates


def apply_mismatch_guard(
    post_expected_category: Optional[str],
    candidates: List[Candidate],
) -> GuardResult:
    """Decide whether the top candidate is good enough to suggest.

    Rejection reasons are deliberately explicit, per probe 3/4 in the brief:
    - similarity below threshold
    - category mismatch between expected subject and detected subject
    """
    if not candidates:
        return GuardResult(accepted=False, reason="No images available to match against.")

    top = candidates[0]

    if top.similarity < settings.similarity_threshold:
        return GuardResult(
            accepted=False,
            reason=(
                f"No confident match found. Similarity below threshold "
                f"({top.similarity:.2f} < {settings.similarity_threshold})."
            ),
        )

    if post_expected_category and top.category.lower() != post_expected_category.lower():
        return GuardResult(
            accepted=False,
            reason=(
                f"Category mismatch: expected '{post_expected_category}', "
                f"detected '{top.category}' ({top.subject})."
            ),
        )

    return GuardResult(
        accepted=True,
        reason=f"Matched '{top.subject}' with similarity {top.similarity:.2f}.",
        chosen=top,
    )


def infer_expected_category(post_title: str, post_body: str, known_categories: List[str]) -> Optional[str]:
    """Lightweight heuristic: check if any known category word appears in the
    post text. This is a simple keyword check, not a model call — the real
    matching happens via embeddings; this only helps the guard's category
    check catch obvious mismatches like the wolf-on-a-fox-post case.
    """
    text = f"{post_title} {post_body}".lower()
    for cat in known_categories:
        if cat.lower() in text:
            return cat
    return None
