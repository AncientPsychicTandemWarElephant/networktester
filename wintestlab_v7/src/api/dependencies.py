"""
WinTestLab v7.0 - API Dependencies
Dependency injection for FastAPI routes
"""

import logging
import time
from typing import Optional
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..database import get_database_manager, DatabaseManager, is_database_initialized
from ..services.auth_service import AuthService, get_current_user
from ..services.desktop_service import DesktopService
from ..core.reliability import DesktopErrorHandler
from ..database.models import User

logger = logging.getLogger(__name__)

# Security scheme for Bearer token
security = HTTPBearer(auto_error=False)

async def get_database() -> DatabaseManager:
    """Get database manager dependency"""
    if not is_database_initialized():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not available"
        )
    return get_database_manager()

async def get_database_manager() -> DatabaseManager:
    """Get database manager dependency (alias for get_database)"""
    return await get_database()

async def get_auth_service(db: DatabaseManager = Depends(get_database)) -> AuthService:
    """Get authentication service dependency"""
    return AuthService(db)

async def get_desktop_service(request: Request) -> DesktopService:
    """Get desktop service from app state"""
    if not hasattr(request.app.state, 'desktop_service'):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Desktop service not available"
        )
    return request.app.state.desktop_service

def get_error_handler(request: Request = None) -> DesktopErrorHandler:
    """Get error handler from app state"""
    if request and hasattr(request.app.state, 'error_handler'):
        return request.app.state.error_handler
    
    # Fallback for when request is not available
    # This should not happen in normal operation
    raise RuntimeError("Error handler not available")

# Authentication dependencies
async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
) -> Optional[User]:
    """Get current user if authenticated, None otherwise"""
    if not credentials:
        return None
    
    try:
        return await get_current_user(credentials.credentials, auth_service)
    except HTTPException:
        return None

async def get_current_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
) -> User:
    """Get current authenticated user (required)"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return await get_current_user(credentials.credentials, auth_service)

async def get_admin_user(
    current_user: User = Depends(get_current_authenticated_user)
) -> User:
    """Require admin user permissions"""
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user

# Service health check dependency
async def check_service_health(
    request: Request,
    db: DatabaseManager = Depends(get_database)
) -> dict:
    """Check all services are healthy"""
    health_status = {"healthy": True, "services": {}}
    
    # Check database
    try:
        health = db.get_health_status()
        health_status["services"]["database"] = "healthy" if health.get('overall_health') == 'healthy' else "degraded"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        health_status["services"]["database"] = "unhealthy"
        health_status["healthy"] = False
    
    # Check desktop service
    try:
        desktop_service = await get_desktop_service(request)
        health_status["services"]["desktop_service"] = "healthy" if desktop_service.is_running else "unhealthy"
        if not desktop_service.is_running:
            health_status["healthy"] = False
    except Exception as e:
        logger.error(f"Desktop service health check failed: {e}")
        health_status["services"]["desktop_service"] = "unhealthy"
        health_status["healthy"] = False
    
    # Check error handler
    try:
        error_handler = get_error_handler(request)
        health_status["services"]["error_handler"] = "healthy"
    except Exception as e:
        logger.error(f"Error handler health check failed: {e}")
        health_status["services"]["error_handler"] = "unhealthy"
        health_status["healthy"] = False
    
    if not health_status["healthy"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="One or more services are unhealthy"
        )
    
    return health_status

# Rate limiting dependency
class RateLimitChecker:
    """Rate limiting dependency class"""
    
    def __init__(self, calls_per_minute: int = 60):
        self.calls_per_minute = calls_per_minute
        self.calls = {}
        
    async def check_rate_limit(self, request: Request):
        """Check if request exceeds rate limit"""
        client_id = f"{request.client.host}:{request.client.port}" if request.client else "unknown"
        current_time = time.time()
        
        # Clean old entries
        cutoff_time = current_time - 60  # 1 minute window
        if client_id in self.calls:
            self.calls[client_id] = [
                call_time for call_time in self.calls[client_id] 
                if call_time > cutoff_time
            ]
        else:
            self.calls[client_id] = []
        
        # Check rate limit
        if len(self.calls[client_id]) >= self.calls_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: {self.calls_per_minute} calls per minute",
                headers={"Retry-After": "60"}
            )
        
        # Record this call
        self.calls[client_id].append(current_time)
        return True

# Create rate limit instances for different endpoint types
standard_rate_limit = RateLimitChecker(calls_per_minute=60)
heavy_operation_rate_limit = RateLimitChecker(calls_per_minute=10)

# Validation helpers
async def validate_test_plan_access(
    test_plan_id: int,
    user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database)
) -> int:
    """Validate user has access to test plan"""
    # For desktop app, we'll implement basic validation
    # In a multi-user environment, this would check ownership/permissions
    
    # Check if test plan exists
    test_plan = await db.get_project(test_plan_id)  # Project = TestPlan in our model
    if not test_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test plan not found"
        )
    
    return test_plan_id

async def validate_execution_access(
    execution_id: int,
    user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database)
) -> int:
    """Validate user has access to execution"""
    # Check if execution exists
    execution = await db.get_test_execution(execution_id)
    if not execution:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Execution not found"
        )
    
    return execution_id

# Common query parameter dependencies
class PaginationParams:
    """Common pagination parameters"""
    
    def __init__(
        self,
        page: int = 1,
        limit: int = 20,
        sort: Optional[str] = None,
        order: str = "asc"
    ):
        if page < 1:
            raise HTTPException(status_code=400, detail="Page must be >= 1")
        if limit < 1 or limit > 100:
            raise HTTPException(status_code=400, detail="Limit must be between 1 and 100")
        if order not in ["asc", "desc"]:
            raise HTTPException(status_code=400, detail="Order must be 'asc' or 'desc'")
        
        self.page = page
        self.limit = limit
        self.offset = (page - 1) * limit
        self.sort = sort
        self.order = order

def get_pagination_params(
    page: int = 1,
    limit: int = 20,
    sort: Optional[str] = None,
    order: str = "asc"
) -> PaginationParams:
    """Get pagination parameters with validation"""
    return PaginationParams(page, limit, sort, order)

# File operation helpers
async def validate_file_path(file_path: str) -> str:
    """Validate file path for security (prevent path traversal)"""
    import os
    import tempfile
    from pathlib import Path
    
    # Normalize the path
    normalized_path = os.path.normpath(file_path)
    
    # Check for path traversal attempts
    if ".." in normalized_path or normalized_path.startswith("/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file path"
        )
    
    # Ensure path is within allowed directories (Windows AppData)
    app_data_dir = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab")
    temp_dir = tempfile.gettempdir()
    
    abs_path = os.path.abspath(normalized_path)
    allowed_dirs = [
        os.path.abspath(app_data_dir),
        os.path.abspath(temp_dir),
        os.path.abspath(os.getcwd())  # Current working directory
    ]
    
    if not any(abs_path.startswith(allowed_dir) for allowed_dir in allowed_dirs):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="File path not in allowed directory"
        )
    
    return abs_path