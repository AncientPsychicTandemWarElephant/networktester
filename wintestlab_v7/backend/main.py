"""
WinTestLab v7 Backend - FastAPI Application
Main application entry point with FastAPI configuration.
"""

import logging
import structlog
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from core.config import settings
from core.database import engine, Base
from api.health import router as health_router
from api.tests import router as tests_router
from api.auth import router as auth_router
from api.metrics import router as metrics_router
# Import new v1 endpoints
from api.v1.endpoints.claudetechmap import router as claudetechmap_router
from api.v1.endpoints.websockets import router as websocket_router
from api.v1.endpoints.test_plans import router as test_plans_router
from api.v1.endpoints.test_executions import router as test_executions_router
from api.v1.endpoints.browser_automation import router as browser_automation_router
from api.evidence_management_api import router as evidence_management_router
from api.analytics_api import router as analytics_router
from api.collaboration_api import router as collaboration_router
from api.websocket_api import router as websocket_collaboration_router
from api.cicd_api import router as cicd_router
from api.external_trigger_api import router as external_trigger_router
from api.performance_api import router as performance_router
from services.evidence_startup_service import initialize_evidence_system_on_startup, shutdown_evidence_system_on_exit
from services.websocket_manager import websocket_manager
from services.realtime_events_service import realtime_events_service
from services.notification_service import notification_service
from services.chat_service import chat_service
from services.presence_service import presence_service
from services.activity_service import activity_service
from services.job_queue_service import job_queue_service
from services.performance_monitor_service import performance_monitor
from services.resource_manager_service import resource_manager
from services.alert_engine_service import alert_engine


# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan context manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("Starting WinTestLab v7 backend...")
    
    # Create database tables
    async with engine.begin() as conn:
        # In production, use Alembic migrations instead
        if settings.ENVIRONMENT == "development":
            await conn.run_sync(Base.metadata.create_all)
    
    # Initialize evidence management system
    try:
        evidence_init_results = await initialize_evidence_system_on_startup()
        logger.info("Evidence management system initialized", 
                   system_ready=evidence_init_results.get("system_ready", False),
                   services_count=len(evidence_init_results.get("initialized_services", [])))
    except Exception as e:
        logger.error("Evidence management system initialization failed", error=str(e))
    
    # Initialize real-time collaboration services
    try:
        await websocket_manager.start_background_tasks()
        await realtime_events_service.start_background_tasks() if hasattr(realtime_events_service, 'start_background_tasks') else None
        await notification_service.start_background_tasks()
        await chat_service.start_background_tasks()
        await presence_service.start_background_tasks()
        await activity_service.start_background_tasks()
        logger.info("Real-time collaboration services initialized")
    except Exception as e:
        logger.error("Real-time collaboration services initialization failed", error=str(e))
    
    # Initialize CI/CD job queue workers
    try:
        await job_queue_service.start_workers()
        logger.info("CI/CD job queue workers started")
    except Exception as e:
        logger.error("CI/CD job queue initialization failed", error=str(e))
    
    # Initialize performance monitoring services
    try:
        # Start performance monitoring in background
        import asyncio
        asyncio.create_task(performance_monitor.start_monitoring())
        asyncio.create_task(resource_manager.start_management())
        asyncio.create_task(alert_engine.start_monitoring())
        logger.info("Performance monitoring services started")
    except Exception as e:
        logger.error("Performance monitoring initialization failed", error=str(e))
    
    logger.info("Backend startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down WinTestLab v7 backend...")
    
    # Shutdown evidence management system
    try:
        await shutdown_evidence_system_on_exit()
        logger.info("Evidence management system shutdown complete")
    except Exception as e:
        logger.error("Error during evidence management system shutdown", error=str(e))
    
    # Shutdown real-time collaboration services
    try:
        await websocket_manager.stop_background_tasks()
        await notification_service.stop_background_tasks()
        await chat_service.stop_background_tasks()
        await presence_service.stop_background_tasks()
        await activity_service.stop_background_tasks()
        logger.info("Real-time collaboration services shutdown complete")
    except Exception as e:
        logger.error("Error during collaboration services shutdown", error=str(e))
    
    # Shutdown CI/CD job queue workers
    try:
        await job_queue_service.stop_workers()
        logger.info("CI/CD job queue workers stopped")
    except Exception as e:
        logger.error("Error during job queue shutdown", error=str(e))
    
    # Shutdown performance monitoring services
    try:
        await performance_monitor.stop_monitoring()
        await resource_manager.stop_management()
        await alert_engine.stop_monitoring()
        logger.info("Performance monitoring services stopped")
    except Exception as e:
        logger.error("Error during performance monitoring shutdown", error=str(e))
    
    await engine.dispose()
    logger.info("Backend shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="WinTestLab v7 API",
    description="Backend API for Windows Testing Laboratory v7",
    version="7.0.0",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)

# Add security middleware
app.add_middleware(
    TrustedHostMiddleware, 
    allowed_hosts=settings.ALLOWED_HOSTS
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)


# Global exception handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions with structured logging."""
    logger.error(
        "HTTP exception occurred",
        status_code=exc.status_code,
        detail=exc.detail,
        path=request.url.path,
        method=request.method
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "HTTP Exception",
            "detail": exc.detail,
            "status_code": exc.status_code
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors."""
    logger.error(
        "Validation error occurred",
        errors=exc.errors(),
        path=request.url.path,
        method=request.method
    )
    return JSONResponse(
        status_code=422,
        content={
            "error": "Validation Error",
            "detail": exc.errors(),
            "status_code": 422
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions."""
    logger.error(
        "Unexpected error occurred",
        error=str(exc),
        error_type=type(exc).__name__,
        path=request.url.path,
        method=request.method,
        exc_info=True
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "detail": "An unexpected error occurred",
            "status_code": 500
        }
    )


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all HTTP requests."""
    start_time = structlog.stdlib.get_logger().time()
    
    logger.info(
        "Request started",
        method=request.method,
        path=request.url.path,
        query_params=str(request.query_params),
        client_host=request.client.host if request.client else None
    )
    
    response = await call_next(request)
    
    process_time = structlog.stdlib.get_logger().time() - start_time
    
    logger.info(
        "Request completed",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        process_time=process_time
    )
    
    return response


# Include API routers
app.include_router(
    health_router,
    prefix="/api/v1/health",
    tags=["Health"]
)

app.include_router(
    metrics_router,
    prefix="/api/v1/metrics",
    tags=["Monitoring"]
)

app.include_router(
    tests_router,
    prefix="/api/v1/tests",
    tags=["Test Management"]
)

app.include_router(
    auth_router,
    prefix="/api/v1/auth",
    tags=["Authentication"]
)

# Include new v1 API endpoints
app.include_router(
    claudetechmap_router,
    prefix="/api/v1",
    tags=["ClaudeTechMap"]
)

app.include_router(
    websocket_router,
    tags=["WebSocket"]
)

app.include_router(
    test_plans_router,
    prefix="/api/v1",
    tags=["Test Plans"]
)

app.include_router(
    test_executions_router,
    prefix="/api/v1",
    tags=["Test Executions"]
)

app.include_router(
    browser_automation_router,
    prefix="/api/v1",
    tags=["Browser Automation"]
)

app.include_router(
    evidence_management_router,
    prefix="/api/v1/evidence",
    tags=["Evidence Management"]
)

app.include_router(
    analytics_router,
    prefix="/api/v1/analytics",
    tags=["Analytics & ML"]
)

app.include_router(
    collaboration_router,
    tags=["Real-time Collaboration"]
)

app.include_router(
    websocket_collaboration_router,
    tags=["WebSocket Collaboration"]
)

app.include_router(
    cicd_router,
    tags=["CI/CD Integration"]
)

app.include_router(
    external_trigger_router,
    tags=["External CI/CD Triggers"]
)

app.include_router(
    performance_router,
    tags=["Performance Monitoring"]
)


# Root endpoint
@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint for basic API information."""
    return {
        "message": "WinTestLab v7 Backend API",
        "version": "7.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
        "features": [
            "Real-time Collaboration",
            "WebSocket Support",
            "Team Chat",
            "Notifications",
            "Presence Tracking",
            "Activity Feed",
            "Evidence Management",
            "Browser Automation",
            "ML Analytics",
            "CI/CD Integration",
            "Pipeline Automation",
            "Job Queue Processing",
            "Build Artifacts",
            "Webhook Processing",
            "Performance Monitoring",
            "Resource Management",
            "Alert Engine",
            "System Health Monitoring"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.ENVIRONMENT == "development",
        log_config=None,  # Use our structured logging
        access_log=False,  # We handle request logging in middleware
    )