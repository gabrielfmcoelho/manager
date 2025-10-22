"""Template schemas."""

from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class TemplateCreate(BaseModel):
    """Template creation schema."""

    name: str = Field(..., min_length=1, max_length=255)
    content: str
    variables: Optional[List[str]] = None
    category: Optional[str] = None


class TemplateUpdate(BaseModel):
    """Template update schema."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    content: Optional[str] = None
    variables: Optional[List[str]] = None
    category: Optional[str] = None
    is_active: Optional[bool] = None


class TemplateResponse(BaseModel):
    """Template response schema."""

    id: UUID
    name: str
    content: str
    variables: Optional[List[str]] = None
    category: Optional[str] = None
    usage_count: int
    is_active: bool
    created_at: str
    updated_at: str

    class Config:
        """Pydantic config."""
        from_attributes = True


class TemplateFilter(BaseModel):
    """Template filter schema."""

    category: Optional[str] = None
    is_active: Optional[bool] = None
    search: Optional[str] = None
    limit: int = 25
    offset: int = 0
