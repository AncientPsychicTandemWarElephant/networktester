"""API routes package."""

from fastapi import APIRouter

from .health import router as health_router
from .production_test import router as production_test_router
from .load_test import router as load_test_router
from .interference import router as interference_router
from .devices import router as devices_router
from .config import router as config_router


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

    return api_router


__all__ = [
    "create_api_router",
    "health_router",
    "production_test_router",
    "load_test_router",
    "interference_router",
    "devices_router",
    "config_router",
]
