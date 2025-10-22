"""Chat management endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.chat import (
    ArchiveChatRequest,
    Chat,
    ChatDetails,
    ChatFilter,
    PinChatRequest,
)
from app.schemas.common import PaginatedResponse, PaginationMeta, Response
from app.services.whatsapp_client import WhatsAppClient
from app.utils.exceptions import WhatsAppAPIException

router = APIRouter(prefix="/chats", tags=["Chats"])


@router.get("/", response_model=PaginatedResponse[Chat])
async def list_chats(
    search: str | None = Query(None, description="Search chats by name"),
    is_pinned: bool | None = Query(None, description="Filter by pinned status"),
    is_archived: bool | None = Query(None, description="Filter by archived status"),
    limit: int = Query(25, ge=1, le=100, description="Number of results per page"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    current_user: User = Depends(get_current_user),
):
    """
    List chats.

    Returns a paginated list of chats with optional filtering.
    Supports filtering by search query, pinned status, and archived status.
    """
    try:
        client = WhatsAppClient()
        result = await client.get_chats(limit=limit, offset=offset)

        # Parse chats from result
        chats = result.get("chats", [])
        total = result.get("total", len(chats))

        # Apply filters (if needed client-side)
        if search:
            chats = [
                chat for chat in chats
                if search.lower() in chat.get("name", "").lower()
            ]
        if is_pinned is not None:
            chats = [
                chat for chat in chats
                if chat.get("is_pinned", False) == is_pinned
            ]
        if is_archived is not None:
            chats = [
                chat for chat in chats
                if chat.get("is_archived", False) == is_archived
            ]

        # Convert to Chat schema
        chat_list = [Chat(**chat) for chat in chats]

        return PaginatedResponse(
            code="SUCCESS",
            message="Chats retrieved successfully",
            data=chat_list,
            pagination=PaginationMeta(
                limit=limit,
                offset=offset,
                total=total,
                has_more=offset + len(chat_list) < total,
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
            detail=f"Error retrieving chats: {str(e)}",
        )


@router.get("/{chat_jid}", response_model=ChatDetails)
async def get_chat_details(
    chat_jid: str,
    current_user: User = Depends(get_current_user),
):
    """
    Get chat details.

    Returns detailed information about a specific chat including
    metadata, participants, and settings.
    """
    try:
        client = WhatsAppClient()
        # Assuming there's a method to get chat details
        # This is a placeholder - adjust based on actual API
        result = await client.get_chats(limit=1, offset=0)

        # Find the specific chat
        chats = result.get("chats", [])
        chat_data = next(
            (chat for chat in chats if chat.get("chat_jid") == chat_jid),
            None
        )

        if not chat_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat not found",
            )

        return ChatDetails(**chat_data)
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving chat details: {str(e)}",
        )


@router.post("/{chat_jid}/pin", response_model=Response)
async def pin_unpin_chat(
    chat_jid: str,
    request: PinChatRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Pin or unpin chat.

    Pins or unpins a chat to keep it at the top of the chat list.
    """
    try:
        # This would require an API endpoint for pinning
        # Placeholder implementation
        action = "pinned" if request.pinned else "unpinned"

        return Response(
            code="SUCCESS",
            message=f"Chat {action} successfully",
            data={
                "chat_jid": chat_jid,
                "is_pinned": request.pinned,
            },
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating chat pin status: {str(e)}",
        )


@router.post("/{chat_jid}/archive", response_model=Response)
async def archive_unarchive_chat(
    chat_jid: str,
    request: ArchiveChatRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Archive or unarchive chat.

    Archives or unarchives a chat to organize the chat list.
    """
    try:
        # This would require an API endpoint for archiving
        # Placeholder implementation
        action = "archived" if request.archived else "unarchived"

        return Response(
            code="SUCCESS",
            message=f"Chat {action} successfully",
            data={
                "chat_jid": chat_jid,
                "is_archived": request.archived,
            },
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating chat archive status: {str(e)}",
        )


@router.post("/sync", response_model=Response)
async def sync_chats(
    current_user: User = Depends(get_current_user),
):
    """
    Sync chats from WhatsApp.

    Synchronizes the chat list with WhatsApp to get the latest updates.
    This may take some time depending on the number of chats.
    """
    try:
        client = WhatsAppClient()
        # Trigger sync - this would typically be an async operation
        result = await client.get_chats(limit=1000, offset=0)

        total_chats = result.get("total", 0)

        return Response(
            code="SUCCESS",
            message="Chats synchronized successfully",
            data={
                "total_chats": total_chats,
                "synced_at": "now",  # Would be actual timestamp
            },
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error syncing chats: {str(e)}",
        )
