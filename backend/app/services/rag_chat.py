"""
Conversational interface: lets a recruiter ask free-form questions about a
specific candidate ("Does she have cloud experience?", "Summarize their most
recent role") and get answers grounded in that resume via retrieval-augmented
generation (RAG):

  1. Retrieve the top-k most relevant chunks of the resume for the question
     (FAISS similarity search over sentence embeddings).
  2. Feed only those chunks + the question to the LLM, so answers are grounded
     in the actual document instead of the model's memory.
  3. If no LLM key is configured, OR the LLM call fails for any reason, fall
     back to a clean, deduplicated, bullet-point summary of the retrieved
     evidence — never a raw dump of overlapping resume text — so the feature
     still works end-to-end without a paid API and degrades gracefully.
"""
from __future__ import annotations

import logging
import re

from app.config import ANTHROPIC_API_KEY, LLM_MODEL, USE_LLM_FEEDBACK
from app.services.embedding_engine import vector_index

logger = logging.getLogger("hiring_assistant.rag_chat")

SYSTEM_PROMPT = (
    "You are a hiring assistant answering a recruiter's question about ONE candidate. "
    "Only use the provided resume excerpts as evidence. If the excerpts don't contain "
    "the answer, say clearly that the resume doesn't mention it — never guess or invent "
    "experience, dates, or skills. Keep answers to 2-4 sentences."
)


def _dedupe_chunks(chunks: list[str]) -> list[str]:
    """Retrieval chunks are built with word-level overlap, so adjacent chunks
    often repeat a large chunk of each other. This trims that repetition so
    the fallback view doesn't show the same sentence three times."""
    seen_sentences: set[str] = set()
    cleaned = []
    for chunk in chunks:
        chunk = re.sub(r"\s+", " ", chunk).strip()
        # split on common resume delimiters as a lightweight "sentence" proxy
        pieces = re.split(r"(?<=[.!?])\s+|(?=\u2013\s)|\n", chunk)
        kept = []
        for piece in pieces:
            key = piece.strip().lower()
            if len(key) < 8 or key in seen_sentences:
                continue
            seen_sentences.add(key)
            kept.append(piece.strip())
        if kept:
            cleaned.append(" ".join(kept))
    return cleaned


def _fallback_answer(question: str, chunks: list[str]) -> str:
    if not chunks:
        return "I couldn't find anything in this resume relevant to that question."

    cleaned = _dedupe_chunks(chunks)
    if not cleaned:
        return "I couldn't find anything in this resume relevant to that question."

    ellipsis = "\u2026"
    bullets = "\n".join(f"\u2022 {c[:280]}{ellipsis if len(c) > 280 else ''}" for c in cleaned[:3])
    return (
        f"No LLM is configured right now, so here's what the resume itself says "
        f"that's most relevant to \u201c{question}\u201d:\n\n{bullets}"
    )


def answer_question(resume_id: int, resume_text: str, question: str, history: list[dict] | None = None) -> dict:
    chunks = vector_index.retrieve(resume_id, resume_text, question, k=3)

    if not (USE_LLM_FEEDBACK and ANTHROPIC_API_KEY):
        return {"reply": _fallback_answer(question, chunks), "sources": chunks}

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        context = "\n---\n".join(chunks) if chunks else "(no relevant excerpt found)"
        messages = [
            {
                "role": "user",
                "content": f"Resume excerpts:\n{context}\n\nQuestion: {question}",
            }
        ]
        resp = client.messages.create(
            model=LLM_MODEL,
            max_tokens=300,
            system=SYSTEM_PROMPT,
            messages=messages,
        )
        return {"reply": resp.content[0].text.strip(), "sources": chunks}
    except Exception as exc:
        # Log the FULL exception with traceback so the real cause (bad API key,
        # wrong model name, rate limit, network issue, etc.) is visible in the
        # server terminal instead of being silently swallowed.
        logger.exception("LLM chat call failed for resume_id=%s: %s", resume_id, exc)
        return {
            "reply": _fallback_answer(question, chunks),
            "sources": chunks,
        }
