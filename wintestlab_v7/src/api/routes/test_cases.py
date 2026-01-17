"""
WinTestLab v7.0 - Test Cases Routes
Test case management endpoints
"""

import logging
import json
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query

from ..models.requests import TestCaseCreate
from ..models.responses import StandardResponse, PaginatedResponse
from ..dependencies import (
    get_database,
    get_current_authenticated_user,
    get_pagination_params,
    PaginationParams,
)
from ...database import DatabaseManager
from ...database.models import User, TestCase

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=StandardResponse, summary="List Test Cases")
async def list_test_cases(
    test_plan_id: Optional[int] = Query(None, description="Filter by test plan ID"),
    priority: Optional[int] = Query(
        None, ge=1, le=10, description="Filter by priority"
    ),
    is_automated: Optional[bool] = Query(
        None, description="Filter by automation status"
    ),
    tags: Optional[str] = Query(None, description="Comma-separated tags filter"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    List test cases with optional filtering and pagination.
    """
    try:
        # Build query filters
        where_clauses = []
        params = []

        if test_plan_id:
            where_clauses.append("test_plan_id = ?")
            params.append(test_plan_id)

        if priority:
            where_clauses.append("priority = ?")
            params.append(priority)

        if is_automated is not None:
            where_clauses.append("is_automated = ?")
            params.append(1 if is_automated else 0)

        # Parse tags filter
        tags_filter = None
        if tags:
            tags_filter = [tag.strip().lower() for tag in tags.split(",")]

        # Build base query
        where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"

        # Get total count for pagination
        count_query = f"SELECT COUNT(*) as count FROM test_cases WHERE {where_clause}"
        count_result = await db.execute_query(
            count_query, tuple(params), fetch_one=True, fetch_all=False
        )
        total_count = count_result["count"] if count_result else 0

        # Get test cases
        sort_field = pagination.sort or "created_at"
        allowed_sort_fields = [
            "name",
            "priority",
            "created_at",
            "updated_at",
            "estimated_duration",
        ]
        if sort_field not in allowed_sort_fields:
            sort_field = "created_at"

        query = f"""
            SELECT * FROM test_cases 
            WHERE {where_clause}
            ORDER BY {sort_field} {pagination.order.upper()}
            LIMIT ? OFFSET ?
        """
        params.extend([pagination.limit, pagination.offset])

        rows = await db.execute_query(query, tuple(params))
        test_cases = [TestCase.from_row(row) for row in rows]

        # Apply tags filtering (would be better done in database)
        if tags_filter:
            filtered_cases = []
            for case in test_cases:
                case_tags = [tag.lower() for tag in case.tags]
                if any(tag in case_tags for tag in tags_filter):
                    filtered_cases.append(case)
            test_cases = filtered_cases
            total_count = len(test_cases)

        # Convert to response format
        items = []
        for test_case in test_cases:
            item_data = {
                "id": test_case.id,
                "test_plan_id": test_case.test_plan_id,
                "name": test_case.name,
                "description": test_case.description,
                "priority": test_case.priority,
                "estimated_duration": test_case.estimated_duration,
                "tags": test_case.tags,
                "is_automated": test_case.is_automated,
                "steps_count": len(test_case.steps),
                "created_at": (
                    test_case.created_at.isoformat() if test_case.created_at else None
                ),
                "updated_at": (
                    test_case.updated_at.isoformat() if test_case.updated_at else None
                ),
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
        logger.error(f"List test cases error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve test cases",
        )


@router.post(
    "",
    response_model=StandardResponse,
    status_code=201,
    summary="Create Test Case",
    description="Create a new test case",
)
async def create_test_case(
    test_case_data: TestCaseCreate,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Create a new test case.
    """
    try:
        # Note: test_plan_id validation would be done here in production
        # For now, we'll trust the provided test_plan_id

        # Convert steps from request format to database format
        steps_data = []
        for step in test_case_data.steps:
            steps_data.append({"action": step.action, "expected": step.expected})

        # Create test case instance
        test_case = TestCase(
            test_plan_id=test_case_data.test_plan_id,
            name=test_case_data.name,
            description=test_case_data.description,
            priority=test_case_data.priority,
            estimated_duration=test_case_data.estimated_duration,
            preconditions=test_case_data.preconditions,
            steps=steps_data,
            expected_results=test_case_data.expected_results,
            tags=test_case_data.tags,
            is_automated=False,  # Default to manual
            created_by=current_user.id,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

        # Save to database
        created_test_case = await db.create_test_case(test_case)
        if not created_test_case:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create test case",
            )

        # Prepare response
        response_data = {
            "id": created_test_case.id,
            "test_plan_id": created_test_case.test_plan_id,
            "name": created_test_case.name,
            "priority": created_test_case.priority,
            "steps_count": len(created_test_case.steps),
            "created_at": created_test_case.created_at.isoformat(),
            "is_automated": created_test_case.is_automated,
        }

        logger.info(
            f"Test case '{created_test_case.name}' created by user {current_user.username}"
        )

        return StandardResponse(success=True, data=response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create test case error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create test case",
        )


@router.get(
    "/{test_case_id}",
    response_model=StandardResponse,
    summary="Get Test Case",
    description="Get detailed test case information",
)
async def get_test_case(
    test_case_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Get detailed information about a specific test case.
    """
    try:
        # Get test case
        query = "SELECT * FROM test_cases WHERE id = ?"
        row = await db.execute_query(
            query, (test_case_id,), fetch_one=True, fetch_all=False
        )

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Test case not found"
            )

        test_case = TestCase.from_row(row)

        # Get test plan info
        project = await db.get_project(test_case.test_plan_id)
        test_plan_info = {"id": project.id, "name": project.name} if project else None

        # Get recent test results
        results_query = """
            SELECT tr.*, te.started_at as execution_started
            FROM test_results tr
            JOIN test_executions te ON tr.execution_id = te.id
            WHERE tr.test_case_id = ?
            ORDER BY tr.completed_at DESC
            LIMIT 5
        """
        recent_results = []
        try:
            results_rows = await db.execute_query(results_query, (test_case_id,))
            for result_row in results_rows:
                recent_results.append(
                    {
                        "id": result_row["id"],
                        "status": result_row["status"],
                        "duration_ms": result_row["duration_ms"],
                        "execution_started": result_row["execution_started"],
                        "completed_at": result_row["completed_at"],
                    }
                )
        except Exception as e:
            logger.warning(
                f"Failed to get recent results for test case {test_case_id}: {e}"
            )

        # Build detailed response
        response_data = {
            "id": test_case.id,
            "test_plan_id": test_case.test_plan_id,
            "test_plan": test_plan_info,
            "name": test_case.name,
            "description": test_case.description,
            "priority": test_case.priority,
            "estimated_duration": test_case.estimated_duration,
            "preconditions": test_case.preconditions,
            "steps": test_case.steps,
            "expected_results": test_case.expected_results,
            "tags": test_case.tags,
            "is_automated": test_case.is_automated,
            "created_by": test_case.created_by,
            "created_at": (
                test_case.created_at.isoformat() if test_case.created_at else None
            ),
            "updated_at": (
                test_case.updated_at.isoformat() if test_case.updated_at else None
            ),
            "recent_results": recent_results,
        }

        return StandardResponse(success=True, data=response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get test case error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve test case",
        )


@router.put(
    "/{test_case_id}",
    response_model=StandardResponse,
    summary="Update Test Case",
    description="Update test case information",
)
async def update_test_case(
    test_case_id: int,
    update_data: TestCaseCreate,  # Reusing create model for simplicity
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Update an existing test case.
    """
    try:
        # Check if test case exists
        query = "SELECT * FROM test_cases WHERE id = ?"
        row = await db.execute_query(
            query, (test_case_id,), fetch_one=True, fetch_all=False
        )

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Test case not found"
            )

        test_case = TestCase.from_row(row)

        # Convert steps from request format to database format
        steps_data = []
        for step in update_data.steps:
            steps_data.append({"action": step.action, "expected": step.expected})

        # Update fields
        test_case.name = update_data.name
        test_case.description = update_data.description
        test_case.priority = update_data.priority
        test_case.estimated_duration = update_data.estimated_duration
        test_case.preconditions = update_data.preconditions
        test_case.steps = steps_data
        test_case.expected_results = update_data.expected_results
        test_case.tags = update_data.tags
        test_case.updated_at = datetime.now()

        # Build update query
        update_fields = {
            "name": test_case.name,
            "description": test_case.description,
            "priority": test_case.priority,
            "estimated_duration": test_case.estimated_duration,
            "preconditions": json.dumps(test_case.preconditions),
            "steps": json.dumps(test_case.steps),
            "expected_results": json.dumps(test_case.expected_results),
            "tags": ",".join(test_case.tags) if test_case.tags else None,
            "updated_at": test_case.updated_at.isoformat(),
        }

        # Execute update
        query_builder = db.query_builder
        update_query = query_builder.build_update(
            "test_cases", update_fields, {"id": test_case_id}
        )
        result = await db.execute_query(
            update_query["sql"], update_query["params"], fetch_all=False
        )

        if result == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update test case",
            )

        logger.info(f"Test case {test_case_id} updated by user {current_user.username}")

        return StandardResponse(
            success=True, data={"id": test_case_id, "updated": True}
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update test case error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update test case",
        )


@router.delete(
    "/{test_case_id}",
    status_code=204,
    summary="Delete Test Case",
    description="Delete test case",
)
async def delete_test_case(
    test_case_id: int,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Delete a test case (hard delete for desktop application).
    """
    try:
        # Check if test case exists
        query = "SELECT id FROM test_cases WHERE id = ?"
        row = await db.execute_query(
            query, (test_case_id,), fetch_one=True, fetch_all=False
        )

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Test case not found"
            )

        # Check if test case has associated results
        results_query = (
            "SELECT COUNT(*) as count FROM test_results WHERE test_case_id = ?"
        )
        results_row = await db.execute_query(
            results_query, (test_case_id,), fetch_one=True, fetch_all=False
        )

        if results_row and results_row["count"] > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete test case with existing test results",
            )

        # Delete test case
        delete_query = "DELETE FROM test_cases WHERE id = ?"
        result = await db.execute_query(delete_query, (test_case_id,), fetch_all=False)

        if result == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete test case",
            )

        logger.info(f"Test case {test_case_id} deleted by user {current_user.username}")

        # Return 204 No Content
        return None

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete test case error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete test case",
        )
