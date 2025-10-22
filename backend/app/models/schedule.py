"""Scheduled message model."""

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship

from app.database.postgres import Base
from app.models.base import TimestampMixin, UUIDMixin


class ScheduledMessage(Base, UUIDMixin, TimestampMixin):
    """Scheduled message model."""

    __tablename__ = "scheduled_messages"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    message_template = Column(Text, nullable=False)
    recipients = Column(JSON, nullable=False)  # [{"phone": "xxx", "name": "yyy"}]
    schedule_type = Column(String(50), nullable=False)  # 'once', 'recurring'
    scheduled_at = Column(DateTime, nullable=False)
    timezone = Column(String(50), default="UTC")
    recurrence_pattern = Column(JSON, nullable=True)  # {"freq": "daily", "interval": 1}
    status = Column(String(50), nullable=False, default="pending")
    sent_count = Column(Integer, default=0)
    failed_count = Column(Integer, default=0)
    total_recipients = Column(Integer, nullable=True)
    sent_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

    # Relationships
    user = relationship("User", back_populates="scheduled_messages")

    def __repr__(self) -> str:
        """String representation."""
        return f"<ScheduledMessage {self.id} - {self.status}>"
