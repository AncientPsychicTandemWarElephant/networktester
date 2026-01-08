"""Data management API endpoints for NetworkTester.

Provides endpoints for database statistics, cleanup operations,
and retention policy configuration.
"""

import sqlite3
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ..services.retention_manager import RetentionManager
from ..database.connection import get_db_path

router = APIRouter(prefix="/api/v1/data", tags=["data"])


class RetentionUpdate(BaseModel):
    """Request model for updating retention period."""
    days: int = Field(..., ge=1, le=365, description="Retention period in days (1-365)")


class DatabaseStats(BaseModel):
    """Response model for database statistics."""
    size_bytes: int
    size_mb: float
    max_size_mb: int
    usage_percent: float
    page_count: int
    page_size: int


class DataStatsResponse(BaseModel):
    """Response model for data statistics endpoint."""
    database: DatabaseStats
    records: dict
    retention_days: int


class CleanupResponse(BaseModel):
    """Response model for cleanup endpoint."""
    retention_days: int
    cutoff_date: str
    deleted: dict
    timestamp: str


class DataSummaryResponse(BaseModel):
    """Response model for data summary endpoint."""
    test_runs: dict
    device_scans: dict
    metrics_stream_count: int


@router.get("/stats", response_model=DataStatsResponse)
async def get_data_stats():
    """Get database statistics.

    Returns current database size, record counts, and retention settings.
    """
    db_path = get_db_path()
    manager = RetentionManager(db_path)
    size = manager.get_database_size()

    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute("SELECT COUNT(*) FROM test_runs")
        test_count = cursor.fetchone()[0]

        cursor = conn.execute("SELECT COUNT(*) FROM device_scans")
        scan_count = cursor.fetchone()[0]

        cursor = conn.execute("SELECT COUNT(*) FROM metrics_stream")
        metrics_count = cursor.fetchone()[0]

    return {
        "database": size,
        "records": {
            "test_runs": test_count,
            "device_scans": scan_count,
            "metrics_stream": metrics_count,
        },
        "retention_days": manager.get_retention_days(),
    }


@router.post("/cleanup", response_model=CleanupResponse)
async def trigger_cleanup():
    """Manually trigger data cleanup.

    Deletes data older than the configured retention period and
    vacuums the database to reclaim space.
    """
    db_path = get_db_path()
    manager = RetentionManager(db_path)
    result = manager.cleanup_old_data()
    return result


@router.put("/retention")
async def set_retention(body: RetentionUpdate):
    """Update retention period.

    Args:
        body: Retention update with days field (1-365)

    Returns:
        Updated retention configuration
    """
    db_path = get_db_path()
    manager = RetentionManager(db_path)

    try:
        manager.set_retention_days(body.days)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"retention_days": body.days, "message": "Retention period updated"}


@router.get("/retention")
async def get_retention():
    """Get current retention period.

    Returns:
        Current retention configuration
    """
    db_path = get_db_path()
    manager = RetentionManager(db_path)
    return {
        "retention_days": manager.get_retention_days(),
        "should_cleanup": manager.should_cleanup(),
    }


@router.get("/summary", response_model=DataSummaryResponse)
async def get_data_summary():
    """Get summary of stored data.

    Returns record counts and date ranges for each table.
    """
    db_path = get_db_path()
    manager = RetentionManager(db_path)
    return manager.get_data_summary()


@router.get("/size")
async def get_database_size():
    """Get current database size and capacity information.

    Returns:
        Database size metrics including usage percentage
    """
    db_path = get_db_path()
    manager = RetentionManager(db_path)
    return manager.get_database_size()
