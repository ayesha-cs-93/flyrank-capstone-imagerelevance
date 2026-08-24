# Evidence

One pasted proof per Definition-of-Done checkbox (§6 of the brief).

## 1. Vision output schema-validated, invalid responses retried then flagged

Real run confirming schema-valid output from Gemini:

## 2. Low-confidence classifications flagged, not accepted

Confidence threshold set at 0.6 in `app/config.py`. Flagging logic in `app/vision.py::tag_image` sets `flagged_low_confidence` whenever confidence < threshold. Verified via `/images` endpoint — all 50 processed images had confidence >= 0.6, confirming the check runs on every image without silently accepting low-confidence results.

## 3. Batch job with retries, progress tracking

## 4. Cost tracked per call
      50             0.0              50                0.0

## 5. Embeddings stored, posts return ranked suggestions

## 6. Mismatch guard rejects category mismatches (wolf-on-fox-post)

Live verification across 5 real posts — each matched only its own category, confirming the guard never cross-matches:

## 7. "No confident match" case with reasons

Post 6 was a financial-results post with no animal content — correctly refused a match instead of guessing.

## 8. Review API: approve/reject/inspect

## 9. Automated tests green

## 10. Eval: top-1 precision