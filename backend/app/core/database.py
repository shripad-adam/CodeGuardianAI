"""MongoDB connection management using Motor (asynchronous PyMongo driver)."""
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
        raise RuntimeError("Database is not connected. Call connect_to_mongo() first.")
    return db_manager.db


async def connect_to_mongo():
    """Initialize MongoDB connection and ensure collection indexes."""
    try:
        logger.info(f"Connecting to MongoDB at {settings.MONGODB_URI}...")
        client_kwargs = {
            "serverSelectionTimeoutMS": 5000,
            "connectTimeoutMS": 5000,
        }
        try:
            import certifi
            client_kwargs["tlsCAFile"] = certifi.where()
        except ImportError:
            pass

        db_manager.client = AsyncIOMotorClient(
            settings.MONGODB_URI,
            **client_kwargs
        )
        db_manager.db = db_manager.client[settings.MONGODB_DB_NAME]
        
        # Test connection ping
        await db_manager.client.admin.command("ping")
        logger.info(f"Successfully connected to MongoDB database '{settings.MONGODB_DB_NAME}'")
        
        # Initialize indexes
        await _init_db_indexes(db_manager.db)
        
    except Exception as exc:
        logger.warning(
            f"Failed to connect to MongoDB at {settings.MONGODB_URI}: {exc}. "
            f"App will start, but database operations may fail until MongoDB is active."
        )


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
        return {"status": "disconnected", "error": "Client not initialized"}
    try:
        await db_manager.client.admin.command("ping")
        return {"status": "connected", "database": settings.MONGODB_DB_NAME}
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
