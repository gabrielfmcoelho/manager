"""Contact group model."""

from sqlalchemy import ARRAY, Column, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import relationship

from app.database.postgres import Base
from app.models.base import TimestampMixin, UUIDMixin


class ContactGroup(Base, UUIDMixin, TimestampMixin):
    """Contact group model."""

    __tablename__ = "contact_groups"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    contacts = Column(JSON, nullable=False)  # [{"phone": "xxx", "name": "yyy", "custom_fields": {}}]
    contact_count = Column(Integer, default=0)
    tags = Column(ARRAY(String(255)), nullable=True)

    # Relationships
    user = relationship("User", back_populates="contact_groups")

    def __repr__(self) -> str:
        """String representation."""
        return f"<ContactGroup {self.name} ({self.contact_count} contacts)>"
