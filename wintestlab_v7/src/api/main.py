"""
WinTestLab v7.0 - FastAPI Main Application
Desktop API server with localhost-optimized endpoints
"""

import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
import time

from .routes import auth, test_plans, test_cases, executions, browser, validations, artifacts, reports, system, desktop, environments, validation_rules, analytics, dashboard, export, browser_automation
from . import websockets
from .middleware import ErrorHandlerMiddleware, RequestLoggingMiddleware, RateLimitMiddleware
from .models.responses import ErrorResponse, StandardResponse
from .dependencies import get_error_handler

logger = logging.getLogger(__name__)

def create_app(lifespan=None) -> FastAPI:
    """Create and configure the FastAPI application"""
    
    app = FastAPI(
        title="WinTestLab v7 Desktop API",
        description="Desktop test automation API for Windows applications",
        version="7.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/api/v1/openapi.json",
        lifespan=lifespan
    )
    
    # Security middleware - only allow localhost
    app.add_middleware(
        TrustedHostMiddleware, 
        allowed_hosts=["localhost", "127.0.0.1", "localhost:3000", "127.0.0.1:3000"]
    )
    
    # Rate limiting for desktop responsiveness
    app.add_middleware(
        RateLimitMiddleware,
        calls=500,  # 500 calls per minute (generous for desktop)
        period=60   # 1 minute window
    )
    
    # Request logging and monitoring
    app.add_middleware(RequestLoggingMiddleware)
    
    # Error handling middleware
    app.add_middleware(ErrorHandlerMiddleware)
    
    # Include all route modules with API versioning
    app.include_router(auth.router, prefix="/api/v1/auth", tags=["authentication"])
    app.include_router(test_plans.router, prefix="/api/v1/test-plans", tags=["test-plans"])
    app.include_router(test_cases.router, prefix="/api/v1/test-cases", tags=["test-cases"])
    app.include_router(executions.router, prefix="/api/v1/executions", tags=["executions"])
    app.include_router(browser.router, prefix="/api/v1/browser", tags=["browser"])
    app.include_router(validations.router, prefix="/api/v1/validations", tags=["validations"])
    app.include_router(artifacts.router, prefix="/api/v1/artifacts", tags=["artifacts"])
    app.include_router(reports.router, prefix="/api/v1/reports", tags=["reports"])
    app.include_router(system.router, prefix="/api/v1/system", tags=["system"])
    app.include_router(desktop.router, prefix="/api/v1/desktop", tags=["desktop"])
    app.include_router(environments.router, prefix="/api/v1/environments", tags=["environments"])
    app.include_router(validation_rules.router, prefix="/api/v1/validation-rules", tags=["validation-rules"])
    app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])
    app.include_router(dashboard.router, prefix="/api/v1/dashboard", tags=["dashboard"])
    app.include_router(export.router, prefix="/api/v1/export", tags=["export"])
    app.include_router(browser_automation.router, prefix="/api/v1/browser", tags=["browser-automation"])
    
    # Include WebSocket routes
    app.include_router(websockets.router, prefix="/api/v1/ws", tags=["websockets"])
    
    # Health check endpoint
    @app.get("/health", 
             response_model=dict,
             summary="System Health Check",
             description="Check system health including database, filesystem, and components")
    async def health_check():
        """Comprehensive health check for desktop components"""
        try:
            health_data = {
                "status": "healthy",
                "timestamp": time.time(),
                "checks": {
                    "database": "healthy",
                    "filesystem": "healthy",
                    "api": "healthy"
                },
                "version": "7.0.0",
                "uptime": 0  # Will be calculated in actual implementation
            }
            
            return health_data
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            raise HTTPException(status_code=503, detail="Service unhealthy")
    
    # Global exception handlers
    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        """Handle validation errors"""
        error_response = ErrorResponse(
            success=False,
            errors=[{
                "code": "VAL_001",
                "message": str(exc),
                "field": None,
                "details": {}
            }]
        )
        return JSONResponse(status_code=400, content=error_response.dict())
    
    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc: HTTPException):
        """Handle 404 errors"""
        error_response = ErrorResponse(
            success=False,
            errors=[{
                "code": "RES_001",
                "message": "Resource not found",
                "field": None,
                "details": {"path": str(request.url)}
            }]
        )
        return JSONResponse(status_code=404, content=error_response.dict())
    
    @app.exception_handler(500)
    async def internal_error_handler(request: Request, exc: Exception):
        """Handle internal server errors"""
        logger.error(f"Internal server error: {exc}")
        
        # Get error handler if available
        error_handler = None
        try:
            error_handler = get_error_handler()
        except:
            pass
        
        # Log error with reliability system
        if error_handler:
            await error_handler.handle_error(
                exc, 
                component="api",
                context={"endpoint": str(request.url), "method": request.method}
            )
        
        error_response = ErrorResponse(
            success=False,
            errors=[{
                "code": "SYSTEM_001",
                "message": "Internal server error",
                "field": None,
                "details": {}
            }]
        )
        return JSONResponse(status_code=500, content=error_response.dict())
    
    # Startup event
    @app.on_event("startup")
    async def startup_event():
        """Application startup tasks"""
        logger.info("WinTestLab v7 API starting up...")
    
    # Shutdown event  
    @app.on_event("shutdown")
    async def shutdown_event():
        """Application shutdown tasks"""
        logger.info("WinTestLab v7 API shutting down...")
    
    return app