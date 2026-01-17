"""
API module for WinTestLab v7 Backend.
Contains all REST API endpoints and routers.
"""

from .health import router as health_router
from .tests import router as tests_router
from .auth import router as auth_router

__all__ = [
    "health_router",
    "tests_router", 
    "auth_router"
]