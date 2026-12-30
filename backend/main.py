"""Application entry point. Run with: uvicorn backend.main:app --reload"""
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import Base, engine
from .routes import boards, cards, lists

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

# Creates missing tables. A larger project would use Alembic migrations.
Base.metadata.create_all(engine)

app = FastAPI(title="TaskFlow API")

# Browsers only let a frontend on another domain call the API if it is listed here.
origins = os.getenv("FRONTEND_ORIGINS", "")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip().rstrip("/") for origin in origins.split(",") if origin.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (boards.router, lists.router, cards.router):
    app.include_router(router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# Serves the frontend locally. This must come after the API routes.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
