"""
Quick standalone sanity check for the trained classifier — run after
train_classifier.py to try a few ad-hoc resume snippets.

Usage: python ml/evaluate.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.classifier import predict_category, is_model_available

SAMPLES = [
    "Experienced python developer with django flask rest api aws docker kubernetes machine learning",
    "Recruiter with 5 years experience in talent acquisition onboarding and employee relations",
    "Frontend engineer specializing in react typescript tailwind css responsive web design",
]

if __name__ == "__main__":
    if not is_model_available():
        print("No trained model found. Run prepare_dataset.py then train_classifier.py first.")
        sys.exit(1)

    for text in SAMPLES:
        category, confidence = predict_category(text)
        print(f"[{confidence:.2%}] {category:25s} <- {text[:70]}...")
