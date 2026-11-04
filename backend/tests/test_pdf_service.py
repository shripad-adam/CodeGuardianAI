"""Unit and endpoint tests for ReportLab PDF generation subsystem."""
from datetime import datetime, timezone
import pytest
from app.services.pdf_service import PdfService


def test_pdf_service_buffer_generation():
    review_sample = {
        "title": "Payment Gateway Integration",
        "language": "python",
        "line_count": 48,
        "created_at": datetime.now(timezone.utc),
        "scores": {
            "overall": 82,
            "correctness": 85,
            "security": 75,
            "performance": 90,
            "maintainability": 80,
            "readability": 80,
        },
        "score_explanation": "Overall Score: 82/100. Strong architecture with minor security warnings.",
        "summary": {
            "total_issues": 2,
            "critical_count": 0,
            "warning_count": 1,
            "info_count": 1,
            "static_analysis_count": 1,
            "ai_analysis_count": 1,
        }
    }

    findings_sample = [
        {
            "title": "Missing Transaction Rollback",
            "category": "bug",
            "severity": "major",
            "source": "ai",
            "analyzer_name": "gemini-1.5-flash",
            "line_start": 24,
            "description": "Database commit was placed outside the try block without an explicit rollback on failure.",
            "why_it_matters": "Network or database timeout may leave transactions orphaned in a dirty state.",
            "suggested_fix": "Wrap transaction in a context manager or add db.rollback() in the except block.",
            "corrected_snippet": "try:\n    db.commit()\nexcept Exception:\n    db.rollback()",
        },
        {
            "title": "[E501] Line too long",
            "category": "style",
            "severity": "info",
            "source": "static_analyzer",
            "analyzer_name": "ruff",
            "line_start": 12,
            "description": "Line length exceeds 88 characters (PEP 8).",
            "why_it_matters": "Impedes readability on smaller displays.",
            "suggested_fix": "Wrap string constant across multiple lines.",
        }
    ]

    optimized_sample = {
        "time_complexity_before": "O(N^2)",
        "time_complexity_after": "O(N)",
        "space_complexity": "O(1)",
        "improvements": [
            "Introduced atomic transactional rollback.",
            "PEP 8 formatting standard compliance."
        ]
    }

    pdf_buffer = PdfService.generate_review_pdf(review_sample, findings_sample, optimized_sample)
    pdf_bytes = pdf_buffer.getvalue()

    assert len(pdf_bytes) > 1000
    # Standard PDF file header check
    assert pdf_bytes.startswith(b"%PDF-")


def test_pdf_download_endpoint(client):
    # 1. Register user
    reg = client.post("/api/v1/auth/register", json={
        "username": "pdfuser",
        "email": "pdf@user.io",
        "password": "Password123!",
        "full_name": "PDF User"
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Submit review
    rev = client.post("/api/v1/reviews", json={
        "title": "Crypto Service Audit",
        "language": "python",
        "code": "def hash_val(val):\n    return hash(val)"
    }, headers=headers)
    assert rev.status_code == 201
    review_id = rev.json()["id"]

    # 3. Request PDF download
    pdf_res = client.get(f"/api/v1/reviews/{review_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert "attachment" in pdf_res.headers["content-disposition"]
    assert pdf_res.content.startswith(b"%PDF-")
