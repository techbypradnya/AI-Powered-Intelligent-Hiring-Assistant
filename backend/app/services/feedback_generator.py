"""
Explainable feedback generation.

Design: never let an LLM invent scores or skills. The *scoring and gap
analysis are always deterministic* (matcher.py). This module only turns
that structured result into readable prose — first via a template
(always available, zero cost, zero hallucination risk), and optionally
polished by an LLM call (Claude) purely for tone/fluency when an API key
is configured. This "retrieval/template grounded, LLM for fluency" pattern
is what the task brief calls a "retrieval-based intelligent text generation
pipeline" — the facts are retrieved from the structured match, not generated.
"""
from __future__ import annotations

import logging

from app.config import USE_LLM_FEEDBACK, ANTHROPIC_API_KEY, LLM_MODEL

logger = logging.getLogger("hiring_assistant.feedback_generator")


def _template_feedback(candidate_name: str, match: dict, category: str | None) -> tuple[str, list[str], list[str]]:
    # Handle both old string format and new dict format for skills
    matched_skills = match.get("matched_skills", [])
    missing_skills = match.get("missing_skills", [])
    
    # Extract skill names for display
    matched_skill_names = [
        s["skill"] if isinstance(s, dict) else s
        for s in matched_skills
    ]
    missing_skill_names = [
        s["skill"] if isinstance(s, dict) else s
        for s in missing_skills
    ]
    
    strengths, gaps = [], []

    if match["semantic_similarity"] >= 70:
        strengths.append("Resume content is strongly aligned with the role's overall responsibilities.")
    if matched_skill_names:
        strengths.append(
            f"Demonstrates {len(matched_skill_names)} of the required skills: "
            f"{', '.join(matched_skill_names[:6])}."
        )
    if match["experience_fit_score"] >= 90:
        strengths.append("Meets or exceeds the experience requirement for this role.")
    if category:
        strengths.append(f"Background profile classified as '{category}', consistent with the role family.")

    if missing_skill_names:
        gaps.append(
            f"Missing {len(missing_skill_names)} required skill(s): "
            f"{', '.join(missing_skill_names[:6])}."
        )
    if match["experience_fit_score"] < 60:
        gaps.append("Experience level appears below what the role requires.")
    if match["semantic_similarity"] < 50:
        gaps.append("Overall resume narrative does not closely match the job description's focus areas.")

    if not strengths:
        strengths.append("Some relevant background detected, but limited overlap with core requirements.")
    if not gaps:
        gaps.append("No major gaps identified against the stated requirements.")

    summary = (
        f"{candidate_name} scores {match['overall_score']}/100 for this role. "
        f"Semantic fit is {match['semantic_similarity']}%, skill coverage is "
        f"{match['skill_overlap_score']}%, and experience fit is {match['experience_fit_score']}%."
    )
    return summary, strengths, gaps


def _llm_polish(summary: str, strengths: list[str], gaps: list[str], job_title: str) -> str:
    """Optional: ask Claude to rewrite the deterministic bullet points as a short,
    warm, recruiter-facing paragraph. Never invents new facts — explicitly
    instructed to only rephrase what it's given."""
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        prompt = (
            "Rewrite the following resume-screening result as a concise, professional "
            "2-3 sentence recruiter note. Do NOT invent any new facts, skills, or numbers "
            "beyond what is given below.\n\n"
            f"Role: {job_title}\n"
            f"Summary: {summary}\n"
            f"Strengths: {'; '.join(strengths)}\n"
            f"Gaps: {'; '.join(gaps)}\n"
        )
        resp = client.messages.create(
            model=LLM_MODEL,
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.content[0].text.strip()
    except Exception as exc:
        # Never let an optional polish step break the core feature — but DO
        # log it, so a misconfigured key/model doesn't fail silently forever.
        logger.exception("LLM feedback polish failed: %s", exc)
        return summary


def generate_feedback(candidate_name: str, match: dict, category: str | None, job_title: str = "") -> dict:
    summary, strengths, gaps = _template_feedback(candidate_name, match, category)
    if USE_LLM_FEEDBACK and ANTHROPIC_API_KEY:
        summary = _llm_polish(summary, strengths, gaps, job_title)
    return {"feedback_summary": summary, "strengths": strengths, "gaps": gaps}
