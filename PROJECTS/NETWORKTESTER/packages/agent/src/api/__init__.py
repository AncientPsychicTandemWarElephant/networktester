"""API routes module for Agent."""

from .health import router as health_router
from .test import router as test_router
from .iperf3 import router as iperf3_router

__all__ = ["health_router", "test_router", "iperf3_router"]
