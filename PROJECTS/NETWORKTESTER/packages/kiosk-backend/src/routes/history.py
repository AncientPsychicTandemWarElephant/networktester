"""Test history API routes."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from ..services.results_storage import get_results_storage
from ..models.errors import create_error_response
from ..middleware import limiter

router = APIRouter()


class TestHistoryQuery(BaseModel):
    """Query parameters for test history."""

    start_date: Optional[str] = None
    end_date: Optional[str] = None
    test_type: Optional[str] = None
    result: Optional[str] = None
    limit: int = 50
    offset: int = 0


# SOW-062: Asset update request model
class AssetUpdateRequest(BaseModel):
    """Request body for updating asset info."""

    asset_id: Optional[str] = Field(None, max_length=64, description="Asset identifier")
    device_type: Optional[str] = Field(None, description="Device type (must be valid enum)")
    notes: Optional[str] = Field(None, max_length=2000, description="User notes")


@router.get("/history")
@limiter.limit("100/minute")
async def get_test_history(
    request: Request,
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    test_type: Optional[str] = Query(None, description="Filter by test type"),
    result: Optional[str] = Query(None, description="Filter by result (pass/fail)"),
    limit: int = Query(50, ge=1, le=100, description="Results per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
):
    """Get test history with optional filters.

    Returns a paginated list of test summaries.

    Args:
        request: HTTP request
        start_date: Filter tests after this date
        end_date: Filter tests before this date
        test_type: Filter by type (production, load, etc.)
        result: Filter by result (pass, fail)
        limit: Maximum results per page
        offset: Pagination offset

    Returns:
        dict: Test history with pagination info
    """
    storage = get_results_storage()

    # Parse dates
    start_dt = None
    end_dt = None

    try:
        if start_date:
            start_dt = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
        if end_date:
            end_dt = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                code="INVALID_DATE_FORMAT",
                message=f"Invalid date format: {e}",
            ),
        )

    tests, total = storage.get_test_history(
        start_date=start_dt,
        end_date=end_dt,
        test_type=test_type,
        result_filter=result,
        limit=limit,
        offset=offset,
    )

    return {
        "tests": tests,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": offset + limit < total,
        },
    }


# NOTE: /history/stats/storage MUST come BEFORE /history/{test_id}
# because FastAPI matches routes in definition order
@router.get("/history/stats/storage")
@limiter.limit("60/minute")
async def get_storage_stats(request: Request):
    """Get storage statistics.

    Returns database size, test counts, and retention info.

    Args:
        request: HTTP request

    Returns:
        dict: Storage statistics
    """
    storage = get_results_storage()
    return storage.get_storage_stats()


@router.get("/history/{test_id}")
@limiter.limit("100/minute")
async def get_test_detail(request: Request, test_id: int):
    """Get detailed results for a specific test.

    Args:
        request: HTTP request
        test_id: Test ID

    Returns:
        dict: Full test details

    Raises:
        HTTPException: 404 if test not found
    """
    storage = get_results_storage()
    result = storage.get_test_result(test_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=create_error_response(
                code="TEST_NOT_FOUND",
                message=f"Test {test_id} not found",
                details={"test_id": test_id},
            ),
        )

    return result.to_dict()


# SOW-062: PATCH endpoint to update asset identification
@router.patch("/history/{test_id}")
@limiter.limit("60/minute")
async def update_test_asset_info(request: Request, test_id: int, body: AssetUpdateRequest):
    """Update asset identification info for a test result.

    SOW-062: Allows updating asset_id, device_type, and notes fields.

    Args:
        request: HTTP request
        test_id: Test ID (integer primary key)
        body: Asset update fields (all optional)

    Returns:
        dict: {"updated": true}

    Raises:
        HTTPException: 400 if validation fails, 404 if test not found
    """
    storage = get_results_storage()

    try:
        updated = storage.update_asset_info(
            test_id=test_id,
            asset_id=body.asset_id,
            device_type=body.device_type,
            notes=body.notes,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                code="VALIDATION_ERROR",
                message=str(e),
            ),
        )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail=create_error_response(
                code="TEST_NOT_FOUND",
                message=f"Test {test_id} not found",
                details={"test_id": test_id},
            ),
        )

    return {"updated": True}


@router.post("/history/purge")
@limiter.limit("5/minute")
async def purge_old_data(
    request: Request,
    days_to_keep: int = Query(30, ge=1, le=365, description="Days to keep"),
):
    """Purge data older than specified days.

    Args:
        request: HTTP request
        days_to_keep: Number of days to retain

    Returns:
        dict: Purge result
    """
    storage = get_results_storage()
    deleted = storage.purge_old_data(days_to_keep)

    return {
        "deleted_count": deleted,
        "days_kept": days_to_keep,
        "message": f"Deleted {deleted} tests older than {days_to_keep} days",
    }
