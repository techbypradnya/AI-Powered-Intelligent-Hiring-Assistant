"""
Loads the Kaggle "Resume Dataset" (Category, Resume columns) and produces a
cleaned CSV ready for training.

Dataset: https://www.kaggle.com/datasets/rayyankauchali0/resume-dataset

Usage:
    1. Download via the Kaggle CLI (needs ~/.kaggle/kaggle.json credentials):
         kaggle datasets download -d rayyankauchali0/resume-dataset -p ml/raw_data --unzip
    2. python ml/prepare_dataset.py

If no Kaggle download is present, this script falls back to generating a
small synthetic dataset (ml/raw_data/synthetic_resumes.csv) so the rest of
the pipeline (training, the API, the UI) can be exercised end-to-end without
any external dependency — swap in the real dataset for real accuracy.
"""
import re
import sys
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).parent / "raw_data"
RAW_DIR.mkdir(exist_ok=True)
OUT_PATH = Path(__file__).parent / "processed_resumes.csv"


def clean(text: str) -> str:
    text = re.sub(r"http\S+", " ", text)
    text = re.sub(r"[^A-Za-z0-9+#.,/\- ]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def find_kaggle_file() -> Path | None:
    """The Kaggle dataset has shipped as both a .csv and a .jsonl at different
    times — check for either, preferring .csv if both exist."""
    csvs = list(RAW_DIR.glob("*.csv"))
    if csvs:
        return csvs[0]
    jsonls = list(RAW_DIR.glob("*.jsonl"))
    if jsonls:
        return jsonls[0]
    return None


def load_any(path: Path) -> pd.DataFrame:
    if path.suffix == ".jsonl":
        return pd.read_json(path, lines=True)
    return pd.read_csv(path)


CATEGORY_ALIASES = ["Category", "category", "label", "Label", "job_category", "field", "role", "Role"]
TEXT_ALIASES = ["Resume", "Resume_str", "resume", "resume_text", "text", "Text", "content", "Content"]


def resolve_column(df: pd.DataFrame, aliases: list[str]) -> str | None:
    for name in aliases:
        if name in df.columns:
            return name
    return None


def build_synthetic_dataset() -> pd.DataFrame:
    """Small hand-authored fallback so the pipeline is runnable with zero setup.
    Replace with the real Kaggle CSV for production-grade accuracy."""
    samples = {
        "Data Science": [
            "Experienced data scientist skilled in python pandas numpy scikit-learn machine learning deep learning tensorflow keras nlp computer vision statistics data visualization",
            "Built predictive models using python and xgboost, deployed ML pipelines on aws, strong background in statistics and experiment design",
        ],
        "Software Engineer": [
            "Backend software engineer proficient in java spring boot microservices rest api sql docker kubernetes ci cd git agile",
            "Full stack developer experienced with react node.js express mongodb typescript unit testing system design",
        ],
        "Web Developer": [
            "Frontend developer skilled in react javascript html css tailwind next.js responsive design rest api integration",
            "Web developer with php laravel mysql html css javascript jquery bootstrap experience building e-commerce sites",
        ],
        "HR": [
            "Human resources specialist experienced in recruitment onboarding employee relations communication leadership performance management",
            "HR generalist skilled in talent acquisition payroll compliance conflict resolution project management",
        ],
        "DevOps Engineer": [
            "DevOps engineer experienced with aws azure terraform docker kubernetes jenkins ci cd linux infrastructure as code",
            "Site reliability engineer skilled in kubernetes prometheus grafana ci cd pipelines cloud infrastructure automation",
        ],
    }
    rows = []
    for category, texts in samples.items():
        for t in texts:
            rows.append({"Category": category, "Resume": t})
    return pd.DataFrame(rows)


def main():
    kaggle_file = find_kaggle_file()
    if kaggle_file:
        print(f"Found Kaggle dataset at {kaggle_file}, loading...")
        df = load_any(kaggle_file)
    else:
        print(
            "No CSV or JSONL found in ml/raw_data/. Falling back to a small synthetic dataset.\n"
            "For real accuracy, run:\n"
            "  kaggle datasets download -d rayyankauchali0/resume-dataset -p ml/raw_data --unzip\n"
        )
        df = build_synthetic_dataset()

    category_col = resolve_column(df, CATEGORY_ALIASES)
    text_col = resolve_column(df, TEXT_ALIASES)

    if category_col is None or text_col is None:
        print(
            "ERROR: couldn't recognize the category/text columns automatically.\n"
            f"Columns found in the file: {list(df.columns)}\n"
            f"Resolved category column: {category_col!r}, text column: {text_col!r}\n"
            "Open ml/prepare_dataset.py and add the real column names to CATEGORY_ALIASES / "
            "TEXT_ALIASES near the top of the file, then re-run.",
            file=sys.stderr,
        )
        sys.exit(1)

    df = df[[category_col, text_col]].rename(columns={category_col: "Category", text_col: "Resume"})
    df = df.dropna()
    df["Resume"] = df["Resume"].astype(str).map(clean)
    df = df[df["Resume"].str.len() > 20]
    df = df.drop_duplicates(subset=["Resume"])

    df.to_csv(OUT_PATH, index=False)
    print(f"Saved {len(df)} cleaned rows across {df['Category'].nunique()} categories to {OUT_PATH}")


if __name__ == "__main__":
    main()
