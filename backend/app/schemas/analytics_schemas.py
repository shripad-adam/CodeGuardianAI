"""Schemas for dashboard and analytics metrics."""
from typing import List
from pydantic import BaseModel, ConfigDict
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
