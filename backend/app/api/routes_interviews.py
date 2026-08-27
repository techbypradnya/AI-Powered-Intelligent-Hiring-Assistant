from __future__ import annotations

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import crud
from app.models.schemas import (
    InterviewSessionOut,
    InterviewStartRequest,
    InterviewAnswerRequest,
    ScorecardIn,
    ScorecardOut,
)
from app.services.interview_generator import (
    generate_interview_questions,
    evaluate_answer,
    summarize_interview,
)

router = APIRouter(prefix="/api/interviews", tags=["interviews"])


@router.post("/ai-screen/start")
def start_ai_screen_interview(payload: InterviewStartRequest, db: Session = Depends(get_db)):
    resume = crud.get_resume(db, payload.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    job = crud.get_job(db, payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job description not found")

    match = crud.get_match_for_resume_and_job(db, payload.resume_id, payload.job_id)
    matched_skills = match.matched_skills if match else []
    missing_skills = match.missing_skills if match else []
    questions = generate_interview_questions(job.title, matched_skills, missing_skills)

    session = crud.create_interview_session(db, {
        "resume_id": payload.resume_id,
        "job_id": payload.job_id,
        "status": "in_progress",
        "questions": questions,
        "transcript": [],
        "overall_evaluation": None,
        "created_at": datetime.now(timezone.utc),
    })

    total_questions = len(questions)
    first_question = questions[0] if total_questions > 0 else ""
    return {
        "session_id": session.id,
        "question": first_question,
        "question_number": 1,
        "total_questions": total_questions,
    }


@router.post("/ai-screen/{session_id}/answer")
def answer_ai_screen_question(session_id: int, payload: InterviewAnswerRequest, db: Session = Depends(get_db)):
    session = crud.get_interview_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")

    job = crud.get_job(db, session.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job description not found")

    if session.status == "completed":
        return {
            "done": True,
            "overall_evaluation": session.overall_evaluation,
        }

    expected_index = len(session.transcript or [])
    if expected_index >= len(session.questions or []):
        raise HTTPException(status_code=400, detail="No remaining questions in this interview session")

    match = crud.get_match_for_resume_and_job(db, session.resume_id, session.job_id)
    matched_skills = match.matched_skills if match else []
    missing_skills = match.missing_skills if match else []
    question = session.questions[expected_index]
    evaluation = evaluate_answer(question, payload.answer, matched_skills, missing_skills)
    transcript_item = {
        "question": question,
        "answer": payload.answer,
        "evaluation": evaluation,
    }
    transcript = list(session.transcript or [])
    transcript.append(transcript_item)

    if expected_index + 1 < len(session.questions or []):
        next_question = session.questions[expected_index + 1]
        updated = crud.update_interview_session(db, session_id, {"transcript": transcript})
        return {
            "session_id": session_id,
            "question": next_question,
            "question_number": expected_index + 2,
            "total_questions": len(session.questions or []),
            "evaluation": evaluation,
        }

    overall_evaluation = summarize_interview(transcript, job.title, matched_skills, missing_skills)
    updated = crud.update_interview_session(db, session_id, {
        "transcript": transcript,
        "status": "completed",
        "overall_evaluation": overall_evaluation,
    })
    return {
        "done": True,
        "overall_evaluation": overall_evaluation,
    }


@router.get("/resume/{resume_id}", response_model=List[InterviewSessionOut])
def list_interviews_for_resume(resume_id: int, db: Session = Depends(get_db)):
    sessions = crud.list_interview_sessions(db, resume_id)
    return [
        InterviewSessionOut(
            session_id=s.id,
            resume_id=s.resume_id,
            job_id=s.job_id,
            status=s.status,
            questions=s.questions or [],
            transcript=s.transcript or [],
            overall_evaluation=s.overall_evaluation,
            created_at=s.created_at.isoformat() if s.created_at else "",
        )
        for s in sessions
    ]




@router.post("/scorecard")
def create_scorecard(payload: ScorecardIn, db: Session = Depends(get_db)):
    resume = crud.get_resume(db, payload.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    job = crud.get_job(db, payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # persist scorecard
    card = crud.create_scorecard(db, {
        "resume_id": payload.resume_id,
        "job_id": payload.job_id,
        "interviewer_name": payload.interviewer_name,
        "question_ratings": [item.model_dump() for item in payload.question_ratings],
        "overall_recommendation": payload.overall_recommendation,
        "overall_notes": payload.overall_notes,
        "created_at": datetime.now(timezone.utc),
    })

    suggestion = None
    # If positive recommendation, auto-shortlist via existing update_match
    if payload.overall_recommendation in ("strong_hire", "hire"):
        match = crud.get_match_for_resume_and_job(db, payload.resume_id, payload.job_id)
        if match:
            crud.update_match(db, match.id, {"stage": "shortlisted"})
    elif payload.overall_recommendation in ("no_hire", "strong_no_hire"):
        # suggest rejection but do not apply
        suggestion = {"suggest_stage": "rejected", "message": "Consider moving candidate to Rejected"}

    scorecard_out = ScorecardOut(
        id=card.id,
        resume_id=card.resume_id,
        job_id=card.job_id,
        interviewer_name=card.interviewer_name,
        question_ratings=card.question_ratings or [],
        overall_recommendation=card.overall_recommendation,
        overall_notes=card.overall_notes,
        created_at=card.created_at.isoformat() if card.created_at else "",
    )

    return {"scorecard": scorecard_out, "suggestion": suggestion}


@router.get("/resume/{resume_id}/scorecards", response_model=list[ScorecardOut])
def list_scorecards_for_resume(resume_id: int, job_id: int | None = None, db: Session = Depends(get_db)):
    sessions = crud.list_scorecards(db, resume_id, job_id)
    return [
        ScorecardOut(
            id=s.id,
            resume_id=s.resume_id,
            job_id=s.job_id,
            interviewer_name=s.interviewer_name,
            question_ratings=s.question_ratings or [],
            overall_recommendation=s.overall_recommendation,
            overall_notes=s.overall_notes,
            created_at=s.created_at.isoformat() if s.created_at else "",
        )
        for s in sessions
    ]


@router.get("/ai-screen/{session_id}", response_model=InterviewSessionOut)
def get_ai_screen_interview(session_id: int, db: Session = Depends(get_db)):
    session = crud.get_interview_session(db, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")
    return InterviewSessionOut(
        session_id=session.id,
        resume_id=session.resume_id,
        job_id=session.job_id,
        status=session.status,
        questions=session.questions or [],
        transcript=session.transcript or [],
        overall_evaluation=session.overall_evaluation,
        created_at=session.created_at.isoformat() if session.created_at else "",
    )
