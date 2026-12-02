"""MongoDB Document models for GitHub repository analyses and file-level results."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.review import (
    ActionableRecommendation,
    CodeMetricsSummary,
    CodeReviewScores,
    CodeReviewSummary,
    ScorePillarBreakdown,
)


class RepoFileResultInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
    analysis_id: str
    user_id: str
    file_path: str
    file_name: str
    language: str
    project_type: str
    line_count: int
    size_bytes: int
    scores: CodeReviewScores = Field(default_factory=CodeReviewScores)
    metrics: CodeMetricsSummary = Field(default_factory=CodeMetricsSummary)
    summary: CodeReviewSummary = Field(default_factory=CodeReviewSummary)
    findings: List[Dict[str, Any]] = Field(default_factory=list)
    ai_summary: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RepoAnalysisInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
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
    files_scanned: int = 0
    files_skipped: int = 0
    total_lines: int = 0
    scores: CodeReviewScores = Field(default_factory=CodeReviewScores)
    score_explanation: str = ""
    score_breakdown: List[ScorePillarBreakdown] = Field(default_factory=list)
    metrics: CodeMetricsSummary = Field(default_factory=CodeMetricsSummary)
    summary: CodeReviewSummary = Field(default_factory=CodeReviewSummary)
    recommendations: List[ActionableRecommendation] = Field(default_factory=list)
    executive_summary: str = ""
    duration_ms: int = 0
    status: str = "completed"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
