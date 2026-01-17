#!/usr/bin/env python3
"""
WinTestLab v7.0 - Main Application Entry Point
FastAPI-based desktop service for Windows test automation
"""

import asyncio
import logging
import os
import sys
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import signal

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.api.main import create_app
from src.services.desktop_service import DesktopService
from src.database import initialize_database, shutdown_database, is_database_initialized
from src.core.reliability import DesktopErrorHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(
            os.path.join(os.path.expanduser("~"), "AppData", "Local", "WinTestLab", "app.log"),
            encoding='utf-8'
        ),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

# Global instances
desktop_service: DesktopService = None
error_handler: DesktopErrorHandler = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global desktop_service, error_handler
    
    try:
        # Initialize error handling system
        logger.info("Starting WinTestLab v7 Desktop Application...")
        error_handler = DesktopErrorHandler()
        await error_handler.start()
        
        # Initialize database
        logger.info("Initializing database...")
        db_initialized = await initialize_database(
            enable_reliability=True,
            max_connections=5
        )
        
        if not db_initialized:
            logger.error("Failed to initialize database")
            raise RuntimeError("Database initialization failed")
        
        # Initialize desktop service
        logger.info("Starting desktop service...")
        desktop_service = DesktopService(error_handler=error_handler)
        await desktop_service.start()
        
        # Store in app state for access in endpoints
        app.state.desktop_service = desktop_service
        app.state.error_handler = error_handler
        
        logger.info("WinTestLab v7 Desktop Application started successfully on http://localhost:3000")
        
        yield
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise
    finally:
        # Cleanup
        logger.info("Shutting down WinTestLab v7...")
        
        if desktop_service:
            await desktop_service.stop()
        
        if error_handler:
            await error_handler.stop()
            
        await shutdown_database()
        logger.info("Application shutdown complete")

def create_application() -> FastAPI:
    """Create the FastAPI application"""
    # Create the main FastAPI app with lifespan
    app = create_app(lifespan=lifespan)
    
    # Configure CORS for desktop application
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add static files serving for desktop UI assets
    static_dir = os.path.join(os.path.dirname(__file__), "frontend", "dist")
    if os.path.exists(static_dir):
        app.mount("/static", StaticFiles(directory=static_dir), name="static")
    
    # Root redirect to API docs during development
    @app.get("/", include_in_schema=False)
    async def root():
        return RedirectResponse(url="/docs")
    
    return app

def setup_signal_handlers():
    """Setup graceful shutdown signal handlers"""
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        sys.exit(0)
    
    if sys.platform != "win32":
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)

def main():
    """Main application entry point"""
    # Ensure required directories exist
    app_data_dir = os.path.join(os.path.expanduser("~"), "AppData", "Local", "WinTestLab")
    os.makedirs(app_data_dir, exist_ok=True)
    
    setup_signal_handlers()
    
    # Create FastAPI application
    app = create_application()
    
    # Configure uvicorn server for Windows desktop
    config = uvicorn.Config(
        app,
        host="localhost",  # Only localhost for desktop security
        port=3000,
        log_level="info",
        access_log=True,
        reload=False,  # Disable reload for production desktop app
        workers=1,     # Single worker for desktop app
    )
    
    server = uvicorn.Server(config)
    
    try:
        # Run the server
        logger.info("Starting FastAPI server on http://localhost:3000")
        server.run()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt, shutting down...")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()