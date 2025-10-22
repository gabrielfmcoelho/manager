"""Message service."""

import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database.mongodb import get_database
from app.schemas.message import Message, MessageFilter, SendMessageRequest
from app.services.whatsapp_client import WhatsAppClient
from app.utils.exceptions import NotFoundException, WhatsAppAPIException

logger = logging.getLogger(__name__)


class MessageService:
    """Message service for managing messages."""

    def __init__(self, user_id: UUID):
        self.user_id = str(user_id)
        self.whatsapp_client = WhatsAppClient()

    async def get_messages(
        self,
        chat_jid: str,
        filters: MessageFilter
    ) -> tuple[List[Message], int]:
        """Fetch messages from MongoDB with pagination."""
        db: AsyncIOMotorDatabase = await get_database()
        messages_collection = db.messages

        # Build query
        query = {
            "user_id": self.user_id,
            "chat_jid": chat_jid
        }

        # Apply filters
        if filters.start_time:
            query["timestamp"] = {"$gte": filters.start_time}

        if filters.end_time:
            if "timestamp" in query:
                query["timestamp"]["$lte"] = filters.end_time
            else:
                query["timestamp"] = {"$lte": filters.end_time}

        if filters.media_only:
            query["message_type"] = {"$in": ["image", "video", "audio", "document"]}

        if filters.is_from_me is not None:
            query["is_from_me"] = filters.is_from_me

        if filters.search:
            query["content"] = {"$regex": filters.search, "$options": "i"}

        # Get total count
        total = await messages_collection.count_documents(query)

        # Fetch messages with pagination
        cursor = messages_collection.find(query).sort(
            "timestamp", -1
        ).skip(filters.offset).limit(filters.limit)

        messages = []
        async for msg_doc in cursor:
            # Convert MongoDB document to Message
            message_data = {
                "id": msg_doc["message_id"],
                "chat_jid": msg_doc["chat_jid"],
                "sender_jid": msg_doc.get("sender_jid", ""),
                "content": msg_doc.get("content"),
                "message_type": msg_doc.get("message_type", "text"),
                "timestamp": msg_doc.get("timestamp", datetime.utcnow()),
                "is_from_me": msg_doc.get("is_from_me", False),
                "status": msg_doc.get("status", "sent"),
                "media": msg_doc.get("media"),
                "metadata": msg_doc.get("metadata"),
            }
            messages.append(Message(**message_data))

        return messages, total

    async def get_message_by_id(self, message_id: str) -> Message:
        """Get specific message by ID."""
        db: AsyncIOMotorDatabase = await get_database()
        messages_collection = db.messages

        msg_doc = await messages_collection.find_one({
            "user_id": self.user_id,
            "message_id": message_id
        })

        if not msg_doc:
            raise NotFoundException(f"Message {message_id} not found")

        # Convert MongoDB document to Message
        message_data = {
            "id": msg_doc["message_id"],
            "chat_jid": msg_doc["chat_jid"],
            "sender_jid": msg_doc.get("sender_jid", ""),
            "content": msg_doc.get("content"),
            "message_type": msg_doc.get("message_type", "text"),
            "timestamp": msg_doc.get("timestamp", datetime.utcnow()),
            "is_from_me": msg_doc.get("is_from_me", False),
            "status": msg_doc.get("status", "sent"),
            "media": msg_doc.get("media"),
            "metadata": msg_doc.get("metadata"),
        }

        return Message(**message_data)

    async def send_message(self, request: SendMessageRequest) -> Message:
        """Send message via WhatsApp API and store in MongoDB."""
        try:
            # Send message via WhatsApp API
            response = await self.whatsapp_client.send_message(
                phone=request.phone,
                message=request.message,
                reply_message_id=request.reply_message_id
            )

            if not response.get("success"):
                raise WhatsAppAPIException("Failed to send message via WhatsApp")

            message_data = response.get("data", {})
            message_id = message_data.get("message_id") or message_data.get("id")

            if not message_id:
                raise WhatsAppAPIException("No message ID returned from WhatsApp API")

            # Determine chat JID from phone
            chat_jid = self._phone_to_jid(request.phone)

            # Store message in MongoDB
            db: AsyncIOMotorDatabase = await get_database()
            messages_collection = db.messages

            message_doc = {
                "user_id": self.user_id,
                "message_id": message_id,
                "chat_jid": chat_jid,
                "sender_jid": message_data.get("from", chat_jid),
                "content": request.message,
                "message_type": "text",
                "timestamp": datetime.utcnow(),
                "is_from_me": True,
                "status": "sent",
                "media": None,
                "metadata": {
                    "quoted_message_id": request.reply_message_id,
                    "is_forwarded": request.is_forwarded,
                    "mentions": [],
                    "is_view_once": False,
                },
                "created_at": datetime.utcnow(),
            }

            await messages_collection.insert_one(message_doc)

            # Update chat's last message
            await self._update_chat_last_message(chat_jid, message_doc)

            # Return Message object
            return Message(
                id=message_id,
                chat_jid=chat_jid,
                sender_jid=message_doc["sender_jid"],
                content=request.message,
                message_type="text",
                timestamp=message_doc["timestamp"],
                is_from_me=True,
                status="sent",
                media=None,
                metadata=message_doc["metadata"],
            )

        except WhatsAppAPIException:
            raise
        except Exception as e:
            logger.error(f"Error sending message: {str(e)}")
            raise WhatsAppAPIException(f"Error sending message: {str(e)}")

    async def sync_messages_from_whatsapp(
        self,
        chat_jid: str,
        limit: int = 100
    ) -> int:
        """Sync messages from WhatsApp API to MongoDB."""
        try:
            # Fetch messages from WhatsApp API
            response = await self.whatsapp_client.get_chat_messages(
                chat_jid=chat_jid,
                limit=limit,
                offset=0
            )

            if not response.get("success"):
                raise WhatsAppAPIException("Failed to fetch messages from WhatsApp")

            messages_data = response.get("data", {}).get("messages", [])
            db: AsyncIOMotorDatabase = await get_database()
            messages_collection = db.messages

            synced_count = 0
            for msg in messages_data:
                message_id = msg.get("id")
                if not message_id:
                    continue

                # Prepare message document
                message_doc = {
                    "user_id": self.user_id,
                    "message_id": message_id,
                    "chat_jid": chat_jid,
                    "sender_jid": msg.get("from", ""),
                    "content": self._extract_message_content(msg),
                    "message_type": self._determine_message_type(msg),
                    "timestamp": self._parse_timestamp(msg.get("timestamp")),
                    "is_from_me": msg.get("fromMe", False),
                    "status": self._map_message_status(msg.get("status")),
                    "media": self._extract_media_info(msg),
                    "metadata": {
                        "quoted_message_id": msg.get("quotedMessageId"),
                        "quoted_content": msg.get("quotedContent"),
                        "mentions": msg.get("mentions", []),
                        "is_forwarded": msg.get("isForwarded", False),
                        "is_view_once": msg.get("isViewOnce", False),
                    },
                    "updated_at": datetime.utcnow(),
                }

                # Upsert message
                result = await messages_collection.update_one(
                    {"user_id": self.user_id, "message_id": message_id},
                    {
                        "$set": message_doc,
                        "$setOnInsert": {"created_at": datetime.utcnow()}
                    },
                    upsert=True
                )

                if result.upserted_id or result.modified_count > 0:
                    synced_count += 1

            logger.info(f"Synced {synced_count} messages for chat {chat_jid}")
            return synced_count

        except WhatsAppAPIException:
            raise
        except Exception as e:
            logger.error(f"Error syncing messages: {str(e)}")
            raise WhatsAppAPIException(f"Error syncing messages: {str(e)}")

    async def delete_message(self, message_id: str, phone: str) -> bool:
        """Delete message via WhatsApp API and update in MongoDB."""
        try:
            # Delete message via WhatsApp API
            response = await self.whatsapp_client.delete_message(
                message_id=message_id,
                phone=phone
            )

            if not response.get("success"):
                raise WhatsAppAPIException("Failed to delete message via WhatsApp")

            # Update message status in MongoDB
            db: AsyncIOMotorDatabase = await get_database()
            messages_collection = db.messages

            result = await messages_collection.update_one(
                {"user_id": self.user_id, "message_id": message_id},
                {
                    "$set": {
                        "status": "deleted",
                        "content": None,
                        "updated_at": datetime.utcnow()
                    }
                }
            )

            if result.matched_count == 0:
                raise NotFoundException(f"Message {message_id} not found")

            return True

        except WhatsAppAPIException:
            raise
        except Exception as e:
            logger.error(f"Error deleting message: {str(e)}")
            raise WhatsAppAPIException(f"Error deleting message: {str(e)}")

    async def search_messages(
        self,
        search_query: str,
        chat_jid: Optional[str] = None,
        limit: int = 50
    ) -> List[Message]:
        """Search messages by content."""
        filters = MessageFilter(
            search=search_query,
            limit=limit,
            offset=0
        )

        if chat_jid:
            messages, _ = await self.get_messages(chat_jid, filters)
        else:
            # Search across all chats
            db: AsyncIOMotorDatabase = await get_database()
            messages_collection = db.messages

            query = {
                "user_id": self.user_id,
                "content": {"$regex": search_query, "$options": "i"}
            }

            cursor = messages_collection.find(query).sort(
                "timestamp", -1
            ).limit(limit)

            messages = []
            async for msg_doc in cursor:
                message_data = {
                    "id": msg_doc["message_id"],
                    "chat_jid": msg_doc["chat_jid"],
                    "sender_jid": msg_doc.get("sender_jid", ""),
                    "content": msg_doc.get("content"),
                    "message_type": msg_doc.get("message_type", "text"),
                    "timestamp": msg_doc.get("timestamp", datetime.utcnow()),
                    "is_from_me": msg_doc.get("is_from_me", False),
                    "status": msg_doc.get("status", "sent"),
                    "media": msg_doc.get("media"),
                    "metadata": msg_doc.get("metadata"),
                }
                messages.append(Message(**message_data))

        return messages

    async def _update_chat_last_message(self, chat_jid: str, message_doc: dict) -> None:
        """Update chat's last message information."""
        db: AsyncIOMotorDatabase = await get_database()
        chats_collection = db.chats

        await chats_collection.update_one(
            {"user_id": self.user_id, "chat_jid": chat_jid},
            {
                "$set": {
                    "last_message": {
                        "id": message_doc["message_id"],
                        "content": message_doc["content"],
                        "timestamp": message_doc["timestamp"],
                        "is_from_me": message_doc["is_from_me"],
                    },
                    "last_message_time": message_doc["timestamp"],
                    "updated_at": datetime.utcnow(),
                }
            }
        )

    def _phone_to_jid(self, phone: str) -> str:
        """Convert phone number to WhatsApp JID."""
        # Remove any non-digit characters
        clean_phone = "".join(filter(str.isdigit, phone))
        return f"{clean_phone}@s.whatsapp.net"

    def _extract_message_content(self, msg: dict) -> Optional[str]:
        """Extract message content from WhatsApp API response."""
        return msg.get("message") or msg.get("body") or msg.get("text")

    def _determine_message_type(self, msg: dict) -> str:
        """Determine message type from WhatsApp API response."""
        if msg.get("hasMedia"):
            media_type = msg.get("mediaType", "").lower()
            if media_type in ["image", "video", "audio", "document"]:
                return media_type
            return "media"
        return "text"

    def _extract_media_info(self, msg: dict) -> Optional[dict]:
        """Extract media information from message."""
        if not msg.get("hasMedia"):
            return None

        return {
            "url": msg.get("mediaUrl"),
            "filename": msg.get("filename"),
            "mime_type": msg.get("mimeType"),
            "file_size": msg.get("fileSize"),
            "thumbnail_url": msg.get("thumbnailUrl"),
        }

    def _map_message_status(self, status: Optional[str]) -> str:
        """Map WhatsApp message status to internal status."""
        status_map = {
            "PENDING": "pending",
            "SERVER_ACK": "sent",
            "DELIVERY_ACK": "delivered",
            "READ": "read",
            "PLAYED": "played",
            "ERROR": "error",
            "DELETED": "deleted",
        }
        return status_map.get(status, "sent")

    def _parse_timestamp(self, timestamp: Optional[int]) -> datetime:
        """Parse timestamp from WhatsApp API."""
        if not timestamp:
            return datetime.utcnow()

        try:
            # WhatsApp timestamps are in seconds or milliseconds
            if timestamp > 10000000000:  # Likely milliseconds
                return datetime.fromtimestamp(timestamp / 1000)
            else:  # Likely seconds
                return datetime.fromtimestamp(timestamp)
        except Exception:
            return datetime.utcnow()
