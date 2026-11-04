"""Integration tests for system health and metadata endpoints."""


def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "CodeGuardian AI"
    assert data["status"] == "online"
    assert "documentation" in data


def test_health_check_endpoint(client):
    response = client.get("/api/v1/health")
    # Health returns 200 or 503 depending on db connection
    assert response.status_code in [200, 503]
    data = response.json()
    assert "app" in data
    assert "status" in data
    assert "database" in data
