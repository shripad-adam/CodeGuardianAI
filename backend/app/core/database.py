"""MongoDB connection management using Motor (asynchronous PyMongo driver).
Strictly connects to the database URI configured in settings (.env).
"""
import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings

logger = logging.getLogger("codeguardian.database")


class DatabaseManager:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


db_manager = DatabaseManager()


async def get_database() -> AsyncIOMotorDatabase:
    """Dependency / getter for the active MongoDB database."""
    if db_manager.db is None:
        raise RuntimeError(
            f"Database is not connected. Could not reach MongoDB at {settings.MONGODB_URI}."
        )
    return db_manager.db


async def connect_to_mongo():
    """Initialize MongoDB connection exclusively using MONGODB_URI from .env and ensure indexes."""
    target_uri = settings.MONGODB_URI
    logger.info(f"Connecting to MongoDB at {target_uri}...")

    client_kwargs = {
        "serverSelectionTimeoutMS": 10000,
        "connectTimeoutMS": 10000,
    }
    if "mongodb+srv://" in target_uri or "ssl=true" in target_uri.lower() or "tls=true" in target_uri.lower():
        try:
            import certifi
            client_kwargs["tlsCAFile"] = certifi.where()
        except ImportError:
            pass

    try:
        db_manager.client = AsyncIOMotorClient(target_uri, **client_kwargs)
        db_manager.db = db_manager.client[settings.MONGODB_DB_NAME]

        # Test connection ping directly to configured target
        await db_manager.client.admin.command("ping")
        logger.info(
            f"✅ Successfully connected to MongoDB database '{settings.MONGODB_DB_NAME}' at {target_uri}"
        )

        # Initialize required indexes
        await _init_db_indexes(db_manager.db)

    except Exception as exc:
        db_manager.client = None
        db_manager.db = None
        logger.error(
            f"❌ Failed to connect to MongoDB at {target_uri}: {exc}. "
            f"Please verify your connection string and network access in .env."
        )
        raise exc


async def close_mongo_connection():
    """Gracefully close the MongoDB client."""
    if db_manager.client:
        logger.info("Closing MongoDB connection...")
        db_manager.client.close()
        db_manager.client = None
        db_manager.db = None
        logger.info("MongoDB connection closed.")


async def check_db_health() -> dict:
    """Healthcheck probe for MongoDB connectivity."""
    if not db_manager.client:
        return {
            "status": "disconnected",
            "error": f"Not connected to {settings.MONGODB_URI}",
            "database": settings.MONGODB_DB_NAME,
        }
    try:
        await db_manager.client.admin.command("ping")
        return {
            "status": "connected",
            "database": settings.MONGODB_DB_NAME,
            "uri": "configured_env_uri",
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc), "database": settings.MONGODB_DB_NAME}


async def _init_db_indexes(db: AsyncIOMotorDatabase):
    """Ensure required unique and query indexes exist across collections."""
    try:
        # Users collection indexes
        await db.users.create_index("email", unique=True)
        await db.users.create_index("username", unique=True)

        # Code reviews collection indexes
        await db.code_reviews.create_index([("user_id", 1), ("created_at", -1)])
        await db.code_reviews.create_index("language")

        # Findings collection indexes
        await db.review_findings.create_index([("review_id", 1), ("severity", 1)])

        # Optimized code collection indexes
        await db.optimized_code.create_index("review_id", unique=True)

        # Repository analysis collections indexes
        await db.repo_analyses.create_index([("user_id", 1), ("created_at", -1)])
        await db.repo_analyses.create_index([("user_id", 1), ("repo_full_name", 1), ("commit_sha", 1)])
        await db.repo_file_results.create_index([("analysis_id", 1), ("file_path", 1)])

        logger.info("MongoDB collection indexes verified successfully.")
    except Exception as exc:
        logger.error(f"Error creating MongoDB indexes: {exc}")
