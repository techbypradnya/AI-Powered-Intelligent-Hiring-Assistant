# Hire Signal — AI-Powered Intelligent Hiring Assistant

An end-to-end hiring platform: screens resumes against a job description using
a trained classifier and sentence-embedding semantic matching, generates
explainable skill-gap feedback, runs an AI-conducted screening interview,
tracks candidates through a full hiring pipeline, and gives recruiters a
searchable candidate directory with analytics, exports, and human interview
scorecards.

Built with: **FastAPI · scikit-learn · sentence-transformers · FAISS · SQLite ·
React · Tailwind CSS · recharts**

---

## Why this project is worth putting on a resume

It touches every layer recruiters/interviewers ask about in an "AI product"
project, and each one has a genuine, explainable design decision behind it
instead of just calling an LLM and hoping:

| Layer | What it does | Why it's designed this way |
|---|---|---|
| **Classical ML** | TF-IDF + Logistic Regression classifies each resume into one of 36 job categories (trained on the Kaggle Resume Dataset, 89% held-out accuracy) | Fast, interpretable, cheap to serve — a strong baseline before reaching for a transformer |
| **Deep learning** | Sentence-transformer (`all-MiniLM-L6-v2`) embeds the JD and resume text; cosine similarity captures *meaning*, not just keyword overlap | Catches candidates who describe the same skill differently than the JD does |
| **Explainable scoring** | Final score = weighted blend of semantic similarity + explicit skill overlap (grouped by taxonomy category) + experience fit, with every sub-score shown | Recruiters don't trust a black-box number — this shows *why* |
| **RAG (retrieval-augmented generation)** | Resume text is chunked by actual section (EXPERIENCE, SKILLS, EDUCATION...) and embedded into a per-candidate FAISS index; questions retrieve the most relevant section before any answer is generated | Section-aware chunking means a question like "summarize their most recent role" reliably retrieves the actual experience section, not scattered unrelated text |
| **Conversational interface** | Chat endpoint per candidate, works with or without an LLM key (falls back to a clean, deduplicated excerpt view) | Demonstrates the system degrades gracefully instead of hard-failing |
| **AI-conducted screening interview** | A structured, multi-question interview flow that asks role-specific questions (generated from the candidate's matched/missing skills), evaluates each answer, and produces a final recommendation with strengths/concerns | Same "deterministic structure + optional LLM polish" pattern as the scoring engine — never silently fabricates a verdict when no LLM is configured |
| **Human interview scorecard** | Structured rating form (per-question stars + notes + overall recommendation) with a submission history, and an auto-suggested (never auto-applied) pipeline stage change | Keeps the human reviewer in control while still connecting to the same pipeline data |
| **Hiring pipeline** | Kanban-style board with drag-and-drop stage management (New → Screened → Shortlisted → Interviewing → Rejected/Hired) | Turns raw match scores into an actual workflow, not just a ranked list |
| **Candidate directory & analytics** | A searchable, filterable directory of every candidate across every role, plus score-distribution and category-breakdown charts per job | Shows product thinking beyond a single screening session |
| **Export & reporting** | Per-job CSV export, per-candidate PDF report generation | A real deliverable a recruiter could actually hand to someone else |
| **Full-stack delivery** | FastAPI REST API + SQLite persistence + a real React/Tailwind dashboard with 15+ components | Shows you can ship a product, not just a notebook |

---

## Architecture


```
┌─────────────┐      upload resume       ┌──────────────────────────┐
│   React     │ ───────────────────────▶ │  FastAPI                 │
│  Dashboard  │                          │  ┌─────────────────────┐ │
│             │      run match           │  │ resume_parser.py     │ │  PDF/DOCX/TXT -> text,
│  - JD form  │ ───────────────────────▶ │  │ classifier.py        │ │  skills, years-exp
│  - Upload   │                          │  │ embedding_engine.py  │ │  TF-IDF+LogReg category
│  - Ranked   │      ask question        │  │ matcher.py           │ │  MiniLM embeddings + FAISS
│    table    │ ───────────────────────▶ │  │ feedback_generator.py│ │  weighted explainable score
│  - Chat     │                          │  │ rag_chat.py          │ │  template + optional LLM polish
└─────────────┘                          │  └─────────────────────┘ │  retrieval -> grounded answer
                                          │         │                │
                                          │         ▼                │
                                          │      SQLite              │
                                          └──────────────────────────┘
```

### Repository layout

```
ai-hiring-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI app + router registration
│   │   ├── config.py               # all tunables (weights, paths, model names)
│   │   ├── models/schemas.py       # Pydantic request/response models
│   │   ├── db/                     # SQLAlchemy models + CRUD
│   │   ├── services/
│   │   │   ├── resume_parser.py    # PDF/DOCX/TXT -> text, skills, experience
│   │   │   ├── classifier.py       # loads trained TF-IDF+LogReg model
│   │   │   ├── embedding_engine.py # sentence-transformers + FAISS
│   │   │   ├── matcher.py          # explainable weighted scoring
│   │   │   ├── feedback_generator.py # deterministic + optional LLM polish
│   │   │   └── rag_chat.py         # retrieval-augmented Q&A per candidate
│   │   ├── api/                    # route handlers
│   │   └── utils/text_cleaning.py
│   ├── ml/
│   │   ├── prepare_dataset.py      # loads + cleans the Kaggle dataset
│   │   ├── train_classifier.py     # trains & saves the classifier
│   │   └── evaluate.py             # quick sanity-check on sample text
│   ├── tests/test_matcher.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/             # JobPanel, UploadResumes, CandidateTable,
│   │   │                           # CandidateDetail, ChatPanel, MatchMeter
│   │   ├── pages/Dashboard.jsx
│   │   ├── api/api.js              # axios client
│   │   └── App.jsx
│   └── package.json
├── docker-compose.yml
└── README.md   (you are here)
```

---

## Getting started

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Train the classifier** (uses the real Kaggle dataset if present, otherwise
a small bundled synthetic set so the app still runs):

```bash
# Optional but recommended — get the real dataset for real accuracy:
# 1. pip install kaggle, set up ~/.kaggle/kaggle.json (https://www.kaggle.com/docs/api)
# 2. kaggle datasets download -d rayyankauchali0/resume-dataset -p ml/raw_data --unzip

python ml/prepare_dataset.py
python ml/train_classifier.py
python ml/evaluate.py     # optional sanity check
```

**Run the API:**

```bash
uvicorn app.main:app --reload
# -> http://localhost:8000/docs for interactive Swagger UI
```

Optional: to enable the LLM-polished feedback and full conversational chat
(instead of the built-in extractive fallback), set an API key:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
# -> http://localhost:5173
```

### 3. Or run both with Docker

```bash
docker compose up --build
```

---

## How to use it

1. Open the dashboard and add a role — paste a job description, list
   required skills (comma separated) and a minimum years of experience.
2. Drag in a batch of resumes (PDF/DOCX/TXT).
3. Click **Run match** — every resume is scored against the active role.
4. Click any candidate row to see the full breakdown: sub-scores, matched
   vs. missing skills, generated strengths/gaps, and a chat box to ask
   free-form questions about that specific resume.

---

## Extending it further (good talking points for an interview)

- **Swap the classifier for a fine-tuned transformer** (e.g. DistilBERT) —
  `classifier.py` already isolates the model behind `predict_category()`, so
  nothing else in the app needs to change.
- **Move from SQLite to Postgres + pgvector** for production scale, replacing
  the per-resume in-memory FAISS index with a single persistent vector table.
- **Add authentication + multi-tenant roles** so multiple recruiters can use
  isolated workspaces.
- **Bias/fairness auditing** — log score distributions by demographic proxy
  fields (with consent) to check the matcher isn't systematically penalizing
  any group; this is a real concern for any hiring-adjacent ML system and
  worth mentioning proactively in an interview.
- **Batch processing** — add a background worker (Celery/RQ) so scoring
  hundreds of resumes doesn't block the request/response cycle.

## Dataset

[Kaggle: Resume Dataset](https://www.kaggle.com/datasets/rayyankauchali0/resume-dataset)
— `Category` / `Resume` columns used to train the job-family classifier.
#   A I - P o w e r e d - I n t e l l i g e n t - H i r i n g - A s s i s t a n t  
 #   A I - P o w e r e d - I n t e l l i g e n t - H i r i n g - A s s i s t a n t  
 