"""Authentication and user management business logic service."""
from datetime import datetime, timezone
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.config import settings
from app.core.exceptions import (
    AuthenticationException,
    DuplicateEntityException,
    EntityNotFoundException,
    ValidationException,
)
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.user import UserSettings
from app.schemas.auth_schemas import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.schemas.user_schemas import PasswordChangeRequest, UserProfileUpdateRequest


class AuthService:
    @staticmethod
    async def register_user(
        db: AsyncIOMotorDatabase,
        req: UserRegisterRequest
    ) -> TokenResponse:
        """Register a new user, store hashed credentials, and issue initial token."""
        # Check unique email
        existing_email = await db.users.find_one({"email": req.email.lower()})
        if existing_email:
            raise DuplicateEntityException(f"An account with email '{req.email}' already exists.")

        # Check unique username
        existing_username = await db.users.find_one({"username": req.username.lower()})
        if existing_username:
            raise DuplicateEntityException(f"The username '{req.username}' is already taken.")

        hashed_pw = hash_password(req.password)
        now = datetime.now(timezone.utc)

        user_doc = {
            "username": req.username.lower(),
            "email": req.email.lower(),
            "password_hash": hashed_pw,
            "full_name": req.full_name or req.username,
            "avatar_url": None,
            "role": "developer",
            "is_active": True,
            "settings": UserSettings().model_dump(),
            "created_at": now,
            "updated_at": now,
        }

        result = await db.users.insert_one(user_doc)
        user_id_str = str(result.inserted_id)

        user_resp = UserResponse(
            id=user_id_str,
            username=user_doc["username"],
            email=user_doc["email"],
            full_name=user_doc["full_name"],
            avatar_url=user_doc["avatar_url"],
            role=user_doc["role"],
            settings=UserSettings(**user_doc["settings"]),
            created_at=user_doc["created_at"],
        )

        token = create_access_token(data={"sub": user_id_str, "role": user_doc["role"]})

        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            user=user_resp,
        )

    @staticmethod
    async def authenticate_user(
        db: AsyncIOMotorDatabase,
        req: UserLoginRequest
    ) -> TokenResponse:
        """Authenticate user credentials and return access token."""
        identifier = req.username_or_email.lower().strip()
        user_doc = await db.users.find_one({
            "$or": [{"email": identifier}, {"username": identifier}]
        })

        if not user_doc:
            raise AuthenticationException("Invalid username or password.")

        if not verify_password(req.password, user_doc["password_hash"]):
            raise AuthenticationException("Invalid username or password.")

        user_id_str = str(user_doc["_id"])
        token = create_access_token(data={"sub": user_id_str, "role": user_doc.get("role", "developer")})

        user_resp = UserResponse(
            id=user_id_str,
            username=user_doc["username"],
            email=user_doc["email"],
            full_name=user_doc.get("full_name"),
            avatar_url=user_doc.get("avatar_url"),
            role=user_doc.get("role", "developer"),
            settings=UserSettings(**user_doc.get("settings", {})),
            created_at=user_doc.get("created_at", datetime.now(timezone.utc)),
        )

        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            user=user_resp,
        )

    @staticmethod
    def user_doc_to_response(user_doc: dict) -> UserResponse:
        """Helper to transform Mongo dict to Pydantic UserResponse."""
        return UserResponse(
            id=str(user_doc["_id"]),
            username=user_doc["username"],
            email=user_doc["email"],
            full_name=user_doc.get("full_name"),
            avatar_url=user_doc.get("avatar_url"),
            role=user_doc.get("role", "developer"),
            settings=UserSettings(**user_doc.get("settings", {})),
            created_at=user_doc.get("created_at", datetime.now(timezone.utc)),
        )

    @staticmethod
    async def update_profile(
        db: AsyncIOMotorDatabase,
        user_id: str,
        req: UserProfileUpdateRequest
    ) -> UserResponse:
        """Update user profile information and settings."""
        try:
            obj_id = ObjectId(user_id)
        except Exception:
            raise ValidationException("Invalid user ID format.")

        update_fields: dict = {"updated_at": datetime.now(timezone.utc)}
        if req.full_name is not None:
            update_fields["full_name"] = req.full_name
        if req.avatar_url is not None:
            update_fields["avatar_url"] = req.avatar_url
        if req.settings is not None:
            update_fields["settings"] = req.settings.model_dump()

        result = await db.users.find_one_and_update(
            {"_id": obj_id},
            {"$set": update_fields},
            return_document=True
        )

        if not result:
            raise EntityNotFoundException("User", user_id)

        return AuthService.user_doc_to_response(result)

    @staticmethod
    async def change_password(
        db: AsyncIOMotorDatabase,
        user_id: str,
        req: PasswordChangeRequest
    ) -> dict:
        """Verify current password and set new hashed password."""
        try:
            obj_id = ObjectId(user_id)
        except Exception:
            raise ValidationException("Invalid user ID format.")

        user_doc = await db.users.find_one({"_id": obj_id})
        if not user_doc:
            raise EntityNotFoundException("User", user_id)

        if not verify_password(req.current_password, user_doc["password_hash"]):
            raise ValidationException("Current password does not match.")

        new_hash = hash_password(req.new_password)
        await db.users.update_one(
            {"_id": obj_id},
            {"$set": {"password_hash": new_hash, "updated_at": datetime.now(timezone.utc)}}
        )

        return {"message": "Password changed successfully."}
