"""MongoDB Document model for optimized refactored code."""
from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class OptimizedCodeInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
    review_id: str
    user_id: str
    language: str
    original_code: str
    optimized_code: str
    improvements: List[str] = Field(default_factory=list)
    time_complexity_before: Optional[str] = None
    time_complexity_after: Optional[str] = None
    space_complexity: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
