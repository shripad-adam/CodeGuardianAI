"""Integration tests for the AI & static code review pipeline."""
import pytest


def _create_user_and_token(client, username, email):
    res = client.post("/api/v1/auth/register", json={
        "username": username,
        "email": email,
        "password": "Password123!",
        "full_name": f"User {username}"
    })
    return res.json()["access_token"]


def test_submit_code_review_pipeline(client):
    token = _create_user_and_token(client, "reviewer1", "reviewer1@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    sample_code = """import os
import sys

def process_data(items):
    # Unused variable and bare except
    unused_counter = 0
    try:
        for i in items:
            for j in items:
                print(i, j)
    except:
        pass
    return True
"""

    submission_payload = {
        "title": "Data Processing Audit",
        "language": "python",
        "code": sample_code
    }

    # 1. Submit Code Review
    response = client.post("/api/v1/reviews", json=submission_payload, headers=headers)
    assert response.status_code == 201
    data = response.json()

    assert data["title"] == "Data Processing Audit"
    assert data["language"] == "python"
    assert data["line_count"] > 5
    assert data["status"] == "completed"
    assert "scores" in data
    assert 0 <= data["scores"]["overall"] <= 100
    assert 0 <= data["scores"]["correctness"] <= 100
    assert 0 <= data["scores"]["security"] <= 100
    assert "score_explanation" in data

    # Verify findings separation (Deterministic vs AI)
    findings = data["findings"]
    assert len(findings) >= 1

    for f in findings:
        assert "title" in f
        assert "category" in f
        assert "severity" in f
        assert "description" in f
        assert "why_it_matters" in f
        assert "suggested_fix" in f
        if f["source"] == "static_analyzer":
            assert f["is_potential"] is False
        elif f["source"] == "ai":
            assert f["is_potential"] is True

    # Verify optimized code
    opt = data["optimized_code"]
    assert opt is not None
    assert "optimized_code" in opt
    assert len(opt["optimized_code"]) > 10
    assert isinstance(opt["improvements"], list)
    assert opt["time_complexity_before"] is not None

    review_id = data["id"]

    # 2. Get Review Detail by ID
    get_res = client.get(f"/api/v1/reviews/{review_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == review_id
    assert len(get_res.json()["findings"]) == len(findings)

    # 3. Get Optimized Code Endpoint
    opt_res = client.get(f"/api/v1/reviews/{review_id}/optimized", headers=headers)
    assert opt_res.status_code == 200
    assert opt_res.json()["review_id"] == review_id

    # 4. List reviews with pagination
    list_res = client.get("/api/v1/reviews?page=1&page_size=10", headers=headers)
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] >= 1
    assert any(item["id"] == review_id for item in list_data["items"])

    # 5. Unauthorized access test: User 2 cannot access User 1's review
    token2 = _create_user_and_token(client, "reviewer2", "reviewer2@example.com")
    forbidden_res = client.get(
        f"/api/v1/reviews/{review_id}",
        headers={"Authorization": f"Bearer {token2}"}
    )
    assert forbidden_res.status_code == 403

    # 6. Delete review
    del_res = client.delete(f"/api/v1/reviews/{review_id}", headers=headers)
    assert del_res.status_code == 200

    # 7. Review is now gone -> 404
    not_found = client.get(f"/api/v1/reviews/{review_id}", headers=headers)
    assert not_found.status_code == 404


def test_empty_code_validation(client):
    token = _create_user_and_token(client, "emptycoder", "empty@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post("/api/v1/reviews", json={
        "title": "Empty Review",
        "language": "python",
        "code": "   "
    }, headers=headers)
    assert res.status_code == 422
