from sqlalchemy.orm import Session
from app.db.database import JobDescription, Resume, MatchRecord, InterviewSession, InterviewScorecard


def create_job(db: Session, data: dict) -> JobDescription:
    job = JobDescription(**data)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def get_job(db: Session, job_id: int) -> JobDescription | None:
    return db.query(JobDescription).filter(JobDescription.id == job_id).first()


def list_jobs(db: Session):
    return db.query(JobDescription).all()


def create_resume(db: Session, data: dict) -> Resume:
    resume = Resume(**data)
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


def get_resume(db: Session, resume_id: int) -> Resume | None:
    return db.query(Resume).filter(Resume.id == resume_id).first()


def list_resumes(db: Session, ids: list[int] | None = None):
    q = db.query(Resume)
    if ids:
        q = q.filter(Resume.id.in_(ids))
    return q.all()


def save_match(db: Session, data: dict) -> MatchRecord:
    match = MatchRecord(**data)
    db.add(match)
    db.commit()
    db.refresh(match)
    return match


def update_match(db: Session, match_id: int, data: dict) -> MatchRecord | None:
    match = db.query(MatchRecord).filter(MatchRecord.id == match_id).first()
    if not match:
        return None

    for k, v in data.items():
        if hasattr(match, k):
            setattr(match, k, v)

    db.add(match)
    db.commit()
    db.refresh(match)
    return match


def get_matches_for_job(db: Session, job_id: int):
    return (
        db.query(MatchRecord)
        .filter(MatchRecord.job_id == job_id)
        .order_by(MatchRecord.overall_score.desc())
        .all()
    )


def get_matches_for_resume(db: Session, resume_id: int):
    return (
        db.query(MatchRecord)
        .filter(MatchRecord.resume_id == resume_id)
        .order_by(MatchRecord.id.desc())
        .all()
    )


def get_latest_match_for_resume(db: Session, resume_id: int):
    return (
        db.query(MatchRecord)
        .filter(MatchRecord.resume_id == resume_id)
        .order_by(MatchRecord.id.desc())
        .first()
    )


def get_match_for_resume_and_job(db: Session, resume_id: int, job_id: int) -> MatchRecord | None:
    return (
        db.query(MatchRecord)
        .filter(MatchRecord.resume_id == resume_id, MatchRecord.job_id == job_id)
        .order_by(MatchRecord.id.desc())
        .first()
    )


def create_interview_session(db: Session, data: dict) -> InterviewSession:
    session = InterviewSession(**data)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_interview_session(db: Session, session_id: int) -> InterviewSession | None:
    return db.query(InterviewSession).filter(InterviewSession.id == session_id).first()


def list_interview_sessions(db: Session, resume_id: int, job_id: int | None = None):
    query = db.query(InterviewSession).filter(InterviewSession.resume_id == resume_id)
    if job_id is not None:
        query = query.filter(InterviewSession.job_id == job_id)
    return query.order_by(InterviewSession.created_at.desc()).all()


def update_interview_session(db: Session, session_id: int, data: dict) -> InterviewSession | None:
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id).first()
    if not session:
        return None
    for k, v in data.items():
        if hasattr(session, k):
            setattr(session, k, v)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def create_scorecard(db: Session, data: dict) -> InterviewScorecard:
    card = InterviewScorecard(**data)
    db.add(card)
    db.commit()
    db.refresh(card)
    return card


def list_scorecards(db: Session, resume_id: int, job_id: int | None = None):
    query = db.query(InterviewScorecard).filter(InterviewScorecard.resume_id == resume_id)
    if job_id is not None:
        query = query.filter(InterviewScorecard.job_id == job_id)
    return query.order_by(InterviewScorecard.created_at.desc()).all()
