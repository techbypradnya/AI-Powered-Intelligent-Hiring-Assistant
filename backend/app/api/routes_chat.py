from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db import crud
from app.models.schemas import ChatMessageIn, ChatMessageOut
from app.services.rag_chat import answer_question

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatMessageOut)
def chat(payload: ChatMessageIn, db: Session = Depends(get_db)):
    resume = crud.get_resume(db, payload.resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    result = answer_question(
        resume_id=resume.id,
        resume_text=resume.raw_text,
        question=payload.message,
        history=payload.history,
    )
    return ChatMessageOut(reply=result["reply"], sources=result["sources"])
