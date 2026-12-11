"""Core resume parsing, similarity scoring, multi-backend LLM evaluation, and history storage."""

from __future__ import annotations

import datetime
import json
import os
import re
import uuid
from collections import Counter
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from pdfminer.high_level import extract_text
from sklearn.metrics.pairwise import cosine_similarity

load_dotenv()

SENTENCE_TRANSFORMER_MODEL = "all-MiniLM-L6-v2"
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
MAX_SCORE_PER_POINT = 5

_EMBEDDER = None


def _get_embedder():
    global _EMBEDDER
    if _EMBEDDER is None:
        from sentence_transformers import SentenceTransformer

        _EMBEDDER = SentenceTransformer(SENTENCE_TRANSFORMER_MODEL)
    return _EMBEDDER


def extract_text_from_pdf(raw_bytes: bytes) -> str:
    text = extract_text(BytesIO(raw_bytes)) or ""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Could not extract selectable text from this PDF resume.")
    return cleaned


def calculate_similarity(resume_text: str, job_desc_text: str) -> float:
    """Compute semantic cosine similarity via SentenceTransformer, falling back to TF cosine if offline."""
    try:
        model = _get_embedder()
        embs = model.encode([resume_text[:6000], job_desc_text[:6000]])
        return round(float(cosine_similarity([embs[0]], [embs[1]])[0][0]), 4)
    except Exception:
        words_a = Counter(re.findall(r"[a-z0-9]+", resume_text.lower()))
        words_b = Counter(re.findall(r"[a-z0-9]+", job_desc_text.lower()))
        common = set(words_a) & set(words_b)
        dot = sum(words_a[w] * words_b[w] for w in common)
        na = sum(v * v for v in words_a.values()) ** 0.5
        nb = sum(v * v for v in words_b.values()) ** 0.5
        return round(dot / (na * nb), 4) if na and nb else 0.0


def extract_scores(text: str) -> list[float]:
    return [float(s) for s in re.findall(r"(\d+(?:\.\d+)?)/5", text)]


def parse_requirement_cards(report: str) -> list[dict[str, Any]]:
    """Parse numbered/bulleted scored points from the LLM report into structured cards."""
    cards: list[dict[str, Any]] = []
    lines = [ln.strip() for ln in report.splitlines() if ln.strip()]
    current: dict[str, Any] | None = None

    score_re = re.compile(r"(\d+(?:\.\d+)?)/5")
    for line in lines:
        m = score_re.search(line)
        if m:
            if current:
                cards.append(current)
            score_val = min(5.0, max(0.0, float(m.group(1))))
            status = "strong" if "✅" in line or score_val >= 4 else ("partial" if "⚠️" in line or score_val >= 2.5 else "gap")
            title_clean = re.sub(r"^[\-\*\d\.\)\s]+", "", line)
            current = {
                "title": title_clean[:110],
                "score": score_val,
                "status": status,
                "detail": line,
            }
        elif current:
            current["detail"] += "\n" + line

    if current:
        cards.append(current)
    return cards


def build_analysis_prompt(resume_text: str, job_desc_text: str) -> str:
    return f"""# Context:
- You are an AI Resume Analyzer. You will be given a candidate's resume and a job description.

# Instruction:
- Analyze the candidate's resume against the job description.
- Evaluate each key requirement from the job description and score it out of {MAX_SCORE_PER_POINT}.
- Use ✅ if the resume aligns with a point, ❌ if it doesn't, and ⚠️ if uncertain.
- Provide a concise explanation for each point's score.
- Conclude with a "Suggestions to improve your resume:" section.

# Inputs:
Candidate Resume:
{resume_text[:7000]}
---
Job Description:
{job_desc_text[:4000]}

# Output:
- Start each point with the score (e.g., 4/5 ✅) followed by the requirement title and explanation.
"""


def list_ollama_models(base_url: str = OLLAMA_BASE_URL) -> list[str]:
    try:
        sess = requests.Session()
        sess.trust_env = False
        r = sess.get(f"{base_url.rstrip('/')}/api/tags", timeout=3)
        r.raise_for_status()
        return sorted(m["name"] for m in r.json().get("models", []) if "embed" not in m["name"].lower())
    except Exception:
        return []


def generate_report(
    resume_text: str,
    job_desc_text: str,
    backend: str = "ollama",
    model_name: str | None = None,
    api_key: str = "",
    ollama_base_url: str = OLLAMA_BASE_URL,
) -> tuple[str, str]:
    """Generate analysis report via selected backend (ollama | gemini | groq). Returns (report, backend_used)."""
    prompt = build_analysis_prompt(resume_text, job_desc_text)
    key = api_key.strip()

    if backend == "gemini" or (backend == "auto" and (key or os.getenv("GEMINI_API_KEY"))):
        g_key = key or os.getenv("GEMINI_API_KEY", "").strip()
        if not g_key:
            raise ValueError("Gemini API key is required for Gemini backend.")
        model = model_name or GEMINI_MODEL
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": g_key, "Content-Type": "application/json"},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.5, "maxOutputTokens": 4096},
            },
            timeout=60,
        )
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"], f"Gemini ({model})"

    if backend == "groq" or (backend == "auto" and os.getenv("GROQ_API_KEY")):
        groq_key = key or os.getenv("GROQ_API_KEY", "").strip()
        if not groq_key:
            raise ValueError("Groq API key is required for Groq backend.")
        from groq import Groq

        client = Groq(api_key=groq_key)
        model = model_name or GROQ_MODEL
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=4096,
        )
        return resp.choices[0].message.content or "", f"Groq ({model})"

    # Default: Local Ollama with trust_env=False
    model = model_name or OLLAMA_MODEL
    sess = requests.Session()
    sess.trust_env = False
    resp = sess.post(
        f"{ollama_base_url.rstrip('/')}/api/chat",
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": 0.4},
        },
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"], f"Ollama ({model})"


def save_analysis(history_file: Path, record: dict[str, Any]) -> list[dict[str, Any]]:
    history_file.parent.mkdir(parents=True, exist_ok=True)
    items = load_analyses(history_file)
    record.setdefault("id", uuid.uuid4().hex[:10])
    record.setdefault("created_at", datetime.datetime.now(datetime.timezone.utc).isoformat())
    items.insert(0, record)
    items = items[:25]
    history_file.write_text(json.dumps(items, indent=2), encoding="utf-8")
    return items


def load_analyses(history_file: Path) -> list[dict[str, Any]]:
    if not history_file.exists():
        return []
    try:
        return json.loads(history_file.read_text(encoding="utf-8"))
    except Exception:
        return []


def delete_analysis(history_file: Path, analysis_id: str) -> bool:
    items = load_analyses(history_file)
    filtered = [i for i in items if i.get("id") != analysis_id]
    if len(filtered) == len(items):
        return False
    history_file.write_text(json.dumps(filtered, indent=2), encoding="utf-8")
    return True
