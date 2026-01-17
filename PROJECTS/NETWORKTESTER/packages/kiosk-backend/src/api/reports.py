"""
SOW-107: Test Report API Endpoints

Provides endpoints for generating and exporting test reports.
"""

import logging
from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response

from ..middleware import limiter
from ..services import get_session_manager, get_results_storage
from ..services.report_generator import (
    get_report_generator,
    export_json,
    export_markdown,
    export_csv,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/test/report", tags=["reports"])


# =============================================================================
# REQ-2: Report Generation Endpoint
# =============================================================================

@router.post("/generate")
@limiter.limit("30/minute")
async def generate_report(
    request: Request,
    session_id: str,
    profile_name: Optional[str] = None,
    profile_id: Optional[str] = None,
):
    """Generate a stress test report for a completed session.

    Args:
        request: HTTP request
        session_id: Session ID to generate report for
        profile_name: Optional profile name override
        profile_id: Optional profile ID

    Returns:
        dict: Generated StressTestReport
    """
    session_manager = get_session_manager()
    report_generator = get_report_generator()

    # Get session data
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

    # Check session is completed
    if session.status not in ("completed", "failed", "stopped"):
        raise HTTPException(
            status_code=400,
            detail=f"Session {session_id} is not completed (status: {session.status})"
        )

    # Get session data as dict
    session_data = session.to_dict()

    # Use provided profile name or extract from config
    name = profile_name or session_data.get("config", {}).get("profile_name", "Unknown Profile")

    # Generate report
    try:
        report = report_generator.generate(
            session_id=session_id,
            session_data=session_data,
            profile_name=name,
            profile_id=profile_id,
        )
        return report.to_dict()
    except Exception as e:
        logger.exception(f"Failed to generate report for session {session_id}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# REQ-3: Report Export Formats
# =============================================================================

@router.get("/{session_id}/export")
@limiter.limit("30/minute")
async def export_report(
    request: Request,
    session_id: str,
    format: str = Query("json", regex="^(json|markdown|csv)$"),
    profile_name: Optional[str] = None,
):
    """Export a test report in the specified format.

    Args:
        request: HTTP request
        session_id: Session ID to export
        format: Export format (json, markdown, csv)
        profile_name: Optional profile name override

    Returns:
        Response: Exported report with appropriate content type
    """
    session_manager = get_session_manager()
    report_generator = get_report_generator()

    # Get session data
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

    # Get session data as dict
    session_data = session.to_dict()

    # Use provided profile name or extract from config
    name = profile_name or session_data.get("config", {}).get("profile_name", "Unknown Profile")

    # Generate report
    try:
        report = report_generator.generate(
            session_id=session_id,
            session_data=session_data,
            profile_name=name,
        )
    except Exception as e:
        logger.exception(f"Failed to generate report for session {session_id}")
        raise HTTPException(status_code=500, detail=str(e))

    # Export in requested format
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename_base = f"report_{session_id}_{timestamp}"

    if format == "json":
        content = export_json(report)
        return Response(
            content=content,
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="{filename_base}.json"'
            },
        )
    elif format == "markdown":
        content = export_markdown(report)
        return Response(
            content=content,
            media_type="text/markdown",
            headers={
                "Content-Disposition": f'attachment; filename="{filename_base}.md"'
            },
        )
    elif format == "csv":
        content = export_csv(report)
        return Response(
            content=content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="{filename_base}.csv"'
            },
        )
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {format}")


# =============================================================================
# REQ-4: Report from stored results
# =============================================================================

@router.get("/{result_id}")
@limiter.limit("30/minute")
async def get_report_from_result(
    request: Request,
    result_id: int,
):
    """Generate a report from a stored test result.

    Args:
        request: HTTP request
        result_id: Stored result ID

    Returns:
        dict: Generated StressTestReport
    """
    results_storage = get_results_storage()
    report_generator = get_report_generator()

    # Get stored result
    result = results_storage.get_test_result(result_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Result {result_id} not found")

    # Convert to session-like data structure
    result_dict = result.to_dict()
    session_data = {
        "config": result_dict.get("config", {}),
        "results": {
            "port_results": result_dict.get("port_results", []),
            "overall_result": result_dict.get("overall_result", "unknown"),
            "metrics_history": result_dict.get("metrics_history", []),
        },
    }

    # Add events if available
    if result_dict.get("events"):
        session_data["config"]["events"] = result_dict["events"]

    # Generate report
    try:
        report = report_generator.generate(
            session_id=f"result-{result_id}",
            session_data=session_data,
            profile_name=result_dict.get("config", {}).get("profile_name", "Unknown Profile"),
        )
        return report.to_dict()
    except Exception as e:
        logger.exception(f"Failed to generate report for result {result_id}")
        raise HTTPException(status_code=500, detail=str(e))
