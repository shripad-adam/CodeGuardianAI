"""User document model for MongoDB."""
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserSettings(BaseModel):
    preferred_theme: str = "dark"
    default_language: str = "python"
    email_notifications: bool = True


class GitHubConnectionInDB(BaseModel):
    github_id: int
    github_username: str
    avatar_url: Optional[str] = None
    encrypted_access_token: str
    scope: Optional[str] = None
    auth_mode: str = "oauth"  # oauth | pat
    connected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserInDB(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: Optional[str] = Field(default=None, alias="_id")
    username: str
    email: EmailStr
    password_hash: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str = "developer"  # developer, lead, admin
    is_active: bool = True
    settings: UserSettings = Field(default_factory=UserSettings)
    github: Optional[GitHubConnectionInDB] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
