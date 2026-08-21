# AI Image Understanding & Content Matching Engine

FlyRank Backend Track capstone. Given a library of images and a set of blog
posts, this service tags every image using a vision model, embeds images and
posts into a shared semantic space, ranks the best image for each post, and
refuses to suggest a match when nothing is confident enough — the **mismatch
guard**.

> Good suggestions when confident, safe rejection when uncertain.

## Architecture

```
Images ─(batch job)─► Vision Model ─► {tags, caption, confidence} ─► image_metadata
        └─► embed(caption) ────────► image_vectors

Posts ──────────────► embed(post text) ─────────────────────────────► post_vectors

GET /posts/:id/images
        └─► Similarity Ranking (image_vectors × post_vector)
        └─► Mismatch Guard (category check + similarity threshold + confidence)
              ├─► Suggested image (ranked, explained)
              └─► "No confident match" + explanation
        └─► Review API: approve / reject
```

## Stack

- Python + FastAPI
- PostgreSQL (via Docker)
- Gemini Flash (vision tagging) + Gemini text-embedding-004 (embeddings) — both free tier
- Pydantic (schema validation)

## Setup (clean machine)

```bash
git clone <this repo>
cd flyrank-capstone-imagerelevance

# 1. Start Postgres
docker compose up -d

# 2. Install deps
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 3. Configure secrets
cp .env.example .env
# edit .env: paste your free Gemini API key from https://aistudio.google.com/apikey

# 4. Add ~50 images to data/images/ (see data/images/README below)

# 5. Run the API
uvicorn app.main:app --reload
```

## Seed & run

```bash
# Tag all images + generate embeddings (the batch job)
curl -X POST http://localhost:8000/images/process-batch

# Seed demo posts
python -m scripts.seed_posts

# Query a match
curl http://localhost:8000/posts/1/images

# Run the eval (top-1 precision)
python -m scripts.eval

# Run tests
pytest
```

## Image corpus

~50 images across 5 categories (fox, wolf, dog, bear, deer), sourced from
Unsplash/Pexels (free license, no attribution required but appreciated).
Not committed to the repo (see `.gitignore`) — download script or manual
placement into `data/images/` before running the batch job.

## Definition of done — status

See `EVIDENCE.md` for proof of each checkbox below.

- [x] Vision output schema-validated (Pydantic), invalid responses retried then flagged
- [x] Low-confidence classifications flagged, not accepted
- [x] Batch background job with retries + progress tracking
- [x] Cost tracked per vision/embedding call (`/images/costs`)
- [x] Embeddings stored, posts return ranked suggestions
- [x] Mismatch guard rejects category mismatches + low-similarity matches
- [x] Rejections include human-readable explanation
- [x] Review API: approve / reject / inspect
- [x] Automated tests: schema validation, mismatch rejection, ranking
- [ ] Eval precision number — run `scripts/eval.py` after seeding real images + fill in `GROUND_TRUTH`

## Limitations (honest)

- Matching runs synchronously inside the request in this MVP; a production
  version would enqueue vision/embedding calls onto a real job queue
  (Celery/RQ/Inngest) instead of blocking.
- `infer_expected_category` is a simple keyword match on post text, not a
  model call — good enough to catch the wolf/fox demo case, not a general
  category classifier.
- No auth on the API — out of scope for this capstone per the brief.
- pgvector not used (array + Python cosine similarity is fine at ~50 images).

## Demo script

1. `POST /images/process-batch` — watch tags appear on the animal photos.
2. `GET /posts/1/images` (red fox post) — fox image ranks first.
3. Force a wolf image as the only candidate for a fox post — guard rejects
   with a category-mismatch reason.
4. Query a post with no good match — "no confident match" + reason.
5. `POST /review/{id}` approve one, reject another — check `GET /review`.
6. Close with the eval number from `scripts/eval.py`.
