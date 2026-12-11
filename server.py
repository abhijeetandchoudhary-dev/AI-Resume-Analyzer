"""FastAPI backend for ResumeMatch Studio (AI Resume Analyzer)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from analyzer_core import (
    MAX_SCORE_PER_POINT,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    calculate_similarity,
    delete_analysis,
    extract_scores,
    extract_text_from_pdf,
    generate_report,
    list_ollama_models,
    load_analyses,
    parse_requirement_cards,
    save_analysis,
)

PROJECT_DIR = Path(__file__).resolve().parent
STATIC_DIR = PROJECT_DIR / "static"
HISTORY_FILE = PROJECT_DIR / "data" / "analyses.json"


def create_app(history_file: Path = HISTORY_FILE) -> FastAPI:
    app = FastAPI(title="ResumeMatch Studio", version="2.0.0")
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        idx = STATIC_DIR / "index.html"
        if not idx.exists():
            raise HTTPException(status_code=404, detail="Frontend assets not found")
        return FileResponse(str(idx))

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        models = list_ollama_models(OLLAMA_BASE_URL)
        return {
            "ollama_connected": len(models) > 0,
            "ollama_base_url": OLLAMA_BASE_URL,
            "default_ollama_model": models[0] if models else OLLAMA_MODEL,
            "ollama_models": models,
        }

    @app.get("/api/analyses")
    def get_analyses() -> dict[str, Any]:
        return {"analyses": load_analyses(history_file)}

    @app.delete("/api/analyses/{analysis_id}")
    def remove_analysis(analysis_id: str) -> dict[str, str]:
        if not delete_analysis(history_file, analysis_id):
            raise HTTPException(status_code=404, detail="Analysis not found")
        return {"status": "deleted"}

    @app.post("/api/analyze")
    async def analyze_resume(
        resume: UploadFile = File(...),
        job_desc: str = Form(...),
        backend: str = Form("ollama"),
        model_name: str = Form(""),
        api_key: str = Form(""),
    ) -> dict[str, Any]:
        if not job_desc.strip():
            raise HTTPException(status_code=400, detail="Job description cannot be empty.")
        raw = await resume.read()
        try:
            resume_text = extract_text_from_pdf(raw)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        similarity = calculate_similarity(resume_text, job_desc)
        try:
            report, used_backend = generate_report(
                resume_text,
                job_desc,
                backend=backend,
                model_name=model_name or None,
                api_key=api_key,
            )
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"LLM error: {exc}") from exc

        scores = extract_scores(report)
        avg_score = round(sum(scores) / (MAX_SCORE_PER_POINT * len(scores)), 4) if scores else 0.0
        cards = parse_requirement_cards(report)

        record = {
            "filename": resume.filename or "resume.pdf",
            "similarity_score": similarity,
            "avg_score": avg_score,
            "backend": used_backend,
            "cards": cards,
            "report": report,
            "job_desc_snippet": job_desc.strip()[:140],
        }
        save_analysis(history_file, record)
        return {"analysis": record}

    @app.get("/api/analyses/{analysis_id}/download")
    def download_report(analysis_id: str) -> PlainTextResponse:
        items = [i for i in load_analyses(history_file) if i.get("id") == analysis_id]
        if not items:
            raise HTTPException(status_code=404, detail="Report not found")
        item = items[0]
        content = (
            f"Resume: {item['filename']}\n"
            f"Backend: {item['backend']}\n"
            f"Semantic Similarity: {item['similarity_score']:.2f}\n"
            f"AI Requirement Match: {item['avg_score']:.2f}\n\n"
            f"{item['report']}\n"
        )
        return PlainTextResponse(
            content=content,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="analysis_report.txt"'},
        )

    return app


app = create_app()
