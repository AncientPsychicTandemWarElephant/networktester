"""Export API endpoints.

SOW-109: USB Export Functionality
"""

import asyncio
from fastapi import APIRouter, Request
from pydantic import BaseModel
from typing import List, Optional
from ..middleware import limiter
from ..services.usb_export import (
    usb_export, ExportRequest, ExportType, ExportFormat
)

router = APIRouter(tags=["export"])


class StartExportRequest(BaseModel):
    export_type: str  # test_results, profiles, full_backup
    formats: List[str] = ["json"]
    result_ids: Optional[List[str]] = None
    include_logs: bool = True


class ExportProgressResponse(BaseModel):
    state: str
    percent_complete: int
    current_file: str
    completed_files: int
    total_files: int
    bytes_written: int
    total_bytes: int
    error_code: Optional[str]
    error_message: Optional[str]


@router.post("/export/start")
@limiter.limit("10/minute")
async def start_export(request: Request, body: StartExportRequest):
    """Start export to USB device.

    Args:
        request: HTTP request (for rate limiting)
        body: Export configuration

    Returns:
        dict: Export started status
    """
    try:
        export_type = ExportType(body.export_type)
    except ValueError:
        return {"status": "error", "message": f"Invalid export type: {body.export_type}"}

    formats = []
    for fmt in body.formats:
        try:
            formats.append(ExportFormat(fmt))
        except ValueError:
            pass  # Skip invalid formats

    if not formats:
        formats = [ExportFormat.JSON]

    export_request = ExportRequest(
        export_type=export_type,
        formats=formats,
        result_ids=body.result_ids,
        include_logs=body.include_logs,
    )

    # Start export in background
    asyncio.create_task(usb_export.export(export_request))

    return {"status": "started"}


@router.post("/export/cancel")
@limiter.limit("10/minute")
async def cancel_export(request: Request):
    """Cancel ongoing export.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Cancellation status
    """
    usb_export.cancel()
    return {"status": "cancelled"}


@router.get("/export/progress")
@limiter.limit("60/minute")
async def get_export_progress(request: Request) -> ExportProgressResponse:
    """Get current export progress.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        ExportProgressResponse: Current progress
    """
    p = usb_export.get_progress()
    return ExportProgressResponse(
        state=p.state.value,
        percent_complete=p.percent_complete,
        current_file=p.current_file,
        completed_files=p.completed_files,
        total_files=p.total_files,
        bytes_written=p.bytes_written,
        total_bytes=p.total_bytes,
        error_code=p.error_code.value if p.error_code else None,
        error_message=p.error_message,
    )
