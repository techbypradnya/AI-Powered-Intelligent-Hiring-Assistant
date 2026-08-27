"""
Trains the resume-category classifier used by app/services/classifier.py.

Pipeline: TF-IDF (word uni+bi-grams, English stopwords removed) -> multinomial
Logistic Regression with class balancing (handles the Kaggle dataset's
uneven category sizes well and stays fast to train/serve).

Run:
    python ml/prepare_dataset.py   # once, to produce processed_resumes.csv
    python ml/train_classifier.py

Outputs (used by the API at inference time):
    ml/artifacts/tfidf_vectorizer.joblib
    ml/artifacts/resume_category_clf.joblib
    ml/artifacts/label_encoder.joblib
"""
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from sklearn.preprocessing import LabelEncoder

ROOT = Path(__file__).parent
DATA_PATH = ROOT / "processed_resumes.csv"
ARTIFACT_DIR = ROOT / "artifacts"
ARTIFACT_DIR.mkdir(exist_ok=True)


def main():
    if not DATA_PATH.exists():
        print("processed_resumes.csv not found — run `python ml/prepare_dataset.py` first.", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(DATA_PATH)
    print(f"Loaded {len(df)} rows, {df['Category'].nunique()} categories.")

    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df["Category"])

    # A held-out split only makes sense once each class has enough samples;
    # the tiny bundled synthetic fallback (2 rows/class) trains on everything instead.
    class_counts = pd.Series(y).value_counts()
    n_classes = len(class_counts)
    can_split = len(df) >= n_classes * 5 and class_counts.min() >= 2

    if can_split:
        X_train_text, X_test_text, y_train, y_test = train_test_split(
            df["Resume"], y, test_size=0.2, random_state=42, stratify=y
        )
    else:
        print("Dataset too small for a held-out split — training on all rows "
              "(expected for the bundled synthetic fallback; the real Kaggle "
              "dataset will split normally).")
        X_train_text, y_train = df["Resume"], y
        X_test_text, y_test = pd.Series([], dtype=str), []

    vectorizer = TfidfVectorizer(
        max_features=20000,
        ngram_range=(1, 2),
        stop_words="english",
        sublinear_tf=True,
    )
    X_train = vectorizer.fit_transform(X_train_text)
    X_test = vectorizer.transform(X_test_text) if len(X_test_text) > 0 else None

    clf = LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
    )
    clf.fit(X_train, y_train)

    if X_test is not None and X_test.shape[0] > 0:
        y_pred = clf.predict(X_test)
        print("\n--- Held-out evaluation ---")
        print(classification_report(
            y_test, y_pred, target_names=label_encoder.classes_, zero_division=0
        ))

    joblib.dump(vectorizer, ARTIFACT_DIR / "tfidf_vectorizer.joblib")
    joblib.dump(clf, ARTIFACT_DIR / "resume_category_clf.joblib")
    joblib.dump(label_encoder, ARTIFACT_DIR / "label_encoder.joblib")
    print(f"\nSaved model artifacts to {ARTIFACT_DIR}")


if __name__ == "__main__":
    main()
