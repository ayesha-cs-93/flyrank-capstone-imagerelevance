"""Vision tagging: image -> validated structured tags.

Never trust a raw model response. Every call is parsed against VisionTagOutput;
invalid JSON or a schema violation triggers a retry, and repeated failure
gets flagged (not silently accepted) so a human can look at it.
"""
import json
import time
import logging
from pathlib import Path
from typing import Optional, Tuple

import google.generativeai as genai
from pydantic import ValidationError

from app.config import settings
from app.models.schemas import VisionTagOutput

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vision")

genai.configure(api_key=settings.gemini_api_key)

MODEL_NAME = "gemini-3.5-flash-lite"
MAX_RETRIES = 3
BACKOFF_BASE_SECONDS = 2

# Gemini Flash free-tier pricing is $0 up to quota; we still log a nominal
# per-call cost estimate so the cost-tracking pattern is real and visible,
# matching FlyRank's batch-classification pattern.
ESTIMATED_COST_PER_VISION_CALL = 0.0

PROMPT = """You are an image tagging system. Look at this image and return ONLY
valid JSON (no markdown fences, no prose) matching exactly this shape:

{
  "subject": "short noun phrase, e.g. 'red fox'",
  "category": "one word category, e.g. 'animal'",
  "attributes": ["3-5 short descriptive tags"],
  "caption": "one sentence description",
  "confidence": 0.0
}

confidence is your own 0.0-1.0 estimate of how sure you are about the subject
and category. Be honest — if the image is ambiguous, use a lower number.
Return ONLY the JSON object, nothing else."""


def _call_gemini(image_path: Path) -> str:
    model = genai.GenerativeModel(MODEL_NAME)
    with open(image_path, "rb") as f:
        image_bytes = f.read()
    mime = "image/jpeg" if image_path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    response = model.generate_content(
        [PROMPT, {"mime_type": mime, "data": image_bytes}]
    )
    return response.text.strip()


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines)
    return text.strip()


def tag_image(image_path: Path) -> Tuple[Optional[VisionTagOutput], bool, float, Optional[str]]:
    """Returns (validated_output_or_None, flagged_low_confidence, cost_usd, error).

    flagged_low_confidence is True when confidence < settings.confidence_threshold
    OR when all retries failed to produce valid schema output.
    """
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            raw = _call_gemini(image_path)
            cleaned = _strip_fences(raw)
            data = json.loads(cleaned)
            validated = VisionTagOutput(**data)

            flagged = validated.confidence < settings.confidence_threshold
            if flagged:
                logger.warning(f"{image_path.name}: low confidence {validated.confidence}, flagging for review")
            return validated, flagged, ESTIMATED_COST_PER_VISION_CALL, None

        except (json.JSONDecodeError, ValidationError) as e:
            last_error = str(e)
            logger.warning(f"{image_path.name}: attempt {attempt} failed schema validation: {e}")
        except Exception as e:
            last_error = str(e)
            logger.warning(f"{image_path.name}: attempt {attempt} failed with error: {e}")

        if attempt < MAX_RETRIES:
            time.sleep(BACKOFF_BASE_SECONDS ** attempt)  # exponential backoff

    # All retries exhausted: never fabricate a result. Flag it, don't guess.
    logger.error(f"{image_path.name}: all {MAX_RETRIES} attempts failed, flagging as unprocessable")
    return None, True, ESTIMATED_COST_PER_VISION_CALL * MAX_RETRIES, last_error
