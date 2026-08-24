# Build Log — AI usage, honestly

## Phase 1 — Design

- Used Claude to scaffold the initial architecture (FastAPI routers, SQLAlchemy models, matching/guard logic split into separate modules).
- Kept the DB schema as designed — images, image_metadata, image_vectors, posts, post_vectors, suggestions, batch_jobs.

## Phase 2 — Vision pipeline

- Had to change the Gemini model name three times during setup: gemini-1.5-flash and gemini-2.0-flash-lite were both deprecated by Google since the code was written; ended up on gemini-3.5-flash-lite after checking the actual error messages from the API.
- Hit the free-tier daily quota (20 requests/day) on gemini-3.7-flash before switching models — had to wait and retry with a different model to keep testing.
- Also hit a network-level block on Gemini's API from my local ISP — had to use a VPN to get calls through reliably.

## Phase 3 — Matching engine

- Mismatch guard logic: checks similarity threshold first, then category match.
- Similarity threshold left at the default 0.75 — tested it against a real off-topic post (a financial-results post) and it correctly refused a match (best candidate scored 0.70), so the default held up without tuning.

## Phase 4 — Production layer

- Also had to update the embeddings model name (models/text-embedding-004 → models/gemini-embedding-001) since the old one was deprecated too.
- Switched from psycopg2-binary to psycopg[binary] v3 because Python 3.14 had no prebuilt wheel for the old driver.
- Tested all 5 seeded posts end-to-end plus one deliberately unrelated post to confirm the "no confident match" path works, not just the happy path.

## What I'd explain if picked at random

- `app/matching.py::apply_mismatch_guard` — checks similarity threshold first, then category match. Order matters because a low-similarity match should be rejected on its own merits before even checking category — a wrong category is a more specific reason to give, so it only gets reported once we know the candidate was at least similarity-plausible.
- `app/vision.py::tag_image` — retries up to 3 times with exponential backoff before giving up. On final failure it does NOT return a guessed result — it returns None and flags the image, so a human has to look at it. This was a deliberate choice to match the brief's "never trust invalid model output" rule.
- `app/batch.py::run_vision_tagging_job` — skips images that are already tagged (checks for an existing metadata row) so re-running the batch endpoint is idempotent and doesn't burn API quota re-tagging the same images.