"""
Health check endpoints for WinTestLab v7 Backend.
Provides system health status and monitoring information.
"""

import asyncio
from datetime import datetime, timezone
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
import aioredis
from redis.asyncio import Redis

from core.config import settings
from core.database import get_db_session, db_manager
from core.dependencies import get_redis_client


router = APIRouter()


class HealthStatus(BaseModel):
    """Health status response model."""
    status: str
    timestamp: datetime
    version: str
    environment: str
    uptime_seconds: float


class DetailedHealthStatus(BaseModel):
    """Detailed health status response model."""
    status: str
    timestamp: datetime
    version: str
    environment: str
    uptime_seconds: float
    services: Dict[str, Dict[str, Any]]
    system_info: Dict[str, Any]


# Track application start time for uptime calculation
_start_time = datetime.now(timezone.utc)


async def check_database_health() -> Dict[str, Any]:
    """
    Check database connection health.
    
    Returns:
        Dict[str, Any]: Database health information
    """
    try:
        health_ok = await db_manager.health_check()
        connection_info = await db_manager.get_connection_info()
        
        return {
            "status": "healthy" if health_ok else "unhealthy",
            "response_time_ms": 0,  # Could add timing here
            "connection_pool": connection_info,
            "error": None
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "response_time_ms": 0,
            "connection_pool": None,
            "error": str(e)
        }


async def check_redis_health(redis: Redis) -> Dict[str, Any]:
    """
    Check Redis connection health.
    
    Args:
        redis: Redis client instance
        
    Returns:
        Dict[str, Any]: Redis health information
    """
    try:
        start_time = asyncio.get_event_loop().time()
        
        # Test basic operations
        await redis.ping()
        test_key = "health_check_test"
        await redis.setex(test_key, 10, "test_value")
        value = await redis.get(test_key)
        await redis.delete(test_key)
        
        response_time = (asyncio.get_event_loop().time() - start_time) * 1000
        
        return {
            "status": "healthy" if value == "test_value" else "unhealthy",
            "response_time_ms": round(response_time, 2),
            "ping": "pong",
            "error": None
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "response_time_ms": 0,
            "ping": None,
            "error": str(e)
        }


def get_system_info() -> Dict[str, Any]:
    """
    Get system information.
    
    Returns:
        Dict[str, Any]: System information
    """
    import platform
    import psutil
    import sys
    
    try:
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return {
            "platform": platform.platform(),
            "python_version": sys.version,
            "cpu_count": psutil.cpu_count(),
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory": {
                "total_mb": round(memory.total / (1024 * 1024), 2),
                "available_mb": round(memory.available / (1024 * 1024), 2),
                "percent_used": memory.percent
            },
            "disk": {
                "total_gb": round(disk.total / (1024 * 1024 * 1024), 2),
                "free_gb": round(disk.free / (1024 * 1024 * 1024), 2),
                "percent_used": round((disk.used / disk.total) * 100, 2)
            }
        }
    except Exception as e:
        return {
            "error": f"Could not retrieve system info: {str(e)}"
        }


@router.get("/", response_model=HealthStatus, summary="Basic health check")
async def health_check():
    """
    Basic health check endpoint.
    Returns simple status and basic application information.
    """
    uptime = (datetime.now(timezone.utc) - _start_time).total_seconds()
    
    return HealthStatus(
        status="healthy",
        timestamp=datetime.now(timezone.utc),
        version="7.0.0",
        environment=settings.ENVIRONMENT,
        uptime_seconds=uptime
    )


@router.get("/detailed", response_model=DetailedHealthStatus, summary="Detailed health check")
async def detailed_health_check(
    db: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis_client)
):
    """
    Detailed health check endpoint.
    Returns comprehensive system health including database, Redis, and system metrics.
    """
    uptime = (datetime.now(timezone.utc) - _start_time).total_seconds()
    
    # Check all services in parallel
    db_health_task = asyncio.create_task(check_database_health())
    redis_health_task = asyncio.create_task(check_redis_health(redis))
    
    # Wait for all health checks
    db_health, redis_health = await asyncio.gather(
        db_health_task,
        redis_health_task,
        return_exceptions=True
    )
    
    # Handle exceptions from health checks
    if isinstance(db_health, Exception):
        db_health = {
            "status": "unhealthy",
            "error": str(db_health)
        }
    
    if isinstance(redis_health, Exception):
        redis_health = {
            "status": "unhealthy",
            "error": str(redis_health)
        }
    
    # Determine overall status
    services_healthy = all(
        service.get("status") == "healthy" 
        for service in [db_health, redis_health]
    )
    
    overall_status = "healthy" if services_healthy else "degraded"
    
    return DetailedHealthStatus(
        status=overall_status,
        timestamp=datetime.now(timezone.utc),
        version="7.0.0",
        environment=settings.ENVIRONMENT,
        uptime_seconds=uptime,
        services={
            "database": db_health,
            "redis": redis_health
        },
        system_info=get_system_info()
    )


@router.get("/liveness", summary="Kubernetes liveness probe")
async def liveness_probe():
    """
    Kubernetes liveness probe endpoint.
    Returns 200 if the application is running.
    """
    return {"status": "alive", "timestamp": datetime.now(timezone.utc)}


@router.get("/readiness", summary="Kubernetes readiness probe")
async def readiness_probe(
    db: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis_client)
):
    """
    Kubernetes readiness probe endpoint.
    Returns 200 if the application is ready to serve requests.
    """
    try:
        # Quick health checks for critical services
        db_healthy = await db_manager.health_check()
        
        # Quick Redis ping
        await redis.ping()
        redis_healthy = True
        
        if not (db_healthy and redis_healthy):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Service not ready"
            )
        
        return {
            "status": "ready",
            "timestamp": datetime.now(timezone.utc),
            "services": {
                "database": "healthy",
                "redis": "healthy"
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service not ready: {str(e)}"
        )