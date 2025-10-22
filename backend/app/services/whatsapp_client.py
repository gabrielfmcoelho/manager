"""WhatsApp API client."""

import logging
from typing import Optional

import httpx

from app.config import settings
from app.utils.exceptions import WhatsAppAPIException

logger = logging.getLogger(__name__)


class WhatsAppClient:
    """WhatsApp API client wrapper."""

    def __init__(self):
        self.base_url = settings.whatsapp_api_url
        self.username = settings.whatsapp_api_username
        self.password = settings.whatsapp_api_password
        self.timeout = 30.0

    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[dict] = None,
        files: Optional[dict] = None,
    ) -> dict:
        """Make HTTP request to WhatsApp API."""
        url = f"{self.base_url}{endpoint}"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    auth=(self.username, self.password),
                    json=data if data and not files else None,
                    files=files,
                    data=data if files else None,
                )

                response.raise_for_status()
                return response.json()

        except httpx.HTTPStatusError as e:
            logger.error(f"WhatsApp API error: {e.response.status_code} - {e.response.text}")
            raise WhatsAppAPIException(f"WhatsApp API error: {e.response.text}")
        except httpx.RequestError as e:
            logger.error(f"WhatsApp API request error: {str(e)}")
            raise WhatsAppAPIException(f"WhatsApp API request error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error calling WhatsApp API: {str(e)}")
            raise WhatsAppAPIException(f"Unexpected error: {str(e)}")

    async def login_qr(self) -> dict:
        """Generate QR code for login."""
        return await self._request("GET", "/app/login")

    async def login_with_code(self, phone: str) -> dict:
        """Login with pairing code."""
        return await self._request("GET", f"/app/login-with-code?phone={phone}")

    async def logout(self) -> dict:
        """Logout from WhatsApp."""
        return await self._request("GET", "/app/logout")

    async def reconnect(self) -> dict:
        """Reconnect to WhatsApp."""
        return await self._request("GET", "/app/reconnect")

    async def get_devices(self) -> dict:
        """Get list of connected devices."""
        return await self._request("GET", "/app/devices")

    async def get_chats(self, limit: int = 25, offset: int = 0) -> dict:
        """Get list of chats."""
        return await self._request("GET", f"/chats?limit={limit}&offset={offset}")

    async def get_chat_messages(
        self,
        chat_jid: str,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        """Get messages from a chat."""
        return await self._request(
            "GET",
            f"/chat/{chat_jid}/messages?limit={limit}&offset={offset}",
        )

    async def send_message(
        self,
        phone: str,
        message: str,
        reply_message_id: Optional[str] = None,
    ) -> dict:
        """Send text message."""
        data = {
            "phone": phone,
            "message": message,
        }
        if reply_message_id:
            data["reply_message_id"] = reply_message_id

        return await self._request("POST", "/send/message", data=data)

    async def send_image(
        self,
        phone: str,
        image_url: Optional[str] = None,
        caption: Optional[str] = None,
    ) -> dict:
        """Send image message."""
        data = {
            "phone": phone,
        }
        if image_url:
            data["image_url"] = image_url
        if caption:
            data["caption"] = caption

        return await self._request("POST", "/send/image", data=data)

    async def delete_message(self, message_id: str, phone: str) -> dict:
        """Delete message."""
        data = {"phone": phone}
        return await self._request("POST", f"/message/{message_id}/delete", data=data)

    async def react_message(self, message_id: str, phone: str, emoji: str) -> dict:
        """React to message."""
        data = {"phone": phone, "emoji": emoji}
        return await self._request("POST", f"/message/{message_id}/reaction", data=data)
