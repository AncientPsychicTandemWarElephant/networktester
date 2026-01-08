"""Kiosk Backend API Service main entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from .api import create_api_router
from .middleware import limiter, rate_limit_exceeded_handler, global_exception_handler
from .services import get_agent_client, get_iperf3_runner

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

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://10.42.0.50:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "packages.kiosk_backend.src.main:app",
        host="0.0.0.0",
        port=3001,
        reload=True,
    )
