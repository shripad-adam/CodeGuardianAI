"""FastAPI dependency injection providers."""
from bson import ObjectId
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.core.database import get_database
from app.core.security import decode_access_token
from app.core.exceptions import AuthenticationException

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_db() -> AsyncIOMotorDatabase:
    """Dependency for providing database connection."""
    return await get_database()


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncIOMotorDatabase = Depends(get_db)
) -> dict:
    """Dependency for validating JWT token and returning authenticated user."""
    payload = decode_access_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationException("Your session credentials are incomplete. Please sign in again.")
    
    try:
        obj_id = ObjectId(user_id)
    except Exception:
        raise AuthenticationException("Your session credentials are invalid. Please sign in again.")
        
    user = await db.users.find_one({"_id": obj_id})
    if not user:
        raise AuthenticationException("Your account session could not be verified. Please sign in again.")
        
    return user
