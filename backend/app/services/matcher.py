"""
Core scoring engine. Produces an explainable match score between a Job
Description and a Resume by combining three signals:

  1. Semantic similarity  — sentence-embedding cosine similarity (captures meaning,
                             not just keyword overlap; the "deep learning" signal).
  2. Skill overlap        — precise, auditable keyword match against the JD's
                             required skills (recruiters trust this one).
  3. Experience fit        — years-of-experience vs. the JD's stated minimum.

Weights are configured in app.config and sum to 1.0.
"""
from __future__ import annotations

from app.config import (
    WEIGHT_SEMANTIC_SIMILARITY,
    WEIGHT_SKILL_OVERLAP,
    WEIGHT_EXPERIENCE_FIT,
)
from app.services.embedding_engine import semantic_similarity


def _normalize_skills(skills: list) -> tuple[list[str], dict]:
    """Convert skills to normalized strings and keep a category map.
    
    Args:
        skills: List of skill strings OR list of {"skill": str, "category": str} dicts
    
    Returns:
        (normalized_strings, skill_to_category_map)
    """
    normalized = []
    category_map = {}
    for s in skills:
        if isinstance(s, dict):
            skill_name = s.get("skill", "").lower()
            category = s.get("category", "other")
            category_map[skill_name] = category
            normalized.append(skill_name)
        else:
            normalized.append(str(s).lower())
    return normalized, category_map


def _skill_overlap(
    resume_skills: list, 
    required_skills: list[str]
) -> tuple[float, list[dict], list[dict]]:
    """Score skill overlap and return categorized matched/missing skills.
    
    Args:
        resume_skills: List of skill strings OR dicts with {"skill": str, "category": str}
        required_skills: List of required skill strings
    
    Returns:
        (score, matched_skills_with_category, missing_skills_with_category)
    """
    if not required_skills:
        # If no requirements, all resume skills are "matched"
        resume_normalized, resume_categories = _normalize_skills(resume_skills)
        matched = [
            {"skill": s, "category": resume_categories.get(s, "other")}
            for s in sorted(set(resume_normalized))
        ]
        return 1.0, matched, []
    
    resume_normalized, resume_categories = _normalize_skills(resume_skills)
    required_normalized = [s.lower() for s in required_skills]
    
    resume_set = set(resume_normalized)
    required_set = set(required_normalized)
    
    matched_names = sorted(resume_set & required_set)
    missing_names = sorted(required_set - resume_set)
    
    matched = [
        {"skill": s, "category": resume_categories.get(s, "other")}
        for s in matched_names
    ]
    missing = [
        {"skill": s, "category": "other"}  # Missing skills have no category info from resume
        for s in missing_names
    ]
    
    score = len(matched_names) / len(required_set) if required_set else 1.0
    return score, matched, missing


def _experience_fit(candidate_years: float | None, required_years: float) -> float:
    if not required_years or required_years <= 0:
        return 1.0
    if candidate_years is None:
        return 0.4  # unknown experience: neutral-low, not zero
    if candidate_years >= required_years:
        # small bonus taper for meeting/exceeding requirement, capped at 1.0
        return 1.0
    return _clamp_ratio(candidate_years / required_years)


def _clamp_ratio(value: float) -> float:
    return max(0.0, min(1.0, value))


def score_resume_against_job(
    resume_text: str,
    resume_skills: list,
    resume_years: float | None,
    job_description: str,
    required_skills: list[str],
    min_experience_years: float,
) -> dict:
    sem_sim_raw = semantic_similarity(job_description, resume_text)
    skill_score_raw, matched, missing = _skill_overlap(resume_skills, required_skills)
    exp_score_raw = _experience_fit(resume_years, min_experience_years)

    sem_sim = _clamp_ratio(sem_sim_raw)
    skill_score = _clamp_ratio(skill_score_raw)
    exp_score = _clamp_ratio(exp_score_raw)
    overall = _clamp_ratio(
        WEIGHT_SEMANTIC_SIMILARITY * sem_sim
        + WEIGHT_SKILL_OVERLAP * skill_score
        + WEIGHT_EXPERIENCE_FIT * exp_score
    )

    return {
        "overall_score": round(overall * 100, 1),
        "semantic_similarity": round(sem_sim * 100, 1),
        "skill_overlap_score": round(skill_score * 100, 1),
        "experience_fit_score": round(exp_score * 100, 1),
        "matched_skills": matched,
        "missing_skills": missing,
    }
