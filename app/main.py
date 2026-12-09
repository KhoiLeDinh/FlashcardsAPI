from fastapi import FastAPI
from app.api.routers import auth, flashcard
from app.core.database import Base, engine
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pathlib import Path

Base.metadata.create_all(bind=engine)

app=FastAPI(title="FlashcardAPI")

app.include_router(auth.router, prefix="/api/v1")
app.include_router(flashcard.router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok"}

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

@app.get("/", include_in_schema=False)
def root_redirect():
    return RedirectResponse(url="/ui/index.html")

app.mount("/ui", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")