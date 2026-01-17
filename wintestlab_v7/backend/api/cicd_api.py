"""
CI/CD API Endpoints for WinTestLab v7

REST API endpoints for CI/CD platform management, pipeline configuration,
job queue operations, and build artifact handling.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from fastapi import APIRouter, HTTPException, Depends, File, UploadFile, Form, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import io

from services.cicd_integration_service import cicd_integration_service
from services.pipeline_service import pipeline_service
from services.job_queue_service import job_queue_service
from services.artifact_service import artifact_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/cicd", tags=["CI/CD Integration"])


# Pydantic models for request/response
class PlatformCreateRequest(BaseModel):
    name: str = Field(..., description="Unique platform name")
    platform_type: str = Field(..., description="Platform type (jenkins, github, azure_devops, etc.)")
    display_name: str = Field(..., description="Human-readable display name")
    base_url: str = Field(..., description="Platform base URL")
    auth_type: str = Field(default="token", description="Authentication type")
    auth_config: Dict[str, Any] = Field(..., description="Authentication configuration")
    description: Optional[str] = Field(None, description="Platform description")
    api_endpoint: Optional[str] = Field(None, description="API endpoint URL")
    webhook_url: Optional[str] = Field(None, description="Webhook URL")
    webhook_secret: Optional[str] = Field(None, description="Webhook secret")
    supports_parallel_jobs: bool = Field(default=False, description="Supports parallel job execution")
    supports_test_reports: bool = Field(default=False, description="Supports test report generation")
    supports_artifacts: bool = Field(default=False, description="Supports artifact storage")
    rate_limit_per_hour: Optional[int] = Field(None, description="Rate limit per hour")
    concurrent_job_limit: Optional[int] = Field(None, description="Concurrent job limit")
    is_active: bool = Field(default=True, description="Platform is active")


class PipelineConfigCreateRequest(BaseModel):
    platform_id: int = Field(..., description="Platform ID")
    name: str = Field(..., description="Pipeline configuration name")
    display_name: str = Field(..., description="Pipeline display name")
    pipeline_type: str = Field(..., description="Pipeline type")
    config_data: Dict[str, Any] = Field(..., description="Pipeline configuration data")
    description: Optional[str] = Field(None, description="Pipeline description")
    environment_variables: Optional[Dict[str, Any]] = Field(None, description="Environment variables")
    trigger_events: List[str] = Field(default_factory=list, description="Trigger events")
    trigger_branches: List[str] = Field(default_factory=list, description="Trigger branches")
    trigger_paths: Optional[List[str]] = Field(None, description="Trigger paths")
    parallel_execution: bool = Field(default=False, description="Enable parallel execution")
    max_parallel_jobs: int = Field(default=1, description="Maximum parallel jobs")
    timeout_minutes: int = Field(default=60, description="Timeout in minutes")
    retry_attempts: int = Field(default=0, description="Retry attempts")
    quality_gates: Optional[Dict[str, Any]] = Field(None, description="Quality gates configuration")
    notification_settings: Optional[Dict[str, Any]] = Field(None, description="Notification settings")
    is_active: bool = Field(default=True, description="Pipeline is active")


class PipelineTriggerRequest(BaseModel):
    trigger_type: str = Field(..., description="Trigger type")
    trigger_data: Dict[str, Any] = Field(..., description="Trigger data")
    environment: Optional[str] = Field(None, description="Target environment")
    environment_variables: Optional[Dict[str, Any]] = Field(None, description="Environment variables")
    external_execution_id: Optional[str] = Field(None, description="External execution ID")


class JobCreateRequest(BaseModel):
    job_type: str = Field(..., description="Job type")
    job_name: str = Field(..., description="Job name")
    job_data: Dict[str, Any] = Field(..., description="Job data")
    priority: int = Field(default=5, ge=1, le=10, description="Job priority (1=highest, 10=lowest)")
    scheduled_time: Optional[datetime] = Field(None, description="Scheduled execution time")
    pipeline_config_id: Optional[int] = Field(None, description="Associated pipeline config ID")
    max_attempts: int = Field(default=3, description="Maximum retry attempts")


class ApiKeyCreateRequest(BaseModel):
    platform_id: int = Field(..., description="Platform ID")
    key_name: str = Field(..., description="Key name")
    key_type: str = Field(..., description="Key type")
    key_data: str = Field(..., description="Key data (will be encrypted)")
    description: Optional[str] = Field(None, description="Key description")
    key_permissions: Optional[List[str]] = Field(None, description="Key permissions")
    key_scopes: Optional[List[str]] = Field(None, description="Key scopes")
    expires_at: Optional[datetime] = Field(None, description="Expiration date")
    rotation_schedule_days: Optional[int] = Field(None, description="Rotation schedule in days")


# Platform Management Endpoints
@router.post("/platforms", response_model=Dict[str, Any])
async def create_platform(request: PlatformCreateRequest):
    """Create a new CI/CD platform configuration"""
    try:
        result = await cicd_integration_service.create_platform(
            name=request.name,
            platform_type=request.platform_type,
            display_name=request.display_name,
            base_url=request.base_url,
            auth_config=request.auth_config,
            description=request.description,
            api_endpoint=request.api_endpoint,
            auth_type=request.auth_type,
            webhook_url=request.webhook_url,
            webhook_secret=request.webhook_secret,
            supports_parallel_jobs=request.supports_parallel_jobs,
            supports_test_reports=request.supports_test_reports,
            supports_artifacts=request.supports_artifacts,
            rate_limit_per_hour=request.rate_limit_per_hour,
            concurrent_job_limit=request.concurrent_job_limit,
            is_active=request.is_active
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create platform: {e}")
        raise HTTPException(status_code=500, detail="Failed to create platform")


@router.get("/platforms", response_model=List[Dict[str, Any]])
async def get_platforms(
    active_only: bool = True,
    platform_type: Optional[str] = None
):
    """Get all CI/CD platforms"""
    try:
        return await cicd_integration_service.get_platforms(
            active_only=active_only,
            platform_type=platform_type
        )
    except Exception as e:
        logger.error(f"Failed to get platforms: {e}")
        raise HTTPException(status_code=500, detail="Failed to get platforms")


@router.post("/platforms/{platform_id}/health-check", response_model=Dict[str, str])
async def check_platform_health(platform_id: int):
    """Check platform health status"""
    try:
        health_status = await cicd_integration_service.check_platform_health(platform_id)
        return {"platform_id": platform_id, "health_status": health_status}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to check platform health: {e}")
        raise HTTPException(status_code=500, detail="Failed to check platform health")


# Pipeline Configuration Endpoints
@router.post("/pipeline-configs", response_model=Dict[str, Any])
async def create_pipeline_config(request: PipelineConfigCreateRequest):
    """Create a new pipeline configuration"""
    try:
        result = await pipeline_service.create_pipeline_config(
            platform_id=request.platform_id,
            name=request.name,
            display_name=request.display_name,
            pipeline_type=request.pipeline_type,
            config_data=request.config_data,
            description=request.description,
            environment_variables=request.environment_variables,
            trigger_events=request.trigger_events,
            trigger_branches=request.trigger_branches,
            trigger_paths=request.trigger_paths,
            parallel_execution=request.parallel_execution,
            max_parallel_jobs=request.max_parallel_jobs,
            timeout_minutes=request.timeout_minutes,
            retry_attempts=request.retry_attempts,
            quality_gates=request.quality_gates,
            notification_settings=request.notification_settings,
            is_active=request.is_active
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create pipeline config: {e}")
        raise HTTPException(status_code=500, detail="Failed to create pipeline config")


@router.get("/pipeline-configs", response_model=List[Dict[str, Any]])
async def get_pipeline_configs(
    platform_id: Optional[int] = None,
    pipeline_type: Optional[str] = None,
    active_only: bool = True
):
    """Get pipeline configurations"""
    try:
        return await pipeline_service.get_pipeline_configs(
            platform_id=platform_id,
            pipeline_type=pipeline_type,
            active_only=active_only
        )
    except Exception as e:
        logger.error(f"Failed to get pipeline configs: {e}")
        raise HTTPException(status_code=500, detail="Failed to get pipeline configs")


@router.post("/pipeline-configs/{config_id}/trigger", response_model=Dict[str, Any])
async def trigger_pipeline(config_id: int, request: PipelineTriggerRequest):
    """Trigger a pipeline execution"""
    try:
        result = await pipeline_service.trigger_pipeline(
            pipeline_config_id=config_id,
            trigger_type=request.trigger_type,
            trigger_data=request.trigger_data,
            environment=request.environment,
            environment_variables=request.environment_variables,
            external_execution_id=request.external_execution_id
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to trigger pipeline: {e}")
        raise HTTPException(status_code=500, detail="Failed to trigger pipeline")


@router.get("/executions/{execution_id}", response_model=Dict[str, Any])
async def get_pipeline_execution(execution_id: str):
    """Get pipeline execution details"""
    try:
        return await pipeline_service.get_pipeline_execution(execution_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to get pipeline execution: {e}")
        raise HTTPException(status_code=500, detail="Failed to get pipeline execution")


@router.get("/executions", response_model=List[Dict[str, Any]])
async def get_pipeline_executions(
    pipeline_config_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 50
):
    """Get pipeline executions"""
    try:
        return await pipeline_service.get_pipeline_executions(
            pipeline_config_id=pipeline_config_id,
            status=status,
            limit=limit
        )
    except Exception as e:
        logger.error(f"Failed to get pipeline executions: {e}")
        raise HTTPException(status_code=500, detail="Failed to get pipeline executions")


# Job Queue Endpoints
@router.post("/jobs", response_model=Dict[str, Any])
async def create_job(request: JobCreateRequest):
    """Add a job to the queue"""
    try:
        result = await job_queue_service.add_job(
            job_type=request.job_type,
            job_name=request.job_name,
            job_data=request.job_data,
            priority=request.priority,
            scheduled_time=request.scheduled_time,
            pipeline_config_id=request.pipeline_config_id,
            max_attempts=request.max_attempts
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create job: {e}")
        raise HTTPException(status_code=500, detail="Failed to create job")


@router.get("/jobs", response_model=List[Dict[str, Any]])
async def get_jobs(
    status: Optional[str] = None,
    job_type: Optional[str] = None,
    limit: int = 50
):
    """Get jobs from the queue"""
    try:
        return await job_queue_service.get_jobs(
            status=status,
            job_type=job_type,
            limit=limit
        )
    except Exception as e:
        logger.error(f"Failed to get jobs: {e}")
        raise HTTPException(status_code=500, detail="Failed to get jobs")


@router.get("/jobs/status", response_model=Dict[str, Any])
async def get_queue_status():
    """Get job queue status and statistics"""
    try:
        return await job_queue_service.get_queue_status()
    except Exception as e:
        logger.error(f"Failed to get queue status: {e}")
        raise HTTPException(status_code=500, detail="Failed to get queue status")


@router.post("/jobs/{job_id}/cancel", response_model=Dict[str, Any])
async def cancel_job(job_id: int):
    """Cancel a pending job"""
    try:
        return await job_queue_service.cancel_job(job_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to cancel job: {e}")
        raise HTTPException(status_code=500, detail="Failed to cancel job")


@router.post("/jobs/{job_id}/retry", response_model=Dict[str, Any])
async def retry_job(job_id: int):
    """Retry a failed job"""
    try:
        return await job_queue_service.retry_job(job_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to retry job: {e}")
        raise HTTPException(status_code=500, detail="Failed to retry job")


# Artifact Management Endpoints
@router.post("/artifacts", response_model=Dict[str, Any])
async def upload_artifact(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    name: str = Form(...),
    artifact_type: str = Form(...),
    pipeline_execution_id: Optional[int] = Form(None),
    version: Optional[str] = Form(None),
    display_name: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    retention_days: Optional[int] = Form(30),
    is_public: bool = Form(False),
    tags: Optional[str] = Form(None),  # JSON string
    build_number: Optional[str] = Form(None),
    branch: Optional[str] = Form(None),
    commit_hash: Optional[str] = Form(None)
):
    """Upload a build artifact"""
    try:
        # Read file content
        content = await file.read()
        
        # Parse tags if provided
        parsed_tags = []
        if tags:
            import json
            try:
                parsed_tags = json.loads(tags)
            except json.JSONDecodeError:
                parsed_tags = [tag.strip() for tag in tags.split(",")]
        
        result = await artifact_service.store_artifact(
            name=name,
            file_path=file.filename or name,
            content=content,
            artifact_type=artifact_type,
            pipeline_execution_id=pipeline_execution_id,
            version=version,
            display_name=display_name,
            description=description,
            retention_days=retention_days,
            is_public=is_public,
            tags=parsed_tags,
            build_number=build_number,
            branch=branch,
            commit_hash=commit_hash,
            mime_type=file.content_type
        )
        
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to upload artifact: {e}")
        raise HTTPException(status_code=500, detail="Failed to upload artifact")


@router.get("/artifacts", response_model=List[Dict[str, Any]])
async def get_artifacts(
    pipeline_execution_id: Optional[int] = None,
    artifact_type: Optional[str] = None,
    branch: Optional[str] = None,
    archived: bool = False,
    limit: int = 50
):
    """Get artifacts with optional filtering"""
    try:
        return await artifact_service.get_artifacts(
            pipeline_execution_id=pipeline_execution_id,
            artifact_type=artifact_type,
            branch=branch,
            archived=archived,
            limit=limit
        )
    except Exception as e:
        logger.error(f"Failed to get artifacts: {e}")
        raise HTTPException(status_code=500, detail="Failed to get artifacts")


@router.get("/artifacts/{artifact_id}", response_model=Dict[str, Any])
async def get_artifact(artifact_id: int):
    """Get artifact metadata"""
    try:
        return await artifact_service.get_artifact(artifact_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to get artifact: {e}")
        raise HTTPException(status_code=500, detail="Failed to get artifact")


@router.get("/artifacts/{artifact_id}/download")
async def download_artifact(artifact_id: int):
    """Download artifact content"""
    try:
        content, metadata = await artifact_service.download_artifact(artifact_id)
        
        return StreamingResponse(
            io.BytesIO(content),
            media_type=metadata.get("mime_type", "application/octet-stream"),
            headers={
                "Content-Disposition": f"attachment; filename={metadata['file_name']}",
                "Content-Length": str(metadata["file_size"]),
                "X-Artifact-Name": metadata["name"],
                "X-MD5-Hash": metadata["md5_hash"],
                "X-SHA256-Hash": metadata["sha256_hash"]
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to download artifact: {e}")
        raise HTTPException(status_code=500, detail="Failed to download artifact")


@router.delete("/artifacts/{artifact_id}", response_model=Dict[str, Any])
async def delete_artifact(artifact_id: int):
    """Delete an artifact"""
    try:
        return await artifact_service.delete_artifact(artifact_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to delete artifact: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete artifact")


@router.post("/artifacts/{artifact_id}/archive", response_model=Dict[str, Any])
async def archive_artifact(artifact_id: int):
    """Archive an artifact"""
    try:
        return await artifact_service.archive_artifact(artifact_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to archive artifact: {e}")
        raise HTTPException(status_code=500, detail="Failed to archive artifact")


@router.get("/artifacts/statistics", response_model=Dict[str, Any])
async def get_storage_statistics():
    """Get storage statistics"""
    try:
        return await artifact_service.get_storage_statistics()
    except Exception as e:
        logger.error(f"Failed to get storage statistics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get storage statistics")


# API Key Management Endpoints
@router.post("/api-keys", response_model=Dict[str, Any])
async def create_api_key(request: ApiKeyCreateRequest):
    """Store encrypted API key for platform authentication"""
    try:
        result = await cicd_integration_service.store_api_key(
            platform_id=request.platform_id,
            key_name=request.key_name,
            key_type=request.key_type,
            key_data=request.key_data,
            description=request.description,
            key_permissions=request.key_permissions,
            key_scopes=request.key_scopes,
            expires_at=request.expires_at,
            rotation_schedule_days=request.rotation_schedule_days
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create API key: {e}")
        raise HTTPException(status_code=500, detail="Failed to create API key")


# Management and Maintenance Endpoints
@router.post("/maintenance/cleanup-artifacts", response_model=Dict[str, Any])
async def cleanup_expired_artifacts(background_tasks: BackgroundTasks):
    """Clean up expired artifacts"""
    try:
        # Run cleanup in background
        background_tasks.add_task(artifact_service.cleanup_expired_artifacts)
        return {"message": "Cleanup task started", "started_at": datetime.utcnow().isoformat()}
    except Exception as e:
        logger.error(f"Failed to start cleanup: {e}")
        raise HTTPException(status_code=500, detail="Failed to start cleanup")


@router.post("/maintenance/health-check-all", response_model=Dict[str, Any])
async def health_check_all_platforms(background_tasks: BackgroundTasks):
    """Run health checks for all platforms"""
    try:
        platforms = await cicd_integration_service.get_platforms(active_only=True)
        
        # Schedule health checks for all platforms
        for platform in platforms:
            background_tasks.add_task(
                cicd_integration_service.check_platform_health,
                platform["id"]
            )
        
        return {
            "message": f"Health checks scheduled for {len(platforms)} platforms",
            "started_at": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to schedule health checks: {e}")
        raise HTTPException(status_code=500, detail="Failed to schedule health checks")