"""
WinTestLab v7.0 - Executions Routes
Test execution management endpoints
"""

import logging
import json
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query

from ..models.requests import ExecutionCreate
from ..models.responses import (
    StandardResponse,
    PaginatedResponse,
    ExecutionStatus,
    ExecutionProgress,
)
from ..dependencies import (
    get_database,
    get_current_authenticated_user,
    get_pagination_params,
    PaginationParams,
)
from ...database import DatabaseManager
from ...database.models import User, Test, TestStatus

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=StandardResponse, summary="List Executions")
async def list_executions(
    test_plan_id: Optional[int] = Query(None, description="Filter by test plan ID"),
    status_filter: Optional[str] = Query(
        None, description="Filter by execution status"
    ),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    List test executions with optional filtering and pagination.
    """
    try:
        # Build query filters
        where_clauses = []
        params = []

        if test_plan_id:
            where_clauses.append("test_plan_id = ?")
            params.append(test_plan_id)

        if status_filter:
            where_clauses.append("status = ?")
            params.append(status_filter)

        # Build base query
        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"

        # Get total count for pagination
        count_query = (
            f"SELECT COUNT(*) as count FROM test_executions WHERE {where_clause}"
        )
        count_result = await db.execute_query(
            count_query, tuple(params), fetch_one=True, fetch_all=False
        )
        total_count = count_result["count"] if count_result else 0

        # Get executions
        sort_field = pagination.sort or "created_at"
        allowed_sort_fields = [
            "created_at",
            "started_at",
            "completed_at",
            "status",
            "duration_ms",
        ]
        if sort_field not in allowed_sort_fields:
            sort_field = "created_at"

        query = f"""
            SELECT te.*, tp.name as test_plan_name
            FROM test_executions te
            LEFT JOIN test_plans tp ON te.test_plan_id = tp.id
            WHERE {where_clause}
            ORDER BY {sort_field} {pagination.order.upper()}
            LIMIT ? OFFSET ?
        """
        params.extend([pagination.limit, pagination.offset])

        rows = await db.execute_query(query, tuple(params))

        # Convert to response format
        items = []
        for row in rows:
            # Get execution progress
            progress_query = """
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                    SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) as passed,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed,
                    SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) as skipped
                FROM test_results 
                WHERE execution_id = ?
            """
            progress_row = await db.execute_query(
                progress_query, (row["id"],), fetch_one=True, fetch_all=False
            )

            progress = ExecutionProgress(
                total=progress_row["total"] if progress_row else 0,
                completed=progress_row["completed"] if progress_row else 0,
                passed=progress_row["passed"] if progress_row else 0,
                failed=progress_row["failed"] if progress_row else 0,
                skipped=progress_row["skipped"] if progress_row else 0,
            )

            item_data = {
                "id": row["id"],
                "test_plan_id": row["test_plan_id"],
                "test_plan_name": row["test_plan_name"],
                "status": row["status"],
                "trigger_type": row["trigger_type"],
                "started_at": row["started_at"],
                "completed_at": row["completed_at"],
                "duration_ms": row["duration_ms"],
                "executed_by": row["executed_by"],
                "created_at": row["created_at"],
                "progress": progress.dict(),
            }
            items.append(item_data)

        # Calculate pagination info
        total_pages = (total_count + pagination.limit - 1) // pagination.limit

        paginated_response = PaginatedResponse(
            items=items,
            total=total_count,
            page=pagination.page,
            pages=total_pages,
            limit=pagination.limit,
        )

        return StandardResponse(success=True, data=paginated_response.dict())

    except Exception as e:
        logger.error(f"List executions error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve executions",
        )


@router.post(
    "",
    response_model=StandardResponse,
    status_code=201,
    summary="Start New Execution",
    description="Start a new test execution",
)
async def start_execution(
    execution_data: ExecutionCreate,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Start a new test execution for the specified test plan.
    """
    try:
        # Validate test plan exists
        project = await db.get_project(execution_data.test_plan_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Test plan not found"
            )

        # Check if test plan has test cases
        test_cases = await db.get_test_cases_for_project(execution_data.test_plan_id)
        if not test_cases:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Test plan has no test cases to execute",
            )

        # Create execution instance
        execution = Test(
            test_plan_id=execution_data.test_plan_id,
            environment_id=None,  # Could be added later for environment selection
            status=TestStatus.PENDING,
            trigger_type="manual",
            started_at=None,  # Will be set when execution actually starts
            completed_at=None,
            duration_ms=None,
            config=execution_data.config.dict(),
            executed_by=current_user.id,
            created_at=datetime.now(),
        )

        # Save to database
        created_execution = await db.create_test_execution(execution)
        if not created_execution:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create test execution",
            )

        # Create test result entries for each test case
        for test_case in test_cases:
            test_result_data = {
                "execution_id": created_execution.id,
                "test_case_id": test_case.id,
                "status": TestStatus.PENDING.value,
                "duration_ms": None,
                "attempts": 0,
                "error_message": None,
                "error_stack_trace": None,
                "actual_results": "{}",
                "metadata": "{}",
                "started_at": None,
                "completed_at": None,
            }

            query_builder = db.query_builder
            insert_query = query_builder.build_insert("test_results", test_result_data)
            await db.execute_query(
                insert_query["sql"], insert_query["params"], fetch_all=False
            )

        # Prepare response
        response_data = {
            "id": created_execution.id,
            "test_plan_id": created_execution.test_plan_id,
            "status": created_execution.status.value,
            "created_at": created_execution.created_at.isoformat(),
            "test_cases_count": len(test_cases),
            "websocket_url": f"ws://localhost:3000/api/v1/executions/{created_execution.id}/ws",
        }

        logger.info(
            f"Test execution {created_execution.id} started for plan {execution_data.test_plan_id} by user {current_user.username}"
        )

        return StandardResponse(success=True, data=response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Start execution error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start test execution",
        )


@router.get(
    "/{execution_id}",
    response_model=StandardResponse,
    summary="Get Execution Details",
    description="Get detailed execution information",
)
async def get_execution(
    execution_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Get detailed information about a specific test execution.
    """
    try:
        # Get execution
        query = """
            SELECT te.*, tp.name as test_plan_name, u.username as executed_by_username
            FROM test_executions te
            LEFT JOIN test_plans tp ON te.test_plan_id = tp.id
            LEFT JOIN users u ON te.executed_by = u.id
            WHERE te.id = ?
        """
        row = await db.execute_query(
            query, (execution_id,), fetch_one=True, fetch_all=False
        )

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found"
            )

        # Get test results
        results_query = """
            SELECT tr.*, tc.name as test_case_name, tc.priority
            FROM test_results tr
            JOIN test_cases tc ON tr.test_case_id = tc.id
            WHERE tr.execution_id = ?
            ORDER BY tc.priority DESC, tc.created_at ASC
        """
        result_rows = await db.execute_query(results_query, (execution_id,))

        test_results = []
        for result_row in result_rows:
            test_results.append(
                {
                    "id": result_row["id"],
                    "test_case_id": result_row["test_case_id"],
                    "test_case_name": result_row["test_case_name"],
                    "priority": result_row["priority"],
                    "status": result_row["status"],
                    "duration_ms": result_row["duration_ms"],
                    "attempts": result_row["attempts"],
                    "error_message": result_row["error_message"],
                    "started_at": result_row["started_at"],
                    "completed_at": result_row["completed_at"],
                }
            )

        # Calculate progress
        total_tests = len(test_results)
        completed_tests = len(
            [r for r in test_results if r["status"] in ["passed", "failed", "skipped"]]
        )
        passed_tests = len([r for r in test_results if r["status"] == "passed"])
        failed_tests = len([r for r in test_results if r["status"] == "failed"])
        skipped_tests = len([r for r in test_results if r["status"] == "skipped"])

        progress = ExecutionProgress(
            total=total_tests,
            completed=completed_tests,
            passed=passed_tests,
            failed=failed_tests,
            skipped=skipped_tests,
        )

        # Get current running test
        current_test = None
        running_result = next(
            (r for r in test_results if r["status"] == "running"), None
        )
        if running_result:
            current_test = running_result["test_case_name"]

        # Build detailed response
        execution_status = ExecutionStatus(
            id=row["id"],
            status=row["status"],
            progress=progress,
            started_at=row["started_at"],
            completed_at=row["completed_at"],
            duration_ms=row["duration_ms"],
            current_test=current_test,
            results=test_results,
        )

        response_data = {
            "execution": execution_status.dict(),
            "test_plan": {"id": row["test_plan_id"], "name": row["test_plan_name"]},
            "executed_by": {
                "id": row["executed_by"],
                "username": row["executed_by_username"],
            },
            "config": json.loads(row["config"]) if row["config"] else {},
            "created_at": row["created_at"],
        }

        return StandardResponse(success=True, data=response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get execution error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve execution",
        )


@router.put(
    "/{execution_id}/status",
    response_model=StandardResponse,
    summary="Update Execution Status",
    description="Update execution status",
)
async def update_execution_status(
    execution_id: int,
    status_update: dict,  # Simplified for now - could create proper model
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Update execution status (start, complete, fail, etc.).
    """
    try:
        # Validate execution exists
        query = "SELECT * FROM test_executions WHERE id = ?"
        row = await db.execute_query(
            query, (execution_id,), fetch_one=True, fetch_all=False
        )

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found"
            )

        new_status = status_update.get("status")
        if not new_status:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Status is required"
            )

        # Validate status transition
        current_status = row["status"]
        valid_transitions = {
            "pending": ["running", "cancelled"],
            "running": ["completed", "failed", "cancelled"],
            "completed": [],  # Terminal state
            "failed": [],  # Terminal state
            "cancelled": [],  # Terminal state
        }

        if new_status not in valid_transitions.get(current_status, []):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status transition from {current_status} to {new_status}",
            )

        # Build update data
        update_data = {"status": new_status}

        if new_status == "running" and not row["started_at"]:
            update_data["started_at"] = datetime.now().isoformat()

        if new_status in ["completed", "failed", "cancelled"]:
            if not row["completed_at"]:
                update_data["completed_at"] = datetime.now().isoformat()

            # Calculate duration if we have start time
            if row["started_at"] and not row["duration_ms"]:
                started = datetime.fromisoformat(row["started_at"])
                completed = datetime.now()
                duration_ms = int((completed - started).total_seconds() * 1000)
                update_data["duration_ms"] = duration_ms

        # Execute update
        query_builder = db.query_builder
        update_query = query_builder.build_update(
            "test_executions", update_data, {"id": execution_id}
        )
        result = await db.execute_query(
            update_query["sql"], update_query["params"], fetch_all=False
        )

        if result == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update execution status",
            )

        logger.info(
            f"Execution {execution_id} status updated to {new_status} by user {current_user.username}"
        )

        return StandardResponse(
            success=True,
            data={"id": execution_id, "status": new_status, "updated": True},
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update execution status error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update execution status",
        )


@router.post(
    "/{execution_id}/stop",
    response_model=StandardResponse,
    summary="Stop Execution",
    description="Stop running execution",
)
async def stop_execution(
    execution_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Stop a running test execution.
    """
    try:
        # Validate execution exists and is running
        query = "SELECT * FROM test_executions WHERE id = ?"
        row = await db.execute_query(
            query, (execution_id,), fetch_one=True, fetch_all=False
        )

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found"
            )

        if row["status"] not in ["running", "pending"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only stop running or pending executions",
            )

        # Update execution status to cancelled
        now = datetime.now()
        update_data = {"status": "cancelled", "completed_at": now.isoformat()}

        # Calculate duration if we have start time
        if row["started_at"]:
            started = datetime.fromisoformat(row["started_at"])
            duration_ms = int((now - started).total_seconds() * 1000)
            update_data["duration_ms"] = duration_ms

        # Update execution
        query_builder = db.query_builder
        update_query = query_builder.build_update(
            "test_executions", update_data, {"id": execution_id}
        )
        await db.execute_query(
            update_query["sql"], update_query["params"], fetch_all=False
        )

        # Cancel any running test results
        cancel_results_query = """
            UPDATE test_results 
            SET status = 'cancelled', completed_at = ? 
            WHERE execution_id = ? AND status IN ('pending', 'running')
        """
        await db.execute_query(
            cancel_results_query, (now.isoformat(), execution_id), fetch_all=False
        )

        logger.info(f"Execution {execution_id} stopped by user {current_user.username}")

        return StandardResponse(
            success=True,
            data={"id": execution_id, "status": "cancelled", "stopped": True},
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Stop execution error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to stop execution",
        )


@router.get(
    "/{execution_id}/results",
    response_model=StandardResponse,
    summary="Get Execution Results",
    description="Get detailed execution results",
)
async def get_execution_results(
    execution_id: int,
    include_steps: bool = Query(False, description="Include test step results"),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Get detailed execution results with optional test step details.
    """
    try:
        # Validate execution exists
        execution_query = "SELECT * FROM test_executions WHERE id = ?"
        execution_row = await db.execute_query(
            execution_query, (execution_id,), fetch_one=True, fetch_all=False
        )

        if not execution_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found"
            )

        # Get test results with case details
        results_query = """
            SELECT tr.*, tc.name as test_case_name, tc.description, tc.priority
            FROM test_results tr
            JOIN test_cases tc ON tr.test_case_id = tc.id
            WHERE tr.execution_id = ?
            ORDER BY tc.priority DESC, tr.started_at ASC
        """
        result_rows = await db.execute_query(results_query, (execution_id,))

        results = []
        for result_row in result_rows:
            result_data = {
                "id": result_row["id"],
                "test_case_id": result_row["test_case_id"],
                "test_case": {
                    "name": result_row["test_case_name"],
                    "description": result_row["description"],
                    "priority": result_row["priority"],
                },
                "status": result_row["status"],
                "duration_ms": result_row["duration_ms"],
                "attempts": result_row["attempts"],
                "error_message": result_row["error_message"],
                "error_stack_trace": result_row["error_stack_trace"],
                "actual_results": (
                    json.loads(result_row["actual_results"])
                    if result_row["actual_results"]
                    else {}
                ),
                "metadata": (
                    json.loads(result_row["metadata"]) if result_row["metadata"] else {}
                ),
                "started_at": result_row["started_at"],
                "completed_at": result_row["completed_at"],
            }

            # Include step results if requested
            if include_steps:
                steps_query = """
                    SELECT * FROM test_step_results 
                    WHERE test_result_id = ?
                    ORDER BY step_index ASC
                """
                step_rows = await db.execute_query(steps_query, (result_row["id"],))

                steps = []
                for step_row in step_rows:
                    steps.append(
                        {
                            "id": step_row["id"],
                            "step_index": step_row["step_index"],
                            "step_name": step_row["step_name"],
                            "status": step_row["status"],
                            "duration_ms": step_row["duration_ms"],
                            "screenshot_path": step_row["screenshot_path"],
                            "error_details": (
                                json.loads(step_row["error_details"])
                                if step_row["error_details"]
                                else {}
                            ),
                            "created_at": step_row["created_at"],
                        }
                    )

                result_data["steps"] = steps

            results.append(result_data)

        # Get execution summary
        summary = {
            "total": len(results),
            "passed": len([r for r in results if r["status"] == "passed"]),
            "failed": len([r for r in results if r["status"] == "failed"]),
            "skipped": len([r for r in results if r["status"] == "skipped"]),
            "cancelled": len([r for r in results if r["status"] == "cancelled"]),
            "pending": len([r for r in results if r["status"] == "pending"]),
            "pass_rate": 0.0,
        }

        if summary["total"] > 0:
            summary["pass_rate"] = (summary["passed"] / summary["total"]) * 100

        response_data = {
            "execution_id": execution_id,
            "summary": summary,
            "results": results,
        }

        return StandardResponse(success=True, data=response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get execution results error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve execution results",
        )
