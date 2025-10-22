"""Authentication schemas."""

from typing import Optional

from pydantic import BaseModel

from app.schemas.user import UserResponse


class Token(BaseModel):
    """Token response schema."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class TokenPayload(BaseModel):
    """Token payload schema."""

    sub: str  # user_id
    exp: int
    type: str  # 'access' or 'refresh'


class RefreshTokenRequest(BaseModel):
    """Refresh token request schema."""

    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    """Forgot password request schema."""

    email: str


class ResetPasswordRequest(BaseModel):
    """Reset password request schema."""

    token: str
    new_password: str
