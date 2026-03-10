import logging

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import get_settings

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient | None = None


async def connect_db() -> None:
    global _client
    settings = get_settings()
    _client = AsyncIOMotorClient(settings.mongodb_url)
    # Verify connection
    await _client.admin.command("ping")
    logger.info("Connected to MongoDB")


async def close_db() -> None:
    global _client
    if _client:
        _client.close()
        logger.info("Disconnected from MongoDB")


def get_database() -> AsyncIOMotorDatabase:
    if _client is None:
        raise RuntimeError("Database not connected. Call connect_db() first.")
    settings = get_settings()
    return _client[settings.mongodb_db_name]


async def get_db() -> AsyncIOMotorDatabase:
    """FastAPI dependency for database access."""
    return get_database()
