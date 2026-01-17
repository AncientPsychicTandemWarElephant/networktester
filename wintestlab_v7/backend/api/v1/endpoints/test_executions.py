"""
WinTestLab v7 - Test Execution CRUD Endpoints
Test execution management with real-time updates
"""

import uuid
import asyncio
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks, status
from pydantic import BaseModel, Field, validator
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import get_current_user, check_rate_limit, validate_input_size
from core.database import get_db_session
from .websockets import broadcast_execution_update

router = APIRouter(prefix="/executions", tags=["Test Executions"])


# Pydantic Models
class ExecutionConfig(BaseModel):
    """Test execution configuration"""
    parallel_workers: int = Field(1, ge=1, le=20)
    continue_on_failure: bool = Field(True)
    retry_failed: bool = Field(True)
    max_retries: int = Field(3, ge=0, le=10)
    timeout_seconds: int = Field(3600, ge=60, le=28800)  # 1 minute to 8 hours
    screenshot_on_failure: bool = Field(True)
    record_video: bool = Field(False)
    browser_config: Dict[str, Any] = Field(default_factory=dict)
    environment_variables: Dict[str, str] = Field(default_factory=dict)

    @validator('browser_config')
    def validate_browser_config(cls, v):
        allowed_keys = ['headless', 'viewport', 'user_agent', 'proxy']
        for key in v.keys():
            if key not in allowed_keys:
                raise ValueError(f'Invalid browser config key: {key}')
        return v


class ExecutionRequest(BaseModel):
    """Test execution request model"""
    test_plan_id: str = Field(..., pattern="^[0-9a-fA-F-]{36}$")
    environment_id: str = Field(..., pattern="^[0-9a-fA-F-]{36}$")
    config: ExecutionConfig = Field(default_factory=ExecutionConfig)
    notify_channels: List[str] = Field(default_factory=list, max_items=10)
    tags: List[str] = Field(default_factory=list, max_items=20)
    priority: int = Field(5, ge=1, le=10)
    scheduled_at: Optional[datetime] = None
    test_case_ids: Optional[List[str]] = None  # Execute specific test cases only

    @validator('notify_channels')
    def validate_notify_channels(cls, v):
        allowed_channels = ['email', 'slack', 'webhook', 'sms']
        for channel in v:
            if channel not in allowed_channels:
                raise ValueError(f'Invalid notify channel: {channel}')
        return v

    @validator('tags')
    def validate_tags(cls, v):
        return [tag.strip().lower() for tag in v if tag.strip()]


class TestResultDetail(BaseModel):
    """Individual test result details"""
    id: str
    test_case_id: str
    test_case_name: str
    status: str = Field(..., pattern="^(passed|failed|skipped|error)$")
    duration_ms: int
    attempts: int = 1
    error_message: Optional[str] = None
    error_stack_trace: Optional[str] = None
    screenshots: List[str] = Field(default_factory=list)
    logs: List[str] = Field(default_factory=list)
    performance_metrics: Dict[str, Any] = Field(default_factory=dict)
    started_at: datetime
    completed_at: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ExecutionProgress(BaseModel):
    """Test execution progress information"""
    total: int
    completed: int
    passed: int
    failed: int
    skipped: int
    errors: int
    in_progress: int
    percentage: float
    estimated_remaining_seconds: Optional[int] = None
    current_test_name: Optional[str] = None


class ExecutionResponse(BaseModel):
    """Test execution response model"""
    id: str
    test_plan_id: str
    test_plan_name: str
    environment_id: str
    environment_name: str
    status: str = Field(..., pattern="^(pending|queued|running|completed|failed|cancelled|timeout)$")
    trigger_type: str = Field(..., pattern="^(manual|scheduled|api|ci_cd|webhook)$")
    priority: int
    config: ExecutionConfig
    progress: ExecutionProgress
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    executed_by: str
    tags: List[str]
    results: List[TestResultDetail] = Field(default_factory=list)
    artifacts_count: int = 0
    websocket_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    statistics: Optional[Dict[str, Any]] = None


class ExecutionRetryRequest(BaseModel):
    """Execution retry request model"""
    only_failed: bool = Field(True)
    max_retries: int = Field(3, ge=1, le=10)
    test_case_ids: Optional[List[str]] = None  # Retry specific test cases
    config_overrides: Optional[Dict[str, Any]] = None


class PaginatedExecutionsResponse(BaseModel):
    """Paginated executions response"""
    items: List[ExecutionResponse]
    total: int
    page: int
    pages: int
    limit: int
    has_next: bool
    has_prev: bool


# Background Tasks
async def execute_test_plan(
    execution_id: str,
    test_plan_id: str,
    environment_id: str,
    config: ExecutionConfig,
    user_id: str,
    db: AsyncSession
):
    """Execute test plan in background"""
    try:
        # Update status to running
        await broadcast_execution_update(execution_id, {
            "type": "status_update",
            "execution_id": execution_id,
            "status": "running",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Mock test execution
        total_tests = 25  # Mock total
        
        for i in range(total_tests):
            # Simulate test execution time
            await asyncio.sleep(0.5 if config.parallel_workers > 1 else 1)
            
            # Broadcast progress
            await broadcast_execution_update(execution_id, {
                "type": "progress",
                "execution_id": execution_id,
                "progress": {
                    "completed": i + 1,
                    "total": total_tests,
                    "passed": i,  # Mock: most tests pass
                    "failed": 1 if i > 20 else 0,  # Mock: some failures
                    "percentage": ((i + 1) / total_tests) * 100
                },
                "current_test": f"Test Case {i + 1}",
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Broadcast test result
            test_status = "passed" if i < 23 else "failed"  # Mock some failures
            await broadcast_execution_update(execution_id, {
                "type": "test_result",
                "execution_id": execution_id,
                "result": {
                    "test_case_name": f"Test Case {i + 1}",
                    "status": test_status,
                    "duration_ms": 2000,
                    "timestamp": datetime.utcnow().isoformat()
                },
                "timestamp": datetime.utcnow().isoformat()
            })
        
        # Execution completed
        await broadcast_execution_update(execution_id, {
            "type": "execution_completed",
            "execution_id": execution_id,
            "status": "completed",
            "final_results": {
                "total": total_tests,
                "passed": 23,
                "failed": 2,
                "pass_rate": 0.92
            },
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        await broadcast_execution_update(execution_id, {
            "type": "execution_failed",
            "execution_id": execution_id,
            "status": "failed",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        })


# API Endpoints
@router.post("/", response_model=ExecutionResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_test_execution(
    execution_request: ExecutionRequest,
    background_tasks: BackgroundTasks,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Start a new test execution.
    
    Creates and queues a test execution job that will run the specified
    test plan in the target environment. Supports:
    - Parallel execution configuration
    - Retry policies for failed tests
    - Real-time progress updates via WebSocket
    - Multiple notification channels
    """
    # Rate limiting - stricter for executions
    check_rate_limit(current_user, limit=5)  # 5 executions per minute
    
    # Input validation
    validate_input_size(execution_request.dict(), max_size=50000)  # 50KB limit
    
    try:
        execution_id = str(uuid.uuid4())
        
        # Create execution record
        execution = ExecutionResponse(
            id=execution_id,
            test_plan_id=execution_request.test_plan_id,
            test_plan_name="Sample Test Plan",  # Mock - would fetch from DB
            environment_id=execution_request.environment_id,
            environment_name="Development",  # Mock - would fetch from DB
            status="pending",
            trigger_type="manual",
            priority=execution_request.priority,
            config=execution_request.config,
            progress=ExecutionProgress(
                total=25,  # Mock total
                completed=0,
                passed=0,
                failed=0,
                skipped=0,
                errors=0,
                in_progress=0,
                percentage=0.0
            ),
            executed_by=current_user,
            tags=execution_request.tags,
            websocket_url=f"/ws/executions/{execution_id}",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        # Start execution in background
        background_tasks.add_task(
            execute_test_plan,
            execution_id,
            execution_request.test_plan_id,
            execution_request.environment_id,
            execution_request.config,
            current_user,
            db
        )
        
        return execution
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start test execution: {str(e)}"
        )


@router.get("/", response_model=PaginatedExecutionsResponse)
async def list_test_executions(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    status: Optional[str] = Query(None, pattern="^(pending|queued|running|completed|failed|cancelled|timeout)$"),
    test_plan_id: Optional[str] = Query(None, pattern="^[0-9a-fA-F-]{36}$"),
    environment_id: Optional[str] = Query(None, pattern="^[0-9a-fA-F-]{36}$"),
    executed_by: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    sort: str = Query("created_at", pattern="^(created_at|updated_at|started_at|completed_at)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    List test executions with advanced filtering and pagination.
    
    Supports filtering by:
    - Execution status
    - Test plan and environment
    - Execution date range
    - User who executed
    - Tags
    """
    try:
        # Mock executions data
        mock_executions = [
            ExecutionResponse(
                id=str(uuid.uuid4()),
                test_plan_id=str(uuid.uuid4()),
                test_plan_name=f"Test Plan {i}",
                environment_id=str(uuid.uuid4()),
                environment_name="Development",
                status="completed" if i % 2 == 0 else "running",
                trigger_type="manual",
                priority=5,
                config=ExecutionConfig(),
                progress=ExecutionProgress(
                    total=25,
                    completed=25 if i % 2 == 0 else 15,
                    passed=23 if i % 2 == 0 else 13,
                    failed=2 if i % 2 == 0 else 1,
                    skipped=0,
                    errors=0,
                    in_progress=0 if i % 2 == 0 else 1,
                    percentage=100.0 if i % 2 == 0 else 60.0
                ),
                executed_by=current_user,
                tags=["regression", "nightly"],
                artifacts_count=15,
                created_at=datetime.utcnow() - timedelta(days=i),
                updated_at=datetime.utcnow() - timedelta(days=i)
            ) for i in range(1, 51)  # Mock 50 executions
        ]
        
        # Apply filters
        filtered_executions = mock_executions
        if status:
            filtered_executions = [e for e in filtered_executions if e.status == status]
        if test_plan_id:
            filtered_executions = [e for e in filtered_executions if e.test_plan_id == test_plan_id]
        if environment_id:
            filtered_executions = [e for e in filtered_executions if e.environment_id == environment_id]
        if executed_by:
            filtered_executions = [e for e in filtered_executions if e.executed_by == executed_by]
        
        total = len(filtered_executions)
        total_pages = (total + limit - 1) // limit
        
        # Pagination
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        items = filtered_executions[start_idx:end_idx]
        
        return PaginatedExecutionsResponse(
            items=items,
            total=total,
            page=page,
            pages=total_pages,
            limit=limit,
            has_next=page < total_pages,
            has_prev=page > 1
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve executions: {str(e)}"
        )


@router.get("/{execution_id}", response_model=ExecutionResponse)
async def get_test_execution(
    execution_id: str,
    include_results: bool = Query(False, description="Include detailed test results"),
    include_logs: bool = Query(False, description="Include execution logs"),
    include_artifacts: bool = Query(False, description="Include artifact information"),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Get detailed test execution information.
    
    Can optionally include:
    - Detailed test results for each test case
    - Execution logs and debugging information
    - Artifact metadata and download links
    """
    try:
        # Mock execution data
        execution = ExecutionResponse(
            id=execution_id,
            test_plan_id=str(uuid.uuid4()),
            test_plan_name="Sample E2E Test Plan",
            environment_id=str(uuid.uuid4()),
            environment_name="Development",
            status="completed",
            trigger_type="manual",
            priority=5,
            config=ExecutionConfig(),
            progress=ExecutionProgress(
                total=25,
                completed=25,
                passed=23,
                failed=2,
                skipped=0,
                errors=0,
                in_progress=0,
                percentage=100.0
            ),
            started_at=datetime.utcnow() - timedelta(hours=1),
            completed_at=datetime.utcnow() - timedelta(minutes=15),
            duration_ms=2700000,  # 45 minutes
            executed_by=current_user,
            tags=["regression", "critical"],
            artifacts_count=25,
            websocket_url=f"/ws/executions/{execution_id}",
            created_at=datetime.utcnow() - timedelta(hours=1, minutes=5),
            updated_at=datetime.utcnow() - timedelta(minutes=15)
        )
        
        if include_results:
            # Add detailed results
            execution.results = [
                TestResultDetail(
                    id=str(uuid.uuid4()),
                    test_case_id=str(uuid.uuid4()),
                    test_case_name=f"Test Case {i}",
                    status="passed" if i <= 23 else "failed",
                    duration_ms=2000 + (i * 100),
                    screenshots=[f"/artifacts/screenshots/{execution_id}_test_{i}.png"],
                    logs=[f"/artifacts/logs/{execution_id}_test_{i}.log"],
                    performance_metrics={"memory_mb": 45.6, "cpu_percent": 12.3},
                    started_at=datetime.utcnow() - timedelta(minutes=60 - i * 2),
                    completed_at=datetime.utcnow() - timedelta(minutes=58 - i * 2)
                ) for i in range(1, 26)
            ]
        
        if include_artifacts:
            execution.statistics = {
                "artifacts": {
                    "screenshots": 25,
                    "videos": 2,
                    "logs": 25,
                    "reports": 1,
                    "total_size_mb": 156.7
                },
                "performance": {
                    "avg_test_duration_ms": 2150,
                    "fastest_test_ms": 800,
                    "slowest_test_ms": 5200,
                    "parallel_efficiency": 0.85
                }
            }
        
        return execution
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve execution: {str(e)}"
        )


@router.post("/{execution_id}/cancel", response_model=ExecutionResponse)
async def cancel_test_execution(
    execution_id: str,
    reason: Optional[str] = Query(None, max_length=500, description="Cancellation reason"),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Cancel a running test execution.
    
    Gracefully stops the execution, allowing currently running
    tests to complete before marking the execution as cancelled.
    """
    try:
        # Broadcast cancellation request
        await broadcast_execution_update(execution_id, {
            "type": "cancellation_requested",
            "execution_id": execution_id,
            "reason": reason or "User requested cancellation",
            "cancelled_by": current_user,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Mock cancelled execution
        execution = ExecutionResponse(
            id=execution_id,
            test_plan_id=str(uuid.uuid4()),
            test_plan_name="Sample Test Plan",
            environment_id=str(uuid.uuid4()),
            environment_name="Development",
            status="cancelled",
            trigger_type="manual",
            priority=5,
            config=ExecutionConfig(),
            progress=ExecutionProgress(
                total=25,
                completed=15,
                passed=13,
                failed=1,
                skipped=10,  # Remaining tests skipped
                errors=1,
                in_progress=0,
                percentage=60.0
            ),
            started_at=datetime.utcnow() - timedelta(minutes=30),
            completed_at=datetime.utcnow(),
            duration_ms=1800000,  # 30 minutes
            executed_by=current_user,
            tags=["cancelled"],
            created_at=datetime.utcnow() - timedelta(minutes=32),
            updated_at=datetime.utcnow()
        )
        
        return execution
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel execution: {str(e)}"
        )


@router.post("/{execution_id}/retry", response_model=ExecutionResponse, status_code=status.HTTP_202_ACCEPTED)
async def retry_test_execution(
    execution_id: str,
    retry_request: ExecutionRetryRequest,
    background_tasks: BackgroundTasks,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Retry failed tests from a completed execution.
    
    Creates a new execution that runs only the failed test cases
    from the original execution. Useful for addressing flaky tests
    or environment issues.
    """
    # Rate limiting
    check_rate_limit(current_user, limit=10)  # 10 retries per minute
    
    try:
        new_execution_id = str(uuid.uuid4())
        
        # Create retry execution
        retry_execution = ExecutionResponse(
            id=new_execution_id,
            test_plan_id=str(uuid.uuid4()),
            test_plan_name="Retry Execution",
            environment_id=str(uuid.uuid4()),
            environment_name="Development",
            status="pending",
            trigger_type="manual",
            priority=8,  # Higher priority for retries
            config=ExecutionConfig(max_retries=retry_request.max_retries),
            progress=ExecutionProgress(
                total=2 if retry_request.only_failed else 25,  # Mock: 2 failed tests
                completed=0,
                passed=0,
                failed=0,
                skipped=0,
                errors=0,
                in_progress=0,
                percentage=0.0
            ),
            executed_by=current_user,
            tags=["retry", f"original:{execution_id}"],
            websocket_url=f"/ws/executions/{new_execution_id}",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        # Start retry execution in background
        background_tasks.add_task(
            execute_test_plan,
            new_execution_id,
            retry_execution.test_plan_id,
            retry_execution.environment_id,
            retry_execution.config,
            current_user,
            db
        )
        
        return retry_execution
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retry execution: {str(e)}"
        )


@router.delete("/{execution_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_test_execution(
    execution_id: str,
    delete_artifacts: bool = Query(False, description="Also delete associated artifacts"),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session)
):
    """
    Delete test execution record.
    
    Optionally deletes associated artifacts (screenshots, logs, videos).
    Completed executions cannot be deleted if they are referenced by reports.
    """
    try:
        # Mock deletion - in real implementation, check constraints and delete
        pass
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete execution: {str(e)}"
        )
