#!/usr/bin/env python3
"""NetworkTester Agent REST API Service.

Main entry point for the Agent API running on Agent Pi (10.42.0.51).
Manages iperf3 tests and provides metrics to the Kiosk controller.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import health_router, test_router, iperf3_router, video_router, system_router, rs485_router, lidar_router
from .middleware import setup_rate_limiting, setup_error_handlers
from .services import get_iperf3_service, get_video_validator, get_rs485_responder, get_lidar_validator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager.

    Handles startup and shutdown events.
    """
    # Startup
    logger.info("Starting NetworkTester Agent API...")

    # Verify iperf3 is installed
    iperf3_service = get_iperf3_service()
    if not iperf3_service.is_iperf3_installed():
        logger.warning("iperf3 not installed - some features will be unavailable")
    else:
        logger.info("iperf3 detected and available")

    # Verify FFmpeg is installed (SOW-040: Video validation)
    video_validator = get_video_validator()
    if not video_validator.is_ffmpeg_installed():
        logger.warning("FFmpeg not installed - video validation will be unavailable")
    else:
        logger.info("FFmpeg detected and available for video validation")

    # SOW-044: RS485 responder is always available (pure Python, no dependencies)
    logger.info("RS485 responder service available")

    # SOW-045: Lidar validator is always available (pure Python, no dependencies)
    logger.info("Lidar validator service available")

    yield

    # Shutdown
    logger.info("Shutting down NetworkTester Agent API...")

    # Stop all iperf3 servers
    iperf3_service = get_iperf3_service()
    stopped = iperf3_service.stop_all_servers()
    if stopped > 0:
        logger.info(f"Stopped {stopped} iperf3 servers on shutdown")

    # Stop all video receivers (SOW-040)
    video_validator = get_video_validator()
    stopped = video_validator.stop_all_receivers()
    if stopped > 0:
        logger.info(f"Stopped {stopped} video receivers on shutdown")

    # Stop all RS485 responders (SOW-044)
    rs485_responder = get_rs485_responder()
    stopped = rs485_responder.stop_all_responders()
    if stopped > 0:
        logger.info(f"Stopped {stopped} RS485 responders on shutdown")

    # Stop all Lidar validators (SOW-045)
    lidar_validator = get_lidar_validator()
    stopped = lidar_validator.stop_all_validators()
    if stopped > 0:
        logger.info(f"Stopped {stopped} Lidar validators on shutdown")


# Create FastAPI app
app = FastAPI(
    title="NetworkTester Agent API",
    description="Backend service for managing iperf3 tests on Agent Pi",
    version="1.0.0",
    lifespan=lifespan,
)

# Setup middleware
setup_rate_limiting(app)
setup_error_handlers(app)

# CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router, prefix="/api/v1", tags=["health"])
app.include_router(test_router, prefix="/api/v1", tags=["test"])
app.include_router(iperf3_router, prefix="/api/v1", tags=["iperf3"])
app.include_router(video_router, prefix="/api/v1", tags=["video"])
app.include_router(rs485_router, prefix="/api/v1", tags=["rs485"])
app.include_router(lidar_router, prefix="/api/v1", tags=["lidar"])
app.include_router(system_router, prefix="/api/v1", tags=["system"])


@app.get("/")
async def root():
    """Root endpoint - redirect to docs."""
    return {
        "service": "NetworkTester Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("AGENT_PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)
