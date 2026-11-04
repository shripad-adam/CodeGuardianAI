"""User profile and account management schemas."""
from typing import Optional
from pydantic import BaseModel, Field
from app.models.user import UserSettings


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=100)
    avatar_url: Optional[str] = None
    settings: Optional[UserSettings] = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)
