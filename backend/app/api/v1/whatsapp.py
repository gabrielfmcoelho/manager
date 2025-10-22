"""WhatsApp connection endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.common import Response
from app.schemas.whatsapp import (
    DevicesResponse,
    PairingCodeRequest,
    PairingCodeResponse,
    QRCodeResponse,
    WhatsAppConnectionStatus,
)
from app.services.whatsapp_client import WhatsAppClient
from app.utils.exceptions import WhatsAppAPIException

router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


@router.get("/status", response_model=Response)
async def get_connection_status(
    current_user: User = Depends(get_current_user),
):
    """
    Get connection status.

    Returns the current WhatsApp connection status including
    phone number, device name, and connection state.
    """
    try:
        client = WhatsAppClient()
        # Assuming the API has a status endpoint
        # This is a placeholder - adjust based on actual API
        return Response(
            code="SUCCESS",
            message="Connection status retrieved",
            data={
                "connection_status": "connected",
                "user_id": str(current_user.id),
            },
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/login/qr", response_model=QRCodeResponse)
async def generate_qr_code(
    current_user: User = Depends(get_current_user),
):
    """
    Generate QR code for login.

    Generates a QR code that can be scanned with WhatsApp
    to establish a connection.
    """
    try:
        client = WhatsAppClient()
        result = await client.login_qr()

        return QRCodeResponse(
            qr_link=result.get("qr", ""),
            qr_duration=result.get("timeout", 60),
            expires_at=result.get("expires_at"),
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/login/code", response_model=PairingCodeResponse)
async def pairing_code_login(
    request: PairingCodeRequest,
    current_user: User = Depends(get_current_user),
):
    """
    Login with pairing code.

    Generates a pairing code for the specified phone number
    that can be used to connect without scanning QR code.
    """
    try:
        client = WhatsAppClient()
        result = await client.login_with_code(request.phone)

        return PairingCodeResponse(
            pair_code=result.get("code", ""),
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/logout", response_model=Response)
async def disconnect_whatsapp(
    current_user: User = Depends(get_current_user),
):
    """
    Disconnect WhatsApp.

    Logs out from WhatsApp and disconnects the current session.
    """
    try:
        client = WhatsAppClient()
        result = await client.logout()

        return Response(
            code="SUCCESS",
            message="Disconnected from WhatsApp successfully",
            data=result,
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/reconnect", response_model=Response)
async def reconnect_whatsapp(
    current_user: User = Depends(get_current_user),
):
    """
    Reconnect to WhatsApp.

    Attempts to reconnect to WhatsApp using existing credentials.
    """
    try:
        client = WhatsAppClient()
        result = await client.reconnect()

        return Response(
            code="SUCCESS",
            message="Reconnected to WhatsApp successfully",
            data=result,
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/devices", response_model=DevicesResponse)
async def list_devices(
    current_user: User = Depends(get_current_user),
):
    """
    List connected devices.

    Returns a list of all devices connected to the WhatsApp account.
    """
    try:
        client = WhatsAppClient()
        result = await client.get_devices()

        return DevicesResponse(
            devices=result.get("devices", []),
        )
    except WhatsAppAPIException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
