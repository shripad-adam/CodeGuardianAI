"""MongoDB Document model for review findings."""
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ReviewFindingInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
    review_id: str
    user_id: str
    title: str
    category: str = "bug"  # bug, security, performance, maintainability, style, syntax
    severity: str = "minor"  # critical, major, minor, info
    source: str = "ai"  # static_analyzer, ai
    analyzer_name: str = "gemini-1.5-flash"
    is_potential: bool = True  # True if AI inferred, False if deterministic static tool
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    description: str
    why_it_matters: str
    suggested_fix: str
    original_snippet: Optional[str] = None
    corrected_snippet: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
