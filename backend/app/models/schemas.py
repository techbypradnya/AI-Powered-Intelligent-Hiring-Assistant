from pydantic import BaseModel, Field
from typing import List, Optional


class SkillWithCategory(BaseModel):
    """A skill paired with its taxonomy category."""
    skill: str
    category: str


class JobDescriptionIn(BaseModel):
    title: str
    company: Optional[str] = None
    description: str
    required_skills: Optional[List[str]] = None
    min_experience_years: Optional[float] = 0


class JobDescriptionOut(JobDescriptionIn):
    id: int


class ResumeOut(BaseModel):
    id: int
    filename: str
    candidate_name: Optional[str] = None
    predicted_category: Optional[str] = None
    category_confidence: Optional[float] = None
    years_experience: Optional[float] = None
    extracted_skills: List[SkillWithCategory] = []
    raw_text_preview: str = ""


class CandidateMatchSummary(BaseModel):
    job_id: int
    job_title: str
    stage: str
    overall_score: float | None = None
    semantic_similarity: float | None = None
    skill_overlap_score: float | None = None
    experience_fit_score: float | None = None


class CandidateWithMatches(BaseModel):
    id: int
    filename: str
    candidate_name: Optional[str] = None
    predicted_category: Optional[str] = None
    years_experience: Optional[float] = None
    extracted_skills: List[SkillWithCategory] = []
    match_history: List[CandidateMatchSummary] = []


class MatchResult(BaseModel):
    match_id: int
    job_id: int
    resume_id: int
    candidate_name: Optional[str]
    filename: str
    overall_score: float
    semantic_similarity: float
    skill_overlap_score: float
    experience_fit_score: float
    matched_skills: List[SkillWithCategory]
    missing_skills: List[SkillWithCategory]
    predicted_category: Optional[str]
    stage: Optional[str]
    notes: Optional[str] = None
    feedback_summary: str
    strengths: List[str]
    gaps: List[str]


class MatchRequest(BaseModel):
    job_description_id: int
    resume_ids: Optional[List[int]] = None  # if None -> match against all uploaded resumes


class MatchUpdate(BaseModel):
    stage: Optional[str] = None
    notes: Optional[str] = None


class ChatMessageIn(BaseModel):
    resume_id: int
    message: str
    history: Optional[List[dict]] = Field(default_factory=list)


class ChatMessageOut(BaseModel):
    reply: str
    sources: List[str] = []


class InterviewStartRequest(BaseModel):
    resume_id: int
    job_id: int


class InterviewAnswerRequest(BaseModel):
    answer: str


class InterviewSessionOut(BaseModel):
    session_id: int
    resume_id: int
    job_id: int
    status: str
    questions: List[str] = []
    transcript: List[dict] = []
    overall_evaluation: Optional[dict] = None
    created_at: str


class ScoreItem(BaseModel):
    question: str
    rating: int
    notes: Optional[str] = None


class ScorecardIn(BaseModel):
    resume_id: int
    job_id: int
    interviewer_name: str
    question_ratings: List[ScoreItem]
    overall_recommendation: str
    overall_notes: Optional[str] = None


class ScorecardOut(BaseModel):
    id: int
    resume_id: int
    job_id: int
    interviewer_name: str
    question_ratings: List[ScoreItem]
    overall_recommendation: str
    overall_notes: Optional[str] = None
    created_at: str
