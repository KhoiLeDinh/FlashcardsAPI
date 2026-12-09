from fastapi import FastAPI
from app.api.routers import auth, flashcard
from app.core.database import Base, engine

Base.metadata.create_all(bind=engine)

app=FastAPI(title="FlashcardAPI")

app.include_router(auth.router, prefix="/api/v1")
app.include_router(flashcard.router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok"}