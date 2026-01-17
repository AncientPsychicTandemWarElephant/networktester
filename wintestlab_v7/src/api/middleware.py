"""
WinTestLab v7.0 - API Middleware
Custom middleware for desktop API server
"""

import logging
import time
from collections import defaultdict
from typing import Dict, Optional
import asyncio
from datetime import datetime, timedelta

from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .models.responses import ErrorResponse, ErrorDetail, Meta

logger = logging.getLogger(__name__)

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for request/response logging"""
    
    async def dispatch(self, request: Request, call_next):
        # Start timing
        start_time = time.time()
        
        # Log request
        logger.info(
            f"API Request: {request.method} {request.url} "
            f"from {request.client.host if request.client else 'unknown'}"
        )
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000
            
            # Log response
            logger.info(
                f"API Response: {response.status_code} "
                f"({duration_ms:.2f}ms) for {request.method} {request.url}"
            )
            
            # Add timing header
            response.headers["X-Process-Time"] = f"{duration_ms:.2f}ms"
            
            return response
            
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(
                f"API Error: {request.method} {request.url} "
                f"({duration_ms:.2f}ms) - {str(e)}"
            )
            raise

class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """Middleware for centralized error handling"""
    
    async def dispatch(self, request: Request, call_next):
        try:
            return await call_next(request)
        except HTTPException as e:
            # HTTP exceptions are handled by FastAPI
            raise
        except ValueError as e:
            # Validation errors
            error_response = ErrorResponse(
                errors=[ErrorDetail(
                    code="VAL_001",
                    message=str(e),
                    field=None,
                    details={}
                )]
            )
            return JSONResponse(
                status_code=400,
                content=error_response.dict()
            )
        except Exception as e:
            # Unexpected errors
            logger.exception(f"Unexpected error in {request.method} {request.url}")
            
            error_response = ErrorResponse(
                errors=[ErrorDetail(
                    code="SYSTEM_001",
                    message="Internal server error",
                    field=None,
                    details={"endpoint": str(request.url)}
                )]
            )
            return JSONResponse(
                status_code=500,
                content=error_response.dict()
            )

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Desktop-optimized rate limiting middleware"""
    
    def __init__(self, app, calls: int = 500, period: int = 60):
        super().__init__(app)
        self.calls = calls  # Max calls per period
        self.period = period  # Period in seconds
        self.clients: Dict[str, Dict] = defaultdict(lambda: {
            'calls': 0,
            'window_start': time.time()
        })
        self.cleanup_interval = 300  # Clean up old entries every 5 minutes
        self.last_cleanup = time.time()
    
    async def dispatch(self, request: Request, call_next):
        # Get client identifier (localhost only, so use port or session)
        client_id = f"{request.client.host}:{request.client.port}" if request.client else "unknown"
        
        # Cleanup old entries periodically
        if time.time() - self.last_cleanup > self.cleanup_interval:
            await self._cleanup_old_entries()
        
        # Check rate limit
        current_time = time.time()
        client_data = self.clients[client_id]
        
        # Reset window if period has passed
        if current_time - client_data['window_start'] >= self.period:
            client_data['calls'] = 0
            client_data['window_start'] = current_time
        
        # Check if limit exceeded
        if client_data['calls'] >= self.calls:
            remaining_time = self.period - (current_time - client_data['window_start'])
            
            error_response = ErrorResponse(
                errors=[ErrorDetail(
                    code="RATE_LIMIT_001",
                    message=f"Rate limit exceeded. Try again in {remaining_time:.0f} seconds",
                    field=None,
                    details={
                        "limit": self.calls,
                        "period": self.period,
                        "retry_after": remaining_time
                    }
                )]
            )
            
            response = JSONResponse(
                status_code=429,
                content=error_response.dict()
            )
            response.headers["Retry-After"] = str(int(remaining_time))
            return response
        
        # Increment counter
        client_data['calls'] += 1
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.calls)
        response.headers["X-RateLimit-Remaining"] = str(self.calls - client_data['calls'])
        response.headers["X-RateLimit-Reset"] = str(int(client_data['window_start'] + self.period))
        
        return response
    
    async def _cleanup_old_entries(self):
        """Remove old rate limit entries to prevent memory leaks"""
        current_time = time.time()
        cutoff_time = current_time - (self.period * 2)  # Keep entries for 2 periods
        
        clients_to_remove = [
            client_id for client_id, data in self.clients.items()
            if data['window_start'] < cutoff_time
        ]
        
        for client_id in clients_to_remove:
            del self.clients[client_id]
        
        self.last_cleanup = current_time
        
        if clients_to_remove:
            logger.debug(f"Cleaned up {len(clients_to_remove)} old rate limit entries")

class SecurityMiddleware(BaseHTTPMiddleware):
    """Security headers and validation middleware"""
    
    async def dispatch(self, request: Request, call_next):
        # Only allow localhost connections for desktop security
        if request.client and request.client.host not in ['127.0.0.1', 'localhost', '::1']:
            error_response = ErrorResponse(
                errors=[ErrorDetail(
                    code="SECURITY_001",
                    message="Access denied: Only localhost connections allowed",
                    field=None,
                    details={"client_ip": request.client.host}
                )]
            )
            return JSONResponse(
                status_code=403,
                content=error_response.dict()
            )
        
        # Process request
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Desktop-API"] = "WinTestLab-v7"
        
        # Remove server header for security
        if "server" in response.headers:
            del response.headers["server"]
        
        return response

class CacheControlMiddleware(BaseHTTPMiddleware):
    """Cache control middleware for static assets and API responses"""
    
    def __init__(self, app):
        super().__init__(app)
        self.cache_patterns = {
            # No cache for API endpoints
            r'/api/': 'no-cache, no-store, must-revalidate',
            r'/health': 'no-cache, no-store, must-revalidate',
            r'/docs': 'no-cache, no-store, must-revalidate',
            r'/openapi.json': 'no-cache, no-store, must-revalidate',
            
            # Short cache for static assets
            r'/static/.*\.(js|css)$': 'public, max-age=300',  # 5 minutes
            r'/static/.*\.(png|jpg|jpeg|gif|ico)$': 'public, max-age=3600',  # 1 hour
        }
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Apply cache headers based on path
        path = request.url.path
        
        for pattern, cache_header in self.cache_patterns.items():
            import re
            if re.match(pattern, path):
                response.headers["Cache-Control"] = cache_header
                break
        
        return response

class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to collect API metrics for desktop monitoring"""
    
    def __init__(self, app):
        super().__init__(app)
        self.metrics = {
            'requests_total': 0,
            'requests_by_method': defaultdict(int),
            'requests_by_status': defaultdict(int),
            'response_times': [],
            'errors_total': 0,
            'start_time': time.time()
        }
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Increment request counter
        self.metrics['requests_total'] += 1
        self.metrics['requests_by_method'][request.method] += 1
        
        try:
            response = await call_next(request)
            
            # Record response metrics
            duration = time.time() - start_time
            self.metrics['response_times'].append(duration)
            self.metrics['requests_by_status'][response.status_code] += 1
            
            # Keep only last 1000 response times to prevent memory growth
            if len(self.metrics['response_times']) > 1000:
                self.metrics['response_times'] = self.metrics['response_times'][-500:]
            
            # Add metrics headers for debugging
            response.headers["X-Request-ID"] = f"req_{int(time.time() * 1000)}"
            
            return response
            
        except Exception as e:
            # Record error
            self.metrics['errors_total'] += 1
            self.metrics['requests_by_status'][500] += 1
            raise
    
    def get_metrics(self) -> Dict:
        """Get current metrics summary"""
        response_times = self.metrics['response_times']
        
        return {
            'uptime_seconds': time.time() - self.metrics['start_time'],
            'requests_total': self.metrics['requests_total'],
            'requests_by_method': dict(self.metrics['requests_by_method']),
            'requests_by_status': dict(self.metrics['requests_by_status']),
            'errors_total': self.metrics['errors_total'],
            'avg_response_time_ms': sum(response_times) / len(response_times) * 1000 if response_times else 0,
            'requests_per_minute': self.metrics['requests_total'] / max((time.time() - self.metrics['start_time']) / 60, 1)
        }