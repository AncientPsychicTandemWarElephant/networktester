"""API routes package."""

from fastapi import APIRouter

from .health import router as health_router
from .production_test import router as production_test_router
from .load_test import router as load_test_router
from .interference import router as interference_router
from .devices import router as devices_router
from .config import router as config_router
from .system import router as system_router  # SOW-064: Interface mapping
from .usb import router as usb_router  # SOW-109: USB status
from .export import router as new_export_router  # SOW-109: New export API
from .cameras import router as cameras_router  # SOW-110: Camera discovery
from .camera_settings import router as camera_settings_router  # SOW-112: Camera settings
from .streams import router as streams_router  # SOW-110: Stream management
from .reports import router as reports_router  # SOW-107: Test reports
from .categories import router as categories_router  # SOW-107: Category testing
from ..routes.history import router as history_router
from ..routes.export import router as export_router  # Legacy export router
from ..routes.emergency_stop import router as emergency_stop_router


def create_api_router() -> APIRouter:
    """Create main API router with all routes.

    Returns:
        APIRouter: Main router with all sub-routes
    """
    api_router = APIRouter(prefix="/api/v1")

    api_router.include_router(health_router, tags=["health"])
    api_router.include_router(production_test_router, tags=["production-test"])
    api_router.include_router(load_test_router, tags=["load-test"])
    api_router.include_router(interference_router, tags=["interference"])
    api_router.include_router(devices_router, tags=["devices"])
    api_router.include_router(config_router, tags=["config"])
    api_router.include_router(system_router, tags=["system"])  # SOW-064: Interface mapping
    api_router.include_router(usb_router, tags=["usb"])  # SOW-109: USB status
    api_router.include_router(new_export_router, tags=["export-new"])  # SOW-109: New export API
    api_router.include_router(cameras_router, tags=["cameras"])  # SOW-110: Camera discovery
    api_router.include_router(camera_settings_router, tags=["camera-settings"])  # SOW-112: Camera settings
    api_router.include_router(streams_router, tags=["streams"])  # SOW-110: Stream management
    api_router.include_router(reports_router, tags=["reports"])  # SOW-107: Test reports
    api_router.include_router(categories_router, tags=["categories"])  # SOW-107: Category testing
    api_router.include_router(history_router, tags=["history"])
    api_router.include_router(export_router, tags=["export"])  # Legacy export
    api_router.include_router(emergency_stop_router, tags=["emergency-stop"])

    return api_router


__all__ = [
    "create_api_router",
    "health_router",
    "production_test_router",
    "load_test_router",
    "interference_router",
    "devices_router",
    "config_router",
    "system_router",  # SOW-064: Interface mapping
    "usb_router",  # SOW-109: USB status
    "new_export_router",  # SOW-109: New export API
    "cameras_router",  # SOW-110: Camera discovery
    "camera_settings_router",  # SOW-112: Camera settings
    "streams_router",  # SOW-110: Stream management
    "reports_router",  # SOW-107: Test reports
    "categories_router",  # SOW-107: Category testing
    "history_router",
    "export_router",  # Legacy export
    "emergency_stop_router",
]
