"""
WinTestLab v7.0 - Desktop Integration Routes
Windows desktop specific endpoints
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from ..models.requests import NotificationRequest
from ..models.responses import StandardResponse, NotificationResponse
from ..dependencies import get_current_authenticated_user, get_desktop_service
from ...database.models import User
from ...services.desktop_service import DesktopService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/notification",
    response_model=StandardResponse,
    summary="Send Desktop Notification",
)
async def send_notification(
    notification_data: NotificationRequest,
    current_user: User = Depends(get_current_authenticated_user),
    desktop_service: DesktopService = Depends(get_desktop_service),
):
    """Send a Windows desktop notification"""
    try:
        success = await desktop_service.send_desktop_notification(
            title=notification_data.title,
            message=notification_data.message,
            icon=notification_data.icon,
            duration=notification_data.duration,
        )

        notification_response = NotificationResponse(
            sent=success,
            notification_id=None,  # Would generate ID if tracking notifications
        )

        return StandardResponse(success=True, data=notification_response.dict())

    except Exception as e:
        logger.error(f"Desktop notification error: {e}")
        raise HTTPException(
            status_code=500, detail="Failed to send desktop notification"
        )


@router.get(
    "/status", response_model=StandardResponse, summary="Desktop Service Status"
)
async def get_desktop_status(
    current_user: User = Depends(get_current_authenticated_user),
    desktop_service: DesktopService = Depends(get_desktop_service),
):
    """Get desktop service status"""
    try:
        status_info = desktop_service.get_service_status()
        return StandardResponse(success=True, data=status_info)
    except Exception as e:
        logger.error(f"Desktop status error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get desktop status")
