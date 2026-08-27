import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.matcher import _skill_overlap, _experience_fit, score_resume_against_job


def test_skill_overlap_perfect_match():
    score, matched, missing = _skill_overlap(["python", "sql", "aws"], ["python", "sql"])
    assert score == 1.0
    assert missing == []


def test_skill_overlap_partial_match():
    score, matched, missing = _skill_overlap(["python"], ["python", "sql", "aws"])
    assert round(score, 2) == round(1 / 3, 2)
    missing_names = {m["skill"] for m in missing}
    assert "sql" in missing_names and "aws" in missing_names


def test_skill_overlap_no_requirements():
    score, matched, missing = _skill_overlap(["python"], [])
    assert score == 1.0
    assert missing == []


def test_experience_fit_meets_requirement():
    assert _experience_fit(5, 3) == 1.0


def test_experience_fit_below_requirement():
    assert _experience_fit(1, 4) == 0.25


def test_experience_fit_unknown_candidate_years():
    assert _experience_fit(None, 3) == 0.4


def test_experience_fit_no_requirement():
    assert _experience_fit(None, 0) == 1.0


def test_score_resume_against_job_clamps_scores():
    with patch("app.services.matcher.semantic_similarity", return_value=1.2), \
         patch("app.services.matcher._skill_overlap", return_value=(1.5, [], [])), \
         patch("app.services.matcher._experience_fit", return_value=1.3):
        match = score_resume_against_job(
            resume_text="test resume",
            resume_skills=["python"],
            resume_years=5,
            job_description="test job",
            required_skills=["python"],
            min_experience_years=3,
        )

    assert match["overall_score"] == 100.0
    assert match["semantic_similarity"] == 100.0
    assert match["skill_overlap_score"] == 100.0
    assert match["experience_fit_score"] == 100.0
