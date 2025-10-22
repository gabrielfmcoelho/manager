"""User model."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.orm import relationship

from app.database.postgres import Base
from app.models.base import TimestampMixin, UUIDMixin


class User(Base, UUIDMixin, TimestampMixin):
    """User model."""

    __tablename__ = "users"

    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(String(50), nullable=False, default="USER")
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    email_verified_at = Column(DateTime, nullable=True)
    last_login_at = Column(DateTime, nullable=True)

    # Relationships
    whatsapp_connection = relationship(
        "WhatsAppConnection",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    scheduled_messages = relationship(
        "ScheduledMessage",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    templates = relationship(
        "MessageTemplate",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    contact_groups = relationship(
        "ContactGroup",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<User {self.username} ({self.email})>"
