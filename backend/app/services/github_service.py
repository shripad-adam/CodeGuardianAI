"""Secure GitHub OAuth & REST API client service (read-only repository access)."""
import base64
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode

import httpx
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.core.exceptions import (
    AuthenticationException,
    ExternalServiceException,
    ValidationException,
)
from app.core.security import (
    create_oauth_state_token,
    decrypt_secret,
    encrypt_secret,
    verify_oauth_state_token,
)
from app.schemas.github_schemas import (
    GitHubAuthUrlResponse,
    GitHubBranchItem,
    GitHubRepoDetailsResponse,
    GitHubRepoItem,
    GitHubRepoStructureNode,
    GitHubStatusResponse,
)
from app.services.static_analysis.project_detector import ProjectDetector

logger = logging.getLogger("codeguardian.github")

GITHUB_API_BASE = "https://api.github.com"
GITHUB_OAUTH_AUTHORIZE = "https://github.com/login/oauth/authorize"
GITHUB_OAUTH_TOKEN = "https://github.com/login/oauth/access_token"

SLUG_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")
BRANCH_PATTERN = re.compile(r"^[A-Za-z0-9._/\-]+$")

IGNORED_DIRS = {
    "node_modules", ".git", ".hg", ".svn", "venv", ".venv", "env",
    "__pycache__", "dist", "build", "target", "out", ".next", ".nuxt",
    "coverage", ".pytest_cache", ".mypy_cache", "vendor", "bower_components",
}

SUPPORTED_SOURCE_EXTS = {
    ".py", ".java", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    ".c", ".h", ".cpp", ".cc", ".cxx", ".hpp",
}

MANIFEST_FILENAMES = {
    "package.json", "requirements.txt", "pyproject.toml",
    "pom.xml", "build.gradle", "cmakelists.txt", "makefile",
}


class GitHubService:
    """Handles GitHub OAuth, encrypted token storage, repo/branch browsing, and safe file reading."""

    @staticmethod
    def validate_slug(value: str, field_name: str = "identifier") -> str:
        clean = (value or "").strip()
        if not clean or ".." in clean or not SLUG_PATTERN.match(clean):
            raise ValidationException(f"Invalid GitHub {field_name}: '{value}'.")
        return clean

    @staticmethod
    def validate_branch(value: str) -> str:
        clean = (value or "").strip()
        if not clean or ".." in clean or clean.startswith("/") or not BRANCH_PATTERN.match(clean):
            raise ValidationException(f"Invalid GitHub branch name: '{value}'.")
        return clean

    @staticmethod
    def is_safe_repo_path(path: str) -> bool:
        """Protect against path traversal, hidden system directories, and ignored build/vendor trees."""
        if not path or path.startswith("/") or "\\" in path:
            return False
        parts = path.split("/")
        if any(p in ("", ".", "..") for p in parts):
            return False
        for part in parts[:-1]:
            if part.lower() in IGNORED_DIRS:
                return False
        lower_name = parts[-1].lower()
        if lower_name.endswith((".min.js", ".min.css", ".map", ".lock")):
            return False
        return True

    @staticmethod
    def is_analyzable_source(path: str, size_bytes: int = 0) -> bool:
        if not GitHubService.is_safe_repo_path(path):
            return False
        if size_bytes > settings.MAX_REPO_FILE_SIZE_BYTES:
            return False
        if "." not in path.rsplit("/", 1)[-1]:
            return False
        ext = "." + path.rsplit(".", 1)[-1].lower()
        return ext in SUPPORTED_SOURCE_EXTS

    @classmethod
    async def get_connection_status(
        cls, db: AsyncIOMotorDatabase, user_id: str
    ) -> GitHubStatusResponse:
        user_doc = await db.users.find_one({"_id": ObjectId(user_id)})
        gh = (user_doc or {}).get("github") or {}
        oauth_configured = bool(settings.GITHUB_CLIENT_ID and settings.GITHUB_CLIENT_SECRET)

        if not gh.get("encrypted_access_token"):
            return GitHubStatusResponse(
                connected=False,
                oauth_configured=oauth_configured,
            )

        return GitHubStatusResponse(
            connected=True,
            oauth_configured=oauth_configured,
            github_username=gh.get("github_username"),
            avatar_url=gh.get("avatar_url"),
            auth_mode=gh.get("auth_mode", "oauth"),
            connected_at=gh.get("connected_at"),
        )

    @classmethod
    def generate_oauth_authorize_url(cls, user_id: str) -> GitHubAuthUrlResponse:
        if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET:
            raise ValidationException(
                "GitHub OAuth is not configured on the server (missing GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET). "
                "Add them to backend/.env or connect using a GitHub Personal Access Token."
            )
        state = create_oauth_state_token(user_id)
        params = urlencode({
            "client_id": settings.GITHUB_CLIENT_ID,
            "redirect_uri": settings.GITHUB_REDIRECT_URI,
            "scope": "repo read:user",
            "state": state,
        })
        return GitHubAuthUrlResponse(
            authorize_url=f"{GITHUB_OAUTH_AUTHORIZE}?{params}",
            state=state,
        )

    @classmethod
    async def complete_oauth_callback(
        cls, db: AsyncIOMotorDatabase, user_id: str, code: str, state: str
    ) -> GitHubStatusResponse:
        verify_oauth_state_token(state, expected_user_id=user_id)

        if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET:
            raise ValidationException("GitHub OAuth credentials are missing in server configuration.")

        async with httpx.AsyncClient(timeout=20.0) as client:
            token_res = await client.post(
                GITHUB_OAUTH_TOKEN,
                headers={"Accept": "application/json"},
                json={
                    "client_id": settings.GITHUB_CLIENT_ID,
                    "client_secret": settings.GITHUB_CLIENT_SECRET,
                    "code": code,
                    "redirect_uri": settings.GITHUB_REDIRECT_URI,
                },
            )
            if token_res.status_code != 200:
                raise ExternalServiceException("GitHub OAuth", f"Token exchange failed ({token_res.status_code}).")

            token_data = token_res.json()
            access_token = token_data.get("access_token")
            if not access_token:
                err_desc = token_data.get("error_description") or token_data.get("error") or "OAuth code invalid or expired."
                raise AuthenticationException(f"GitHub OAuth failed: {err_desc}")

            scope = token_data.get("scope", "repo read:user")

        return await cls._save_verified_github_token(db, user_id, access_token, scope=scope, auth_mode="oauth")

    @classmethod
    async def connect_with_pat(
        cls, db: AsyncIOMotorDatabase, user_id: str, token: str
    ) -> GitHubStatusResponse:
        clean_token = token.strip()
        if len(clean_token) < 10:
            raise ValidationException("Invalid GitHub Personal Access Token format.")
        return await cls._save_verified_github_token(db, user_id, clean_token, scope="pat", auth_mode="pat")

    @classmethod
    async def _save_verified_github_token(
        cls,
        db: AsyncIOMotorDatabase,
        user_id: str,
        access_token: str,
        scope: str,
        auth_mode: str,
    ) -> GitHubStatusResponse:
        gh_user = await cls._github_get("/user", access_token)
        now = datetime.now(timezone.utc)
        encrypted = encrypt_secret(access_token)

        gh_doc = {
            "github_id": gh_user["id"],
            "github_username": gh_user["login"],
            "avatar_url": gh_user.get("avatar_url"),
            "encrypted_access_token": encrypted,
            "scope": scope,
            "auth_mode": auth_mode,
            "connected_at": now,
        }

        await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"github": gh_doc, "updated_at": now}},
        )

        return GitHubStatusResponse(
            connected=True,
            oauth_configured=bool(settings.GITHUB_CLIENT_ID and settings.GITHUB_CLIENT_SECRET),
            github_username=gh_doc["github_username"],
            avatar_url=gh_doc["avatar_url"],
            auth_mode=auth_mode,
            connected_at=now,
        )

    @classmethod
    async def disconnect(cls, db: AsyncIOMotorDatabase, user_id: str) -> dict:
        await db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"github": None, "updated_at": datetime.now(timezone.utc)}},
        )
        return {"message": "GitHub account disconnected cleanly."}

    @classmethod
    async def get_user_access_token(cls, db: AsyncIOMotorDatabase, user_id: str) -> str:
        user_doc = await db.users.find_one({"_id": ObjectId(user_id)})
        gh = (user_doc or {}).get("github") or {}
        encrypted = gh.get("encrypted_access_token")
        if not encrypted:
            raise AuthenticationException("No GitHub account is currently linked. Please connect your GitHub account to continue.")
        return decrypt_secret(encrypted)

    @classmethod
    async def _github_get(cls, endpoint: str, token: str, params: Optional[dict] = None) -> Any:
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "CodeGuardian-AI",
        }
        url = endpoint if endpoint.startswith("https://") else f"{GITHUB_API_BASE}{endpoint}"
        async with httpx.AsyncClient(timeout=20.0) as client:
            res = await client.get(url, headers=headers, params=params)
            if res.status_code == 401:
                raise AuthenticationException("Your GitHub authorization has expired or been revoked. Please reconnect your GitHub account.")
            if res.status_code == 403:
                raise ExternalServiceException("GitHub API", "Access was denied or the GitHub API rate limit was reached. Please verify repository permissions or try again shortly.")
            if res.status_code == 404:
                raise ValidationException("The requested GitHub repository or branch could not be found. Please confirm it exists and that your account has access.")
            if res.status_code >= 400:
                raise ExternalServiceException("GitHub API", f"Unable to communicate with GitHub at the moment (HTTP {res.status_code}). Please try again shortly.")
            return res.json()

    @classmethod
    async def list_repositories(
        cls, token: str, page: int = 1, per_page: int = 30, search: Optional[str] = None
    ) -> List[GitHubRepoItem]:
        repos_raw = await cls._github_get(
            "/user/repos",
            token,
            params={
                "sort": "updated",
                "direction": "desc",
                "affiliation": "owner,collaborator,organization_member",
                "per_page": min(per_page, 100),
                "page": page,
            },
        )
        items: List[GitHubRepoItem] = []
        q = (search or "").strip().lower()
        for r in repos_raw:
            full_name = r.get("full_name", "")
            if q and q not in full_name.lower() and q not in (r.get("description") or "").lower():
                continue
            items.append(
                GitHubRepoItem(
                    id=r["id"],
                    name=r["name"],
                    full_name=full_name,
                    owner=r["owner"]["login"],
                    private=bool(r.get("private", False)),
                    description=r.get("description"),
                    default_branch=r.get("default_branch", "main"),
                    language=r.get("language"),
                    stargazers_count=r.get("stargazers_count", 0),
                    updated_at=r.get("updated_at"),
                    html_url=r.get("html_url", ""),
                )
            )
        return items

    @classmethod
    async def list_branches(cls, token: str, owner: str, repo: str) -> List[GitHubBranchItem]:
        owner = cls.validate_slug(owner, "owner")
        repo = cls.validate_slug(repo, "repository")
        raw = await cls._github_get(f"/repos/{owner}/{repo}/branches", token, params={"per_page": 100})
        return [
            GitHubBranchItem(
                name=b["name"],
                commit_sha=b["commit"]["sha"],
                protected=bool(b.get("protected", False)),
            )
            for b in raw
        ]

    @classmethod
    async def fetch_file_text(
        cls, token: str, owner: str, repo: str, path: str, ref: str
    ) -> Optional[str]:
        """Safely fetch text content of a single repository file, enforcing size and binary guards."""
        if not cls.is_safe_repo_path(path):
            return None
        data = await cls._github_get(
            f"/repos/{owner}/{repo}/contents/{path}",
            token,
            params={"ref": ref},
        )
        if not isinstance(data, dict) or data.get("type") != "file":
            return None
        size = int(data.get("size", 0))
        if size > settings.MAX_REPO_FILE_SIZE_BYTES:
            return None

        encoded = data.get("content")
        if not encoded:
            return None
        raw_bytes = base64.b64decode(encoded)
        if b"\x00" in raw_bytes:
            return None  # Reject binary files
        return raw_bytes.decode("utf-8", errors="replace")

    @classmethod
    async def get_repo_details_and_tree(
        cls,
        token: str,
        owner: str,
        repo: str,
        branch: Optional[str] = None,
    ) -> Tuple[GitHubRepoDetailsResponse, List[Dict[str, Any]]]:
        """Fetch repository metadata, languages, recursive tree, manifests, and auto-detected project type."""
        owner = cls.validate_slug(owner, "owner")
        repo = cls.validate_slug(repo, "repository")

        repo_meta = await cls._github_get(f"/repos/{owner}/{repo}", token)
        target_branch = cls.validate_branch(branch or repo_meta.get("default_branch", "main"))

        languages, commit_meta = await cls._gather_repo_meta(token, owner, repo, target_branch)
        commit_sha = commit_meta["sha"]
        commit_message = (commit_meta.get("commit") or {}).get("message")

        tree_data = await cls._github_get(
            f"/repos/{owner}/{repo}/git/trees/{commit_sha}",
            token,
            params={"recursive": "1"},
        )
        raw_tree = tree_data.get("tree", [])

        structure_nodes: List[GitHubRepoStructureNode] = []
        all_paths: List[str] = []
        manifest_paths: List[str] = []
        sample_source_paths: List[str] = []
        analyzable_blobs: List[Dict[str, Any]] = []

        for node in raw_tree:
            path = node.get("path", "")
            ntype = node.get("type", "blob")
            size = int(node.get("size", 0) or 0)
            if not cls.is_safe_repo_path(path):
                continue

            name = path.rsplit("/", 1)[-1]
            all_paths.append(path)
            if len(structure_nodes) < 400:
                structure_nodes.append(
                    GitHubRepoStructureNode(path=path, name=name, type=ntype, size=size)
                )

            if ntype == "blob":
                if name.lower() in MANIFEST_FILENAMES and len(manifest_paths) < 8:
                    manifest_paths.append(path)
                if cls.is_analyzable_source(path, size):
                    analyzable_blobs.append({"path": path, "name": name, "size": size})
                    if len(sample_source_paths) < 5:
                        sample_source_paths.append(path)

        manifest_contents: Dict[str, str] = {}
        for mp in manifest_paths:
            txt = await cls.fetch_file_text(token, owner, repo, mp, target_branch)
            if txt:
                manifest_contents[mp] = txt

        sample_contents: Dict[str, str] = {}
        for sp in sample_source_paths:
            txt = await cls.fetch_file_text(token, owner, repo, sp, target_branch)
            if txt:
                sample_contents[sp] = txt

        detection = ProjectDetector.detect_repository(all_paths, manifest_contents, sample_contents)

        details = GitHubRepoDetailsResponse(
            repo_full_name=repo_meta["full_name"],
            owner=owner,
            repo_name=repo_meta["name"],
            branch=target_branch,
            commit_sha=commit_sha,
            commit_message=commit_message,
            description=repo_meta.get("description"),
            private=bool(repo_meta.get("private", False)),
            html_url=repo_meta.get("html_url", ""),
            languages=languages,
            detected_project_type=str(detection["project_type"]),
            detected_frameworks=list(detection["detected_frameworks"]),
            total_files=len(all_paths),
            analyzable_files=len(analyzable_blobs),
            structure=structure_nodes,
        )
        return details, analyzable_blobs

    @classmethod
    async def _gather_repo_meta(
        cls, token: str, owner: str, repo: str, branch: str
    ) -> Tuple[Dict[str, int], Dict[str, Any]]:
        languages = await cls._github_get(f"/repos/{owner}/{repo}/languages", token)
        commit_meta = await cls._github_get(f"/repos/{owner}/{repo}/commits/{branch}", token)
        return languages, commit_meta
