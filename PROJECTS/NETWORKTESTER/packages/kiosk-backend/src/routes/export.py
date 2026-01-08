"""Export API routes."""

from datetime import datetime, date
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response

from ..services.results_storage import get_results_storage
from ..services.usb_export import get_usb_export_service
from ..models.errors import create_error_response
from ..middleware import limiter

router = APIRouter()


@router.get("/export/json")
@limiter.limit("30/minute")
async def export_json(
    request: Request,
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    test_type: Optional[str] = Query(None, description="Filter by test type"),
):
    """Export test results as JSON.

    Args:
        request: HTTP request
        start_date: Filter tests after this date
        end_date: Filter tests before this date
        test_type: Filter by test type

    Returns:
        dict: JSON export with metadata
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

    # Get all matching tests
    tests, total = storage.get_test_history(
        start_date=start_dt,
        end_date=end_dt,
        test_type=test_type,
        limit=10000,  # High limit for export
        offset=0,
    )

    # Get full details for each test
    full_tests = []
    for test_summary in tests:
        full_test = storage.get_test_result(test_summary["id"])
        if full_test:
            full_tests.append(full_test.to_dict())

    return {
        "export_metadata": {
            "export_date": datetime.utcnow().isoformat() + "Z",
            "export_version": "1.0",
            "kiosk_id": "networktester-kiosk-01",
            "date_range": {
                "start": start_date,
                "end": end_date,
            },
            "test_count": len(full_tests),
        },
        "tests": full_tests,
    }


@router.get("/export/csv")
@limiter.limit("30/minute")
async def export_csv(
    request: Request,
    start_date: Optional[str] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format)"),
    test_type: Optional[str] = Query(None, description="Filter by test type"),
):
    """Export test results as CSV.

    Args:
        request: HTTP request
        start_date: Filter tests after this date
        end_date: Filter tests before this date
        test_type: Filter by test type

    Returns:
        Response: CSV file download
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

    # Get all matching tests
    tests, total = storage.get_test_history(
        start_date=start_dt,
        end_date=end_dt,
        test_type=test_type,
        limit=10000,
        offset=0,
    )

    # Generate CSV
    csv_content = _generate_csv(tests)

    filename = f"tests_{date.today().isoformat()}.csv"

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
        },
    )


@router.get("/export/usb/drives")
@limiter.limit("60/minute")
async def get_usb_drives(request: Request):
    """Get list of mounted USB drives.

    Args:
        request: HTTP request

    Returns:
        dict: List of USB drives
    """
    usb_service = get_usb_export_service()
    drives = await usb_service.get_mounted_usb_drives()

    return {"drives": drives}


@router.post("/export/usb")
@limiter.limit("10/minute")
async def export_to_usb(
    request: Request,
    mount_point: str = Query(..., description="USB drive mount point"),
    format: str = Query("json", description="Export format (json/csv)"),
    start_date: Optional[str] = Query(None, description="Start date"),
    end_date: Optional[str] = Query(None, description="End date"),
    test_type: Optional[str] = Query(None, description="Filter by test type"),
):
    """Export data to USB drive.

    Args:
        request: HTTP request
        mount_point: USB drive mount point
        format: Export format (json or csv)
        start_date: Filter start date
        end_date: Filter end date
        test_type: Filter by test type

    Returns:
        dict: Export result
    """
    storage = get_results_storage()
    usb_service = get_usb_export_service()

    # Check if mount point exists
    drives = await usb_service.get_mounted_usb_drives()
    valid_mounts = [d["mount_point"] for d in drives]

    if mount_point not in valid_mounts:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                code="INVALID_MOUNT_POINT",
                message=f"Mount point {mount_point} not found or not a USB drive",
            ),
        )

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

    # Get tests
    tests, total = storage.get_test_history(
        start_date=start_dt,
        end_date=end_dt,
        test_type=test_type,
        limit=10000,
        offset=0,
    )

    # Get full details
    full_tests = []
    for test_summary in tests:
        full_test = storage.get_test_result(test_summary["id"])
        if full_test:
            full_tests.append(full_test.to_dict())

    # Build export data
    export_data = {
        "export_metadata": {
            "export_date": datetime.utcnow().isoformat() + "Z",
            "export_version": "1.0",
            "kiosk_id": "networktester-kiosk-01",
            "date_range": {"start": start_date, "end": end_date},
            "test_count": len(full_tests),
        },
        "tests": full_tests,
    }

    # Export to USB
    try:
        filepath = await usb_service.export_to_usb(mount_point, export_data, format)
        return {
            "success": True,
            "filepath": filepath,
            "test_count": len(full_tests),
            "message": f"Exported {len(full_tests)} tests to {filepath}",
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=create_error_response(
                code="EXPORT_FAILED",
                message=f"Export failed: {e}",
            ),
        )


@router.post("/export/usb/eject")
@limiter.limit("30/minute")
async def eject_usb(
    request: Request,
    mount_point: str = Query(..., description="USB drive mount point"),
):
    """Safely eject USB drive.

    Args:
        request: HTTP request
        mount_point: USB drive mount point

    Returns:
        dict: Eject result
    """
    usb_service = get_usb_export_service()

    # Validate mount_point is a known USB drive (security check)
    drives = await usb_service.get_mounted_usb_drives()
    valid_mounts = [d["mount_point"] for d in drives]

    if mount_point not in valid_mounts:
        raise HTTPException(
            status_code=400,
            detail=create_error_response(
                code="INVALID_MOUNT_POINT",
                message=f"Mount point {mount_point} not found or not a USB drive",
            ),
        )

    success = await usb_service.safe_remove(mount_point)

    if success:
        return {
            "success": True,
            "message": "USB drive safely removed. You can now unplug it.",
        }
    else:
        raise HTTPException(
            status_code=500,
            detail=create_error_response(
                code="EJECT_FAILED",
                message="Failed to safely eject USB drive",
            ),
        )


def _generate_csv(tests: list) -> str:
    """Generate CSV content from test list."""
    headers = [
        "test_id",
        "test_type",
        "started_at",
        "completed_at",
        "status",
        "overall_result",
        "ports_tested",
        "ports_passed",
        "ports_failed",
    ]

    lines = [",".join(headers)]

    for test in tests:
        row = [
            str(test.get("id", "")),
            test.get("test_type", ""),
            test.get("started_at", ""),
            test.get("completed_at", "") or "",
            test.get("status", ""),
            test.get("overall_result", ""),
            str(test.get("ports_tested", 0)),
            str(test.get("ports_passed", 0)),
            str(test.get("ports_failed", 0)),
        ]
        lines.append(",".join(row))

    return "\n".join(lines)
