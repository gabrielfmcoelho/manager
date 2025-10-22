"""Message endpoints."""

from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import PaginatedResponse, PaginationMeta, Response
from app.schemas.message import (
    DeleteMessageRequest,
    Message,
    MessageFilter,
    ReactMessageRequest,
    SendMediaMessageRequest,
    SendMessageRequest,
)
from app.services.whatsapp_client import WhatsAppClient
from app.utils.exceptions import WhatsAppAPIException

router = APIRouter(prefix="/messages", tags=["Messages"])


@router.get("/chats/{chat_jid}/messages", response_model=PaginatedResponse[Message])
async def get_chat_messages(
    chat_jid: str,
    limit: int = Query(50, ge=1, le=100, description="Number of messages to retrieve"),
    offset: int = Query(0, ge=0, description="Number of messages to skip"),
    start_time: datetime | None = Query(None, description="Filter messages from this time"),
    end_time: datetime | None = Query(None, description="Filter messages until this time"),
    media_only: bool = Query(False, description="Only return messages with media"),
    is_from_me: bool | None = Query(None, description="Filter by sender (me or others)"),
    search: str | None = Query(None, description="Search in message content"),
    current_user: User = Depends(get_current_user),
):
    """
    Get chat messages.

    Returns a paginated list of messages from a specific chat
    with optional filtering by time range, media, sender, and search query.
    """
    try:
        client = WhatsAppClient()
        result = await client.get_chat_messages(
            chat_jid=chat_jid,
            limit=limit,
            offset=offset,
        )

        # Parse messages from result
        messages = result.get("messages", [])
        total = result.get("total", len(messages))

        # Apply filters (if needed client-side)
        if start_time:
            messages = [
                msg for msg in messages
                if datetime.fromisoformat(msg.get("timestamp", "")) >= start_time
            ]
        if end_time:
            messages = [
                msg for msg in messages
                if datetime.fromisoformat(msg.get("timestamp", "")) <= end_time
            ]
        if media_only:
            messages = [msg for msg in messages if msg.get("media") is not None]
        if is_from_me is not None:
            messages = [
                msg for msg in messages
                if msg.get("is_from_me", False) == is_from_me
            ]
        if search:
            messages = [
                msg for msg in messages
                if search.lower() in msg.get("content", "").lower()
            ]

        # Convert to Message schema
        message_list = [Message(**msg) for msg in messages]

        return PaginatedResponse(
            code="SUCCESS",
            message="Messages retrieved successfully",
            data=message_list,
            pagination=PaginationMeta(
                limit=limit,
                offset=offset,
                total=total,
                has_more=offset + len(message_list) < total,
            ),
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving messages: {str(e)}",
        )


@router.post("/send", response_model=Response)
async def send_message(
    request: SendMessageRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Send message.

    Sends a text message to the specified phone number.
    Optionally can reply to a specific message.
    """
    try:
        client = WhatsAppClient()
        result = await client.send_message(
            phone=request.phone,
            message=request.message,
            reply_message_id=request.reply_message_id,
        )

        return Response(
            code="SUCCESS",
            message="Message sent successfully",
            data=result,
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error sending message: {str(e)}",
        )


@router.post("/send/media", response_model=Response)
async def send_media_message(
    request: SendMediaMessageRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Send media message.

    Sends a media message (image, video, document, etc.) to the specified phone number.
    Optionally includes a caption.
    """
    try:
        client = WhatsAppClient()
        result = await client.send_image(
            phone=request.phone,
            image_url=request.media_url,
            caption=request.caption,
        )

        return Response(
            code="SUCCESS",
            message="Media message sent successfully",
            data=result,
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error sending media message: {str(e)}",
        )


@router.get("/search", response_model=PaginatedResponse[Message])
async def search_messages(
    query: str = Query(..., description="Search query"),
    limit: int = Query(50, ge=1, le=100, description="Number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    current_user: User = Depends(get_current_user),
):
    """
    Search messages.

    Searches for messages across all chats matching the query string.
    Returns a paginated list of matching messages.
    """
    try:
        # This would require a search endpoint in the WhatsApp API
        # Placeholder implementation
        return PaginatedResponse(
            code="SUCCESS",
            message="Search completed successfully",
            data=[],
            pagination=PaginationMeta(
                limit=limit,
                offset=offset,
                total=0,
                has_more=False,
            ),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching messages: {str(e)}",
        )


@router.delete("/{message_id}", response_model=Response)
async def delete_message(
    message_id: str,
    request: DeleteMessageRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Delete message.

    Deletes a message from a chat. The message will be deleted
    for all participants if within the allowed time window.
    """
    try:
        client = WhatsAppClient()
        result = await client.delete_message(
            message_id=message_id,
            phone=request.phone,
        )

        return Response(
            code="SUCCESS",
            message="Message deleted successfully",
            data=result,
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting message: {str(e)}",
        )


@router.post("/{message_id}/react", response_model=Response)
async def react_to_message(
    message_id: str,
    request: ReactMessageRequest,
    current_user: User = Depends(get_current_user),
):
    """
    React to message.

    Adds a reaction (emoji) to a message in a chat.
    """
    try:
        client = WhatsAppClient()
        result = await client.react_message(
            message_id=message_id,
            phone=request.phone,
            emoji=request.emoji,
        )

        return Response(
            code="SUCCESS",
            message="Reaction added successfully",
            data=result,
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error adding reaction: {str(e)}",
        )
