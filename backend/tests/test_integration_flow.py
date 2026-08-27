import io
import os
import time

import pytest
from fastapi.testclient import TestClient

# Ensure we import app after any test-specific env setup if needed
from app.main import app
from app.db import database

client = TestClient(app)


@pytest.fixture(autouse=True)
def _ensure_db_ready():
    """TestClient only runs FastAPI's startup event (which creates tables via
    init_db()) inside a `with TestClient(app) as c:` context — a bare
    TestClient(app) never triggers it, which caused 'no such table' errors.
    Call init_db() directly here instead of relying on the app's lifecycle,
    so tests are correct regardless of how the client is constructed."""
    database.init_db()
    yield

@pytest.fixture(autouse=True)
def patch_ml(monkeypatch):
    """Patch heavy ML functions to deterministic stubs for integration testing."""
    # Patch semantic similarity where matcher.py actually calls it from.
    # matcher.py does `from app.services.embedding_engine import semantic_similarity`,
    # which binds its OWN local reference in matcher's namespace — patching
    # embedding_engine.semantic_similarity here would never be seen by matcher.py,
    # since it already holds its own copy of that reference from import time.
    import app.services.matcher as matcher_module
    monkeypatch.setattr(matcher_module, "semantic_similarity", lambda a, b: 0.8)

    # Patch vector_index.retrieve to avoid FAISS/model work
    import app.services.rag_chat as rc
    monkeypatch.setattr(rc.vector_index, "retrieve", lambda resume_id, resume_text, query, k=3: ["Sample relevant excerpt about experience with Python."])

    yield


def test_full_integration_flow(tmp_path):
    # 1. Create a job
    job_payload = {
        "title": "Software Engineer",
        "company": "Acme",
        "description": "Looking for a software engineer with Python experience.",
        "required_skills": ["Python", "SQL"],
        "min_experience_years": 2,
    }
    r = client.post("/api/jobs", json=job_payload)
    assert r.status_code == 200, r.text
    job = r.json()
    job_id = job["id"] if isinstance(job, dict) and "id" in job else job["id"] if isinstance(job, dict) else job.get("id", job)
    # job is returned as JobDescriptionOut dict
    if isinstance(job, dict):
        job_id = job["id"]
    else:
        job_id = job["id"]

    # 2. Upload resumes (2 files)
    files = [
        ("files", ("alice.txt", b"Alice has 3 years of Python and SQL experience.", "text/plain")),
        ("files", ("bob.txt", b"Bob has 1 year of Python and some AWS exposure.", "text/plain")),
    ]
    r = client.post("/api/resumes/upload", files=files)
    assert r.status_code == 200, r.text
    resumes = r.json()
    assert len(resumes) >= 2
    resume_ids = [resumes[0]["id"], resumes[1]["id"]]

    # 3. Run a match
    r = client.post("/api/match", json={"job_description_id": job_id, "resume_ids": resume_ids})
    assert r.status_code == 200, r.text
    matches = r.json()
    assert isinstance(matches, list) and len(matches) >= 2

    # 4. Confirm sub-scores in 0-100
    for m in matches:
        assert 0.0 <= float(m.get("overall_score", 0)) <= 100.0
        assert 0.0 <= float(m.get("semantic_similarity", 0)) <= 100.0
        assert 0.0 <= float(m.get("skill_overlap_score", 0)) <= 100.0
        assert 0.0 <= float(m.get("experience_fit_score", 0)) <= 100.0

    # 5. PATCH a match stage through pipeline
    match_id = matches[0]["match_id"]
    stages = ["screened", "shortlisted", "interviewing", "rejected", "hired"]
    for s in stages:
        r = client.patch(f"/api/matches/{match_id}", json={"stage": s})
        assert r.status_code == 200, r.text
        resp = r.json()
        assert resp.get("stage") == s

    # 6. Ask RAG chat a question
    resume_id = resume_ids[0]
    r = client.post("/api/chat", json={"resume_id": resume_id, "message": "Does this candidate have Python?", "history": []})
    assert r.status_code == 200, r.text
    chat_resp = r.json()
    assert chat_resp.get("reply")

    # 7. AI interview flow (if present)
    r = client.post("/api/interviews/ai-screen/start", json={"resume_id": resume_id, "job_id": job_id})
    assert r.status_code == 200, r.text
    start_resp = r.json()
    session_id = start_resp.get("session_id")
    assert session_id

    # answer until done
    done = False
    attempts = 0
    while not done and attempts < 10:
        q = start_resp.get("question")
        r = client.post(f"/api/interviews/ai-screen/{session_id}/answer", json={"answer": "I have used Python in multiple projects."})
        assert r.status_code == 200, r.text
        ans = r.json()
        if ans.get("done"):
            done = True
            assert ans.get("overall_evaluation") is not None
        else:
            # prepare next question payload
            start_resp = ans
        attempts += 1
    assert done, "AI interview did not complete"

    # 8. Scorecard endpoints
    score_payload = {
        "resume_id": resume_id,
        "job_id": job_id,
        "interviewer_name": "Interviewer 1",
        "question_ratings": [{"question": "Tell me about X", "rating": 4, "notes": "Good"}],
        "overall_recommendation": "hire",
        "overall_notes": "Recommended",
    }
    r = client.post("/api/interviews/scorecard", json=score_payload)
    assert r.status_code == 200, r.text
    sc = r.json()
    # response contains scorecard and suggestion optionally
    assert sc.get("scorecard")

    # If hire, match should be auto-updated to shortlisted
    r = client.get(f"/api/jobs/{job_id}/matches")
    assert r.status_code == 200
    matches_after = r.json()
    # find the match for resume_id
    found = next((m for m in matches_after if m.get("resume_id") == resume_id), None)
    assert found and found.get("stage") == "shortlisted"

    # 9. Export endpoints
    r = client.get(f"/api/jobs/{job_id}/export/csv")
    assert r.status_code == 200
    content_type = r.headers.get("content-type", "")
    assert content_type.startswith(("text/csv", "application/octet-stream", "text/plain"))
    assert r.content

    r = client.get(f"/api/resumes/{resume_id}/report/pdf")
    assert r.status_code == 200
    assert r.headers.get("content-type") == "application/pdf"
    assert r.content

    # 10. Candidate directory
    r = client.get("/api/candidates")
    assert r.status_code == 200
    candidates = r.json()
    assert any(c.get("id") == resume_id for c in candidates)
