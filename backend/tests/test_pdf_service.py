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


def test_pdf_escapes_xml_brackets_and_renders_metrics():
    review_sample = {
        "title": "React <XSS> & MERN Audit",
        "language": "react",
        "project_type": "react",
        "detected_frameworks": ["React.js", "React Hooks"],
        "line_count": 20,
        "created_at": datetime.now(timezone.utc),
        "scores": {"overall": 70, "correctness": 80, "security": 50, "performance": 75, "maintainability": 85, "readability": 80},
        "score_explanation": "Score < 80 due to XSS & hooks.",
        "metrics": {"cyclomatic_complexity_avg": 2.5, "max_cyclomatic_complexity": 6, "duplication_percentage": 0.0, "duplicate_blocks_count": 0},
        "recommendations": [{"priority": "P0 - Critical", "title": "Fix XSS & Sanitize HTML", "description": "Use DOMPurify before <div />."}],
        "summary": {"total_issues": 1, "critical_count": 1, "warning_count": 0, "info_count": 0, "static_analysis_count": 1, "ai_analysis_count": 0},
    }
    findings_sample = [
        {
            "file_name": "Profile.jsx",
            "title": "Unsafe <div dangerouslySetInnerHTML>",
            "category": "security",
            "severity": "critical",
            "source": "static_analyzer",
            "analyzer_name": "react-rule-engine",
            "line_start": 12,
            "code_snippet": "<div dangerouslySetInnerHTML={{ __html: bio & name }} />",
            "description": "Raw HTML <script> injection risk.",
            "why_it_matters": "Allows XSS when user input contains <script> & event handlers.",
            "suggested_fix": "Render {bio} safely.",
            "corrected_snippet": "<div>{bio}</div>",
        }
    ]
    pdf_buf = PdfService.generate_review_pdf(review_sample, findings_sample)
    assert pdf_buf.getvalue().startswith(b"%PDF-")
