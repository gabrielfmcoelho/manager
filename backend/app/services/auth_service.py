"""Authentication service."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.utils.exceptions import ConflictException, NotFoundException, UnauthorizedException
from app.utils.security import hash_password, verify_password
from app.utils.validators import validate_password, validate_username


class AuthService:
    """Authentication service."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def register_user(self, user_data: UserCreate) -> User:
        """Register a new user."""
        # Validate username
        is_valid, error = validate_username(user_data.username)
        if not is_valid:
            raise ConflictException(error)

        # Validate password
        is_valid, error = validate_password(user_data.password)
        if not is_valid:
            raise ConflictException(error)

        # Check if email already exists
        existing_user = await self.get_user_by_email(user_data.email)
        if existing_user:
            raise ConflictException("Email already registered")

        # Check if username already exists
        existing_user = await self.get_user_by_username(user_data.username)
        if existing_user:
            raise ConflictException("Username already taken")

        # Create user
        user = User(
            email=user_data.email,
            username=user_data.username,
            password_hash=hash_password(user_data.password),
            full_name=user_data.full_name,
            role="USER",
        )

        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def authenticate_user(self, email: str, password: str) -> User:
        """Authenticate user with email and password."""
        user = await self.get_user_by_email(email)

        if not user:
            raise UnauthorizedException("Invalid email or password")

        if not verify_password(password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")

        if not user.is_active:
            raise UnauthorizedException("User account is inactive")

        # Update last login
        user.last_login_at = datetime.utcnow()
        await self.db.commit()

        return user

    async def get_user_by_id(self, user_id: UUID) -> Optional[User]:
        """Get user by ID."""
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        result = await self.db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def update_user(self, user_id: UUID, user_data: UserUpdate) -> User:
        """Update user profile."""
        user = await self.get_user_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")

        # Update fields
        if user_data.full_name is not None:
            user.full_name = user_data.full_name
        if user_data.email is not None:
            # Check if email already exists
            existing_user = await self.get_user_by_email(user_data.email)
            if existing_user and existing_user.id != user_id:
                raise ConflictException("Email already in use")
            user.email = user_data.email
        if user_data.username is not None:
            # Validate username
            is_valid, error = validate_username(user_data.username)
            if not is_valid:
                raise ConflictException(error)
            # Check if username already exists
            existing_user = await self.get_user_by_username(user_data.username)
            if existing_user and existing_user.id != user_id:
                raise ConflictException("Username already taken")
            user.username = user_data.username

        await self.db.commit()
        await self.db.refresh(user)

        return user

    async def change_password(self, user_id: UUID, old_password: str, new_password: str) -> None:
        """Change user password."""
        user = await self.get_user_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")

        # Verify old password
        if not verify_password(old_password, user.password_hash):
            raise UnauthorizedException("Invalid password")

        # Validate new password
        is_valid, error = validate_password(new_password)
        if not is_valid:
            raise ConflictException(error)

        # Update password
        user.password_hash = hash_password(new_password)
        await self.db.commit()
