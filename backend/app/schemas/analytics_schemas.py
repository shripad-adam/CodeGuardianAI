"""Schemas for dashboard and analytics metrics."""
from typing import List
from pydantic import BaseModel, ConfigDict
from app.schemas.github_schemas import RepoAnalysisListItem
from app.schemas.review_schemas import ReviewListItemResponse


class LanguageStat(BaseModel):
    language: str
    count: int
    avg_score: float


class ScoreRangeStat(BaseModel):
    range: str
    count: int


class DashboardMetricsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_reviews: int
    average_score: float
    total_issues: int
    critical_issues: int
    language_breakdown: List[LanguageStat]
    score_distribution: List[ScoreRangeStat]
    recent_reviews: List[ReviewListItemResponse]
    total_code_reviews: int = 0
    total_repo_analyses: int = 0
    repo_average_score: float = 0.0
    repo_total_issues: int = 0
    repo_critical_issues: int = 0
    total_files_scanned: int = 0
    recent_repo_analyses: List[RepoAnalysisListItem] = []
