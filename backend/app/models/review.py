"""MongoDB Document model for code reviews."""
from datetime import datetime, timezone
from typing import Dict, Optional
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


class CodeReviewInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    title: str = "Untitled Review"
    language: str
    code_snippet: str
    code_hash: str
    line_count: int
    status: str = "completed"  # pending, analyzing, completed, failed
    scores: CodeReviewScores = Field(default_factory=CodeReviewScores)
    score_explanation: str = "No issues detected. Code adheres to quality baselines."
    summary: CodeReviewSummary = Field(default_factory=CodeReviewSummary)
    duration_ms: int = 0
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
