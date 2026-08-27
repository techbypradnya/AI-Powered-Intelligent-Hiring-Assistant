from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import crud
from app.models.schemas import JobDescriptionIn, JobDescriptionOut, MatchRequest, MatchResult, SkillWithCategory
from app.models.schemas import MatchUpdate
from app.services.matcher import score_resume_against_job
from app.services.feedback_generator import generate_feedback
from fastapi.responses import StreamingResponse
import io, csv

router = APIRouter(prefix="/api", tags=["jobs & matching"])


@router.post("/jobs", response_model=JobDescriptionOut)
def create_job(payload: JobDescriptionIn, db: Session = Depends(get_db)):
    job = crud.create_job(db, {
        "title": payload.title,
        "company": payload.company,
        "description": payload.description,
        "required_skills": payload.required_skills or [],
        "min_experience_years": payload.min_experience_years or 0,
    })
    return JobDescriptionOut(id=job.id, **payload.model_dump())


@router.get("/jobs", response_model=list[JobDescriptionOut])
def list_jobs(db: Session = Depends(get_db)):
    jobs = crud.list_jobs(db)
    return [
        JobDescriptionOut(
            id=j.id, title=j.title, company=j.company, description=j.description,
            required_skills=j.required_skills or [], min_experience_years=j.min_experience_years,
        ) for j in jobs
    ]


def _convert_skills_to_schema(skills: list) -> list[SkillWithCategory]:
    """Convert skill dicts or strings to SkillWithCategory objects."""
    result = []
    for s in skills:
        if isinstance(s, dict):
            result.append(SkillWithCategory(**s))
        elif isinstance(s, str):
            result.append(SkillWithCategory(skill=s, category="other"))
        else:
            result.append(SkillWithCategory(skill=str(s), category="other"))
    return result


@router.post("/match", response_model=list[MatchResult])
def run_match(payload: MatchRequest, db: Session = Depends(get_db)):
    job = crud.get_job(db, payload.job_description_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job description not found")

    resumes = crud.list_resumes(db, payload.resume_ids)
    if not resumes:
        raise HTTPException(status_code=400, detail="No resumes available to match against")

    results = []
    for resume in resumes:
        try:
            match = score_resume_against_job(
                resume_text=resume.raw_text,
                resume_skills=resume.extracted_skills or [],
                resume_years=resume.years_experience,
                job_description=job.description,
                required_skills=job.required_skills or [],
                min_experience_years=job.min_experience_years or 0,
            )
            feedback = generate_feedback(
                candidate_name=resume.candidate_name or resume.filename,
                match=match,
                category=resume.predicted_category,
                job_title=job.title,
            )
        except Exception as exc:
            import traceback
            traceback.print_exc()
            raise HTTPException(
                status_code=500,
                detail=(
                    f"Scoring failed on resume '{resume.filename}': {type(exc).__name__}: {exc}. "
                    "Check the backend terminal for the full traceback — this is usually a missing "
                    "sentence-transformers/faiss install or a blocked model download."
                ),
            )

        saved = crud.save_match(db, {
            "job_id": job.id,
            "resume_id": resume.id,
            **match,
            **feedback,
        })

        results.append(MatchResult(
            match_id=saved.id,
            job_id=saved.job_id,
            resume_id=saved.resume_id,
            candidate_name=resume.candidate_name,
            filename=resume.filename,
            predicted_category=resume.predicted_category,
            overall_score=saved.overall_score,
            semantic_similarity=saved.semantic_similarity,
            skill_overlap_score=saved.skill_overlap_score,
            experience_fit_score=saved.experience_fit_score,
            matched_skills=_convert_skills_to_schema(saved.matched_skills or []),
            missing_skills=_convert_skills_to_schema(saved.missing_skills or []),
            feedback_summary=saved.feedback_summary,
            strengths=saved.strengths or [],
            gaps=saved.gaps or [],
            stage=saved.stage,
            notes=saved.notes,
        ))
    return results


@router.get("/jobs/{job_id}/matches", response_model=list[MatchResult])
def get_matches(job_id: int, db: Session = Depends(get_db)):
    records = crud.get_matches_for_job(db, job_id)
    out = []
    for m in records:
        resume = m.resume
        out.append(MatchResult(
            match_id=m.id,
            job_id=m.job_id,
            resume_id=resume.id,
            candidate_name=resume.candidate_name,
            filename=resume.filename,
            predicted_category=resume.predicted_category,
            overall_score=m.overall_score,
            semantic_similarity=m.semantic_similarity,
            skill_overlap_score=m.skill_overlap_score,
            experience_fit_score=m.experience_fit_score,
            matched_skills=_convert_skills_to_schema(m.matched_skills or []),
            missing_skills=_convert_skills_to_schema(m.missing_skills or []),
            feedback_summary=m.feedback_summary,
            strengths=m.strengths or [],
            gaps=m.gaps or [],
            stage=m.stage,
            notes=m.notes,
        ))
    return out



@router.get("/jobs/{job_id}/analytics")
def get_job_analytics(job_id: int, db: Session = Depends(get_db)):
    """Return analytics for a job: score buckets, category breakdown, and average sub-scores."""
    records = crud.get_matches_for_job(db, job_id)
    if not records:
        return {
            "buckets": [],
            "category_counts": {},
            "averages": {"semantic_similarity": None, "skill_overlap_score": None, "experience_fit_score": None},
        }

    # Score buckets: 0-20,20-40,40-60,60-80,80-100
    buckets = {"0-20": 0, "20-40": 0, "40-60": 0, "60-80": 0, "80-100": 0}
    category_counts: dict[str, int] = {}
    sum_sem, sum_skill, sum_exp = 0.0, 0.0, 0.0
    n = 0

    for m in records:
        score = float(m.overall_score or 0)
        if score <= 20:
            buckets["0-20"] += 1
        elif score <= 40:
            buckets["20-40"] += 1
        elif score <= 60:
            buckets["40-60"] += 1
        elif score <= 80:
            buckets["60-80"] += 1
        else:
            buckets["80-100"] += 1

        cat = (m.resume.predicted_category or "unknown")
        category_counts[cat] = category_counts.get(cat, 0) + 1

        sum_sem += float(m.semantic_similarity or 0)
        sum_skill += float(m.skill_overlap_score or 0)
        sum_exp += float(m.experience_fit_score or 0)
        n += 1

    averages = {
        "semantic_similarity": round(sum_sem / n, 4) if n else None,
        "skill_overlap_score": round(sum_skill / n, 4) if n else None,
        "experience_fit_score": round(sum_exp / n, 4) if n else None,
    }

    return {"buckets": buckets, "category_counts": category_counts, "averages": averages}



@router.get("/jobs/{job_id}/export/csv")
def export_matches_csv(job_id: int, db: Session = Depends(get_db)):
    records = crud.get_matches_for_job(db, job_id)
    if not records:
        return StreamingResponse(io.BytesIO(b""), media_type="text/csv")

    output = io.StringIO()
    writer = csv.writer(output)
    header = [
        "match_id",
        "candidate_name",
        "filename",
        "predicted_category",
        "overall_score",
        "semantic_similarity",
        "skill_overlap_score",
        "experience_fit_score",
        "matched_skills",
        "missing_skills",
        "stage",
        "notes",
    ]
    writer.writerow(header)

    for m in records:
        matched = ";".join([s.get("skill") if isinstance(s, dict) else str(s) for s in (m.matched_skills or [])])
        missing = ";".join([s.get("skill") if isinstance(s, dict) else str(s) for s in (m.missing_skills or [])])
        row = [
            m.id,
            (m.resume.candidate_name or ""),
            m.resume.filename,
            (m.resume.predicted_category or ""),
            m.overall_score,
            m.semantic_similarity,
            m.skill_overlap_score,
            m.experience_fit_score,
            matched,
            missing,
            m.stage,
            m.notes or "",
        ]
        writer.writerow(row)

    csv_bytes = output.getvalue().encode("utf-8")
    output.close()
    return StreamingResponse(io.BytesIO(csv_bytes), media_type="text/csv", headers={
        "Content-Disposition": f"attachment; filename=job_{job_id}_matches.csv"
    })



@router.patch("/matches/{match_id}", response_model=MatchResult)
def patch_match(match_id: int, payload: MatchUpdate, db: Session = Depends(get_db)):
    data = payload.model_dump(exclude_unset=True)
    saved = crud.update_match(db, match_id, data)
    if not saved:
        raise HTTPException(status_code=404, detail="Match record not found")

    resume = saved.resume
    return MatchResult(
        match_id=saved.id,
        job_id=saved.job_id,
        resume_id=resume.id,
        candidate_name=resume.candidate_name,
        filename=resume.filename,
        predicted_category=resume.predicted_category,
        overall_score=saved.overall_score,
        semantic_similarity=saved.semantic_similarity,
        skill_overlap_score=saved.skill_overlap_score,
        experience_fit_score=saved.experience_fit_score,
        matched_skills=_convert_skills_to_schema(saved.matched_skills or []),
        missing_skills=_convert_skills_to_schema(saved.missing_skills or []),
        feedback_summary=saved.feedback_summary,
        strengths=saved.strengths or [],
        gaps=saved.gaps or [],
        stage=saved.stage,
        notes=saved.notes,
    )
