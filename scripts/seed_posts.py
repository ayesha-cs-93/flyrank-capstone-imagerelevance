"""Seeds a handful of demo blog posts so /posts/:id/images has something to
query against. Run after images are processed (app/routers/images.py
process-batch) and their embeddings exist.

Usage: python -m scripts.seed_posts
"""
from app.database import SessionLocal
from app.models.db_models import Post

SAMPLE_POSTS = [
    ("The behavior of red foxes", "Red foxes (Vulpes vulpes) are highly adaptable predators found across "
     "forests, grasslands, and even urban edges. This post covers their hunting patterns and social structure."),
    ("Why wolves howl at night", "Gray wolves use howling to communicate across long distances with their pack. "
     "This article explores the science behind wolf vocalizations."),
    ("Caring for your first dog", "Bringing home a new dog? Here's a practical guide covering feeding schedules, "
     "training basics, and vet checkups for new dog owners."),
    ("Bears preparing for hibernation", "As autumn approaches, bears enter hyperphagia, eating up to 20,000 "
     "calories a day to prepare for winter hibernation."),
    ("Deer migration patterns in winter", "Deer herds shift to lower elevations as snow depth increases, "
     "following predictable seasonal migration routes."),
]


def seed():
    db = SessionLocal()
    try:
        for title, body in SAMPLE_POSTS:
            exists = db.query(Post).filter(Post.title == title).first()
            if not exists:
                db.add(Post(title=title, body=body))
        db.commit()
        print(f"Seeded {len(SAMPLE_POSTS)} posts (skipped duplicates).")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
