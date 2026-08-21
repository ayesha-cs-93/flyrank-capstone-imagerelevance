"""Top-1 precision eval.

Fill in GROUND_TRUTH below by hand: for each post title, the filename of
the image you (a human) judge to be the correct match. Run this after
posts are seeded and /posts/:id/images has been queried at least once
(or this script will trigger matching itself).

Usage: python -m scripts.eval
Prints top-1 precision, and writes the number you should paste into README.md.
"""
from app.database import SessionLocal
from app.models.db_models import Post
from app.routers.posts import suggest_images

# EDIT THIS: post title -> expected correct image filename.
# Keep this in sync with your actual seeded posts and image corpus.
GROUND_TRUTH = {
    "The behavior of red foxes": "fox_01.jpg",
    "Why wolves howl at night": "wolf_01.jpg",
    "Caring for your first dog": "dog_01.jpg",
    "Bears preparing for hibernation": "bear_01.jpg",
    "Deer migration patterns in winter": "deer_01.jpg",
}


def run_eval():
    db = SessionLocal()
    correct = 0
    total = 0
    details = []
    try:
        for title, expected_filename in GROUND_TRUTH.items():
            post = db.query(Post).filter(Post.title == title).first()
            if not post:
                print(f"SKIP: post '{title}' not found, seed it first.")
                continue

            result = suggest_images(post.id, db)
            total += 1
            suggested = result.get("suggested_image")
            got_filename = suggested["filename"] if suggested else None

            is_correct = got_filename == expected_filename
            correct += int(is_correct)
            details.append((title, expected_filename, got_filename, is_correct))

        precision = correct / total if total else 0.0

        print("\n--- Eval results ---")
        for title, expected, got, ok in details:
            mark = "PASS" if ok else "FAIL"
            print(f"[{mark}] {title!r}: expected={expected}, got={got}")

        print(f"\nTop-1 precision: {precision:.2%} ({correct}/{total})")
        return precision

    finally:
        db.close()


if __name__ == "__main__":
    run_eval()
