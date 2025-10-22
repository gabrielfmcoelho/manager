"""Message template model."""

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship

from app.database.postgres import Base
from app.models.base import TimestampMixin, UUIDMixin


class MessageTemplate(Base, UUIDMixin, TimestampMixin):
    """Message template model."""

    __tablename__ = "message_templates"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    variables = Column(JSON, nullable=True)  # ["name", "company", "date"]
    category = Column(String(100), nullable=True)
    usage_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    user = relationship("User", back_populates="templates")

    def __repr__(self) -> str:
        """String representation."""
        return f"<MessageTemplate {self.name}>"
