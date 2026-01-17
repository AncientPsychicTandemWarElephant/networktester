"""
Dependency injection utilities for WinTestLab v7 Backend.
Provides common dependencies for FastAPI endpoints.
"""

from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status, Header, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt
from redis.asyncio import Redis
import aioredis

from core.config import settings
from core.database import get_db_session
from models.user import User


# HTTP Bearer token security
security = HTTPBearer(auto_error=False)


async def get_redis_client() -> Redis:
    """
    Get Redis client connection.
    
    Returns:
        Redis: Redis client instance
    """
    redis = aioredis.from_url(
        settings.REDIS_URL,
        password=settings.REDIS_PASSWORD,
        db=settings.REDIS_DB,
        encoding="utf-8",
        decode_responses=True
    )
    try:
        yield redis
    finally:
        await redis.close()


async def verify_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Dict[str, Any]]:
    """
    Verify JWT token and extract payload.
    
    Args:
        credentials: HTTP authorization credentials
        
    Returns:
        Optional[Dict[str, Any]]: Token payload if valid, None otherwise
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    if not credentials:
        return None
    
    token = credentials.credentials
    
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        
        # Check token type
        if payload.get("type") != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return payload
        
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    db: AsyncSession = Depends(get_db_session),
    token_data: Optional[Dict[str, Any]] = Depends(verify_token)
) -> Optional[User]:
    """
    Get current authenticated user.
    
    Args:
        db: Database session
        token_data: Token payload data
        
    Returns:
        Optional[User]: Current user if authenticated, None otherwise
        
    Raises:
        HTTPException: If user not found or inactive
    """
    if not token_data:
        return None
    
    user_id = token_data.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    
    # Query user from database (placeholder - implement based on your User model)
    # user = await db.get(User, user_id)
    # if not user:
    #     raise HTTPException(
    #         status_code=status.HTTP_404_NOT_FOUND,
    #         detail="User not found"
    #     )
    # 
    # if not user.is_active:
    #     raise HTTPException(
    #         status_code=status.HTTP_403_FORBIDDEN,
    #         detail="User account is inactive"
    #     )
    
    # For now, return a mock user object
    # TODO: Replace with actual User model query
    class MockUser:
        def __init__(self, user_id: str):
            self.id = user_id
            self.is_active = True
    
    return MockUser(user_id)


async def require_authentication(
    current_user: Optional[User] = Depends(get_current_user)
) -> User:
    """
    Require user to be authenticated.
    
    Args:
        current_user: Current user from authentication
        
    Returns:
        User: Authenticated user
        
    Raises:
        HTTPException: If user is not authenticated
    """
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return current_user


async def get_pagination_params(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
) -> Dict[str, int]:
    """
    Get pagination parameters.
    
    Args:
        page: Page number (1-based)
        size: Page size (1-100)
        
    Returns:
        Dict[str, int]: Pagination parameters with offset and limit
    """
    offset = (page - 1) * size
    return {
        "offset": offset,
        "limit": size,
        "page": page,
        "size": size
    }


async def get_request_id(
    x_request_id: Optional[str] = Header(None, alias="X-Request-ID")
) -> str:
    """
    Get or generate request ID for tracing.
    
    Args:
        x_request_id: Request ID from header
        
    Returns:
        str: Request ID
    """
    if x_request_id:
        return x_request_id
    
    # Generate UUID if not provided
    import uuid
    return str(uuid.uuid4())


class RateLimitDependency:
    """
    Rate limiting dependency using Redis.
    """
    
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
    
    async def __call__(
        self,
        request_id: str = Depends(get_request_id),
        redis: Redis = Depends(get_redis_client),
        current_user: Optional[User] = Depends(get_current_user)
    ):
        """
        Check rate limit for current user or IP.
        
        Raises:
            HTTPException: If rate limit exceeded
        """
        # Use user ID if authenticated, otherwise use request ID (could be IP-based)
        key = f"rate_limit:{current_user.id if current_user else request_id}"
        
        # Check current request count
        current_requests = await redis.get(key)
        
        if current_requests is None:
            # First request in window
            await redis.setex(key, self.window_seconds, 1)
        else:
            current_count = int(current_requests)
            if current_count >= self.max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Rate limit exceeded. Maximum {self.max_requests} requests per {self.window_seconds} seconds."
                )
            
            await redis.incr(key)


# Pre-configured rate limit dependencies
rate_limit_strict = RateLimitDependency(max_requests=10, window_seconds=60)  # 10 requests per minute
rate_limit_moderate = RateLimitDependency(max_requests=100, window_seconds=60)  # 100 requests per minute
rate_limit_loose = RateLimitDependency(max_requests=1000, window_seconds=60)  # 1000 requests per minute


async def get_user_agent(
    user_agent: Optional[str] = Header(None, alias="User-Agent")
) -> Optional[str]:
    """
    Get User-Agent header.
    
    Args:
        user_agent: User-Agent header value
        
    Returns:
        Optional[str]: User-Agent string
    """
    return user_agent


async def get_client_ip(
    x_forwarded_for: Optional[str] = Header(None, alias="X-Forwarded-For"),
    x_real_ip: Optional[str] = Header(None, alias="X-Real-IP")
) -> Optional[str]:
    """
    Get client IP address from headers.
    
    Args:
        x_forwarded_for: X-Forwarded-For header
        x_real_ip: X-Real-IP header
        
    Returns:
        Optional[str]: Client IP address
    """
    if x_forwarded_for:
        # Take the first IP in the chain
        return x_forwarded_for.split(",")[0].strip()
    
    if x_real_ip:
        return x_real_ip
    
    return None