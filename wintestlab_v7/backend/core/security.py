"""
WinTestLab v7 - Security and Authentication Module
JWT-based authentication with WebSocket support
"""

import jwt
from datetime import datetime, timedelta
from typing import Optional, Union, Dict, Any
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends, Query, WebSocket
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt as jose_jwt

from .config import settings

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# JWT Configuration
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7


class SecurityManager:
    """Security and authentication manager"""
    
    def __init__(self):
        self.pwd_context = pwd_context
        self.algorithm = ALGORITHM
        self.secret_key = SECRET_KEY
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a plain password against its hash"""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """Hash a password"""
        return self.pwd_context.hash(password)
    
    def create_access_token(
        self, 
        data: Dict[str, Any], 
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire, "type": "access"})
        encoded_jwt = jose_jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def create_refresh_token(
        self, 
        data: Dict[str, Any], 
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT refresh token"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jose_jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str, token_type: str = "access") -> Dict[str, Any]:
        """Verify and decode JWT token"""
        try:
            payload = jose_jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Verify token type
            if payload.get("type") != token_type:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=f"Invalid token type. Expected {token_type}"
                )
            
            # Check if token has expired
            if datetime.fromtimestamp(payload.get("exp", 0)) < datetime.utcnow():
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token has expired"
                )
            
            return payload
        
        except JWTError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Could not validate credentials: {str(e)}"
            )
    
    def get_current_user_id(self, token: str) -> str:
        """Extract user ID from JWT token"""
        payload = self.verify_token(token)
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials"
            )
        return user_id


# Global security manager instance
security_manager = SecurityManager()


# FastAPI Dependencies
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """FastAPI dependency to get current user from JWT token"""
    token = credentials.credentials
    return security_manager.get_current_user_id(token)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
) -> Optional[str]:
    """FastAPI dependency to get optional user (can be None)"""
    if credentials:
        token = credentials.credentials
        try:
            return security_manager.get_current_user_id(token)
        except HTTPException:
            return None
    return None


# WebSocket Authentication
async def authenticate_websocket(
    websocket: WebSocket,
    token: Optional[str] = Query(None, alias="token")
) -> str:
    """Authenticate WebSocket connection using JWT token"""
    if not token:
        await websocket.close(code=1008, reason="Missing authentication token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token"
        )
    
    try:
        user_id = security_manager.get_current_user_id(token)
        return user_id
    except HTTPException as e:
        await websocket.close(code=1008, reason=str(e.detail))
        raise e


# Rate Limiting
class RateLimiter:
    """Simple in-memory rate limiter"""
    
    def __init__(self):
        self.requests = {}  # {user_id: [(timestamp, count), ...]}
    
    def is_allowed(self, user_id: str, limit: int = 100, window: int = 60) -> bool:
        """Check if request is within rate limit"""
        now = datetime.utcnow().timestamp()
        
        # Clean old entries
        if user_id in self.requests:
            self.requests[user_id] = [
                (timestamp, count) for timestamp, count in self.requests[user_id]
                if now - timestamp < window
            ]
        else:
            self.requests[user_id] = []
        
        # Count current window requests
        current_requests = sum(
            count for timestamp, count in self.requests[user_id]
            if now - timestamp < window
        )
        
        if current_requests >= limit:
            return False
        
        # Add current request
        self.requests[user_id].append((now, 1))
        return True


# Global rate limiter
rate_limiter = RateLimiter()


def check_rate_limit(user_id: str, limit: int = 100) -> None:
    """Check rate limit and raise exception if exceeded"""
    if not rate_limiter.is_allowed(user_id, limit):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )


# Input Validation
def validate_input_size(data: Union[str, dict], max_size: int = 10000) -> None:
    """Validate input size to prevent DoS attacks"""
    if isinstance(data, str):
        size = len(data.encode('utf-8'))
    else:
        import json
        size = len(json.dumps(data).encode('utf-8'))
    
    if size > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Input size {size} exceeds maximum allowed size {max_size}"
        )


# Security Headers Middleware
def add_security_headers(response):
    """Add security headers to response"""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    return response
