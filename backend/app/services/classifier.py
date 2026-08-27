"""
Loads the trained resume-category classifier (see ml/train_classifier.py)
and exposes a single predict() function used at ingestion time.

Model: TF-IDF (word 1-2 grams) -> Logistic Regression (multinomial, class-balanced).
This mirrors the classic strong baseline for the Kaggle "Resume Dataset"
(Category classification over ~25 job families) and is fast enough to run
synchronously on upload; swap in a fine-tuned transformer (e.g. DistilBERT)
for higher accuracy without changing the calling code.
"""
from __future__ import annotations
import joblib
from app.config import CLASSIFIER_PATH, VECTORIZER_PATH, LABEL_ENCODER_PATH

# Cache artifacts only after they've been successfully loaded. Do not cache
# a missing state (None) so the server will pick up model files that are
# added after startup.
_ARTIFACTS: tuple | None = None


def _load_artifacts():
    global _ARTIFACTS
    if _ARTIFACTS is not None:
        return _ARTIFACTS

    if not (CLASSIFIER_PATH.exists() and VECTORIZER_PATH.exists() and LABEL_ENCODER_PATH.exists()):
        return None

    clf = joblib.load(CLASSIFIER_PATH)
    vectorizer = joblib.load(VECTORIZER_PATH)
    label_encoder = joblib.load(LABEL_ENCODER_PATH)
    _ARTIFACTS = (clf, vectorizer, label_encoder)
    return _ARTIFACTS


def is_model_available() -> bool:
    return _load_artifacts() is not None


def predict_category(text: str) -> tuple[str | None, float | None]:
    """Returns (predicted_category, confidence). Falls back to (None, None)
    gracefully if the model hasn't been trained yet, so the app never crashes
    on a fresh clone before `python ml/train_classifier.py` has been run."""
    artifacts = _load_artifacts()
    if artifacts is None:
        return None, None

    clf, vectorizer, label_encoder = artifacts
    X = vectorizer.transform([text])
    probs = clf.predict_proba(X)[0]
    top_idx = probs.argmax()
    category = label_encoder.inverse_transform([top_idx])[0]
    confidence = float(probs[top_idx])
    return category, round(confidence, 4)
