"""
Central configuration for the AI-Powered Intelligent Hiring Assistant.
All tunables live here so the rest of the codebase never hardcodes paths / constants.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "ml" / "artifacts"
UPLOAD_DIR = DATA_DIR / "uploads"
VECTOR_STORE_DIR = DATA_DIR / "vector_store"
DB_PATH = BASE_DIR / "hiring_assistant.db"

for d in (DATA_DIR, MODEL_DIR, UPLOAD_DIR, VECTOR_STORE_DIR):
    d.mkdir(parents=True, exist_ok=True)

# --- Embedding / ML settings -------------------------------------------------
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
CLASSIFIER_PATH = MODEL_DIR / "resume_category_clf.joblib"
VECTORIZER_PATH = MODEL_DIR / "tfidf_vectorizer.joblib"
LABEL_ENCODER_PATH = MODEL_DIR / "label_encoder.joblib"

# --- Scoring weights (how the final match score is composed) ----------------
WEIGHT_SEMANTIC_SIMILARITY = 0.55   # sentence-embedding cosine similarity (JD <-> resume)
WEIGHT_SKILL_OVERLAP = 0.30         # explicit skill keyword overlap
WEIGHT_EXPERIENCE_FIT = 0.15        # years-of-experience match against JD requirement

# --- LLM (optional, used to turn structured feedback into natural language) -
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "claude-sonnet-5")
USE_LLM_FEEDBACK = bool(ANTHROPIC_API_KEY)

# --- CORS ---------------------------------------------------------------------
ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]

# --- Known skill vocabulary (extend freely / load from a bigger taxonomy) ---
SKILL_VOCAB_PATH = DATA_DIR / "skills_taxonomy.json"
