"""
WinTestLab v7.0 - Test Plans Routes
Test plan management endpoints for desktop application
"""

import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query

from ..models.requests import TestPlanCreate, TestPlanUpdate
from ..models.responses import (
    StandardResponse,
    PaginatedResponse,
    TestPlanSummary,
    TestPlanDetail,
)
from ..dependencies import (
    get_database,
    get_current_authenticated_user,
    get_pagination_params,
    validate_test_plan_access,
    PaginationParams,
)
from ...database import DatabaseManager
from ...database.models import User, Project, TestType, TestStatus

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "",
    response_model=StandardResponse,
    status_code=201,
    summary="Create Test Plan",
    description="Create a new test plan",
)
async def create_test_plan(
    test_plan_data: TestPlanCreate,
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Create a new test plan for the desktop application.
    """
    try:
        # Create project (test plan) instance
        project = Project(
            name=test_plan_data.name,
            description=test_plan_data.description,
            test_type=TestType(test_plan_data.test_type),
            status=TestStatus.DRAFT,
            config=test_plan_data.config,
            tags=test_plan_data.tags,
            created_by=current_user.id,
            updated_by=current_user.id,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

        # Save to database
        created_project = await db.create_project(project)
        if not created_project:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create test plan",
            )

        # Prepare response
        response_data = {
            "id": created_project.id,
            "name": created_project.name,
            "status": created_project.status.value,
            "created_at": created_project.created_at.isoformat(),
            "test_cases_count": 0,
        }

        logger.info(
            f"Test plan '{created_project.name}' created by user {current_user.username}"
        )

        return StandardResponse(success=True, data=response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Create test plan error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create test plan",
        )


@router.get(
    "",
    response_model=StandardResponse,
    summary="List Test Plans",
    description="Get paginated list of test plans",
)
async def list_test_plans(
    status_filter: Optional[str] = Query(
        None, pattern="^(draft|active|archived)$", description="Filter by status"
    ),
    test_type: Optional[str] = Query(
        None,
        pattern="^(UNIT|INTEGRATION|E2E|PERFORMANCE)$",
        description="Filter by test type",
    ),
    tags: Optional[str] = Query(None, description="Comma-separated tags filter"),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    List test plans with optional filtering and pagination.
    """
    try:
        # Parse tags filter
        tags_filter = None
        if tags:
            tags_filter = [tag.strip().lower() for tag in tags.split(",")]

        # Get test plans from database
        projects = await db.list_projects(
            status=status_filter, limit=pagination.limit, offset=pagination.offset
        )

        # Apply additional filtering (would be better done in database layer)
        filtered_projects = []
        for project in projects:
            # Test type filter
            if test_type and project.test_type.value != test_type:
                continue

            # Tags filter
            if tags_filter:
                project_tags = [tag.lower() for tag in project.tags]
                if not any(tag in project_tags for tag in tags_filter):
                    continue

            filtered_projects.append(project)

        # Convert to response format
        items = []
        for project in filtered_projects:
            # Get test cases count (would be optimized with a proper query)
            test_cases = await db.get_test_cases_for_project(project.id)
            test_cases_count = len(test_cases) if test_cases else 0

            # Get last execution (simplified for now)
            last_execution = None  # Would query executions table

            summary = TestPlanSummary(
                id=project.id,
                name=project.name,
                status=project.status.value,
                test_type=project.test_type.value,
                tags=project.tags,
                created_at=project.created_at.isoformat() if project.created_at else "",
                test_cases_count=test_cases_count,
                last_execution=last_execution,
            )
            items.append(summary.dict())

        # Calculate pagination info
        total_count = len(filtered_projects)  # Simplified - would be from count query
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
        logger.error(f"List test plans error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve test plans",
        )


@router.get(
    "/{test_plan_id}",
    response_model=StandardResponse,
    summary="Get Test Plan",
    description="Get detailed test plan information",
)
async def get_test_plan(
    test_plan_id: int = Depends(validate_test_plan_access),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Get detailed information about a specific test plan.
    """
    try:
        # Get test plan
        project = await db.get_project(test_plan_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Test plan not found"
            )

        # Get test cases
        test_cases = await db.get_test_cases_for_project(test_plan_id)
        test_cases_data = []
        for test_case in test_cases or []:
            test_cases_data.append(
                {
                    "id": test_case.id,
                    "name": test_case.name,
                    "priority": test_case.priority,
                    "estimated_duration": test_case.estimated_duration,
                }
            )

        # Get recent executions (simplified)
        recent_executions = []  # Would query test_executions table

        # Calculate statistics
        statistics = {
            "total_cases": len(test_cases_data),
            "last_run": None,  # Would be from last execution
            "pass_rate": 0.0,  # Would be calculated from results
        }

        # Build detailed response
        test_plan_detail = TestPlanDetail(
            id=project.id,
            name=project.name,
            description=project.description,
            test_type=project.test_type.value,
            status=project.status.value,
            config=project.config,
            tags=project.tags,
            created_at=project.created_at.isoformat() if project.created_at else "",
            updated_at=project.updated_at.isoformat() if project.updated_at else None,
            test_cases=test_cases_data,
            recent_executions=recent_executions,
            statistics=statistics,
        )

        return StandardResponse(success=True, data=test_plan_detail.dict())

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get test plan error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve test plan",
        )


@router.put(
    "/{test_plan_id}",
    response_model=StandardResponse,
    summary="Update Test Plan",
    description="Update test plan information",
)
async def update_test_plan(
    update_data: TestPlanUpdate,
    test_plan_id: int = Depends(validate_test_plan_access),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Update an existing test plan.
    """
    try:
        # Get existing test plan
        project = await db.get_project(test_plan_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Test plan not found"
            )

        # Update fields
        update_dict = update_data.dict(exclude_unset=True)

        if "name" in update_dict:
            project.name = update_dict["name"]
        if "description" in update_dict:
            project.description = update_dict["description"]
        if "status" in update_dict:
            project.status = TestStatus(update_dict["status"])
        if "config" in update_dict:
            project.config = update_dict["config"]
        if "tags" in update_dict:
            project.tags = update_dict["tags"]

        project.updated_by = current_user.id
        project.updated_at = datetime.now()

        # Save changes
        updated_project = await db.update_project(project)
        if not updated_project:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update test plan",
            )

        logger.info(f"Test plan {test_plan_id} updated by user {current_user.username}")

        return StandardResponse(
            success=True, data={"id": test_plan_id, "updated": True}
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update test plan error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update test plan",
        )


@router.delete(
    "/{test_plan_id}",
    status_code=204,
    summary="Delete Test Plan",
    description="Delete test plan (soft delete)",
)
async def delete_test_plan(
    test_plan_id: int = Depends(validate_test_plan_access),
    current_user: User = Depends(get_current_authenticated_user),
    db: DatabaseManager = Depends(get_database),
):
    """
    Delete a test plan (soft delete - marks as deleted but preserves data).
    """
    try:
        # Get test plan
        project = await db.get_project(test_plan_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Test plan not found"
            )

        # Soft delete
        project.deleted_at = datetime.now()
        updated_project = await db.update_project(project)

        if not updated_project:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete test plan",
            )

        logger.info(f"Test plan {test_plan_id} deleted by user {current_user.username}")

        # Return 204 No Content
        return None

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete test plan error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete test plan",
        )
