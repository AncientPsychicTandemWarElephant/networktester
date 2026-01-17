"""API routes module for Agent."""

from .health import router as health_router
from .test import router as test_router
from .iperf3 import router as iperf3_router
from .video import router as video_router
from .system import router as system_router
from .rs485 import router as rs485_router
from .lidar import router as lidar_router

__all__ = [
    "health_router",
    "test_router",
    "iperf3_router",
    "video_router",
    "system_router",
    "rs485_router",
    "lidar_router",
]
