"""MongoDB connection management using Motor (asynchronous PyMongo driver) with automatic fallback."""
import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config import settings

logger = logging.getLogger("codeguardian.database")


class DatabaseManager:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    connected_uri: Optional[str] = None
    is_fallback: bool = False


db_manager = DatabaseManager()


async def get_database() -> AsyncIOMotorDatabase:
    """Dependency / getter for the active MongoDB database."""
    if db_manager.db is None:
        raise RuntimeError("Database is not connected. Call connect_to_mongo() first.")
    return db_manager.db


async def _try_connect(uri: str, timeout_ms: int = 5000) -> AsyncIOMotorClient:
    """Helper to test and establish a connection to a MongoDB URI."""
    client_kwargs = {
        "serverSelectionTimeoutMS": timeout_ms,
        "connectTimeoutMS": timeout_ms,
    }
    if "mongodb+srv://" in uri or "ssl=true" in uri.lower() or "tls=true" in uri.lower():
        try:
            import certifi
            client_kwargs["tlsCAFile"] = certifi.where()
        except ImportError:
            pass

    test_client = AsyncIOMotorClient(uri, **client_kwargs)
    await test_client.admin.command("ping")
    return test_client


async def connect_to_mongo():
    """Initialize MongoDB connection with seamless local fallback and ensure collection indexes."""
    primary_uri = settings.MONGODB_URI
    local_uri = "mongodb://localhost:27017"

    logger.info(f"Connecting to MongoDB at {primary_uri}...")
    try:
        client = await _try_connect(primary_uri, timeout_ms=5000)
        db_manager.client = client
        db_manager.db = client[settings.MONGODB_DB_NAME]
        db_manager.connected_uri = primary_uri
        db_manager.is_fallback = False
        logger.info(f"Successfully connected to primary MongoDB database '{settings.MONGODB_DB_NAME}'")
        await _init_db_indexes(db_manager.db)
        return
    except Exception as primary_exc:
        logger.warning(
            f"Failed to connect to primary MongoDB URI ({primary_uri}): {primary_exc}. "
            f"(If using MongoDB Atlas, check that your IP is allowed in Network Access)."
        )

    # If primary URI is remote (e.g. Atlas), attempt local fallback
    if "localhost" not in primary_uri and "127.0.0.1" not in primary_uri:
        logger.info(f"Attempting automatic fallback to local MongoDB at {local_uri}...")
        try:
            client = await _try_connect(local_uri, timeout_ms=3000)
            db_manager.client = client
            db_manager.db = client[settings.MONGODB_DB_NAME]
            db_manager.connected_uri = local_uri
            db_manager.is_fallback = True
            logger.info(
                f"✅ Connected to local MongoDB fallback at {local_uri} "
                f"(database: '{settings.MONGODB_DB_NAME}')"
            )
            await _init_db_indexes(db_manager.db)
            return
        except Exception as local_exc:
            logger.error(f"Local MongoDB fallback also failed: {local_exc}")

    db_manager.client = None
    db_manager.db = None
    logger.error("Could not establish a connection to any MongoDB instance (primary or fallback).")


async def close_mongo_connection():
    """Gracefully close the MongoDB client."""
    if db_manager.client:
        logger.info("Closing MongoDB connection...")
        db_manager.client.close()
        db_manager.client = None
        db_manager.db = None
        db_manager.connected_uri = None
        db_manager.is_fallback = False
        logger.info("MongoDB connection closed.")


async def check_db_health() -> dict:
    """Healthcheck probe for MongoDB connectivity."""
    if not db_manager.client:
        return {"status": "disconnected", "error": "Client not initialized"}
    try:
        await db_manager.client.admin.command("ping")
        return {
            "status": "connected",
            "database": settings.MONGODB_DB_NAME,
            "target": "local_fallback" if db_manager.is_fallback else "primary",
            "is_fallback": db_manager.is_fallback,
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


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

        logger.info("MongoDB collection indexes verified successfully.")
    except Exception as exc:
        logger.error(f"Error creating MongoDB indexes: {exc}")
