"""
WinTestLab v7.0 - System Routes
System management endpoints
"""

import logging
import os
import platform
import sys
from fastapi import APIRouter, Depends, HTTPException
from ..models.responses import StandardResponse, SystemInfo
from ..dependencies import get_current_authenticated_user, get_desktop_service
from ...database.models import User
from ...services.desktop_service import DesktopService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/info", response_model=StandardResponse, summary="System Information")
async def get_system_info(
    current_user: User = Depends(get_current_authenticated_user),
    desktop_service: DesktopService = Depends(get_desktop_service),
):
    """Get Windows system information"""
    try:
        system_info = SystemInfo(
            os=platform.system(),
            version=platform.version(),
            architecture=platform.architecture()[0],
            python_version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            app_version="7.0.0",
            install_path=os.path.dirname(os.path.abspath(__file__)),
            data_path=desktop_service.app_data_dir,
            browsers=[],  # Would be populated with detected browsers
        )

        return StandardResponse(success=True, data=system_info.dict())
    except Exception as e:
        logger.error(f"System info error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system information")


@router.get("/logs", response_model=StandardResponse, summary="System Logs")
async def get_system_logs(current_user: User = Depends(get_current_authenticated_user)):
    """Get system logs - placeholder implementation"""
    return StandardResponse(
        success=True,
        data={"message": "System logs endpoint - implementation in progress"},
    )
