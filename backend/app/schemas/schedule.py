"""Schedule schemas."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class Recipient(BaseModel):
    """Recipient schema."""

    phone: str
    name: Optional[str] = None
    custom_fields: Optional[dict] = None


class RecurrencePattern(BaseModel):
    """Recurrence pattern schema."""

    freq: str = Field(..., description="daily, weekly, monthly")
    interval: int = Field(1, ge=1)
    until: Optional[datetime] = None
    count: Optional[int] = None


class ScheduleCreate(BaseModel):
    """Schedule creation schema."""

    message_template: str
    recipients: List[Recipient]
    schedule_type: str = Field(..., description="once or recurring")
    scheduled_at: datetime
    timezone: str = "UTC"
    recurrence_pattern: Optional[RecurrencePattern] = None


class ScheduleUpdate(BaseModel):
    """Schedule update schema."""

    message_template: Optional[str] = None
    recipients: Optional[List[Recipient]] = None
    scheduled_at: Optional[datetime] = None
    timezone: Optional[str] = None
    recurrence_pattern: Optional[RecurrencePattern] = None


class ScheduleResponse(BaseModel):
    """Schedule response schema."""

    id: UUID
    message_template: str
    recipients: List[Recipient]
    schedule_type: str
    scheduled_at: datetime
    timezone: str
    recurrence_pattern: Optional[RecurrencePattern] = None
    status: str
    sent_count: int
    failed_count: int
    total_recipients: int
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""
        from_attributes = True


class ScheduleFilter(BaseModel):
    """Schedule filter schema."""

    status: Optional[str] = None
    schedule_type: Optional[str] = None
    limit: int = 25
    offset: int = 0
