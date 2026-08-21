from fastapi import FastAPI

from app.database import Base, engine
from app.models import db_models  # noqa: F401 - registers models with Base
from app.routers import images, posts, review

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Image Understanding & Content Matching Engine")

app.include_router(images.router)
app.include_router(posts.router)
app.include_router(review.router)


@app.get("/")
def root():
    return {"status": "ok", "service": "image-content-matching-engine"}
