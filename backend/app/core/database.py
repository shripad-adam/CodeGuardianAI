"""MongoDB connection management using Motor (asynchronous PyMongo driver).
Strictly connects to the database URI configured in settings (.env).
"""
import asyncio
import logging
import time
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings

logger = logging.getLogger("codeguardian.database")

RECONNECT_COOLDOWN_SECONDS = 10.0


class DatabaseManager:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    last_error: Optional[str] = None
    last_attempt_ts: float = 0.0
    _lock: Optional[asyncio.Lock] = None

    def get_lock(self) -> asyncio.Lock:
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock


db_manager = DatabaseManager()


def _format_connection_hint(exc_text: str) -> str:
    if "TLSV1_ALERT_INTERNAL_ERROR" in exc_text or "SSL handshake failed" in exc_text:
        return (
            "MongoDB Atlas rejected the TLS handshake. This usually means your current IP address "
            "is not whitelisted in MongoDB Atlas Network Access (IP Access List) or your Atlas cluster is paused."
        )
    return "Please verify your MONGODB_URI in backend/.env and your internet/MongoDB Atlas access."


async def get_database() -> AsyncIOMotorDatabase:
    """Dependency / getter for the active MongoDB database with lazy auto-reconnect."""
    if db_manager.db is not None:
        return db_manager.db

    now = time.monotonic()
    if now - db_manager.last_attempt_ts >= RECONNECT_COOLDOWN_SECONDS:
        async with db_manager.get_lock():
            if db_manager.db is None and (time.monotonic() - db_manager.last_attempt_ts >= RECONNECT_COOLDOWN_SECONDS):
                try:
                    await connect_to_mongo(timeout_ms=5000)
                except Exception:
                    pass

    if db_manager.db is None:
        detail = db_manager.last_error or "Not connected to MongoDB."
        raise RuntimeError(f"Database is not connected. {detail}")
    return db_manager.db


async def connect_to_mongo(timeout_ms: int = 10000):
    """Initialize MongoDB connection exclusively using MONGODB_URI from .env and ensure indexes."""
    target_uri = settings.MONGODB_URI
    db_manager.last_attempt_ts = time.monotonic()
    logger.info("Connecting to configured MongoDB URI...")

    client_kwargs = {
        "serverSelectionTimeoutMS": timeout_ms,
        "connectTimeoutMS": timeout_ms,
    }
    if "mongodb+srv://" in target_uri or "ssl=true" in target_uri.lower() or "tls=true" in target_uri.lower():
        try:
            import certifi
            client_kwargs["tlsCAFile"] = certifi.where()
        except ImportError:
            pass

    try:
        client = AsyncIOMotorClient(target_uri, **client_kwargs)
        db = client[settings.MONGODB_DB_NAME]

        # Test connection ping directly to configured target
        await client.admin.command("ping")
        db_manager.client = client
        db_manager.db = db
        db_manager.last_error = None
        logger.info(
            f"Successfully connected to MongoDB database '{settings.MONGODB_DB_NAME}'."
        )

        # Initialize required indexes
        await _init_db_indexes(db_manager.db)

    except Exception as exc:
        db_manager.client = None
        db_manager.db = None
        hint = _format_connection_hint(str(exc))
        db_manager.last_error = f"{hint} ({type(exc).__name__})"
        logger.error(
            f"Failed to connect to configured MongoDB URI: {exc}. {hint}"
        )
        raise exc


async def close_mongo_connection():
    """Gracefully close the MongoDB client."""
    if db_manager.client:
        logger.info("Closing MongoDB connection...")
        db_manager.client.close()
        db_manager.client = None
        db_manager.db = None
        db_manager._lock = None
        logger.info("MongoDB connection closed.")


async def check_db_health() -> dict:
    """Healthcheck probe for MongoDB connectivity."""
    if not db_manager.client:
        return {
            "status": "disconnected",
            "error": db_manager.last_error or "Not connected to configured MongoDB URI",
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
        db_manager.last_error = f"{_format_connection_hint(str(exc))} ({type(exc).__name__})"
        return {"status": "error", "error": db_manager.last_error, "database": settings.MONGODB_DB_NAME}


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
