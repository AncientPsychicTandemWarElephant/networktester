"""Kiosk Backend API Service main entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from .api import create_api_router
from .middleware import limiter, rate_limit_exceeded_handler, global_exception_handler, BodySizeLimitMiddleware
from .services import get_agent_client, get_iperf3_runner, get_route_manager, check_udp_buffers
from .services.metrics_stream import get_metrics_manager
from .services.interface_manager import InterfaceManager, MAPPING_FILE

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
    logger.info("Starting Kiosk Backend API Service")

    # Startup: Auto-configure interfaces if enabled (SOW-066)
    try:
        import json
        import os
        if os.path.exists(MAPPING_FILE):
            with open(MAPPING_FILE, 'r') as f:
                mapping = json.load(f)
            if mapping.get('auto_configure_on_boot', False):
                logger.info("Auto-configuring USB-ETH interfaces from saved mapping...")
                interface_manager = InterfaceManager()
                results = interface_manager.apply_mapping(mapping)
                for result in results:
                    if result.status == 'configured':
                        logger.info(f"  {result.channel}: {result.interface} -> {result.ip}")
                    elif result.status == 'not_found':
                        logger.warning(f"  {result.channel}: Interface not found (MAC not detected)")
                    else:
                        logger.error(f"  {result.channel}: {result.error}")
                logger.info("Interface auto-configuration complete")
            else:
                logger.info("Auto-configure on boot disabled, skipping interface setup")
        else:
            logger.info("No interface mapping file found, skipping auto-configuration")
    except Exception as e:
        logger.error(f"Failed to auto-configure interfaces: {e}")

    # Startup: Ensure agent routing (SOW-070)
    try:
        route_manager = get_route_manager()
        result = await route_manager.ensure_agent_route()
        if result.success:
            logger.info(f"Agent route established via {result.interface} (method={result.method}, latency={result.latency_ms:.1f}ms)")
        else:
            logger.warning(f"Could not establish agent route: {result.error}")
    except Exception as e:
        logger.error(f"Failed to ensure agent route: {e}")

    # SOW-106 R3: Check UDP buffers on startup
    try:
        udp_check = check_udp_buffers()
        if not udp_check["passed"]:
            logger.warning(f"UDP buffer issue: {udp_check['message']}")
            if udp_check.get("remediation"):
                logger.warning(f"To fix: {udp_check['remediation']}")
        else:
            logger.info(f"UDP buffers: {udp_check['message']}")
    except Exception as e:
        logger.error(f"Failed to check UDP buffers: {e}")

    # Startup: Initialize services
    yield

    # Shutdown: Cleanup
    logger.info("Shutting down Kiosk Backend API Service")

    # Close Agent client
    agent_client = get_agent_client()
    await agent_client.close()

    # Stop any running iperf3 processes
    iperf3_runner = get_iperf3_runner()
    stopped = iperf3_runner.stop_all()
    if stopped > 0:
        logger.info(f"Stopped {stopped} running iperf3 processes")


# Create FastAPI application
app = FastAPI(
    title="NetworkTester Kiosk Backend API",
    description="Backend service for NetworkTester Kiosk that orchestrates tests and communicates with Agent",
    version="1.0.0",
    lifespan=lifespan,
)

# Add rate limiter state
app.state.limiter = limiter

# Add rate limit exceeded handler
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Add global exception handler
app.add_exception_handler(Exception, global_exception_handler)

# SOW-080 REQ-A1: Add CORS middleware FIRST so it wraps all responses (including errors)
# This ensures CORS headers are added to ALL responses
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# SOW-038 § 1.1: Add body size limit middleware (64KB)
app.add_middleware(BodySizeLimitMiddleware)

# Include API routes
app.include_router(create_api_router())


@app.get("/")
async def root():
    """Root endpoint.

    Returns:
        dict: API information
    """
    return {
        "name": "NetworkTester Kiosk Backend API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.websocket("/ws/metrics/{session_id}")
async def websocket_metrics(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time metrics streaming per SOW-015.

    Provides live test metrics with automatic reconnection support
    and message buffering during disconnection.

    Args:
        websocket: WebSocket connection
        session_id: Test session ID to stream metrics for
    """
    metrics_manager = get_metrics_manager()
    await metrics_manager.connect(websocket, session_id)
    try:
        while True:
            # Keep connection alive, handle client messages
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        metrics_manager.disconnect(websocket, session_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "kiosk_backend.src.main:app",
        host="0.0.0.0",
        port=3001,
        reload=True,
    )
