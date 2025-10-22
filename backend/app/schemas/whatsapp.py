"""WhatsApp schemas."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class WhatsAppConnectionStatus(BaseModel):
    """WhatsApp connection status schema."""

    connection_status: str
    phone_number: Optional[str] = None
    device_name: Optional[str] = None
    last_connected_at: Optional[datetime] = None
    qr_code_url: Optional[str] = None
    qr_expires_at: Optional[datetime] = None


class QRCodeResponse(BaseModel):
    """QR code response schema."""

    qr_link: str
    qr_duration: int
    expires_at: datetime


class PairingCodeRequest(BaseModel):
    """Pairing code request schema."""

    phone: str


class PairingCodeResponse(BaseModel):
    """Pairing code response schema."""

    pair_code: str


class DeviceInfo(BaseModel):
    """Device info schema."""

    name: str
    device: str


class DevicesResponse(BaseModel):
    """Devices response schema."""

    devices: list[DeviceInfo]
