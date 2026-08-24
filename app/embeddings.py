"""Text -> embedding vector, via Gemini's embedding model.

Used for both image captions and post bodies so they land in the same
semantic space and can be compared with cosine similarity.
"""
import time
import logging
from typing import List, Tuple

import google.generativeai as genai

from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("embeddings")

genai.configure(api_key=settings.gemini_api_key)

EMBEDDING_MODEL = "models/gemini-embedding-001"
ESTIMATED_COST_PER_EMBED_CALL = 0.0
MAX_RETRIES = 3


def embed_text(text: str, task_type: str = "SEMANTIC_SIMILARITY") -> Tuple[List[float], float]:
    """Returns (embedding_vector, cost_usd). Retries on transient failure."""
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            result = genai.embed_content(
                model=EMBEDDING_MODEL,
                content=text,
                task_type=task_type,
            )
            return result["embedding"], ESTIMATED_COST_PER_EMBED_CALL
        except Exception as e:
            last_error = str(e)
            logger.warning(f"embed attempt {attempt} failed: {e}")
            if attempt < MAX_RETRIES:
                time.sleep(2 ** attempt)

    raise RuntimeError(f"embedding failed after {MAX_RETRIES} attempts: {last_error}")
