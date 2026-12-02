"""Request and response DTO schemas for code reviews."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.review import (
    ActionableRecommendation,
    CodeMetricsSummary,
    CodeReviewScores,
    CodeReviewSummary,
    ScorePillarBreakdown,
)
from app.schemas.finding_schemas import ReviewFindingResponse


class ReviewSubmissionRequest(BaseModel):
    code: str = Field(min_length=1, max_length=100000, description="Source code text to analyze")
    language: str = Field(
        default="auto",
        description="Project type / language: auto, java, python, javascript, react, nodejs, c, cpp, mern"
    )
    file_name: Optional[str] = Field(default=None, max_length=255)
    title: Optional[str] = Field(default="Untitled", max_length=150)


class OptimizedCodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[str] = None
    review_id: str
    language: str
    original_code: str
    optimized_code: str
    improvements: List[str] = Field(default_factory=list)
    time_complexity_before: Optional[str] = None
    time_complexity_after: Optional[str] = None
    space_complexity: Optional[str] = None
    created_at: datetime


class ReviewDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    title: str
    language: str
    project_type: str = "generic"
    detected_frameworks: List[str] = Field(default_factory=list)
    file_name: Optional[str] = None
    code_snippet: str
    line_count: int
    status: str
    scores: CodeReviewScores
    score_explanation: str
    score_breakdown: List[ScorePillarBreakdown] = Field(default_factory=list)
    metrics: CodeMetricsSummary = Field(default_factory=CodeMetricsSummary)
    recommendations: List[ActionableRecommendation] = Field(default_factory=list)
    summary: CodeReviewSummary
    duration_ms: int
    findings: List[ReviewFindingResponse] = Field(default_factory=list)
    optimized_code: Optional[OptimizedCodeResponse] = None
    created_at: datetime


class ReviewListItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    language: str
    project_type: str = "generic"
    line_count: int
    status: str
    overall_score: int
    total_issues: int
    critical_count: int
    created_at: datetime


class ReviewListPaginationResponse(BaseModel):
    items: List[ReviewListItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
