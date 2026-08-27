"""Interview screening question and evaluation generation.

This module follows the same pattern as feedback_generator.py and rag_chat.py:
- deterministic template-based generation is always available,
- optional LLM polish/evaluation is used only when an API key is configured,
- failures are logged but do not break the core flow.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from app.config import ANTHROPIC_API_KEY, LLM_MODEL, USE_LLM_FEEDBACK

logger = logging.getLogger("hiring_assistant.interview_generator")

DEFAULT_QUESTION_COUNT = 5


def _normalize_skills(skills: list) -> list[str]:
    normalized = []
    for s in skills:
        if isinstance(s, dict):
            normalized.append(str(s.get("skill", "")).strip())
        else:
            normalized.append(str(s).strip())
    return [s for s in normalized if s]


def _template_questions(job_title: str, matched_skills: list[str], missing_skills: list[str]) -> list[str]:
    question_set = []
    title = job_title or "this role"
    if matched_skills:
        question_set.append(
            f"Tell me about your most recent experience using {matched_skills[0]}."
        )
    else:
        question_set.append(
            f"Describe your most relevant experience for {title}."
        )

    if len(matched_skills) > 1:
        question_set.append(
            f"How have you applied {matched_skills[1]} in a real project or team setting?"
        )
    elif missing_skills:
        question_set.append(
            f"What is your familiarity with {missing_skills[0]}, and how would you get up to speed if required?"
        )
    else:
        question_set.append(
            "Tell me about a challenging technical problem you solved recently."
        )

    question_set.extend([
        f"Walk me through a time when you had to learn a new tool or technique for a project related to {title}.",
        f"How do you approach trade-offs when designing a solution for a complex requirement?",
        "What would you ask your manager or team if you joined this role?",
    ])

    return question_set[:DEFAULT_QUESTION_COUNT]


def _llm_polish_questions(job_title: str, questions: list[str]) -> list[str]:
    if not (USE_LLM_FEEDBACK and ANTHROPIC_API_KEY):
        return questions

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        prompt = (
            "Rewrite the following interview questions so they are clear, professional, and focused on assessing depth of experience. "
            "Keep the same meaning and the same number of questions. Output them as a numbered list.\n\n"
            f"Job title: {job_title}\n"
            f"Questions:\n{chr(10).join(f'{i + 1}. {q}' for i, q in enumerate(questions))}"
        )
        resp = client.messages.create(
            model=LLM_MODEL,
            max_tokens=250,
            messages=[{"role": "user", "content": prompt}],
        )
        text = resp.content[0].text.strip()
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        polished = []
        for line in lines:
            if line[0].isdigit() and "." in line:
                _, content = line.split(".", 1)
                polished.append(content.strip())
        if len(polished) >= len(questions):
            return polished[:len(questions)]
    except Exception as exc:
        logger.exception("LLM polish for interview questions failed: %s", exc)
    return questions


def generate_interview_questions(job_title: str, matched_skills: list[Any], missing_skills: list[Any]) -> list[str]:
    matched = _normalize_skills(matched_skills)
    missing = _normalize_skills(missing_skills)
    questions = _template_questions(job_title, matched, missing)
    return _llm_polish_questions(job_title, questions)


def _llm_evaluate_answer(question: str, answer: str, matched_skills: list[Any], missing_skills: list[Any]) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    matched = _normalize_skills(matched_skills)
    missing = _normalize_skills(missing_skills)
    prompt = (
        "Evaluate whether this answer demonstrates real depth and understanding for the given interview question. "
        "Do not invent experience or claim facts not present in the answer. Be concise and specific.\n\n"
        f"Question: {question}\n"
        f"Answer: {answer}\n"
        f"Matched skills: {', '.join(matched) if matched else 'none'}\n"
        f"Missing skills: {', '.join(missing) if missing else 'none'}\n\n"
        "Respond with a short evaluation phrase such as 'Answer demonstrates strong depth and concrete examples.' or "
        "'Answer feels high-level and superficial.'"
    )
    resp = client.messages.create(
        model=LLM_MODEL,
        max_tokens=120,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text.strip()


def evaluate_answer(question: str, answer: str, matched_skills: list[Any], missing_skills: list[Any]) -> str | None:
    if not (USE_LLM_FEEDBACK and ANTHROPIC_API_KEY):
        return None

    try:
        return _llm_evaluate_answer(question, answer, matched_skills, missing_skills)
    except Exception as exc:
        logger.exception("LLM answer evaluation failed: %s", exc)
        return None


def _parse_json_response(text: str) -> dict[str, Any] | None:
    try:
        return json.loads(text)
    except Exception:
        try:
            return json.loads(text[text.index("{"):])
        except Exception:
            return None


def _llm_summarize_interview(transcript: list[dict[str, Any]], job_title: str, matched_skills: list[Any], missing_skills: list[Any]) -> dict[str, Any] | None:
    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    matched = _normalize_skills(matched_skills)
    missing = _normalize_skills(missing_skills)
    transcript_text = "\n".join(
        [f"Q: {item['question']}\nA: {item['answer']}\nEvaluation: {item.get('evaluation') or 'n/a'}" for item in transcript]
    )
    prompt = (
        "Review the interview transcript below and produce a concise JSON evaluation object. "
        "Use only the information provided.\n\n"
        f"Job title: {job_title}\n"
        f"Matched skills: {', '.join(matched) if matched else 'none'}\n"
        f"Missing skills: {', '.join(missing) if missing else 'none'}\n\n"
        f"Transcript:\n{transcript_text}\n\n"
        "Return valid JSON with keys: recommendation, summary, strengths, concerns. "
        "recommendation must be one of 'strong_fit', 'fit', 'weak_fit', or 'not_fit'. "
        "strengths and concerns should be arrays of short bullet points."
    )
    resp = client.messages.create(
        model=LLM_MODEL,
        max_tokens=280,
        messages=[{"role": "user", "content": prompt}],
    )
    return _parse_json_response(resp.content[0].text.strip())


def summarize_interview(transcript: list[dict[str, Any]], job_title: str, matched_skills: list[Any], missing_skills: list[Any]) -> dict[str, Any]:
    if not (USE_LLM_FEEDBACK and ANTHROPIC_API_KEY):
        return {
            "recommendation": "not_evaluated",
            "summary": "Interview completed — no automated evaluation available, review transcript manually.",
            "strengths": [],
            "concerns": [],
        }

    try:
        evaluation = _llm_summarize_interview(transcript, job_title, matched_skills, missing_skills)
        if evaluation and all(key in evaluation for key in ["recommendation", "summary", "strengths", "concerns"]):
            return evaluation
    except Exception as exc:
        logger.exception("LLM interview summarization failed: %s", exc)

    return {
        "recommendation": "not_evaluated",
        "summary": "Interview completed — no automated evaluation available, review transcript manually.",
        "strengths": [],
        "concerns": [],
    }
