import pytest
from pydantic import ValidationError

from app.models.schemas import VisionTagOutput
from app.matching import Candidate, apply_mismatch_guard, cosine_similarity, rank_candidates


# --- Schema validation ---

def test_valid_vision_output_parses():
    data = {
        "subject": "red fox", "category": "animal",
        "attributes": ["orange fur", "wild"],
        "caption": "A red fox in a forest", "confidence": 0.94,
    }
    out = VisionTagOutput(**data)
    assert out.subject == "red fox"
    assert out.confidence == 0.94


def test_invalid_confidence_out_of_range_rejected():
    data = {
        "subject": "red fox", "category": "animal",
        "attributes": [], "caption": "desc", "confidence": 1.5,
    }
    with pytest.raises(ValidationError):
        VisionTagOutput(**data)


def test_blank_subject_rejected():
    data = {
        "subject": "   ", "category": "animal",
        "attributes": [], "caption": "desc", "confidence": 0.9,
    }
    with pytest.raises(ValidationError):
        VisionTagOutput(**data)


# --- Cosine similarity ---

def test_cosine_similarity_identical_vectors():
    v = [1.0, 0.0, 0.0]
    assert cosine_similarity(v, v) == pytest.approx(1.0)


def test_cosine_similarity_orthogonal_vectors():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


# --- Ranking ---

def test_rank_candidates_orders_by_similarity_desc():
    post_emb = [1.0, 0.0]
    rows = [
        (1, "wolf.jpg", "animal", "wolf", 0.9, [0.5, 0.5]),
        (2, "fox.jpg", "animal", "red fox", 0.95, [0.99, 0.01]),
    ]
    ranked = rank_candidates(post_emb, rows)
    assert ranked[0].filename == "fox.jpg"
    assert ranked[0].similarity > ranked[1].similarity


# --- The mismatch guard (probe 2, 3, 4) ---

def test_guard_accepts_high_similarity_matching_category():
    candidates = [Candidate(image_id=1, filename="fox.jpg", category="animal",
                             subject="red fox", confidence=0.9, similarity=0.9)]
    result = apply_mismatch_guard("animal", candidates)
    assert result.accepted is True
    assert result.chosen.filename == "fox.jpg"


def test_guard_rejects_low_similarity():
    candidates = [Candidate(image_id=1, filename="dog.jpg", category="animal",
                             subject="dog", confidence=0.8, similarity=0.3)]
    result = apply_mismatch_guard("animal", candidates)
    assert result.accepted is False
    assert "threshold" in result.reason.lower()


def test_guard_rejects_category_mismatch_wolf_on_fox_post():
    """The headline scenario from the brief: force wolf as candidate for a
    fox post. Guard must refuse with a category-mismatch explanation.
    """
    candidates = [Candidate(image_id=2, filename="wolf.jpg", category="wolf",
                             subject="gray wolf", confidence=0.9, similarity=0.85)]
    result = apply_mismatch_guard("fox", candidates)
    assert result.accepted is False
    assert "mismatch" in result.reason.lower()
    assert result.chosen is None


def test_guard_no_candidates_returns_no_match():
    result = apply_mismatch_guard("animal", [])
    assert result.accepted is False
    assert "no images" in result.reason.lower()
