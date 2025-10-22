"""API v1 routers."""

from fastapi import APIRouter

from app.api.v1 import auth, chats, messages, schedules, templates, whatsapp

# Create main API router
api_router = APIRouter()

# Include all routers
api_router.include_router(auth.router)
api_router.include_router(whatsapp.router)
api_router.include_router(chats.router)
api_router.include_router(messages.router)
api_router.include_router(schedules.router)
api_router.include_router(templates.router)

__all__ = ["api_router"]
