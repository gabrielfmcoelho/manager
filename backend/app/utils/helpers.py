"""Helper utility functions."""

from datetime import datetime
from typing import Any, Dict
from uuid import UUID


def format_datetime(dt: datetime) -> str:
    """Format datetime to ISO format."""
    return dt.isoformat() if dt else None


def uuid_to_str(uuid_obj: UUID) -> str:
    """Convert UUID to string."""
    return str(uuid_obj) if uuid_obj else None


def clean_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Remove None values from dictionary."""
    return {k: v for k, v in data.items() if v is not None}


def paginate_query(query, page: int = 1, page_size: int = 25) -> dict:
    """Add pagination metadata to query result."""
    offset = (page - 1) * page_size
    return {
        "offset": offset,
        "limit": page_size,
        "page": page,
        "page_size": page_size,
    }
