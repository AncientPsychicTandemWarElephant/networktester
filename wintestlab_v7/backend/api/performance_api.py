"""
Performance Monitoring API endpoints for WinTestLab v7.

Provides REST API for performance metrics, resource management, and alerts.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Body, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db_session
from core.security import get_current_user
from models.user import User
from models.performance_models import (
    MetricType, ResourceType, AlertLevel, AlertStatus, SystemHealthStatus
)
from services.performance_monitor_service import performance_monitor
from services.resource_manager_service import resource_manager, AllocationRequest
from services.alert_engine_service import alert_engine


logger = logging.getLogger(__name__)


# Pydantic models for API
class MetricResponse(BaseModel):
    """Response model for performance metrics."""
    id: int
    metric_type: str
    metric_name: str
    metric_value: float
    metric_unit: Optional[str]
    source_component: Optional[str]
    timestamp: str
    tags: Optional[Dict[str, Any]]
    metadata: Optional[Dict[str, Any]]


class CurrentMetricsResponse(BaseModel):
    """Response model for current system metrics."""
    timestamp: str
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_total_gb: float
    disk_usage: Dict[str, Any]
    network_io: Dict[str, Any]
    load_average: Optional[List[float]]
    uptime_seconds: int
    process_count: int
    temperature: Optional[float]
    health_score: float


class ResourceUsageResponse(BaseModel):
    """Response model for resource usage."""
    timestamp: str
    pools: Dict[str, Any]
    system_metrics: Dict[str, Any]
    active_reservations: List[Dict[str, Any]]


class ResourceReservationRequest(BaseModel):
    """Request model for resource reservation."""
    resource_type: str = Field(..., description="Type of resource to reserve")
    amount: float = Field(..., description="Amount of resource to reserve")
    duration_minutes: Optional[int] = Field(None, description="Duration in minutes")
    priority: int = Field(5, description="Priority level (1-10)")
    purpose: str = Field(..., description="Purpose of reservation")
    test_execution_id: Optional[int] = Field(None, description="Associated test execution ID")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class ResourceReservationResponse(BaseModel):
    """Response model for resource reservation."""
    reservation_id: str
    success: bool
    message: str


class PerformanceBaselineRequest(BaseModel):
    """Request model for creating performance baseline."""
    baseline_name: str = Field(..., description="Unique name for baseline")
    metric_type: str = Field(..., description="Type of metric")
    metric_name: str = Field(..., description="Name of metric")
    baseline_value: float = Field(..., description="Baseline value")
    tolerance_percentage: float = Field(10.0, description="Tolerance percentage")
    description: Optional[str] = Field(None, description="Description of baseline")
    environment: Optional[str] = Field(None, description="Environment name")


class AlertResponse(BaseModel):
    """Response model for alerts."""
    alert_id: str
    title: str
    description: str
    alert_level: str
    status: str
    metric_value: float
    threshold_value: float
    first_occurred: str
    last_occurred: str
    occurrence_count: int
    escalated: bool
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[str]
    remediation_attempted: bool
    metadata: Optional[Dict[str, Any]]


class AlertAcknowledgeRequest(BaseModel):
    """Request model for acknowledging alerts."""
    alert_id: str = Field(..., description="Alert ID to acknowledge")
    comment: Optional[str] = Field(None, description="Optional comment")


class SystemHealthResponse(BaseModel):
    """Response model for system health."""
    timestamp: str
    overall_status: str
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    network_io: Optional[float]
    active_processes: int
    test_executions_running: int
    system_load: Optional[float]
    uptime_seconds: Optional[int]
    temperature: Optional[float]
    health_score: float
    details: Optional[Dict[str, Any]]


class AlertThresholdRequest(BaseModel):
    """Request model for creating alert thresholds."""
    threshold_name: str = Field(..., description="Unique name for threshold")
    metric_type: str = Field(..., description="Type of metric to monitor")
    metric_name: str = Field(..., description="Name of metric to monitor")
    warning_threshold: Optional[float] = Field(None, description="Warning level threshold")
    critical_threshold: Optional[float] = Field(None, description="Critical level threshold")
    emergency_threshold: Optional[float] = Field(None, description="Emergency level threshold")
    operator: str = Field(">=", description="Comparison operator")
    cooldown_minutes: int = Field(5, description="Cooldown period between alerts")
    auto_resolve: bool = Field(True, description="Whether to auto-resolve alerts")
    notification_channels: Optional[Dict[str, Any]] = Field(None, description="Notification configuration")
    remediation_actions: Optional[List[Dict[str, Any]]] = Field(None, description="Remediation actions")


# Create router
router = APIRouter(prefix="/api/performance", tags=["performance"])


@router.get("/metrics", response_model=CurrentMetricsResponse)
async def get_current_metrics(
    current_user: User = Depends(get_current_user)
):
    """
    Get current system performance metrics.
    
    Returns real-time system metrics including CPU, memory, disk, and network usage.
    """
    try:
        metrics = await performance_monitor.get_current_metrics()
        return CurrentMetricsResponse(**metrics)
        
    except Exception as e:
        logger.error(f"Error getting current metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get current metrics")


@router.get("/history", response_model=List[MetricResponse])
async def get_metrics_history(
    metric_type: Optional[str] = Query(None, description="Filter by metric type"),
    hours: int = Query(24, description="Number of hours to look back"),
    limit: int = Query(1000, description="Maximum number of records"),
    current_user: User = Depends(get_current_user)
):
    """
    Get historical performance metrics.
    
    Retrieves historical metrics with optional filtering by type and time range.
    """
    try:
        metrics = await performance_monitor.get_metrics_history(
            metric_type=metric_type,
            hours=hours,
            limit=limit
        )
        
        return [MetricResponse(**metric) for metric in metrics]
        
    except Exception as e:
        logger.error(f"Error getting metrics history: {e}")
        raise HTTPException(status_code=500, detail="Failed to get metrics history")


@router.post("/baseline")
async def create_performance_baseline(
    baseline_request: PerformanceBaselineRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Create a performance baseline for comparison.
    
    Establishes baseline values for performance metrics to compare against future measurements.
    """
    try:
        from models.performance_models import PerformanceBaseline
        from sqlalchemy import select
        
        # Check if baseline already exists
        result = await db.execute(
            select(PerformanceBaseline).where(
                PerformanceBaseline.baseline_name == baseline_request.baseline_name
            )
        )
        existing_baseline = result.scalar_one_or_none()
        
        if existing_baseline:
            raise HTTPException(
                status_code=400, 
                detail=f"Baseline '{baseline_request.baseline_name}' already exists"
            )
        
        # Create new baseline
        baseline = PerformanceBaseline(
            baseline_name=baseline_request.baseline_name,
            metric_type=MetricType(baseline_request.metric_type),
            metric_name=baseline_request.metric_name,
            baseline_value=baseline_request.baseline_value,
            tolerance_percentage=baseline_request.tolerance_percentage,
            description=baseline_request.description,
            environment=baseline_request.environment,
            created_by=current_user.username
        )
        
        db.add(baseline)
        await db.commit()
        await db.refresh(baseline)
        
        logger.info(f"Created performance baseline: {baseline_request.baseline_name}")
        
        return {
            "baseline_id": baseline.id,
            "baseline_name": baseline.baseline_name,
            "message": "Baseline created successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating baseline: {e}")
        raise HTTPException(status_code=500, detail="Failed to create baseline")


@router.get("/resources/usage", response_model=ResourceUsageResponse)
async def get_resource_usage(
    current_user: User = Depends(get_current_user)
):
    """
    Get current resource usage across all pools.
    
    Returns comprehensive resource usage information including allocations and reservations.
    """
    try:
        usage = await resource_manager.get_resource_usage()
        return ResourceUsageResponse(**usage)
        
    except Exception as e:
        logger.error(f"Error getting resource usage: {e}")
        raise HTTPException(status_code=500, detail="Failed to get resource usage")


@router.post("/resources/reserve", response_model=ResourceReservationResponse)
async def reserve_resources(
    reservation_request: ResourceReservationRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Reserve resources for test execution or other purposes.
    
    Creates a resource reservation to ensure availability for critical operations.
    """
    try:
        # Validate resource type
        try:
            resource_type = ResourceType(reservation_request.resource_type)
        except ValueError:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid resource type: {reservation_request.resource_type}"
            )
        
        # Create allocation request
        allocation_request = AllocationRequest(
            resource_type=resource_type,
            amount=reservation_request.amount,
            duration_minutes=reservation_request.duration_minutes,
            priority=reservation_request.priority,
            requester=current_user.username,
            purpose=reservation_request.purpose,
            test_execution_id=reservation_request.test_execution_id,
            metadata=reservation_request.metadata
        )
        
        # Reserve resources
        reservation_id = await resource_manager.reserve_resources(allocation_request)
        
        if reservation_id:
            return ResourceReservationResponse(
                reservation_id=reservation_id,
                success=True,
                message="Resources reserved successfully"
            )
        else:
            return ResourceReservationResponse(
                reservation_id="",
                success=False,
                message="Insufficient resources available"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reserving resources: {e}")
        raise HTTPException(status_code=500, detail="Failed to reserve resources")


@router.delete("/resources/reserve/{reservation_id}")
async def release_reservation(
    reservation_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Release a resource reservation.
    
    Frees up previously reserved resources for other uses.
    """
    try:
        success = await resource_manager.release_reservation(reservation_id)
        
        if success:
            return {"message": "Reservation released successfully"}
        else:
            raise HTTPException(
                status_code=404, 
                detail="Reservation not found or already released"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error releasing reservation: {e}")
        raise HTTPException(status_code=500, detail="Failed to release reservation")


@router.get("/alerts/active", response_model=List[AlertResponse])
async def get_active_alerts(
    limit: int = Query(50, description="Maximum number of alerts to return"),
    current_user: User = Depends(get_current_user)
):
    """
    Get active performance alerts.
    
    Returns currently active or acknowledged alerts in the system.
    """
    try:
        alerts = await alert_engine.get_active_alerts(limit=limit)
        return [AlertResponse(**alert) for alert in alerts]
        
    except Exception as e:
        logger.error(f"Error getting active alerts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get active alerts")


@router.post("/alerts/acknowledge")
async def acknowledge_alert(
    acknowledge_request: AlertAcknowledgeRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Acknowledge a performance alert.
    
    Marks an alert as acknowledged by the current user.
    """
    try:
        success = await alert_engine.acknowledge_alert(
            acknowledge_request.alert_id,
            current_user.username
        )
        
        if success:
            return {"message": "Alert acknowledged successfully"}
        else:
            raise HTTPException(
                status_code=404, 
                detail="Alert not found or not in acknowledgeable state"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error acknowledging alert: {e}")
        raise HTTPException(status_code=500, detail="Failed to acknowledge alert")


@router.get("/health/system", response_model=SystemHealthResponse)
async def get_system_health(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Get current system health status.
    
    Returns comprehensive system health information including overall status and metrics.
    """
    try:
        from models.performance_models import SystemHealthSnapshot
        from sqlalchemy import desc
        
        # Get latest health snapshot
        result = await db.execute(
            select(SystemHealthSnapshot)
            .order_by(desc(SystemHealthSnapshot.timestamp))
            .limit(1)
        )
        latest_snapshot = result.scalar_one_or_none()
        
        if not latest_snapshot:
            # If no snapshot exists, create one from current metrics
            metrics = await performance_monitor.get_current_metrics()
            
            return SystemHealthResponse(
                timestamp=metrics["timestamp"],
                overall_status="unknown",
                cpu_usage=metrics["cpu_percent"],
                memory_usage=metrics["memory_percent"],
                disk_usage=0.0,  # Would need to calculate average
                network_io=0.0,
                active_processes=metrics["process_count"],
                test_executions_running=0,
                system_load=metrics.get("load_average", [0])[0] if metrics.get("load_average") else None,
                uptime_seconds=metrics["uptime_seconds"],
                temperature=metrics["temperature"],
                health_score=metrics["health_score"],
                details={}
            )
        
        return SystemHealthResponse(
            timestamp=latest_snapshot.timestamp.isoformat(),
            overall_status=latest_snapshot.overall_status.value,
            cpu_usage=latest_snapshot.cpu_usage,
            memory_usage=latest_snapshot.memory_usage,
            disk_usage=latest_snapshot.disk_usage,
            network_io=latest_snapshot.network_io,
            active_processes=latest_snapshot.active_processes,
            test_executions_running=latest_snapshot.test_executions_running,
            system_load=latest_snapshot.system_load,
            uptime_seconds=latest_snapshot.uptime_seconds,
            temperature=latest_snapshot.temperature,
            health_score=latest_snapshot.health_score,
            details=latest_snapshot.details
        )
        
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        raise HTTPException(status_code=500, detail="Failed to get system health")


@router.post("/alerts/threshold")
async def create_alert_threshold(
    threshold_request: AlertThresholdRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Create a new alert threshold.
    
    Sets up monitoring thresholds that will trigger alerts when exceeded.
    """
    try:
        # Validate metric type
        try:
            metric_type = MetricType(threshold_request.metric_type)
        except ValueError:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid metric type: {threshold_request.metric_type}"
            )
        
        threshold_id = await alert_engine.create_threshold(
            threshold_name=threshold_request.threshold_name,
            metric_type=metric_type,
            metric_name=threshold_request.metric_name,
            warning_threshold=threshold_request.warning_threshold,
            critical_threshold=threshold_request.critical_threshold,
            emergency_threshold=threshold_request.emergency_threshold,
            operator=threshold_request.operator,
            cooldown_minutes=threshold_request.cooldown_minutes,
            auto_resolve=threshold_request.auto_resolve,
            notification_channels=threshold_request.notification_channels,
            remediation_actions=threshold_request.remediation_actions
        )
        
        return {
            "threshold_id": threshold_id,
            "threshold_name": threshold_request.threshold_name,
            "message": "Alert threshold created successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating alert threshold: {e}")
        raise HTTPException(status_code=500, detail="Failed to create alert threshold")


@router.post("/optimize/memory")
async def optimize_memory(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """
    Trigger memory optimization.
    
    Performs memory cleanup and optimization operations.
    """
    try:
        # Run optimization in background
        background_tasks.add_task(resource_manager.optimize_memory_usage)
        
        return {"message": "Memory optimization started"}
        
    except Exception as e:
        logger.error(f"Error starting memory optimization: {e}")
        raise HTTPException(status_code=500, detail="Failed to start memory optimization")


@router.post("/optimize/workload")
async def balance_workload(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """
    Trigger workload balancing.
    
    Balances workload across available system resources.
    """
    try:
        # Run balancing in background
        background_tasks.add_task(resource_manager.balance_workload)
        
        return {"message": "Workload balancing started"}
        
    except Exception as e:
        logger.error(f"Error starting workload balancing: {e}")
        raise HTTPException(status_code=500, detail="Failed to start workload balancing")


@router.get("/metrics/types")
async def get_metric_types(
    current_user: User = Depends(get_current_user)
):
    """
    Get available metric types.
    
    Returns list of available metric types for filtering and configuration.
    """
    return {
        "metric_types": [metric_type.value for metric_type in MetricType],
        "resource_types": [resource_type.value for resource_type in ResourceType],
        "alert_levels": [alert_level.value for alert_level in AlertLevel],
        "alert_statuses": [alert_status.value for alert_status in AlertStatus],
        "health_statuses": [health_status.value for health_status in SystemHealthStatus]
    }


@router.delete("/metrics/cleanup")
async def cleanup_old_metrics(
    days: int = Query(30, description="Number of days to keep"),
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user)
):
    """
    Clean up old performance metrics.
    
    Removes performance metrics older than specified number of days.
    """
    try:
        if days < 1:
            raise HTTPException(status_code=400, detail="Days must be at least 1")
        
        # Run cleanup in background
        background_tasks.add_task(performance_monitor.cleanup_old_metrics, days)
        
        return {"message": f"Cleanup of metrics older than {days} days started"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting metrics cleanup: {e}")
        raise HTTPException(status_code=500, detail="Failed to start metrics cleanup")


@router.post("/monitor/process/{pid}")
async def add_process_to_monitor(
    pid: int,
    current_user: User = Depends(get_current_user)
):
    """
    Add a specific process to monitoring.
    
    Includes a process in detailed performance monitoring.
    """
    try:
        await performance_monitor.add_process_to_monitor(pid)
        
        return {"message": f"Process {pid} added to monitoring"}
        
    except Exception as e:
        logger.error(f"Error adding process to monitor: {e}")
        raise HTTPException(status_code=500, detail="Failed to add process to monitoring")


@router.delete("/monitor/process/{pid}")
async def remove_process_from_monitor(
    pid: int,
    current_user: User = Depends(get_current_user)
):
    """
    Remove a process from monitoring.
    
    Stops detailed monitoring of a specific process.
    """
    try:
        await performance_monitor.remove_process_from_monitor(pid)
        
        return {"message": f"Process {pid} removed from monitoring"}
        
    except Exception as e:
        logger.error(f"Error removing process from monitor: {e}")
        raise HTTPException(status_code=500, detail="Failed to remove process from monitoring")


# Export router
__all__ = ["router"]