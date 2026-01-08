"""Data retention manager for NetworkTester.

Handles automatic cleanup of old data based on configurable retention policies.
"""

import sqlite3
import logging
import asyncio
from datetime import datetime, timedelta, time
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class RetentionManager:
    """Manages automatic data cleanup based on retention policy.

    Attributes:
        db_path: Path to SQLite database file
    """

    def __init__(self, db_path: str):
        """Initialize retention manager.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path

    def get_retention_days(self) -> int:
        """Get retention period from settings.

        Returns:
            int: Number of days to retain data (default: 30)
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT value FROM settings WHERE key = 'retention_days'"
            )
            row = cursor.fetchone()
            return int(row[0]) if row else 30

    def set_retention_days(self, days: int):
        """Set retention period.

        Args:
            days: Number of days to retain data (1-365)

        Raises:
            ValueError: If days is out of valid range
        """
        if days < 1 or days > 365:
            raise ValueError("Retention must be between 1 and 365 days")

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO settings (key, value, updated_at)
                VALUES ('retention_days', ?, datetime('now'))
            """, (str(days),))
            conn.commit()

        logger.info(f"Retention period set to {days} days")

    def cleanup_old_data(self) -> Dict[str, Any]:
        """Delete data older than retention period.

        Removes test runs, device scans, and associated data older than
        the configured retention period. Uses CASCADE delete to clean
        related tables.

        Returns:
            dict: Cleanup results with counts of deleted rows
        """
        retention_days = self.get_retention_days()
        cutoff_date = (datetime.utcnow() - timedelta(days=retention_days)).isoformat()

        results = {
            "retention_days": retention_days,
            "cutoff_date": cutoff_date,
            "deleted": {},
            "timestamp": datetime.utcnow().isoformat(),
        }

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA foreign_keys = ON")

            # Delete old test runs (cascades to port_results, metrics_stream, interference_log)
            cursor = conn.execute(
                "DELETE FROM test_runs WHERE started_at < ?",
                (cutoff_date,)
            )
            results["deleted"]["test_runs"] = cursor.rowcount

            # Delete old device scans (cascades to device_status)
            cursor = conn.execute(
                "DELETE FROM device_scans WHERE scan_started_at < ?",
                (cutoff_date,)
            )
            results["deleted"]["device_scans"] = cursor.rowcount

            # Clean up old retention logs (keep 90 days of logs)
            log_cutoff = (datetime.utcnow() - timedelta(days=90)).isoformat()
            cursor = conn.execute(
                "DELETE FROM retention_log WHERE deleted_at < ?",
                (log_cutoff,)
            )
            results["deleted"]["retention_log"] = cursor.rowcount

            # Log the cleanup
            total_deleted = sum(results["deleted"].values())
            if total_deleted > 0:
                conn.execute("""
                    INSERT INTO retention_log (table_name, rows_deleted, oldest_date, newest_date)
                    VALUES ('cleanup_summary', ?, ?, ?)
                """, (total_deleted, cutoff_date, datetime.utcnow().isoformat()))

            conn.commit()

            # Vacuum to reclaim space
            conn.execute("VACUUM")

        logger.info(f"Retention cleanup completed: {results['deleted']}")
        return results

    def get_database_size(self) -> Dict[str, Any]:
        """Get current database size and page statistics.

        Returns:
            dict: Database size information including:
                - size_bytes: Total size in bytes
                - size_mb: Total size in megabytes
                - max_size_mb: Maximum allowed size
                - usage_percent: Current usage percentage
                - page_count: Number of database pages
                - page_size: Size of each page in bytes
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("PRAGMA page_count")
            page_count = cursor.fetchone()[0]

            cursor = conn.execute("PRAGMA page_size")
            page_size = cursor.fetchone()[0]

            size_bytes = page_count * page_size
            size_mb = size_bytes / (1024 * 1024)

            cursor = conn.execute("SELECT value FROM settings WHERE key = 'max_db_size_mb'")
            row = cursor.fetchone()
            max_size = int(row[0]) if row else 500

            return {
                "size_bytes": size_bytes,
                "size_mb": round(size_mb, 2),
                "max_size_mb": max_size,
                "usage_percent": round((size_mb / max_size) * 100, 1),
                "page_count": page_count,
                "page_size": page_size,
            }

    def should_cleanup(self) -> bool:
        """Check if cleanup should run based on database size.

        Returns:
            bool: True if database exceeds 80% of maximum size
        """
        stats = self.get_database_size()
        return stats["usage_percent"] > 80

    def get_data_summary(self) -> Dict[str, Any]:
        """Get summary of stored data.

        Returns:
            dict: Record counts and date ranges for each table
        """
        with sqlite3.connect(self.db_path) as conn:
            summary = {}

            # Test runs summary
            cursor = conn.execute("""
                SELECT COUNT(*), MIN(started_at), MAX(started_at)
                FROM test_runs
            """)
            row = cursor.fetchone()
            summary["test_runs"] = {
                "count": row[0],
                "oldest": row[1],
                "newest": row[2],
            }

            # Device scans summary
            cursor = conn.execute("""
                SELECT COUNT(*), MIN(scan_started_at), MAX(scan_started_at)
                FROM device_scans
            """)
            row = cursor.fetchone()
            summary["device_scans"] = {
                "count": row[0],
                "oldest": row[1],
                "newest": row[2],
            }

            # Metrics stream count
            cursor = conn.execute("SELECT COUNT(*) FROM metrics_stream")
            summary["metrics_stream_count"] = cursor.fetchone()[0]

            return summary


async def run_scheduled_cleanup(db_path: str, scheduled_hour: int = 3):
    """Run cleanup at scheduled time daily.

    Args:
        db_path: Path to database file
        scheduled_hour: Hour to run cleanup (0-23, default 3 AM)
    """
    manager = RetentionManager(db_path)

    while True:
        now = datetime.now()
        scheduled_time = time(scheduled_hour, 0)

        # Calculate next run time
        next_run = datetime.combine(now.date(), scheduled_time)
        if now.time() > scheduled_time:
            next_run += timedelta(days=1)

        wait_seconds = (next_run - now).total_seconds()
        logger.info(f"Next scheduled cleanup at {next_run.isoformat()}")

        await asyncio.sleep(wait_seconds)

        # Run cleanup
        try:
            result = manager.cleanup_old_data()
            logger.info(f"Scheduled cleanup completed: {result}")
        except Exception as e:
            logger.error(f"Scheduled cleanup failed: {e}")
