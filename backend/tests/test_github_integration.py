"""Tests for GitHub integration, token encryption, path guards, repository scan, and commit comparison."""
from unittest.mock import AsyncMock, patch
import pytest

from app.core.security import create_oauth_state_token, decrypt_secret, encrypt_secret, verify_oauth_state_token
from app.services.github_service import GitHubService


def _register_and_headers(client, username="ghuser", email="ghuser@example.com"):
    res = client.post("/api/v1/auth/register", json={
        "username": username,
        "email": email,
        "password": "Password123!",
    })
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_github_token_encryption_and_oauth_state():
    secret = "ghp_ExampleSuperSecretGitHubToken12345"
    enc = encrypt_secret(secret)
    assert enc != secret
    assert decrypt_secret(enc) == secret

    state = create_oauth_state_token("user123")
    verify_oauth_state_token(state, "user123")


def test_github_path_traversal_and_malicious_guards():
    assert GitHubService.is_safe_repo_path("src/components/App.jsx") is True
    assert GitHubService.is_safe_repo_path("../etc/passwd") is False
    assert GitHubService.is_safe_repo_path("src/../../secret") is False
    assert GitHubService.is_safe_repo_path("/abs/path.js") is False
    assert GitHubService.is_safe_repo_path("node_modules/pkg/index.js") is False
    assert GitHubService.is_safe_repo_path(".git/config") is False
    assert GitHubService.is_analyzable_source("src/big.py", size_bytes=10_000_000) is False


def test_github_pat_connect_repo_scan_and_commit_comparison(client, mock_db):
    headers = _register_and_headers(client)

    # 1. Connect via PAT (mock GitHub /user call)
    with patch.object(GitHubService, "_github_get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = {
            "id": 999001,
            "login": "octo_dev",
            "avatar_url": "https://avatars.githubusercontent.com/u/999001",
        }
        conn_res = client.post("/api/v1/github/auth/pat", json={"token": "ghp_valid_mock_token_123456"}, headers=headers)
        assert conn_res.status_code == 200
        assert conn_res.json()["connected"] is True
        assert conn_res.json()["github_username"] == "octo_dev"
        # Ensure raw token is encrypted in MongoDB
        stored_user = mock_db.users.docs[0]
        assert stored_user["github"]["encrypted_access_token"] != "ghp_valid_mock_token_123456"

    # 2. Run Commit 1 repository analysis (MERN repo with issues)
    tree_commit_1 = [
        {"path": "client/package.json", "type": "blob", "size": 120},
        {"path": "server/package.json", "type": "blob", "size": 120},
        {"path": "server/routes/auth.js", "type": "blob", "size": 300},
        {"path": "client/src/App.jsx", "type": "blob", "size": 250},
    ]
    files_commit_1 = {
        "client/package.json": '{"dependencies": {"react": "^18.2.0"}}',
        "server/package.json": '{"dependencies": {"express": "^4.18.2", "mongoose": "^8.0.0"}}',
        "server/routes/auth.js": (
            "const express = require('express');\n"
            "const router = express.Router();\n"
            "router.post('/login', async (req, res) => {\n"
            "  const user = await User.findOne(req.body);\n"
            "  res.json(user);\n"
            "});\n"
        ),
        "client/src/App.jsx": (
            "import React from 'react';\n"
            "export function App({ bio }) {\n"
            "  return <div dangerouslySetInnerHTML={{ __html: bio }} />;\n"
            "}\n"
        ),
    }

    async def fake_github_get_c1(endpoint, token, params=None):
        if endpoint == "/repos/octo_dev/mern-shop":
            return {"full_name": "octo_dev/mern-shop", "name": "mern-shop", "default_branch": "main", "private": False, "html_url": "https://github.com/octo_dev/mern-shop"}
        if endpoint == "/repos/octo_dev/mern-shop/languages":
            return {"JavaScript": 12000}
        if endpoint == "/repos/octo_dev/mern-shop/commits/main":
            return {"sha": "commit_sha_111111", "commit": {"message": "Initial insecure MERN auth"}}
        if endpoint.startswith("/repos/octo_dev/mern-shop/git/trees/"):
            return {"tree": tree_commit_1}
        raise AssertionError(f"Unexpected endpoint: {endpoint}")

    async def fake_fetch_c1(token, owner, repo, path, ref):
        return files_commit_1.get(path)

    with patch.object(GitHubService, "_github_get", side_effect=fake_github_get_c1), \
         patch.object(GitHubService, "fetch_file_text", side_effect=fake_fetch_c1):
        scan1 = client.post(
            "/api/v1/github/analyze",
            json={"owner": "octo_dev", "repo": "mern-shop", "branch": "main"},
            headers=headers,
        )
    assert scan1.status_code == 201
    d1 = scan1.json()
    assert d1["project_type"] == "mern"
    assert d1["files_scanned"] == 2  # auth.js + App.jsx
    assert d1["summary"]["critical_count"] >= 2
    analysis1_id = d1["id"]

    # 3. Run Commit 2 repository analysis (fixed XSS & NoSQL injection)
    files_commit_2 = {
        "client/package.json": '{"dependencies": {"react": "^18.2.0"}}',
        "server/package.json": '{"dependencies": {"express": "^4.18.2", "mongoose": "^8.0.0"}}',
        "server/routes/auth.js": (
            "const express = require('express');\n"
            "const helmet = require('helmet');\n"
            "const router = express.Router();\n"
            "router.post('/login', async (req, res, next) => {\n"
            "  try {\n"
            "    const email = String(req.body.email || '');\n"
            "    const user = await User.findOne({ email }).lean();\n"
            "    res.json(user);\n"
            "  } catch (err) { next(err); }\n"
            "});\n"
        ),
        "client/src/App.jsx": (
            "import React from 'react';\n"
            "export function App({ bio }) {\n"
            "  return <div>{bio}</div>;\n"
            "}\n"
        ),
    }

    async def fake_github_get_c2(endpoint, token, params=None):
        if endpoint == "/repos/octo_dev/mern-shop":
            return {"full_name": "octo_dev/mern-shop", "name": "mern-shop", "default_branch": "main", "private": False, "html_url": "https://github.com/octo_dev/mern-shop"}
        if endpoint == "/repos/octo_dev/mern-shop/languages":
            return {"JavaScript": 12500}
        if endpoint == "/repos/octo_dev/mern-shop/commits/main":
            return {"sha": "commit_sha_222222", "commit": {"message": "Fix XSS and NoSQL injection"}}
        if endpoint.startswith("/repos/octo_dev/mern-shop/git/trees/"):
            return {"tree": tree_commit_1}
        raise AssertionError(f"Unexpected endpoint: {endpoint}")

    async def fake_fetch_c2(token, owner, repo, path, ref):
        return files_commit_2.get(path)

    with patch.object(GitHubService, "_github_get", side_effect=fake_github_get_c2), \
         patch.object(GitHubService, "fetch_file_text", side_effect=fake_fetch_c2):
        scan2 = client.post(
            "/api/v1/github/analyze",
            json={"owner": "octo_dev", "repo": "mern-shop", "branch": "main"},
            headers=headers,
        )
    assert scan2.status_code == 201
    d2 = scan2.json()
    analysis2_id = d2["id"]
    assert d2["scores"]["security"] > d1["scores"]["security"]

    # 4. Compare Commit 1 vs Commit 2
    cmp_res = client.get(f"/api/v1/github/compare?base_id={analysis1_id}&target_id={analysis2_id}", headers=headers)
    assert cmp_res.status_code == 200
    cmp_data = cmp_res.json()
    assert cmp_data["score_deltas"]["security"] > 0
    assert cmp_data["score_deltas"]["overall"] > 0
    assert len(cmp_data["resolved_issues"]) >= 2

    # 5. Download PDF Report for Repository Analysis
    pdf_res = client.get(f"/api/v1/github/analyses/{analysis2_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert "attachment" in pdf_res.headers["content-disposition"]
    assert pdf_res.content.startswith(b"%PDF-")

    # 6. List analyses & Disconnect GitHub
    list_res = client.get("/api/v1/github/analyses", headers=headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 2

    disc_res = client.delete("/api/v1/github/disconnect", headers=headers)
    assert disc_res.status_code == 200
