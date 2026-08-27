from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, Integer, String, Float, Text, ForeignKey, JSON, DateTime, text
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from app.config import DB_PATH


def _utcnow():
    return datetime.now(timezone.utc)


engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    company = Column(String, nullable=True)
    description = Column(Text, nullable=False)
    required_skills = Column(JSON, default=list)
    min_experience_years = Column(Float, default=0)

    matches = relationship("MatchRecord", back_populates="job")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    candidate_name = Column(String, nullable=True)
    raw_text = Column(Text, nullable=False)
    predicted_category = Column(String, nullable=True)
    category_confidence = Column(Float, nullable=True)
    years_experience = Column(Float, nullable=True)
    extracted_skills = Column(JSON, default=list)
    embedding_id = Column(String, nullable=True)  # key into the FAISS/vector store

    matches = relationship("MatchRecord", back_populates="resume")


class MatchRecord(Base):
    __tablename__ = "match_records"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("job_descriptions.id"))
    resume_id = Column(Integer, ForeignKey("resumes.id"))
    overall_score = Column(Float)
    semantic_similarity = Column(Float)
    skill_overlap_score = Column(Float)
    experience_fit_score = Column(Float)
    matched_skills = Column(JSON, default=list)
    missing_skills = Column(JSON, default=list)
    feedback_summary = Column(Text)
    strengths = Column(JSON, default=list)
    gaps = Column(JSON, default=list)
    stage = Column(String, default="new")
    notes = Column(Text, nullable=True)

    job = relationship("JobDescription", back_populates="matches")
    resume = relationship("Resume", back_populates="matches")


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=False)
    status = Column(String, default="in_progress")
    questions = Column(JSON, default=list)
    transcript = Column(JSON, default=list)
    overall_evaluation = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    resume = relationship("Resume")
    job = relationship("JobDescription")


class InterviewScorecard(Base):
    __tablename__ = "interview_scorecards"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=False)
    interviewer_name = Column(String, nullable=False)
    question_ratings = Column(JSON, default=list)  # list of {question, rating, notes}
    overall_recommendation = Column(String, nullable=False)
    overall_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    resume = relationship("Resume")
    job = relationship("JobDescription")


def init_db():
    # Create tables if missing — this already correctly creates brand-new
    # tables (InterviewSession, InterviewScorecard, etc.) from their ORM
    # model definitions, with correct column types.
    Base.metadata.create_all(bind=engine)

    # Migration-safe addition of columns added to a PRE-EXISTING table
    # (match_records existed before `stage`/`notes` were introduced, so an
    # old dev database won't have them until we ALTER TABLE). This is only
    # needed for columns bolted onto an existing table — brand-new tables
    # are already handled correctly above by create_all(), so there's no
    # need to hand-write their CREATE TABLE here too.
    with engine.connect() as conn:
        res = conn.execute(text("PRAGMA table_info('match_records')")).mappings().all()
        existing_cols = {row['name'] for row in res}
        if 'stage' not in existing_cols:
            conn.execute(text("ALTER TABLE match_records ADD COLUMN stage VARCHAR DEFAULT 'new'"))
        if 'notes' not in existing_cols:
            conn.execute(text("ALTER TABLE match_records ADD COLUMN notes TEXT"))
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
