"""
Prometheus metrics endpoint for WinTestLab v7 Backend.
Provides application metrics in Prometheus format.
"""

import time
from datetime import datetime, timezone
from typing import Dict, Any

from fastapi import APIRouter, Response, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from core.config import settings
from core.database import get_db_session, db_manager
from core.dependencies import get_redis_client


router = APIRouter()


# Application start time for uptime calculation
_start_time = time.time()


def generate_prometheus_metrics(
    db_health: Dict[str, Any],
    redis_health: Dict[str, Any],
    system_info: Dict[str, Any]
) -> str:
    """
    Generate Prometheus metrics format.
    
    Args:
        db_health: Database health information
        redis_health: Redis health information  
        system_info: System information
        
    Returns:
        str: Prometheus metrics format
    """
    uptime_seconds = time.time() - _start_time
    
    metrics = []
    
    # Application metrics
    metrics.extend([
        f"# HELP wintestlab_uptime_seconds Application uptime in seconds",
        f"# TYPE wintestlab_uptime_seconds gauge",
        f"wintestlab_uptime_seconds {uptime_seconds}",
        "",
        f"# HELP wintestlab_version_info Application version information",
        f"# TYPE wintestlab_version_info gauge", 
        f'wintestlab_version_info{{version="7.0.0",environment="{settings.ENVIRONMENT}"}} 1',
        "",
    ])
    
    # Database metrics
    db_status = 1 if db_health.get("status") == "healthy" else 0
    metrics.extend([
        f"# HELP wintestlab_database_up Database connection status",
        f"# TYPE wintestlab_database_up gauge",
        f"wintestlab_database_up {db_status}",
        "",
        f"# HELP wintestlab_database_response_time_seconds Database response time",
        f"# TYPE wintestlab_database_response_time_seconds gauge", 
        f"wintestlab_database_response_time_seconds {db_health.get('response_time_ms', 0) / 1000}",
        "",
    ])
    
    # Redis metrics
    redis_status = 1 if redis_health.get("status") == "healthy" else 0
    metrics.extend([
        f"# HELP wintestlab_redis_up Redis connection status",
        f"# TYPE wintestlab_redis_up gauge",
        f"wintestlab_redis_up {redis_status}",
        "",
        f"# HELP wintestlab_redis_response_time_seconds Redis response time",
        f"# TYPE wintestlab_redis_response_time_seconds gauge",
        f"wintestlab_redis_response_time_seconds {redis_health.get('response_time_ms', 0) / 1000}",
        "",
    ])
    
    # System metrics
    if "memory" in system_info:
        memory = system_info["memory"]
        metrics.extend([
            f"# HELP wintestlab_memory_usage_percent Memory usage percentage",
            f"# TYPE wintestlab_memory_usage_percent gauge",
            f"wintestlab_memory_usage_percent {memory.get('percent_used', 0)}",
            "",
            f"# HELP wintestlab_memory_total_bytes Total memory in bytes", 
            f"# TYPE wintestlab_memory_total_bytes gauge",
            f"wintestlab_memory_total_bytes {memory.get('total_mb', 0) * 1024 * 1024}",
            "",
            f"# HELP wintestlab_memory_available_bytes Available memory in bytes",
            f"# TYPE wintestlab_memory_available_bytes gauge", 
            f"wintestlab_memory_available_bytes {memory.get('available_mb', 0) * 1024 * 1024}",
            "",
        ])
    
    if "disk" in system_info:
        disk = system_info["disk"]
        metrics.extend([
            f"# HELP wintestlab_disk_usage_percent Disk usage percentage",
            f"# TYPE wintestlab_disk_usage_percent gauge",
            f"wintestlab_disk_usage_percent {disk.get('percent_used', 0)}",
            "",
            f"# HELP wintestlab_disk_total_bytes Total disk space in bytes",
            f"# TYPE wintestlab_disk_total_bytes gauge", 
            f"wintestlab_disk_total_bytes {disk.get('total_gb', 0) * 1024 * 1024 * 1024}",
            "",
            f"# HELP wintestlab_disk_free_bytes Free disk space in bytes",
            f"# TYPE wintestlab_disk_free_bytes gauge",
            f"wintestlab_disk_free_bytes {disk.get('free_gb', 0) * 1024 * 1024 * 1024}",
            "",
        ])
    
    if "cpu_percent" in system_info:
        metrics.extend([
            f"# HELP wintestlab_cpu_usage_percent CPU usage percentage",
            f"# TYPE wintestlab_cpu_usage_percent gauge",
            f"wintestlab_cpu_usage_percent {system_info.get('cpu_percent', 0)}",
            "",
        ])
    
    # HTTP request metrics (placeholder - would be populated by middleware)
    metrics.extend([
        f"# HELP wintestlab_http_requests_total Total HTTP requests",
        f"# TYPE wintestlab_http_requests_total counter",
        f"# This would be populated by middleware",
        "",
        f"# HELP wintestlab_http_request_duration_seconds HTTP request duration", 
        f"# TYPE wintestlab_http_request_duration_seconds histogram",
        f"# This would be populated by middleware",
        "",
    ])
    
    return "\n".join(metrics)


async def get_metrics_data(
    db: AsyncSession,
    redis: Redis
) -> tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """
    Collect metrics data from all sources.
    
    Args:
        db: Database session
        redis: Redis client
        
    Returns:
        Tuple of (db_health, redis_health, system_info)
    """
    import asyncio
    from api.health import check_database_health, check_redis_health, get_system_info
    
    # Collect metrics in parallel
    db_health_task = asyncio.create_task(check_database_health())
    redis_health_task = asyncio.create_task(check_redis_health(redis))
    
    db_health, redis_health = await asyncio.gather(
        db_health_task,
        redis_health_task,
        return_exceptions=True
    )
    
    # Handle exceptions
    if isinstance(db_health, Exception):
        db_health = {
            "status": "unhealthy",
            "response_time_ms": 0,
            "error": str(db_health)
        }
    
    if isinstance(redis_health, Exception):
        redis_health = {
            "status": "unhealthy", 
            "response_time_ms": 0,
            "error": str(redis_health)
        }
    
    system_info = get_system_info()
    
    return db_health, redis_health, system_info


@router.get("/", summary="Prometheus metrics")
async def get_metrics(
    db: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis_client)
):
    """
    Prometheus metrics endpoint.
    Returns application metrics in Prometheus exposition format.
    """
    db_health, redis_health, system_info = await get_metrics_data(db, redis)
    
    metrics_content = generate_prometheus_metrics(
        db_health=db_health,
        redis_health=redis_health,
        system_info=system_info
    )
    
    return Response(
        content=metrics_content,
        media_type="text/plain; version=0.0.4; charset=utf-8"
    )


@router.get("/json", summary="Metrics in JSON format")
async def get_metrics_json(
    db: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis_client)
):
    """
    Metrics endpoint in JSON format for debugging and alternative monitoring systems.
    """
    db_health, redis_health, system_info = await get_metrics_data(db, redis)
    
    uptime_seconds = time.time() - _start_time
    
    return {
        "timestamp": datetime.now(timezone.utc),
        "application": {
            "version": "7.0.0",
            "environment": settings.ENVIRONMENT,
            "uptime_seconds": uptime_seconds
        },
        "services": {
            "database": db_health,
            "redis": redis_health
        },
        "system": system_info
    }