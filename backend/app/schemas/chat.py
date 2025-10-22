"""Chat schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class LastMessage(BaseModel):
    """Last message schema."""

    id: Optional[str] = None
    content: Optional[str] = None
    timestamp: Optional[datetime] = None
    is_from_me: bool = False


class Chat(BaseModel):
    """Chat schema."""

    chat_jid: str
    name: str
    chat_type: str
    last_message: Optional[LastMessage] = None
    last_message_time: Optional[datetime] = None
    unread_count: int = 0
    is_pinned: bool = False
    is_archived: bool = False
    is_muted: bool = False


class ChatDetails(Chat):
    """Chat details schema."""

    metadata: Optional[dict] = None
    created_at: datetime
    updated_at: datetime


class PinChatRequest(BaseModel):
    """Pin chat request schema."""

    pinned: bool


class ArchiveChatRequest(BaseModel):
    """Archive chat request schema."""

    archived: bool


class ChatFilter(BaseModel):
    """Chat filter schema."""

    search: Optional[str] = None
    is_pinned: Optional[bool] = None
    is_archived: Optional[bool] = None
    limit: int = 25
    offset: int = 0
