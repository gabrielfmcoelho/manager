"""WhatsApp connection model."""

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship

from app.database.postgres import Base
from app.models.base import TimestampMixin, UUIDMixin


class WhatsAppConnection(Base, UUIDMixin, TimestampMixin):
    """WhatsApp connection model."""

    __tablename__ = "whatsapp_connections"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    phone_number = Column(String(20), nullable=True)
    device_name = Column(String(255), nullable=True)
    connection_status = Column(String(50), nullable=False, default="disconnected")
    qr_code_url = Column(Text, nullable=True)
    qr_generated_at = Column(DateTime, nullable=True)
    qr_expires_at = Column(DateTime, nullable=True)
    session_data = Column(JSON, nullable=True)
    last_connected_at = Column(DateTime, nullable=True)
    last_disconnected_at = Column(DateTime, nullable=True)
    disconnect_reason = Column(String(255), nullable=True)

    # Relationships
    user = relationship("User", back_populates="whatsapp_connection")

    def __repr__(self) -> str:
        """String representation."""
        return f"<WhatsAppConnection {self.phone_number} - {self.connection_status}>"
