import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import ALLOWED_ORIGINS
from app.db.database import init_db
from app.api import routes_resume, routes_match, routes_chat, routes_candidates
from app.api.routes_interviews import router as interview_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AI-Powered Intelligent Hiring Assistant",
    description=(
        "End-to-end resume screening system: parses resumes, classifies them with a "
        "trained ML model, semantically matches them against job descriptions using "
        "sentence embeddings, generates explainable feedback, and exposes a "
        "retrieval-augmented conversational interface per candidate."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["health"])
def health():
    from app.services.classifier import is_model_available
    return {"status": "ok", "classifier_trained": is_model_available()}


app.include_router(routes_resume.router)
app.include_router(routes_match.router)
app.include_router(routes_chat.router)
app.include_router(routes_candidates.router)
app.include_router(interview_router)
