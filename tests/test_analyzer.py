from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from analyzer_core import extract_scores, parse_requirement_cards
from server import create_app


def _make_resume_pdf() -> bytes:
    # Build minimal PDF using PyMuPDF if available, or fallback valid PDF bytes
    return (
        b"%PDF-1.4\n1 0 obj<<>>endobj\n2 0 obj<< /Type /Catalog /Pages 3 0 R >>endobj\n"
        b"3 0 obj<< /Type /Pages /Kids [4 0 R] /Count 1 >>endobj\n"
        b"4 0 obj<< /Type /Page /Parent 3 0 R /MediaBox [0 0 612 792] /Contents 5 0 R /Resources << /Font << /F1 6 0 R >> >> >>endobj\n"
        b"5 0 obj<< /Length 55 >>stream\nBT /F1 12 Tf 72 720 Td (Python FastAPI Machine Learning) Tj ET\nendstream\nendobj\n"
        b"6 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n"
        b"xref\n0 7\n0000000000 65535 f \n0000000009 00000 n \n0000000029 00000 n \n0000000078 00000 n \n"
        b"0000000135 00000 n \n0000000253 00000 n \n0000000357 00000 n \ntrailer<< /Size 7 /Root 2 0 R >>\nstartxref\n425\n%%EOF\n"
    )


def test_parse_scores_and_cards() -> None:
    report = (
        "1. 4/5 ✅ Python & FastAPI experience\nStrong backend match.\n"
        "2. 2/5 ❌ Kubernetes deployment\nMissing cluster orchestration.\n"
    )
    assert extract_scores(report) == [4.0, 2.0]
    cards = parse_requirement_cards(report)
    assert len(cards) == 2
    assert cards[0]["status"] == "strong"
    assert cards[1]["status"] == "gap"


def test_full_resume_analyze_and_download(tmp_path: Path) -> None:
    app = create_app(tmp_path / "analyses.json")
    client = TestClient(app)

    mock_report = "1. 5/5 ✅ Python skills matched.\n2. 3/5 ⚠️ Cloud partial.\n\nSuggestions to improve your resume:\nAdd Docker."
    with patch("server.extract_text_from_pdf", return_value="Python FastAPI Machine Learning Engineer"):
        with patch("server.calculate_similarity", return_value=0.84):
            with patch("server.generate_report", return_value=(mock_report, "Ollama (llama3.2:1b)")):
                res = client.post(
                    "/api/analyze",
                    files={"resume": ("cv.pdf", _make_resume_pdf(), "application/pdf")},
                    data={"job_desc": "Looking for Python FastAPI engineer", "backend": "ollama"},
                )

    assert res.status_code == 200
    a = res.json()["analysis"]
    assert a["similarity_score"] == 0.84
    assert a["avg_score"] == 0.8
    assert len(a["cards"]) == 2

    dl = client.get(f"/api/analyses/{a['id']}/download")
    assert dl.status_code == 200
    assert "Semantic Similarity: 0.84" in dl.text

    assert client.delete(f"/api/analyses/{a['id']}").status_code == 200
