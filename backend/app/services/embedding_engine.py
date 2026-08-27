"""
Embedding engine: a thin, cached wrapper around sentence-transformers.

Used for two things:
1. Semantic similarity between a Job Description and a Resume (the "deep learning" scoring signal).
2. Chunk-level embeddings stored in FAISS per-resume, so the conversational
   assistant can retrieve the most relevant slice of a resume to ground its answer (RAG).
"""
from __future__ import annotations

import os

# This app only ever needs the PyTorch backend. If TensorFlow happens to be
# installed in the same environment (common when other ML projects share a
# global/user site-packages), `transformers` auto-detects it and tries to
# import its TF integration on load — which breaks under Keras 3 with
# "ValueError: ... install the backwards-compatible tf-keras package".
# Setting these BEFORE sentence_transformers/transformers is imported makes
# them skip TensorFlow (and Flax) entirely, sidestepping that crash without
# needing to install anything extra.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("USE_FLAX", "0")
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

import re
import numpy as np
from functools import lru_cache

from app.config import EMBEDDING_MODEL_NAME


@lru_cache(maxsize=1)
def _get_model():
    # Imported lazily so the API can boot even before the (fairly heavy) model is downloaded,
    # and so `python -m pytest` on lightweight unit tests doesn't need the model at all.
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL_NAME)


def embed_texts(texts: list[str]) -> np.ndarray:
    model = _get_model()
    return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    # vectors are already L2-normalized by embed_texts, so dot product == cosine similarity
    return float(np.dot(vec_a, vec_b))


def semantic_similarity(text_a: str, text_b: str) -> float:
    embeddings = embed_texts([text_a, text_b])
    sim = cosine_similarity(embeddings[0], embeddings[1])
    # clip to [0, 1] for a clean score (cosine can dip slightly negative on unrelated text)
    return max(0.0, min(1.0, (sim + 1) / 2 if sim < 0 else sim))


_SECTION_HEADER_RE = re.compile(
    r"\b(EXPERIENCE|WORK EXPERIENCE|EMPLOYMENT|EDUCATION|SKILLS|TECHNICAL SKILLS|"
    r"PROJECTS|KEY ACHIEVEMENTS|ACHIEVEMENTS|CERTIFICATIONS|TRAINING\s*&?\s*CERTIFICATIONS|"
    r"SUMMARY|OBJECTIVE|PROFILE|PUBLICATIONS|AWARDS|LEADERSHIP|VOLUNTEER(?:ING)?|"
    r"EXTRA[- ]?CURRICULAR|INTERESTS|LANGUAGES|REFERENCES)\b\s*[:\-–]?"
)


def chunk_text(text: str, max_words: int = 90, overlap: int = 15) -> list[str]:
    """Splits resume text into chunks for retrieval-augmented chat.

    Prefers section-aware chunking: resumes have a strong, well-known structure
    (EXPERIENCE, SKILLS, EDUCATION, PROJECTS, ...), and a query like "summarize
    their most recent role" is answered far more reliably by retrieving the
    whole EXPERIENCE section as one unit than by a query matching against
    arbitrary fixed-word windows that ignore section boundaries — those windows
    can straddle two unrelated sections and dilute the embedding, or split the
    EXPERIENCE section awkwardly so no single chunk scores highly enough to win.

    Falls back to fixed-width sliding windows if no recognizable section
    headers are found (e.g. a resume with unconventional formatting), and
    still sub-chunks any individual section that's too long for one embedding
    to represent well.
    """
    text = text.strip()
    if not text:
        return []

    matches = list(_SECTION_HEADER_RE.finditer(text))
    if len(matches) >= 2:  # need at least 2 headers to trust this is real section structure
        sections = []
        # keep the leading block (name/contact info) as its own chunk if non-trivial
        if matches[0].start() > 40:
            lead = text[: matches[0].start()].strip()
            if lead:
                sections.append(lead)
        for i, m in enumerate(matches):
            start = m.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            section = text[start:end].strip()
            if section:
                sections.append(section)

        chunks = []
        for section in sections:
            words = section.split()
            if len(words) <= max_words:
                chunks.append(section)
            else:
                # still sub-chunk oversized sections (e.g. a long PROJECTS list)
                step = max_words - overlap
                for start_i in range(0, len(words), step):
                    piece = " ".join(words[start_i:start_i + max_words])
                    if piece:
                        chunks.append(piece)
                    if start_i + max_words >= len(words):
                        break
        return chunks

    # fallback: no clear section headers detected, use fixed-width sliding windows
    words = re.split(r"\s+", text)
    if not words:
        return []
    chunks = []
    step = max_words - overlap
    for start in range(0, len(words), step):
        chunk = " ".join(words[start:start + max_words])
        if chunk:
            chunks.append(chunk)
        if start + max_words >= len(words):
            break
    return chunks


class ResumeVectorIndex:
    """A tiny in-memory FAISS index, one per resume, built on demand and cached.

    For a production system with thousands of resumes this would be a single
    persistent FAISS/pgvector index with metadata filtering instead of one
    index per document — kept simple here for clarity and because each chat
    session is scoped to a single candidate.
    """

    def __init__(self):
        self._cache: dict[int, tuple] = {}  # resume_id -> (index, chunks)

    def build(self, resume_id: int, text: str):
        import faiss
        chunks = chunk_text(text)
        if not chunks:
            chunks = [text[:500]]
        vectors = embed_texts(chunks).astype("float32")
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)
        self._cache[resume_id] = (index, chunks)
        return index, chunks

    def get_or_build(self, resume_id: int, text: str):
        if resume_id not in self._cache:
            self.build(resume_id, text)
        return self._cache[resume_id]

    def retrieve(self, resume_id: int, text: str, query: str, k: int = 3) -> list[str]:
        index, chunks = self.get_or_build(resume_id, text)
        q_vec = embed_texts([query]).astype("float32")
        k = min(k, len(chunks))
        _, indices = index.search(q_vec, k)
        return [chunks[i] for i in indices[0] if i != -1]


vector_index = ResumeVectorIndex()
