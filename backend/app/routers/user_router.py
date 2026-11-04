"""User profile and settings endpoints."""
from fastapi import APIRouter, Depends, status
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.dependencies import get_current_user, get_db
from app.schemas.auth_schemas import UserResponse
from app.schemas.user_schemas import PasswordChangeRequest, UserProfileUpdateRequest
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users", tags=["Users"])


@router.put(
    "/profile",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update profile and preferences",
    description="Updates user full name, avatar, and developer preferences (theme, default language)."
)
async def update_profile(
    payload: UserProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    return await AuthService.update_profile(db, user_id, payload)


@router.post(
    "/change-password",
    status_code=status.HTTP_200_OK,
    summary="Change user password",
    description="Validates current password and updates with new bcrypt hash."
)
async def change_password(
    payload: PasswordChangeRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    user_id = str(current_user["_id"])
    return await AuthService.change_password(db, user_id, payload)
