"""
External Trigger API for WinTestLab v7

External API endpoints for CI/CD systems to trigger pipelines,
submit webhooks, and interact with WinTestLab programmatically.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, Depends, Request, Header, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
import hashlib
import hmac

from services.cicd_integration_service import cicd_integration_service
from services.pipeline_service import pipeline_service
from services.webhook_handlers import webhook_processor
from services.job_queue_service import job_queue_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/external", tags=["External CI/CD Triggers"])

# Security
security = HTTPBearer(auto_error=False)


# Pydantic models
class WebhookPayload(BaseModel):
    """Generic webhook payload"""
    event_type: Optional[str] = Field(None, description="Event type")
    data: Dict[str, Any] = Field(..., description="Webhook payload data")
    timestamp: Optional[str] = Field(None, description="Event timestamp")


class TriggerPipelineRequest(BaseModel):
    """External pipeline trigger request"""
    pipeline_name: str = Field(..., description="Pipeline configuration name")
    platform_name: str = Field(..., description="Platform name")
    trigger_data: Dict[str, Any] = Field(..., description="Trigger data")
    environment: Optional[str] = Field("default", description="Target environment")
    priority: int = Field(5, ge=1, le=10, description="Job priority")
    external_execution_id: Optional[str] = Field(None, description="External execution ID")


class TestExecutionRequest(BaseModel):
    """External test execution request"""
    test_suite: str = Field(..., description="Test suite to execute")
    environment: str = Field(default="default", description="Test environment")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Test parameters")
    priority: int = Field(5, ge=1, le=10, description="Job priority")
    callback_url: Optional[str] = Field(None, description="Callback URL for results")


class StatusQueryRequest(BaseModel):
    """Status query request"""
    execution_id: Optional[str] = Field(None, description="Pipeline execution ID")
    job_id: Optional[int] = Field(None, description="Job ID")
    platform_name: Optional[str] = Field(None, description="Platform name")


# Authentication helper
async def verify_api_key(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify API key for external access"""
    if not credentials:
        raise HTTPException(status_code=401, detail="API key required")
    
    # In a real implementation, verify the API key against a database
    # For now, we'll use a simple check
    valid_keys = ["wintestlab-external-api-key", "test-api-key"]
    
    if credentials.credentials not in valid_keys:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    return credentials.credentials


# Rate limiting helper (placeholder)
async def check_rate_limit(api_key: str):
    """Check rate limiting for API key"""
    # In a real implementation, implement rate limiting
    # For now, this is a placeholder
    pass


# Webhook Endpoints
@router.post("/webhooks/{platform_name}")
async def receive_webhook(
    platform_name: str,
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: Optional[str] = Header(None),
    x_gitlab_token: Optional[str] = Header(None),
    x_github_event: Optional[str] = Header(None),
    x_github_delivery: Optional[str] = Header(None),
    user_agent: Optional[str] = Header(None)
):
    """
    Receive webhook from external CI/CD platform
    
    This endpoint accepts webhooks from various platforms:
    - GitHub (with signature verification)
    - GitLab (with token verification)
    - Jenkins (basic authentication)
    - Azure DevOps (custom verification)
    - Other platforms (configurable)
    """
    try:
        # Get request body
        body = await request.body()
        payload = await request.json()
        
        # Extract headers
        headers = dict(request.headers)
        
        # Get client IP
        client_ip = request.client.host if request.client else None
        
        # Process webhook
        result = await cicd_integration_service.process_webhook(
            platform_name=platform_name,
            headers=headers,
            payload=payload,
            source_ip=client_ip
        )
        
        logger.info(f"Webhook received from {platform_name}: {result}")
        
        return {
            "status": "received",
            "platform": platform_name,
            "event_id": result.get("event_id"),
            "event_type": result.get("event_type"),
            "signature_verified": result.get("signature_verified"),
            "received_at": datetime.utcnow().isoformat()
        }
        
    except ValueError as e:
        logger.warning(f"Invalid webhook from {platform_name}: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Webhook processing error for {platform_name}: {e}")
        raise HTTPException(status_code=500, detail="Webhook processing failed")


@router.post("/webhooks/{platform_name}/test")
async def test_webhook(
    platform_name: str,
    payload: WebhookPayload,
    api_key: str = Depends(verify_api_key)
):
    """
    Test webhook processing without triggering actual pipelines
    
    Useful for testing webhook configuration and payload parsing
    """
    try:
        await check_rate_limit(api_key)
        
        # Process webhook with test flag
        headers = {
            "user-agent": "WinTestLab-Test",
            "x-test-webhook": "true"
        }
        
        # Use webhook processor to parse and validate
        result = await webhook_processor.process_webhook(
            platform_type=platform_name,
            headers=headers,
            payload=payload.data
        )
        
        return {
            "status": "test_completed",
            "platform_type": result["platform_type"],
            "event_type": result["event_type"],
            "should_process": result["should_process"],
            "signature_verified": result["signature_verified"],
            "event_data": result["event_data"],
            "processed_at": result["processed_at"]
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Webhook test error: {e}")
        raise HTTPException(status_code=500, detail="Webhook test failed")


# Pipeline Trigger Endpoints
@router.post("/trigger/pipeline")
async def trigger_pipeline_external(
    request: TriggerPipelineRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key)
):
    """
    Trigger a pipeline execution from external CI/CD system
    
    This endpoint allows external systems to programmatically trigger
    WinTestLab pipeline executions with custom parameters.
    """
    try:
        await check_rate_limit(api_key)
        
        # Find pipeline configuration by name and platform
        pipeline_configs = await pipeline_service.get_pipeline_configs(
            platform_id=None,  # Search all platforms
            active_only=True
        )
        
        # Find matching pipeline
        target_config = None
        for config in pipeline_configs:
            if (config["name"] == request.pipeline_name and 
                config.get("platform_name") == request.platform_name):
                target_config = config
                break
        
        if not target_config:
            raise HTTPException(
                status_code=404,
                detail=f"Pipeline '{request.pipeline_name}' not found on platform '{request.platform_name}'"
            )
        
        # Trigger pipeline
        execution_result = await pipeline_service.trigger_pipeline(
            pipeline_config_id=target_config["id"],
            trigger_type="api",
            trigger_data={
                **request.trigger_data,
                "api_key": api_key,
                "external_trigger": True,
                "triggered_at": datetime.utcnow().isoformat()
            },
            environment=request.environment,
            external_execution_id=request.external_execution_id
        )
        
        logger.info(f"External pipeline trigger: {request.pipeline_name} -> {execution_result['execution_id']}")
        
        return {
            "status": "triggered",
            "execution_id": execution_result["execution_id"],
            "pipeline_config_id": execution_result["pipeline_config_id"],
            "pipeline_name": request.pipeline_name,
            "platform_name": request.platform_name,
            "environment": request.environment,
            "triggered_at": execution_result["created_at"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"External pipeline trigger error: {e}")
        raise HTTPException(status_code=500, detail="Pipeline trigger failed")


@router.post("/trigger/test")
async def trigger_test_execution(
    request: TestExecutionRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key)
):
    """
    Trigger test execution from external system
    
    Allows external systems to run specific test suites
    with custom parameters and environments.
    """
    try:
        await check_rate_limit(api_key)
        
        # Create test execution job
        job_data = {
            "test_suite": request.test_suite,
            "environment": request.environment,
            "parameters": request.parameters,
            "callback_url": request.callback_url,
            "external_trigger": True,
            "api_key": api_key,
            "triggered_at": datetime.utcnow().isoformat()
        }
        
        job_result = await job_queue_service.add_job(
            job_type="test_execution",
            job_name=f"External Test: {request.test_suite}",
            job_data=job_data,
            priority=request.priority
        )
        
        logger.info(f"External test execution triggered: {request.test_suite}")
        
        return {
            "status": "queued",
            "job_id": job_result["id"],
            "test_suite": request.test_suite,
            "environment": request.environment,
            "priority": request.priority,
            "queued_at": job_result["created_at"]
        }
        
    except Exception as e:
        logger.error(f"External test trigger error: {e}")
        raise HTTPException(status_code=500, detail="Test execution trigger failed")


# Status Query Endpoints
@router.get("/status/pipeline/{execution_id}")
async def get_pipeline_status(
    execution_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Get pipeline execution status"""
    try:
        await check_rate_limit(api_key)
        
        execution = await pipeline_service.get_pipeline_execution(execution_id)
        
        return {
            "execution_id": execution_id,
            "status": execution["status"],
            "success": execution["success"],
            "started_at": execution["started_at"],
            "completed_at": execution["completed_at"],
            "duration_seconds": execution["duration_seconds"],
            "trigger_type": execution["trigger_type"],
            "branch": execution["branch"],
            "commit_hash": execution["commit_hash"],
            "test_results": execution["test_results"],
            "tests_total": execution["tests_total"],
            "tests_passed": execution["tests_passed"],
            "tests_failed": execution["tests_failed"],
            "error_message": execution["error_message"]
        }
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Pipeline status query error: {e}")
        raise HTTPException(status_code=500, detail="Status query failed")


@router.get("/status/job/{job_id}")
async def get_job_status(
    job_id: int,
    api_key: str = Depends(verify_api_key)
):
    """Get job status"""
    try:
        await check_rate_limit(api_key)
        
        jobs = await job_queue_service.get_jobs(limit=1000)  # Get all jobs for search
        target_job = None
        
        for job in jobs:
            if job["id"] == job_id:
                target_job = job
                break
        
        if not target_job:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
        
        return {
            "job_id": job_id,
            "job_type": target_job["job_type"],
            "job_name": target_job["job_name"],
            "status": target_job["status"],
            "priority": target_job["priority"],
            "scheduled_time": target_job["scheduled_time"],
            "started_at": target_job["started_at"],
            "completed_at": target_job["completed_at"],
            "attempts": target_job["attempts"],
            "max_attempts": target_job["max_attempts"],
            "progress_percentage": target_job["progress_percentage"],
            "current_step": target_job["current_step"],
            "worker_id": target_job["worker_id"],
            "last_error": target_job["last_error"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Job status query error: {e}")
        raise HTTPException(status_code=500, detail="Job status query failed")


@router.get("/status/platform/{platform_name}")
async def get_platform_status(
    platform_name: str,
    api_key: str = Depends(verify_api_key)
):
    """Get platform status and recent activity"""
    try:
        await check_rate_limit(api_key)
        
        # Get platform information
        platforms = await cicd_integration_service.get_platforms(active_only=False)
        target_platform = None
        
        for platform in platforms:
            if platform["name"] == platform_name:
                target_platform = platform
                break
        
        if not target_platform:
            raise HTTPException(status_code=404, detail=f"Platform '{platform_name}' not found")
        
        # Get recent executions for this platform
        pipeline_configs = await pipeline_service.get_pipeline_configs(
            platform_id=target_platform["id"],
            active_only=False
        )
        
        recent_executions = await pipeline_service.get_pipeline_executions(limit=10)
        platform_executions = [
            exec for exec in recent_executions
            if any(config["id"] == exec["pipeline_config_id"] for config in pipeline_configs)
        ]
        
        return {
            "platform_name": platform_name,
            "platform_id": target_platform["id"],
            "platform_type": target_platform["platform_type"],
            "health_status": target_platform["health_status"],
            "is_active": target_platform["is_active"],
            "last_health_check": target_platform["last_health_check"],
            "last_successful_job": target_platform["last_successful_job"],
            "pipeline_configs_count": len(pipeline_configs),
            "recent_executions": platform_executions[:5],  # Last 5 executions
            "capabilities": {
                "supports_parallel_jobs": target_platform["supports_parallel_jobs"],
                "supports_test_reports": target_platform["supports_test_reports"],
                "supports_artifacts": target_platform["supports_artifacts"]
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Platform status query error: {e}")
        raise HTTPException(status_code=500, detail="Platform status query failed")


# Health and Monitoring Endpoints
@router.get("/health")
async def external_api_health():
    """External API health check"""
    try:
        # Check job queue status
        queue_status = await job_queue_service.get_queue_status()
        
        # Check platform count
        platforms = await cicd_integration_service.get_platforms(active_only=True)
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "api_version": "1.0",
            "queue_status": {
                "pending_jobs": queue_status["queue_depth"]["pending"],
                "running_jobs": queue_status["queue_depth"]["running"],
                "workers_active": queue_status["workers"]["active"],
                "workers_running": queue_status["workers"]["running"]
            },
            "platforms": {
                "total_active": len(platforms),
                "healthy_count": len([p for p in platforms if p["health_status"] == "healthy"])
            }
        }
        
    except Exception as e:
        logger.error(f"External API health check error: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }


@router.get("/version")
async def api_version():
    """Get API version information"""
    return {
        "api_version": "1.0.0",
        "service": "WinTestLab v7 External API",
        "features": [
            "webhook_processing",
            "pipeline_triggers",
            "test_execution",
            "status_queries",
            "artifact_access"
        ],
        "supported_platforms": [
            "github",
            "gitlab", 
            "jenkins",
            "azure_devops",
            "circleci",
            "custom"
        ]
    }