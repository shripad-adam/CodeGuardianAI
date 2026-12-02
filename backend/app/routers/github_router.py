"""GitHub integration and multi-file repository code review endpoints."""
from typing import List, Optional
import re
from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import StreamingResponse
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.dependencies import get_current_user, get_db
from app.core.rate_limiter import limiter
from app.schemas.github_schemas import (
    GitHubAuthUrlResponse,
    GitHubBranchItem,
    GitHubOAuthCallbackRequest,
    GitHubPATConnectRequest,
    GitHubRepoDetailsResponse,
    GitHubRepoItem,
    GitHubStatusResponse,
    RepoAnalysisDetailResponse,
    RepoAnalysisListResponse,
    RepoAnalyzeRequest,
    RepoCommitComparisonResponse,
)
from app.services.github_service import GitHubService
from app.services.pdf_service import PdfService
from app.services.repo_scan_service import RepoScanService

router = APIRouter(prefix="/github", tags=["GitHub Integration"])


@router.get(
    "/status",
    response_model=GitHubStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user's GitHub connection status",
)
async def get_github_status(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await GitHubService.get_connection_status(db, str(current_user["_id"]))


@router.get(
    "/auth/url",
    response_model=GitHubAuthUrlResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate GitHub OAuth authorization URL with CSRF state",
)
async def get_github_auth_url(
    current_user: dict = Depends(get_current_user),
):
    return GitHubService.generate_oauth_authorize_url(str(current_user["_id"]))


@router.post(
    "/auth/callback",
    response_model=GitHubStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Complete GitHub OAuth code exchange and securely store encrypted token",
)
async def github_oauth_callback(
    payload: GitHubOAuthCallbackRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await GitHubService.complete_oauth_callback(
        db, str(current_user["_id"]), code=payload.code, state=payload.state
    )


@router.post(
    "/auth/pat",
    response_model=GitHubStatusResponse,
    status_code=status.HTTP_200_OK,
    summary="Connect GitHub account using a Personal Access Token (encrypted at rest)",
)
async def connect_github_pat(
    payload: GitHubPATConnectRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await GitHubService.connect_with_pat(db, str(current_user["_id"]), payload.token)


@router.delete(
    "/disconnect",
    status_code=status.HTTP_200_OK,
    summary="Disconnect GitHub account and clear stored encrypted token",
)
async def disconnect_github(
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await GitHubService.disconnect(db, str(current_user["_id"]))


@router.get(
    "/repos",
    response_model=List[GitHubRepoItem],
    status_code=status.HTTP_200_OK,
    summary="List authenticated user's GitHub repositories",
)
async def list_github_repositories(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    token = await GitHubService.get_user_access_token(db, str(current_user["_id"]))
    return await GitHubService.list_repositories(token, page=page, per_page=per_page, search=search)


@router.get(
    "/repos/{owner}/{repo}/branches",
    response_model=List[GitHubBranchItem],
    status_code=status.HTTP_200_OK,
    summary="List branches for a GitHub repository",
)
async def list_repo_branches(
    owner: str,
    repo: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    token = await GitHubService.get_user_access_token(db, str(current_user["_id"]))
    return await GitHubService.list_branches(token, owner, repo)


@router.get(
    "/repos/{owner}/{repo}/details",
    response_model=GitHubRepoDetailsResponse,
    status_code=status.HTTP_200_OK,
    summary="Inspect repository languages, structure, frameworks, and auto-detected project type",
)
async def get_repo_details(
    owner: str,
    repo: str,
    branch: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    token = await GitHubService.get_user_access_token(db, str(current_user["_id"]))
    details, _ = await GitHubService.get_repo_details_and_tree(token, owner, repo, branch=branch)
    return details


@router.post(
    "/analyze",
    response_model=RepoAnalysisDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Scan and analyze a GitHub repository and branch",
)
@limiter.limit("10/minute")
async def analyze_github_repository(
    request: Request,
    payload: RepoAnalyzeRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await RepoScanService.analyze_repository(
        db,
        user_id=str(current_user["_id"]),
        owner=payload.owner,
        repo=payload.repo,
        branch=payload.branch,
    )


@router.get(
    "/analyses",
    response_model=RepoAnalysisListResponse,
    status_code=status.HTTP_200_OK,
    summary="List saved GitHub repository analyses",
)
async def list_repo_analyses(
    repo_full_name: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await RepoScanService.list_analyses(
        db,
        user_id=str(current_user["_id"]),
        repo_full_name=repo_full_name,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/compare",
    response_model=RepoCommitComparisonResponse,
    status_code=status.HTTP_200_OK,
    summary="Compare two analyzed repository commits",
)
async def compare_repo_commits(
    base_id: str = Query(..., description="Base analysis ID (older commit)"),
    target_id: str = Query(..., description="Target analysis ID (newer commit)"),
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await RepoScanService.compare_commits(
        db, user_id=str(current_user["_id"]), base_id=base_id, target_id=target_id
    )


@router.get(
    "/analyses/{analysis_id}",
    response_model=RepoAnalysisDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get full file-wise and repository-level analysis report",
)
async def get_repo_analysis_detail(
    analysis_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await RepoScanService.get_analysis_detail(db, analysis_id, str(current_user["_id"]))


@router.get(
    "/analyses/{analysis_id}/pdf",
    status_code=status.HTTP_200_OK,
    summary="Download PDF report for a GitHub repository analysis",
)
async def download_repo_analysis_pdf(
    analysis_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    detail = await RepoScanService.get_analysis_detail(db, analysis_id, str(current_user["_id"]))
    pdf_buffer = PdfService.generate_repo_pdf(detail.model_dump())
    safe_repo = re.sub(r"[^A-Za-z0-9._-]+", "_", detail.repo_name or "Repository")
    sha_short = (detail.commit_sha or "HEAD")[:7]
    filename = f"CodeGuardian_Repo_{safe_repo}_{sha_short}.pdf"

    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )


@router.delete(
    "/analyses/{analysis_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a saved repository analysis",
)
async def delete_repo_analysis(
    analysis_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    return await RepoScanService.delete_analysis(db, analysis_id, str(current_user["_id"]))
