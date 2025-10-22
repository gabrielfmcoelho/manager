"""Chat service."""

import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.schemas.chat import Chat, ChatDetails, ChatFilter
from app.services.whatsapp_client import WhatsAppClient
from app.utils.exceptions import NotFoundException, WhatsAppAPIException

logger = logging.getLogger(__name__)


class ChatService:
    """Chat service for managing chats."""

    def __init__(self, user_id: UUID):
        self.user_id = str(user_id)
        self.whatsapp_client = WhatsAppClient()

    async def get_chats(self, filters: ChatFilter) -> tuple[List[ChatDetails], int]:
        """Fetch chats from MongoDB with pagination and filters."""
        db: AsyncIOMotorDatabase = await get_database()
        chats_collection = db.chats

        # Build query
        query = {"user_id": self.user_id}

        if filters.is_pinned is not None:
            query["is_pinned"] = filters.is_pinned

        if filters.is_archived is not None:
            query["is_archived"] = filters.is_archived

        if filters.search:
            query["$or"] = [
                {"name": {"$regex": filters.search, "$options": "i"}},
                {"chat_jid": {"$regex": filters.search, "$options": "i"}},
            ]

        # Get total count
        total = await chats_collection.count_documents(query)

        # Fetch chats with pagination
        cursor = chats_collection.find(query).sort(
            [("is_pinned", -1), ("last_message_time", -1)]
        ).skip(filters.offset).limit(filters.limit)

        chats = []
        async for chat_doc in cursor:
            # Convert MongoDB document to ChatDetails
            chat_data = {
                "chat_jid": chat_doc["chat_jid"],
                "name": chat_doc.get("name", ""),
                "chat_type": chat_doc.get("chat_type", "contact"),
                "last_message": chat_doc.get("last_message"),
                "last_message_time": chat_doc.get("last_message_time"),
                "unread_count": chat_doc.get("unread_count", 0),
                "is_pinned": chat_doc.get("is_pinned", False),
                "is_archived": chat_doc.get("is_archived", False),
                "is_muted": chat_doc.get("is_muted", False),
                "metadata": chat_doc.get("metadata", {}),
                "created_at": chat_doc.get("created_at", datetime.utcnow()),
                "updated_at": chat_doc.get("updated_at", datetime.utcnow()),
            }
            chats.append(ChatDetails(**chat_data))

        return chats, total

    async def get_chat_by_jid(self, chat_jid: str) -> ChatDetails:
        """Get specific chat by JID."""
        db: AsyncIOMotorDatabase = await get_database()
        chats_collection = db.chats

        chat_doc = await chats_collection.find_one({
            "user_id": self.user_id,
            "chat_jid": chat_jid
        })

        if not chat_doc:
            raise NotFoundException(f"Chat {chat_jid} not found")

        # Convert MongoDB document to ChatDetails
        chat_data = {
            "chat_jid": chat_doc["chat_jid"],
            "name": chat_doc.get("name", ""),
            "chat_type": chat_doc.get("chat_type", "contact"),
            "last_message": chat_doc.get("last_message"),
            "last_message_time": chat_doc.get("last_message_time"),
            "unread_count": chat_doc.get("unread_count", 0),
            "is_pinned": chat_doc.get("is_pinned", False),
            "is_archived": chat_doc.get("is_archived", False),
            "is_muted": chat_doc.get("is_muted", False),
            "metadata": chat_doc.get("metadata", {}),
            "created_at": chat_doc.get("created_at", datetime.utcnow()),
            "updated_at": chat_doc.get("updated_at", datetime.utcnow()),
        }

        return ChatDetails(**chat_data)

    async def sync_chats_from_whatsapp(self, limit: int = 100) -> int:
        """Sync chats from WhatsApp API to MongoDB."""
        try:
            # Fetch chats from WhatsApp API
            response = await self.whatsapp_client.get_chats(limit=limit, offset=0)

            if not response.get("success"):
                raise WhatsAppAPIException("Failed to fetch chats from WhatsApp")

            chats_data = response.get("data", {}).get("chats", [])
            db: AsyncIOMotorDatabase = await get_database()
            chats_collection = db.chats

            synced_count = 0
            for chat in chats_data:
                chat_jid = chat.get("id")
                if not chat_jid:
                    continue

                # Prepare chat document
                chat_doc = {
                    "user_id": self.user_id,
                    "chat_jid": chat_jid,
                    "name": chat.get("name", ""),
                    "chat_type": self._determine_chat_type(chat_jid),
                    "last_message": self._extract_last_message(chat.get("lastMessage")),
                    "last_message_time": self._parse_timestamp(chat.get("timestamp")),
                    "unread_count": chat.get("unreadCount", 0),
                    "is_pinned": chat.get("pinned", False),
                    "is_archived": chat.get("archived", False),
                    "is_muted": chat.get("muted", False),
                    "metadata": {
                        "picture_url": chat.get("picture"),
                        "labels": chat.get("labels", []),
                    },
                    "updated_at": datetime.utcnow(),
                }

                # Upsert chat (update if exists, insert if not)
                result = await chats_collection.update_one(
                    {"user_id": self.user_id, "chat_jid": chat_jid},
                    {
                        "$set": chat_doc,
                        "$setOnInsert": {"created_at": datetime.utcnow()}
                    },
                    upsert=True
                )

                if result.upserted_id or result.modified_count > 0:
                    synced_count += 1

            logger.info(f"Synced {synced_count} chats for user {self.user_id}")
            return synced_count

        except WhatsAppAPIException:
            raise
        except Exception as e:
            logger.error(f"Error syncing chats: {str(e)}")
            raise WhatsAppAPIException(f"Error syncing chats: {str(e)}")

    async def pin_chat(self, chat_jid: str) -> ChatDetails:
        """Pin a chat."""
        db: AsyncIOMotorDatabase = await get_database()
        chats_collection = db.chats

        result = await chats_collection.update_one(
            {"user_id": self.user_id, "chat_jid": chat_jid},
            {
                "$set": {
                    "is_pinned": True,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.matched_count == 0:
            raise NotFoundException(f"Chat {chat_jid} not found")

        return await self.get_chat_by_jid(chat_jid)

    async def unpin_chat(self, chat_jid: str) -> ChatDetails:
        """Unpin a chat."""
        db: AsyncIOMotorDatabase = await get_database()
        chats_collection = db.chats

        result = await chats_collection.update_one(
            {"user_id": self.user_id, "chat_jid": chat_jid},
            {
                "$set": {
                    "is_pinned": False,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.matched_count == 0:
            raise NotFoundException(f"Chat {chat_jid} not found")

        return await self.get_chat_by_jid(chat_jid)

    async def archive_chat(self, chat_jid: str) -> ChatDetails:
        """Archive a chat."""
        db: AsyncIOMotorDatabase = await get_database()
        chats_collection = db.chats

        result = await chats_collection.update_one(
            {"user_id": self.user_id, "chat_jid": chat_jid},
            {
                "$set": {
                    "is_archived": True,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.matched_count == 0:
            raise NotFoundException(f"Chat {chat_jid} not found")

        return await self.get_chat_by_jid(chat_jid)

    async def unarchive_chat(self, chat_jid: str) -> ChatDetails:
        """Unarchive a chat."""
        db: AsyncIOMotorDatabase = await get_database()
        chats_collection = db.chats

        result = await chats_collection.update_one(
            {"user_id": self.user_id, "chat_jid": chat_jid},
            {
                "$set": {
                    "is_archived": False,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        if result.matched_count == 0:
            raise NotFoundException(f"Chat {chat_jid} not found")

        return await self.get_chat_by_jid(chat_jid)

    async def search_chats(self, search_query: str, limit: int = 25) -> List[ChatDetails]:
        """Search chats by name or phone number."""
        filters = ChatFilter(
            search=search_query,
            limit=limit,
            offset=0
        )
        chats, _ = await self.get_chats(filters)
        return chats

    def _determine_chat_type(self, chat_jid: str) -> str:
        """Determine chat type from JID."""
        if "@g.us" in chat_jid:
            return "group"
        elif "@broadcast" in chat_jid:
            return "broadcast"
        else:
            return "contact"

    def _extract_last_message(self, last_message: Optional[dict]) -> Optional[dict]:
        """Extract last message data."""
        if not last_message:
            return None

        return {
            "id": last_message.get("id"),
            "content": last_message.get("message", ""),
            "timestamp": self._parse_timestamp(last_message.get("timestamp")),
            "is_from_me": last_message.get("fromMe", False),
        }

    def _parse_timestamp(self, timestamp: Optional[int]) -> Optional[datetime]:
        """Parse timestamp from WhatsApp API."""
        if not timestamp:
            return None

        try:
            # WhatsApp timestamps are in seconds or milliseconds
            if timestamp > 10000000000:  # Likely milliseconds
                return datetime.fromtimestamp(timestamp / 1000)
            else:  # Likely seconds
                return datetime.fromtimestamp(timestamp)
        except Exception:
            return None
