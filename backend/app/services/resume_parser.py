"""
Resume ingestion: turns a raw uploaded file (PDF / DOCX / TXT) into clean text,
then applies lightweight extraction (skills, years of experience, candidate name).

This is the "feature extraction" layer that feeds both the ML classifier
and the semantic matching engine.
"""
import io
import json
from pathlib import Path

import pdfplumber
import docx

from app.config import SKILL_VOCAB_PATH
from app.utils.text_cleaning import clean_text, extract_years_experience, guess_candidate_name

with open(SKILL_VOCAB_PATH) as f:
    _SKILL_TAXONOMY: dict[str, list[str]] = json.load(f)

ALL_SKILLS: list[str] = sorted({s for group in _SKILL_TAXONOMY.values() for s in group})


def extract_text(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return _extract_pdf(content)
    if ext == ".docx":
        return _extract_docx(content)
    if ext in (".txt", ".md"):
        return content.decode("utf-8", errors="ignore")
    raise ValueError(f"Unsupported file type: {ext}")


def _extract_pdf(content: bytes) -> str:
    text_chunks = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            text_chunks.append(page.extract_text() or "")
    return "\n".join(text_chunks)


def _extract_docx(content: bytes) -> str:
    document = docx.Document(io.BytesIO(content))
    return "\n".join(p.text for p in document.paragraphs)


def extract_skills(text: str) -> list[str]:
    """Legacy function: returns flat list of skill strings."""
    lowered = f" {text.lower()} "
    found = []
    for skill in ALL_SKILLS:
        needle = f" {skill.lower()} "
        # also allow skill to appear at line boundaries / punctuation
        if needle in lowered or lowered.find(skill.lower()) != -1:
            found.append(skill)
    return sorted(set(found))


def extract_skills_with_category(text: str) -> list[dict]:
    """Extract skills and attach their taxonomy category.
    
    Returns:
        List of dicts: [{"skill": "python", "category": "programming_languages"}, ...]
    """
    lowered = f" {text.lower()} "
    found_with_category = []
    seen = set()
    
    for category, skills_in_category in _SKILL_TAXONOMY.items():
        for skill in skills_in_category:
            if skill not in seen:
                needle = f" {skill.lower()} "
                if needle in lowered or lowered.find(skill.lower()) != -1:
                    found_with_category.append({"skill": skill, "category": category})
                    seen.add(skill)
    
    # Sort by skill name for consistency
    return sorted(found_with_category, key=lambda x: x["skill"])


def parse_resume(filename: str, content: bytes) -> dict:
    """Full parsing pipeline used by the /resumes/upload endpoint."""
    raw_text = clean_text(extract_text(filename, content))
    skills = extract_skills(raw_text)
    years_exp = extract_years_experience(raw_text)
    candidate_name = guess_candidate_name(raw_text, filename)

    return {
        "filename": filename,
        "candidate_name": candidate_name,
        "raw_text": raw_text,
        "extracted_skills": skills,
        "years_experience": years_exp,
    }
