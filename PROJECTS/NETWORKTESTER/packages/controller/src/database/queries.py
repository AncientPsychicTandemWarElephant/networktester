"""Database query helpers for NetworkTester."""

import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from .connection import get_cursor


class TestRunQueries:
    """Query helpers for test_runs table."""

    @staticmethod
    def create(test_type: str, config: Optional[dict] = None) -> int:
        """Create a new test run.

        Args:
            test_type: Type of test (production, network_scan, load, interference)
            config: Optional configuration dictionary

        Returns:
            int: ID of created test run
        """
        config_json = json.dumps(config or {})
        with get_cursor() as cursor:
            cursor.execute(
                "INSERT INTO test_runs (test_type, config_json) VALUES (?, ?)",
                (test_type, config_json)
            )
            return cursor.lastrowid

    @staticmethod
    def complete(test_id: int, overall_result: str):
        """Mark a test as completed.

        Args:
            test_id: Test run ID
            overall_result: Result ('pass' or 'fail')
        """
        with get_cursor() as cursor:
            cursor.execute("""
                UPDATE test_runs
                SET status = 'completed',
                    completed_at = datetime('now'),
                    overall_result = ?
                WHERE id = ?
            """, (overall_result, test_id))

    @staticmethod
    def fail(test_id: int, reason: Optional[str] = None):
        """Mark a test as failed.

        Args:
            test_id: Test run ID
            reason: Optional failure reason
        """
        with get_cursor() as cursor:
            cursor.execute("""
                UPDATE test_runs
                SET status = 'failed',
                    completed_at = datetime('now'),
                    overall_result = 'fail'
                WHERE id = ?
            """, (test_id,))

    @staticmethod
    def cancel(test_id: int):
        """Cancel a running test.

        Args:
            test_id: Test run ID
        """
        with get_cursor() as cursor:
            cursor.execute("""
                UPDATE test_runs
                SET status = 'cancelled',
                    completed_at = datetime('now')
                WHERE id = ?
            """, (test_id,))

    @staticmethod
    def get(test_id: int) -> Optional[Dict[str, Any]]:
        """Get a test run by ID.

        Args:
            test_id: Test run ID

        Returns:
            dict or None: Test run data
        """
        with get_cursor() as cursor:
            cursor.execute("SELECT * FROM test_runs WHERE id = ?", (test_id,))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

    @staticmethod
    def list_recent(
        test_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List recent test runs.

        Args:
            test_type: Filter by test type
            status: Filter by status
            limit: Maximum number of results

        Returns:
            list: List of test run dictionaries
        """
        query = "SELECT * FROM test_runs WHERE 1=1"
        params = []

        if test_type:
            query += " AND test_type = ?"
            params.append(test_type)
        if status:
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY started_at DESC LIMIT ?"
        params.append(limit)

        with get_cursor() as cursor:
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_incomplete() -> List[Dict[str, Any]]:
        """Get tests that are still running (incomplete).

        Returns:
            list: List of incomplete test runs
        """
        with get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM test_runs
                WHERE status = 'running'
                ORDER BY started_at DESC
            """)
            return [dict(row) for row in cursor.fetchall()]


class PortResultQueries:
    """Query helpers for port_results table."""

    @staticmethod
    def add_result(
        test_run_id: int,
        port_name: str,
        link_status: str,
        speed_gbps: float,
        throughput_mbps: float,
        result: str,
        failure_reason: Optional[str] = None,
        jitter_ms: Optional[float] = None,
        packet_loss_pct: Optional[float] = None
    ) -> int:
        """Add a port test result.

        Returns:
            int: ID of created result
        """
        with get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO port_results (
                    test_run_id, port_name, link_status, speed_gbps,
                    throughput_mbps, jitter_ms, packet_loss_pct, result, failure_reason
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                test_run_id, port_name, link_status, speed_gbps,
                throughput_mbps, jitter_ms, packet_loss_pct, result, failure_reason
            ))
            return cursor.lastrowid

    @staticmethod
    def get_by_test(test_run_id: int) -> List[Dict[str, Any]]:
        """Get all port results for a test run.

        Returns:
            list: List of port result dictionaries
        """
        with get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM port_results WHERE test_run_id = ? ORDER BY port_name",
                (test_run_id,)
            )
            return [dict(row) for row in cursor.fetchall()]


class MetricsStreamQueries:
    """Query helpers for metrics_stream table."""

    @staticmethod
    def add_metric(
        test_run_id: int,
        port_name: str,
        throughput_bps: int,
        retransmits: int = 0,
        jitter_ms: Optional[float] = None,
        packet_loss_pct: Optional[float] = None
    ) -> int:
        """Add a metric data point.

        Returns:
            int: ID of created metric
        """
        with get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO metrics_stream (
                    test_run_id, port_name, throughput_bps, retransmits, jitter_ms, packet_loss_pct
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (test_run_id, port_name, throughput_bps, retransmits, jitter_ms, packet_loss_pct))
            return cursor.lastrowid

    @staticmethod
    def get_by_test(test_run_id: int, limit: int = 1000) -> List[Dict[str, Any]]:
        """Get metrics for a test run.

        Returns:
            list: List of metric dictionaries
        """
        with get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM metrics_stream
                WHERE test_run_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (test_run_id, limit))
            return [dict(row) for row in cursor.fetchall()]


class DeviceScanQueries:
    """Query helpers for device_scans and device_status tables."""

    @staticmethod
    def create_scan() -> int:
        """Create a new device scan.

        Returns:
            int: ID of created scan
        """
        with get_cursor() as cursor:
            cursor.execute("INSERT INTO device_scans DEFAULT VALUES")
            return cursor.lastrowid

    @staticmethod
    def complete_scan(scan_id: int, device_count: int, unknown_count: int, duration_ms: int):
        """Mark a scan as completed.

        Args:
            scan_id: Scan ID
            device_count: Number of devices found
            unknown_count: Number of unknown devices
            duration_ms: Scan duration in milliseconds
        """
        with get_cursor() as cursor:
            cursor.execute("""
                UPDATE device_scans
                SET scan_completed_at = datetime('now'),
                    device_count = ?,
                    unknown_count = ?,
                    duration_ms = ?
                WHERE id = ?
            """, (device_count, unknown_count, duration_ms, scan_id))

    @staticmethod
    def add_device(
        scan_id: int,
        ip_address: str,
        device_name: Optional[str],
        device_type: Optional[str],
        online: bool,
        ping_ms: Optional[float],
        ports: List[dict]
    ) -> int:
        """Add a device status result.

        Returns:
            int: ID of created device status
        """
        with get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO device_status (
                    scan_id, ip_address, device_name, device_type, online, ping_ms, ports_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (scan_id, ip_address, device_name, device_type, int(online), ping_ms, json.dumps(ports)))
            return cursor.lastrowid

    @staticmethod
    def get_scan(scan_id: int) -> Optional[Dict[str, Any]]:
        """Get a scan by ID with all devices.

        Returns:
            dict or None: Scan data with devices list
        """
        with get_cursor() as cursor:
            cursor.execute("SELECT * FROM device_scans WHERE id = ?", (scan_id,))
            scan_row = cursor.fetchone()
            if not scan_row:
                return None

            scan = dict(scan_row)

            cursor.execute(
                "SELECT * FROM device_status WHERE scan_id = ? ORDER BY ip_address",
                (scan_id,)
            )
            scan["devices"] = [dict(row) for row in cursor.fetchall()]

            return scan


class SettingsQueries:
    """Query helpers for settings table."""

    @staticmethod
    def get(key: str, default: Optional[str] = None) -> Optional[str]:
        """Get a setting value.

        Args:
            key: Setting key
            default: Default value if not found

        Returns:
            str or None: Setting value
        """
        with get_cursor() as cursor:
            cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
            row = cursor.fetchone()
            return row[0] if row else default

    @staticmethod
    def set(key: str, value: str):
        """Set a setting value.

        Args:
            key: Setting key
            value: Setting value
        """
        with get_cursor() as cursor:
            cursor.execute("""
                INSERT OR REPLACE INTO settings (key, value, updated_at)
                VALUES (?, ?, datetime('now'))
            """, (key, value))

    @staticmethod
    def get_all() -> Dict[str, str]:
        """Get all settings.

        Returns:
            dict: All settings as key-value pairs
        """
        with get_cursor() as cursor:
            cursor.execute("SELECT key, value FROM settings")
            return {row[0]: row[1] for row in cursor.fetchall()}
