"""Message schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MediaInfo(BaseModel):
    """Media info schema."""

    url: Optional[str] = None
    filename: Optional[str] = None
    mime_type: Optional[str] = None
    file_size: Optional[int] = None
    thumbnail_url: Optional[str] = None


class MessageMetadata(BaseModel):
    """Message metadata schema."""

    quoted_message_id: Optional[str] = None
    quoted_content: Optional[str] = None
    mentions: Optional[list[str]] = None
    is_forwarded: bool = False
    is_view_once: bool = False


class Message(BaseModel):
    """Message schema."""

    id: str
    chat_jid: str
    sender_jid: str
    content: Optional[str] = None
    message_type: str
    timestamp: datetime
    is_from_me: bool
    status: str = "sent"
    media: Optional[MediaInfo] = None
    metadata: Optional[MessageMetadata] = None


class SendMessageRequest(BaseModel):
    """Send message request schema."""

    phone: str
    message: str
    reply_message_id: Optional[str] = None
    is_forwarded: bool = False


class SendMediaMessageRequest(BaseModel):
    """Send media message request schema."""

    phone: str
    caption: Optional[str] = None
    media_url: Optional[str] = None


class MessageFilter(BaseModel):
    """Message filter schema."""

    limit: int = 50
    offset: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    media_only: bool = False
    is_from_me: Optional[bool] = None
    search: Optional[str] = None


class ReactMessageRequest(BaseModel):
    """React message request schema."""

    phone: str
    emoji: str


class DeleteMessageRequest(BaseModel):
    """Delete message request schema."""

    phone: str
