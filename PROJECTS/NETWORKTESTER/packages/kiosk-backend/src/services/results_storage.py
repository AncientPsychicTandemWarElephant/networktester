"""Results storage service for persisting and querying test results."""

import json
import logging
import os
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional, Any, Literal

logger = logging.getLogger(__name__)


@dataclass
class PortResult:
    """Result for a single port test."""

    port_name: str
    link_status: str
    speed_gbps: float
    throughput_mbps: float
    result: str
    tested_at: datetime
    latency_ms: Optional[float] = None
    jitter_ms: Optional[float] = None
    packet_loss_percent: Optional[float] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "port_name": self.port_name,
            "link_status": self.link_status,
            "speed_gbps": self.speed_gbps,
            "throughput_mbps": round(self.throughput_mbps, 2),
            "result": self.result,
            "tested_at": self.tested_at.isoformat() + "Z",
        }
        if self.latency_ms is not None:
            result["latency_ms"] = round(self.latency_ms, 3)
        if self.jitter_ms is not None:
            result["jitter_ms"] = round(self.jitter_ms, 3)
        if self.packet_loss_percent is not None:
            result["packet_loss_percent"] = round(self.packet_loss_percent, 4)
        return result


@dataclass
class TestConfig:
    """Test configuration."""

    test_duration_seconds: int = 10
    throughput_threshold_mbps: float = 900
    ports_to_test: list[str] = field(default_factory=lambda: ["tether", "port1", "port2", "port3", "port4", "port5"])

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "test_duration_seconds": self.test_duration_seconds,
            "throughput_threshold_mbps": self.throughput_threshold_mbps,
            "ports_to_test": self.ports_to_test,
        }


@dataclass
class TestResult:
    """Complete test result."""

    id: int
    test_type: str
    started_at: datetime
    completed_at: Optional[datetime]
    status: str
    overall_result: str
    config: TestConfig
    port_results: list[PortResult]

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "test_type": self.test_type,
            "started_at": self.started_at.isoformat() + "Z",
            "completed_at": self.completed_at.isoformat() + "Z" if self.completed_at else None,
            "status": self.status,
            "overall_result": self.overall_result,
            "config": self.config.to_dict(),
            "port_results": [pr.to_dict() for pr in self.port_results],
        }


class ResultsStorage:
    """Service for storing and querying test results.

    Uses SQLite database for persistence with automatic retention
    management based on configured policy.
    """

    DEFAULT_DB_PATH = "/var/lib/networktester/results.db"
    DEFAULT_RETENTION_DAYS = 30

    def __init__(self, db_path: Optional[str] = None, retention_days: int = DEFAULT_RETENTION_DAYS):
        """Initialize results storage.

        Args:
            db_path: Path to SQLite database
            retention_days: Days to retain test results
        """
        self.db_path = db_path or self.DEFAULT_DB_PATH
        self.retention_days = retention_days

        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        # Initialize database
        self._init_database()

    def _init_database(self) -> None:
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS test_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_type TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    status TEXT NOT NULL,
                    overall_result TEXT,
                    config_json TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS port_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_run_id INTEGER NOT NULL,
                    port_name TEXT NOT NULL,
                    link_status TEXT,
                    speed_gbps REAL,
                    throughput_mbps REAL,
                    latency_ms REAL,
                    jitter_ms REAL,
                    packet_loss_percent REAL,
                    result TEXT,
                    tested_at TEXT,
                    FOREIGN KEY (test_run_id) REFERENCES test_runs(id) ON DELETE CASCADE
                )
            """)

            # Create indexes for common queries
            conn.execute("CREATE INDEX IF NOT EXISTS idx_test_runs_started_at ON test_runs(started_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_test_runs_type ON test_runs(test_type)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_test_runs_result ON test_runs(overall_result)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_port_results_test_run ON port_results(test_run_id)")

    def save_test_result(
        self,
        test_type: str,
        started_at: datetime,
        completed_at: Optional[datetime],
        status: str,
        overall_result: str,
        config: dict[str, Any],
        port_results: list[dict[str, Any]],
    ) -> int:
        """Save a test result to storage.

        Args:
            test_type: Type of test (production, load, etc.)
            started_at: Test start time
            completed_at: Test completion time
            status: Test status (completed, failed, etc.)
            overall_result: Overall result (pass, fail)
            config: Test configuration
            port_results: Results for each port

        Returns:
            int: Test ID
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO test_runs (test_type, started_at, completed_at, status, overall_result, config_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    test_type,
                    started_at.isoformat(),
                    completed_at.isoformat() if completed_at else None,
                    status,
                    overall_result,
                    json.dumps(config),
                ),
            )
            test_id = cursor.lastrowid

            # Save port results
            for pr in port_results:
                conn.execute(
                    """
                    INSERT INTO port_results
                    (test_run_id, port_name, link_status, speed_gbps, throughput_mbps,
                     latency_ms, jitter_ms, packet_loss_percent, result, tested_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        test_id,
                        pr.get("port_name"),
                        pr.get("link_status"),
                        pr.get("speed_gbps"),
                        pr.get("throughput_mbps"),
                        pr.get("latency_ms"),
                        pr.get("jitter_ms"),
                        pr.get("packet_loss_percent"),
                        pr.get("result"),
                        pr.get("tested_at"),
                    ),
                )

            logger.info(f"Saved test result {test_id} ({test_type})")
            return test_id

    def get_test_result(self, test_id: int) -> Optional[TestResult]:
        """Get a single test result by ID.

        Args:
            test_id: Test ID

        Returns:
            TestResult or None
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            row = conn.execute(
                "SELECT * FROM test_runs WHERE id = ?", (test_id,)
            ).fetchone()

            if not row:
                return None

            # Get port results
            port_rows = conn.execute(
                "SELECT * FROM port_results WHERE test_run_id = ? ORDER BY port_name",
                (test_id,),
            ).fetchall()

            return self._row_to_test_result(row, port_rows)

    def get_test_history(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        test_type: Optional[str] = None,
        result_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """Get test history with filters.

        Args:
            start_date: Filter tests after this date
            end_date: Filter tests before this date
            test_type: Filter by test type
            result_filter: Filter by result (pass, fail)
            limit: Maximum results to return
            offset: Offset for pagination

        Returns:
            tuple: (list of test summaries, total count)
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            # Build query
            conditions = []
            params = []

            if start_date:
                conditions.append("started_at >= ?")
                params.append(start_date.isoformat())

            if end_date:
                conditions.append("started_at <= ?")
                params.append(end_date.isoformat())

            if test_type:
                conditions.append("test_type = ?")
                params.append(test_type)

            if result_filter:
                conditions.append("overall_result = ?")
                params.append(result_filter)

            where_clause = " AND ".join(conditions) if conditions else "1=1"

            # Get total count
            count_query = f"SELECT COUNT(*) FROM test_runs WHERE {where_clause}"
            total = conn.execute(count_query, params).fetchone()[0]

            # Get results with pagination
            query = f"""
                SELECT * FROM test_runs
                WHERE {where_clause}
                ORDER BY started_at DESC
                LIMIT ? OFFSET ?
            """
            rows = conn.execute(query, params + [limit, offset]).fetchall()

            # Build summaries
            summaries = []
            for row in rows:
                # Get port stats
                port_stats = conn.execute(
                    """
                    SELECT
                        COUNT(*) as total,
                        SUM(CASE WHEN result = 'pass' THEN 1 ELSE 0 END) as passed,
                        SUM(CASE WHEN result = 'fail' THEN 1 ELSE 0 END) as failed
                    FROM port_results WHERE test_run_id = ?
                    """,
                    (row["id"],),
                ).fetchone()

                duration_seconds = None
                if row["started_at"] and row["completed_at"]:
                    start = datetime.fromisoformat(row["started_at"])
                    end = datetime.fromisoformat(row["completed_at"])
                    duration_seconds = (end - start).total_seconds()

                summaries.append({
                    "id": row["id"],
                    "test_type": row["test_type"],
                    "started_at": row["started_at"],
                    "completed_at": row["completed_at"],
                    "status": row["status"],
                    "overall_result": row["overall_result"],
                    "duration_seconds": duration_seconds,
                    "ports_tested": port_stats["total"] if port_stats else 0,
                    "ports_passed": port_stats["passed"] if port_stats else 0,
                    "ports_failed": port_stats["failed"] if port_stats else 0,
                })

            return summaries, total

    def get_storage_stats(self) -> dict[str, Any]:
        """Get storage statistics.

        Returns:
            dict: Storage statistics
        """
        with sqlite3.connect(self.db_path) as conn:
            # Get database size
            db_size_bytes = os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0

            # Get test counts
            total_tests = conn.execute("SELECT COUNT(*) FROM test_runs").fetchone()[0]
            oldest_test = conn.execute(
                "SELECT MIN(started_at) FROM test_runs"
            ).fetchone()[0]
            newest_test = conn.execute(
                "SELECT MAX(started_at) FROM test_runs"
            ).fetchone()[0]

            return {
                "database_size_mb": round(db_size_bytes / (1024 * 1024), 2),
                "max_size_mb": 500,
                "total_tests": total_tests,
                "oldest_test": oldest_test,
                "newest_test": newest_test,
                "retention_days": self.retention_days,
                "next_cleanup": self._get_next_cleanup_time().isoformat() + "Z",
            }

    def purge_old_data(self, days_to_keep: Optional[int] = None) -> int:
        """Purge data older than retention period.

        Args:
            days_to_keep: Override retention days

        Returns:
            int: Number of tests deleted
        """
        days = days_to_keep or self.retention_days
        cutoff = datetime.utcnow() - timedelta(days=days)

        with sqlite3.connect(self.db_path) as conn:
            # Delete port results first (foreign key)
            conn.execute(
                """
                DELETE FROM port_results
                WHERE test_run_id IN (
                    SELECT id FROM test_runs WHERE started_at < ?
                )
                """,
                (cutoff.isoformat(),),
            )

            # Delete test runs
            cursor = conn.execute(
                "DELETE FROM test_runs WHERE started_at < ?",
                (cutoff.isoformat(),),
            )
            deleted = cursor.rowcount

            # Vacuum to reclaim space
            conn.execute("VACUUM")

            logger.info(f"Purged {deleted} tests older than {days} days")
            return deleted

    def _row_to_test_result(self, row, port_rows) -> TestResult:
        """Convert database row to TestResult object."""
        config_dict = json.loads(row["config_json"]) if row["config_json"] else {}
        config = TestConfig(
            test_duration_seconds=config_dict.get("test_duration_seconds", 10),
            throughput_threshold_mbps=config_dict.get("throughput_threshold_mbps", 900),
            ports_to_test=config_dict.get("ports_to_test", []),
        )

        port_results = []
        for pr in port_rows:
            port_results.append(PortResult(
                port_name=pr["port_name"],
                link_status=pr["link_status"] or "unknown",
                speed_gbps=pr["speed_gbps"] or 0,
                throughput_mbps=pr["throughput_mbps"] or 0,
                result=pr["result"] or "unknown",
                tested_at=datetime.fromisoformat(pr["tested_at"]) if pr["tested_at"] else datetime.utcnow(),
                latency_ms=pr["latency_ms"],
                jitter_ms=pr["jitter_ms"],
                packet_loss_percent=pr["packet_loss_percent"],
            ))

        return TestResult(
            id=row["id"],
            test_type=row["test_type"],
            started_at=datetime.fromisoformat(row["started_at"]),
            completed_at=datetime.fromisoformat(row["completed_at"]) if row["completed_at"] else None,
            status=row["status"],
            overall_result=row["overall_result"] or "unknown",
            config=config,
            port_results=port_results,
        )

    def _get_next_cleanup_time(self) -> datetime:
        """Calculate next scheduled cleanup time (3 AM)."""
        now = datetime.utcnow()
        next_cleanup = now.replace(hour=3, minute=0, second=0, microsecond=0)
        if next_cleanup <= now:
            next_cleanup += timedelta(days=1)
        return next_cleanup


# Singleton instance
_results_storage: Optional[ResultsStorage] = None


def get_results_storage() -> ResultsStorage:
    """Get global results storage instance.

    Returns:
        ResultsStorage: Singleton instance
    """
    global _results_storage
    if _results_storage is None:
        _results_storage = ResultsStorage()
    return _results_storage
