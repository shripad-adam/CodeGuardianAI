"""Integration tests for analytics and dashboard metrics."""


def test_dashboard_metrics_empty(client):
    reg = client.post("/api/v1/auth/register", json={
        "username": "metricuser1",
        "email": "metric1@user.io",
        "password": "Password123!"
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_reviews"] == 0
    assert data["average_score"] == 0.0
    assert len(data["recent_reviews"]) == 0


def test_dashboard_metrics_with_reviews(client):
    reg = client.post("/api/v1/auth/register", json={
        "username": "metricuser2",
        "email": "metric2@user.io",
        "password": "Password123!"
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Submit 2 reviews
    client.post("/api/v1/reviews", json={
        "title": "Module A",
        "language": "python",
        "code": "def a(): return 1"
    }, headers=headers)

    client.post("/api/v1/reviews", json={
        "title": "Module B",
        "language": "javascript",
        "code": "function b() { return 2; }"
    }, headers=headers)

    res = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_reviews"] == 2
    assert data["average_score"] > 0
    assert len(data["recent_reviews"]) == 2
    assert len(data["language_breakdown"]) >= 1
