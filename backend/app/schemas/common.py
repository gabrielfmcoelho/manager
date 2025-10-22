"""Common schemas."""

from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Response(BaseModel):
    """Generic API response."""

    code: str = "SUCCESS"
    message: str
    data: Optional[dict] = None


class PaginationMeta(BaseModel):
    """Pagination metadata."""

    limit: int
    offset: int
    total: int
    has_more: bool


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response."""

    code: str = "SUCCESS"
    message: str
    data: List[T]
    pagination: PaginationMeta


class ErrorResponse(BaseModel):
    """Error response."""

    code: str
    message: str
    details: Optional[dict] = None
