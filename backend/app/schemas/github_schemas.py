"""Request and response schemas for GitHub integration & repository analysis."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.review import (
    ActionableRecommendation,
    CodeMetricsSummary,
    CodeReviewScores,
    CodeReviewSummary,
    ScorePillarBreakdown,
)


class GitHubStatusResponse(BaseModel):
    connected: bool
    oauth_configured: bool = False
    github_username: Optional[str] = None
    avatar_url: Optional[str] = None
    auth_mode: Optional[str] = None
    connected_at: Optional[datetime] = None


class GitHubAuthUrlResponse(BaseModel):
    authorize_url: str
    state: str


class GitHubOAuthCallbackRequest(BaseModel):
    code: str = Field(min_length=1)
    state: str = Field(min_length=1)


class GitHubPATConnectRequest(BaseModel):
    token: str = Field(min_length=10, max_length=255)


class GitHubRepoItem(BaseModel):
    id: int
    name: str
    full_name: str
    owner: str
    private: bool
    description: Optional[str] = None
    default_branch: str
    language: Optional[str] = None
    stargazers_count: int = 0
    updated_at: Optional[str] = None
    html_url: str


class GitHubBranchItem(BaseModel):
    name: str
    commit_sha: str
    protected: bool = False


class GitHubRepoStructureNode(BaseModel):
    path: str
    name: str
    type: str  # blob | tree
    size: int = 0


class GitHubRepoDetailsResponse(BaseModel):
    repo_full_name: str
    owner: str
    repo_name: str
    branch: str
    commit_sha: str
    commit_message: Optional[str] = None
    description: Optional[str] = None
    private: bool
    html_url: str
    languages: Dict[str, int] = Field(default_factory=dict)
    detected_project_type: str
    detected_frameworks: List[str] = Field(default_factory=list)
    total_files: int = 0
    analyzable_files: int = 0
    structure: List[GitHubRepoStructureNode] = Field(default_factory=list)


class RepoAnalyzeRequest(BaseModel):
    owner: str = Field(min_length=1, max_length=100)
    repo: str = Field(min_length=1, max_length=100)
    branch: Optional[str] = Field(default=None, max_length=150)


class RepoFindingItem(BaseModel):
    file_path: str
    file_name: str
    rule_id: Optional[str] = None
    title: str
    category: str
    severity: str
    source: str
    analyzer_name: str
    is_potential: bool = False
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    code_snippet: Optional[str] = None
    description: str
    why_it_matters: str
    suggested_fix: str
    corrected_snippet: Optional[str] = None


class RepoFileResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    file_path: str
    file_name: str
    language: str
    project_type: str
    line_count: int
    size_bytes: int
    scores: CodeReviewScores
    metrics: CodeMetricsSummary
    summary: CodeReviewSummary
    findings: List[RepoFindingItem] = Field(default_factory=list)
    ai_summary: Optional[str] = None


class RepoAnalysisDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    repo_full_name: str
    owner: str
    repo_name: str
    branch: str
    commit_sha: str
    commit_message: Optional[str] = None
    is_private: bool = False
    html_url: Optional[str] = None
    project_type: str
    detected_frameworks: List[str] = Field(default_factory=list)
    languages_breakdown: Dict[str, int] = Field(default_factory=dict)
    structure_tree: List[Dict[str, Any]] = Field(default_factory=list)
    files_scanned: int
    files_skipped: int
    total_lines: int
    scores: CodeReviewScores
    score_explanation: str
    score_breakdown: List[ScorePillarBreakdown] = Field(default_factory=list)
    metrics: CodeMetricsSummary
    summary: CodeReviewSummary
    recommendations: List[ActionableRecommendation] = Field(default_factory=list)
    executive_summary: str
    duration_ms: int
    status: str
    files: List[RepoFileResultResponse] = Field(default_factory=list)
    all_findings: List[RepoFindingItem] = Field(default_factory=list)
    created_at: datetime


class RepoAnalysisListItem(BaseModel):
    id: str
    repo_full_name: str
    branch: str
    commit_sha: str
    project_type: str
    detected_frameworks: List[str] = Field(default_factory=list)
    files_scanned: int
    overall_score: int
    total_issues: int
    critical_count: int
    created_at: datetime


class RepoAnalysisListResponse(BaseModel):
    items: List[RepoAnalysisListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class RepoCommitComparisonResponse(BaseModel):
    repo_full_name: str
    base_analysis: RepoAnalysisListItem
    target_analysis: RepoAnalysisListItem
    score_deltas: Dict[str, int]  # overall, correctness, security, performance, maintainability, readability
    issue_delta: int
    critical_delta: int
    newly_introduced_issues: List[RepoFindingItem] = Field(default_factory=list)
    resolved_issues: List[RepoFindingItem] = Field(default_factory=list)
    changed_files_summary: List[Dict[str, Any]] = Field(default_factory=list)
