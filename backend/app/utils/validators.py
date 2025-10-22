"""Custom validators."""

import re
from typing import Optional


def validate_phone_number(phone: str) -> bool:
    """Validate phone number format."""
    # Basic validation for WhatsApp phone format
    # Format: digits@s.whatsapp.net or digits@g.us (for groups)
    pattern = r'^\d+@(s\.whatsapp\.net|g\.us)$'
    return bool(re.match(pattern, phone))


def format_phone_number(phone: str) -> str:
    """Format phone number to WhatsApp format."""
    # Remove all non-digit characters
    digits = re.sub(r'\D', '', phone)

    # Add WhatsApp suffix if not present
    if '@' not in phone:
        return f"{digits}@s.whatsapp.net"

    return phone


def validate_email(email: str) -> bool:
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_password(password: str) -> tuple[bool, Optional[str]]:
    """
    Validate password strength.

    Returns:
        tuple: (is_valid, error_message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"

    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"

    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"

    if not re.search(r'\d', password):
        return False, "Password must contain at least one digit"

    return True, None


def mask_phone_number(phone: str) -> str:
    """Mask middle digits of phone number for privacy."""
    if '@' in phone:
        number, suffix = phone.split('@')
        if len(number) > 6:
            masked = number[:3] + '*' * (len(number) - 6) + number[-3:]
            return f"{masked}@{suffix}"
    return phone


def validate_username(username: str) -> tuple[bool, Optional[str]]:
    """
    Validate username format.

    Returns:
        tuple: (is_valid, error_message)
    """
    if len(username) < 3:
        return False, "Username must be at least 3 characters long"

    if len(username) > 50:
        return False, "Username must be at most 50 characters long"

    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        return False, "Username can only contain letters, numbers, hyphens, and underscores"

    return True, None
