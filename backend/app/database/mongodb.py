"""MongoDB database connection."""

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.config import settings

logger = logging.getLogger(__name__)


class MongoDB:
    """MongoDB connection manager."""

    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


mongodb = MongoDB()


async def connect_to_mongo() -> None:
    """Connect to MongoDB."""
    logger.info("Connecting to MongoDB...")
    try:
        mongodb.client = AsyncIOMotorClient(settings.mongodb_url)
        # Extract database name from URL
        db_name = settings.mongodb_url.split("/")[-1].split("?")[0] or "whatsapp_db"
        mongodb.db = mongodb.client[db_name]

        # Test connection
        await mongodb.client.admin.command("ping")

        # Create indexes
        await create_indexes()

        logger.info("MongoDB connection established successfully")
    except Exception as e:
        logger.error(f"Error connecting to MongoDB: {e}")
        raise


async def close_mongo_connection() -> None:
    """Close MongoDB connection."""
    logger.info("Closing MongoDB connection...")
    if mongodb.client:
        mongodb.client.close()
        logger.info("MongoDB connection closed")


async def get_database() -> AsyncIOMotorDatabase:
    """Get MongoDB database instance."""
    if mongodb.db is None:
        raise RuntimeError("MongoDB database not initialized")
    return mongodb.db


async def create_indexes() -> None:
    """Create MongoDB indexes."""
    if mongodb.db is None:
        return

    logger.info("Creating MongoDB indexes...")

    # Chats collection indexes
    chats_collection = mongodb.db.chats
    await chats_collection.create_index([("user_id", 1), ("chat_jid", 1)], unique=True)
    await chats_collection.create_index([("user_id", 1), ("last_message_time", -1)])
    await chats_collection.create_index([("user_id", 1), ("is_pinned", 1), ("last_message_time", -1)])
    await chats_collection.create_index([("user_id", 1), ("name", "text")])

    # Messages collection indexes
    messages_collection = mongodb.db.messages
    await messages_collection.create_index([("user_id", 1), ("chat_jid", 1), ("timestamp", -1)])
    await messages_collection.create_index([("user_id", 1), ("message_id", 1)], unique=True)
    await messages_collection.create_index([("user_id", 1), ("chat_jid", 1), ("message_type", 1)])
    await messages_collection.create_index([("user_id", 1), ("content", "text")])

    # Message analytics collection indexes
    analytics_collection = mongodb.db.message_analytics
    await analytics_collection.create_index([("user_id", 1), ("date", -1)], unique=True)

    logger.info("MongoDB indexes created successfully")
