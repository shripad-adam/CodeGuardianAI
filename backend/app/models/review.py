"""MongoDB Document model for code reviews."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CodeReviewScores(BaseModel):
    overall: int = 100
    correctness: int = 100
    readability: int = 100
    maintainability: int = 100
    performance: int = 100
    security: int = 100


class CodeReviewSummary(BaseModel):
    total_issues: int = 0
    critical_count: int = 0
    warning_count: int = 0
    info_count: int = 0
    static_analysis_count: int = 0
    ai_analysis_count: int = 0


class CodeMetricsSummary(BaseModel):
    cyclomatic_complexity_avg: float = 1.0
    max_cyclomatic_complexity: int = 1
    function_count: int = 0
    high_complexity_functions: List[Dict[str, Any]] = Field(default_factory=list)
    duplication_percentage: float = 0.0
    duplicate_blocks_count: int = 0
    duplicate_blocks: List[Dict[str, Any]] = Field(default_factory=list)


class ScorePillarBreakdown(BaseModel):
    pillar: str
    weight: float
    score: int
    deductions: List[str] = Field(default_factory=list)


class ActionableRecommendation(BaseModel):
    priority: str  # P0 - Critical, P1 - High, P2 - Medium, P3 - Low
    title: str
    category: str
    description: str
    impact: str
    action_steps: List[str] = Field(default_factory=list)


class CodeReviewInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    title: str = "Untitled Review"
    language: str
    project_type: str = "generic"
    detected_frameworks: List[str] = Field(default_factory=list)
    file_name: Optional[str] = None
    code_snippet: str
    code_hash: str
    line_count: int
    status: str = "completed"  # pending, analyzing, completed, failed
    scores: CodeReviewScores = Field(default_factory=CodeReviewScores)
    score_explanation: str = "No issues detected. Code adheres to quality baselines."
    score_breakdown: List[ScorePillarBreakdown] = Field(default_factory=list)
    metrics: CodeMetricsSummary = Field(default_factory=CodeMetricsSummary)
    recommendations: List[ActionableRecommendation] = Field(default_factory=list)
    summary: CodeReviewSummary = Field(default_factory=CodeReviewSummary)
    duration_ms: int = 0
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
