from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db import crud
from app.models.schemas import ResumeOut, SkillWithCategory, CandidateWithMatches, CandidateMatchSummary

router = APIRouter(prefix="/api/candidates", tags=["candidates"])


def _skill_item(skill):
    if isinstance(skill, dict):
        return SkillWithCategory(**skill)
    return SkillWithCategory(skill=str(skill), category="other")


@router.get("", response_model=list[CandidateWithMatches])
def list_candidates(
    search: str | None = Query(None),
    category: str | None = Query(None),
    stage: str | None = Query(None),
    db: Session = Depends(get_db),
):
    resumes = crud.list_resumes(db)
    results = []

    for resume in resumes:
        candidate_name = resume.candidate_name or resume.filename
        extracted_skills = [
            _skill_item(s) for s in (resume.extracted_skills or [])
        ]

        if search:
            needle = search.lower()
            skill_text = " ".join([str(s.skill).lower() for s in extracted_skills])
            if (
                needle not in (candidate_name or "").lower()
                and needle not in (resume.filename or "").lower()
                and needle not in skill_text
            ):
                continue

        if category and resume.predicted_category != category:
            continue

        matches = []
        for m in resume.matches:
            stage_match = m.stage or "new"
            if stage and stage_match != stage:
                continue
            matches.append(CandidateMatchSummary(
                job_id=m.job_id,
                job_title=m.job.title if m.job else "Unknown",
                stage=stage_match,
                overall_score=m.overall_score,
                semantic_similarity=m.semantic_similarity,
                skill_overlap_score=m.skill_overlap_score,
                experience_fit_score=m.experience_fit_score,
            ))

        if stage and not matches:
            continue

        results.append(CandidateWithMatches(
            id=resume.id,
            filename=resume.filename,
            candidate_name=resume.candidate_name,
            predicted_category=resume.predicted_category,
            years_experience=resume.years_experience,
            extracted_skills=extracted_skills,
            match_history=matches,
        ))

    return results


@router.get("/stage-summary")
def candidate_stage_summary(
    job_id: int | None = Query(None),
    db: Session = Depends(get_db),
):
    counts = {
        "new": 0,
        "screened": 0,
        "shortlisted": 0,
        "interviewing": 0,
        "rejected": 0,
        "hired": 0,
    }
    query = db.query(crud.MatchRecord)
    if job_id is not None:
        query = query.filter(crud.MatchRecord.job_id == job_id)

    for m in query.all():
        stage = m.stage or "new"
        if stage not in counts:
            counts[stage] = 0
        counts[stage] += 1

    return counts


@router.get("/export/csv")
def export_candidates_csv(
    search: str | None = Query(None),
    category: str | None = Query(None),
    stage: str | None = Query(None),
    db: Session = Depends(get_db),
):
    from fastapi.responses import StreamingResponse
    import csv
    import io

    candidates = list_candidates(search=search, category=category, stage=stage, db=db)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "resume_id",
        "candidate_name",
        "filename",
        "predicted_category",
        "years_experience",
        "match_count",
        "matched_jobs",
    ])
    for candidate in candidates:
        job_info = "; ".join(
            [f"{match.job_title} ({match.stage} / {match.overall_score})" for match in candidate.match_history]
        )
        writer.writerow([
            candidate.id,
            candidate.candidate_name or "",
            candidate.filename,
            candidate.predicted_category or "",
            candidate.years_experience if candidate.years_experience is not None else "",
            len(candidate.match_history),
            job_info,
        ])
    csv_bytes = output.getvalue().encode("utf-8")
    return StreamingResponse(io.BytesIO(csv_bytes), media_type="text/csv", headers={
        "Content-Disposition": "attachment; filename=candidates_export.csv"
    })
