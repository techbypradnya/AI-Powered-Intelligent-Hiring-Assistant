from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi.responses import StreamingResponse
import io
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.db.database import get_db
from app.db import crud
from app.models.schemas import ResumeOut, SkillWithCategory
from app.services.resume_parser import parse_resume, extract_skills_with_category
from app.services.classifier import predict_category

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.post("/upload", response_model=list[ResumeOut])
async def upload_resumes(files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    results = []
    for file in files:
        content = await file.read()
        try:
            parsed = parse_resume(file.filename, content)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        category, confidence = predict_category(parsed["raw_text"])
        
        # Use categorized skills
        skills_with_category = extract_skills_with_category(parsed["raw_text"])

        resume = crud.create_resume(db, {
            "filename": parsed["filename"],
            "candidate_name": parsed["candidate_name"],
            "raw_text": parsed["raw_text"],
            "extracted_skills": skills_with_category,
            "years_experience": parsed["years_experience"],
            "predicted_category": category,
            "category_confidence": confidence,
        })

        results.append(ResumeOut(
            id=resume.id,
            filename=resume.filename,
            candidate_name=resume.candidate_name,
            predicted_category=resume.predicted_category,
            category_confidence=resume.category_confidence,
            years_experience=resume.years_experience,
            extracted_skills=[SkillWithCategory(**s) if isinstance(s, dict) else s 
                            for s in (resume.extracted_skills or [])],
            raw_text_preview=resume.raw_text[:400],
        ))
    return results


@router.get("", response_model=list[ResumeOut])
def list_resumes(db: Session = Depends(get_db)):
    resumes = crud.list_resumes(db)
    return [
        ResumeOut(
            id=r.id, filename=r.filename, candidate_name=r.candidate_name,
            predicted_category=r.predicted_category, category_confidence=r.category_confidence,
            years_experience=r.years_experience,
            extracted_skills=[SkillWithCategory(**s) if isinstance(s, dict) else s 
                            for s in (r.extracted_skills or [])],
            raw_text_preview=(r.raw_text or "")[:400],
        )
        for r in resumes
    ]


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    r = crud.get_resume(db, resume_id)
    if not r:
        raise HTTPException(status_code=404, detail="Resume not found")
    return ResumeOut(
        id=r.id, filename=r.filename, candidate_name=r.candidate_name,
        predicted_category=r.predicted_category, category_confidence=r.category_confidence,
        years_experience=r.years_experience,
        extracted_skills=[SkillWithCategory(**s) if isinstance(s, dict) else s 
                        for s in (r.extracted_skills or [])],
        raw_text_preview=(r.raw_text or "")[:1200],
    )

@router.get("/{resume_id}/report/pdf")
def download_resume_report(resume_id: int, db: Session = Depends(get_db)):
    r = crud.get_resume(db, resume_id)
    if not r:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Fetch latest match record (if any) to populate scores/feedback
    match = crud.get_latest_match_for_resume(db, resume_id)

    # Create a simple one-page PDF using reportlab
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    margin = 50
    y = height - margin
    c.setFont("Helvetica-Bold", 16)
    c.drawString(margin, y, r.candidate_name or r.filename)
    c.setFont("Helvetica", 10)
    y -= 24
    c.drawString(margin, y, f"Filename: {r.filename}")
    y -= 18
    c.drawString(margin, y, f"Predicted category: {r.predicted_category or 'N/A'}")
    y -= 18
    c.drawString(margin, y, f"Stage: {match.stage if match else 'N/A'}")
    y -= 18
    c.drawString(margin, y, f"Overall score: {round(match.overall_score,2) if match and match.overall_score is not None else 'N/A'} ")
    y -= 24

    # Scores
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margin, y, "Score breakdown")
    y -= 16
    c.setFont("Helvetica", 10)
    if match:
        c.drawString(margin, y, f"Semantic similarity: {round(match.semantic_similarity,3)}")
        y -= 14
        c.drawString(margin, y, f"Skill overlap: {round(match.skill_overlap_score,3)}")
        y -= 14
        c.drawString(margin, y, f"Experience fit: {round(match.experience_fit_score,3)}")
        y -= 20
    else:
        c.drawString(margin, y, "No match scores available")
        y -= 20

    # Feedback summary
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margin, y, "Feedback summary")
    y -= 16
    c.setFont("Helvetica", 10)
    text = c.beginText(margin, y)
    text.setLeading(12)
    summary = match.feedback_summary if match and getattr(match, 'feedback_summary', None) else ''
    for line in (summary or '').splitlines()[:20]:
        text.textLine(line[:90])
    c.drawText(text)

    c.showPage()
    c.save()
    buffer.seek(0)

    return StreamingResponse(buffer, media_type="application/pdf", headers={
        "Content-Disposition": f"attachment; filename={r.candidate_name or r.filename}_report.pdf"
    })
