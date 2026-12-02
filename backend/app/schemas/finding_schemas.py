"""Schemas for review findings."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ReviewFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    review_id: str
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    rule_id: Optional[str] = None
    title: str
    category: str
    severity: str
    source: str
    analyzer_name: str
    is_potential: bool
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    code_snippet: Optional[str] = None
    description: str
    why_it_matters: str
    suggested_fix: str
    original_snippet: Optional[str] = None
    corrected_snippet: Optional[str] = None
    created_at: datetime
