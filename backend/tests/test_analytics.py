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
    assert data["total_code_reviews"] == 2
    assert data["total_repo_analyses"] == 0
    assert data["average_score"] > 0
    assert len(data["recent_reviews"]) == 2
    assert len(data["language_breakdown"]) >= 1


def test_dashboard_metrics_with_github_repo_analyses(client):
    from unittest.mock import AsyncMock, patch
    from app.services.github_service import GitHubService

    reg = client.post("/api/v1/auth/register", json={
        "username": "metricrepo",
        "email": "metricrepo@user.io",
        "password": "Password123!"
    })
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Connect via PAT
    with patch.object(GitHubService, "_github_get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = {
            "id": 999111,
            "login": "octo-metric",
            "avatar_url": "https://example.com/a.png",
        }
        pat_res = client.post("/api/v1/github/auth/pat", json={"token": "ghp_1234567890abcdef"}, headers=headers)
        assert pat_res.status_code == 200

    # 2. Scan a Node.js repository
    async def fake_github_get(endpoint, tok, params=None):
        if endpoint == "/repos/octo-metric/demo-api":
            return {
                "full_name": "octo-metric/demo-api",
                "name": "demo-api",
                "default_branch": "main",
                "private": False,
                "html_url": "https://github.com/octo-metric/demo-api",
            }
        if endpoint == "/repos/octo-metric/demo-api/languages":
            return {"JavaScript": 1200}
        if endpoint == "/repos/octo-metric/demo-api/commits/main":
            return {"sha": "abc1234567890", "commit": {"message": "Initial commit"}}
        if endpoint.startswith("/repos/octo-metric/demo-api/git/trees/"):
            return {
                "tree": [
                    {"path": "package.json", "type": "blob", "size": 90},
                    {"path": "server.js", "type": "blob", "size": 80},
                ]
            }
        raise AssertionError(f"Unexpected endpoint: {endpoint}")

    files_map = {
        "package.json": '{"dependencies": {"express": "^4.18.2"}}',
        "server.js": "const express = require('express');\nconst app = express();\napp.get('/', (req, res) => res.send('ok'));\n",
    }

    async def fake_fetch(tok, owner, repo, path, ref):
        return files_map.get(path)

    with patch.object(GitHubService, "_github_get", side_effect=fake_github_get), \
         patch.object(GitHubService, "fetch_file_text", side_effect=fake_fetch):
        scan_res = client.post(
            "/api/v1/github/analyze",
            json={"owner": "octo-metric", "repo": "demo-api", "branch": "main"},
            headers=headers,
        )
    assert scan_res.status_code == 201

    res = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_reviews"] == 1
    assert data["total_code_reviews"] == 0
    assert data["total_repo_analyses"] == 1
    assert data["total_files_scanned"] == 1
    assert data["repo_average_score"] > 0
    assert len(data["recent_repo_analyses"]) == 1
    assert data["recent_repo_analyses"][0]["repo_full_name"] == "octo-metric/demo-api"
    assert any(item["language"].lower() == "nodejs" for item in data["language_breakdown"])
