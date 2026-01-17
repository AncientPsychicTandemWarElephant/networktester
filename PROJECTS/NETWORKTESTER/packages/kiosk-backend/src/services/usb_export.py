"""USB export service with atomic writes.

SOW-109: USB Export Functionality
Exports test results and profiles to USB storage.
Uses atomic writes to prevent data corruption.
"""

import asyncio
import json
import csv
import io
import os
import subprocess
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, List, TYPE_CHECKING
from enum import Enum
from datetime import datetime
import logging

if TYPE_CHECKING:
    from .usb_monitor import USBMonitor

logger = logging.getLogger(__name__)


class ExportType(Enum):
    TEST_RESULTS = "test_results"
    PROFILES = "profiles"
    FULL_BACKUP = "full_backup"


class ExportFormat(Enum):
    JSON = "json"
    CSV = "csv"
    MARKDOWN = "markdown"


class ExportState(Enum):
    IDLE = "idle"
    VALIDATING = "validating"
    PREPARING = "preparing"
    COPYING = "copying"
    FINALIZING = "finalizing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ExportError(Enum):
    NONE = "none"
    USB_NOT_PRESENT = "usb_not_present"
    USB_NOT_WRITABLE = "usb_not_writable"
    USB_FULL = "usb_full"
    USB_REMOVED = "usb_removed"
    USB_TIMEOUT = "usb_timeout"
    WRITE_ERROR = "write_error"
    CANCELLED = "cancelled"


@dataclass
class ExportProgress:
    state: ExportState = ExportState.IDLE
    percent_complete: int = 0
    current_file: str = ""
    completed_files: int = 0
    total_files: int = 0
    bytes_written: int = 0
    total_bytes: int = 0
    error_code: Optional[ExportError] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


@dataclass
class ExportRequest:
    export_type: ExportType
    formats: List[ExportFormat] = field(default_factory=lambda: [ExportFormat.JSON])
    result_ids: Optional[List[str]] = None  # None = all results
    include_logs: bool = True
    include_plots: bool = True


class USBExportService:
    """
    Export service with atomic writes and comprehensive error handling.
    """

    WRITE_TIMEOUT = 30  # seconds per file
    BUFFER_SIZE = 1024 * 1024  # 1MB write buffer

    def __init__(self, usb_monitor: Optional["USBMonitor"] = None):
        self._usb_monitor = usb_monitor
        self._progress = ExportProgress()
        self._cancelled = False
        self._current_task: Optional[asyncio.Task] = None

    def set_usb_monitor(self, usb_monitor: "USBMonitor"):
        """Set USB monitor after initialization."""
        self._usb_monitor = usb_monitor

    def get_progress(self) -> ExportProgress:
        """Get current export progress."""
        return self._progress

    def cancel(self):
        """Cancel ongoing export."""
        self._cancelled = True
        if self._current_task:
            self._current_task.cancel()

    async def export(self, request: ExportRequest) -> ExportProgress:
        """
        Execute export to USB device.
        Uses atomic writes to prevent corruption.
        """
        self._cancelled = False
        self._progress = ExportProgress(
            state=ExportState.VALIDATING,
            started_at=datetime.now(),
        )

        try:
            # Step 1: Validate USB device
            if not self._usb_monitor:
                return self._fail(ExportError.USB_NOT_PRESENT, "USB monitoring not available")

            device = self._usb_monitor.get_primary_device()
            if not device:
                return self._fail(ExportError.USB_NOT_PRESENT, "No USB device detected")

            if not device.is_writable:
                return self._fail(ExportError.USB_NOT_WRITABLE, "USB device is write-protected")

            mount_point = Path(device.mount_point)

            # Step 2: Prepare export data
            self._progress.state = ExportState.PREPARING
            export_data = await self._prepare_export_data(request)

            # Check space requirements
            required_bytes = self._calculate_export_size(export_data)
            if required_bytes > device.free_bytes:
                return self._fail(
                    ExportError.USB_FULL,
                    f"Insufficient space: need {required_bytes:,} bytes, have {device.free_bytes:,}"
                )

            self._progress.total_bytes = required_bytes
            self._progress.total_files = len(export_data)

            # Step 3: Create export directory
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_dir = mount_point / f"NetworkTester_Export_{timestamp}"
            export_dir.mkdir(parents=True, exist_ok=True)

            # Step 4: Write files with atomic writes
            self._progress.state = ExportState.COPYING

            for i, (filename, content) in enumerate(export_data.items()):
                if self._cancelled:
                    return self._fail(ExportError.CANCELLED, "Export cancelled by user")

                # Check device still present
                if not mount_point.exists():
                    return self._fail(ExportError.USB_REMOVED, "USB device was removed")

                self._progress.current_file = filename

                # ATOMIC WRITE: Write to temp file, then rename
                target_path = export_dir / filename
                await self._write_file_atomic(target_path, content)

                self._progress.completed_files = i + 1
                content_bytes = content.encode() if isinstance(content, str) else content
                self._progress.bytes_written += len(content_bytes)
                self._progress.percent_complete = int((i + 1) / len(export_data) * 100)

            # Step 5: Finalize (sync to ensure data is on disk)
            self._progress.state = ExportState.FINALIZING
            await self._sync_filesystem(export_dir)

            # Success
            self._progress.state = ExportState.COMPLETED
            self._progress.completed_at = datetime.now()
            logger.info(f"Export completed: {export_dir}")

            return self._progress

        except asyncio.TimeoutError:
            return self._fail(ExportError.USB_TIMEOUT, "Write operation timed out")
        except OSError as e:
            if "No such file or directory" in str(e):
                return self._fail(ExportError.USB_REMOVED, "USB device was removed during export")
            return self._fail(ExportError.WRITE_ERROR, str(e))
        except Exception as e:
            logger.exception("Export failed")
            return self._fail(ExportError.WRITE_ERROR, str(e))

    async def _write_file_atomic(self, target_path: Path, content):
        """
        Write file atomically: write to temp, then rename.
        This prevents corruption if USB is removed mid-write.
        """
        target_path.parent.mkdir(parents=True, exist_ok=True)

        # Create temp file in same directory (same filesystem for atomic rename)
        temp_path = target_path.with_suffix('.tmp')

        try:
            # Write to temp file with timeout
            async with asyncio.timeout(self.WRITE_TIMEOUT):
                await asyncio.to_thread(self._write_file_sync, temp_path, content)

            # Atomic rename (on same filesystem, this is atomic)
            temp_path.rename(target_path)

        finally:
            # Clean up temp file if it exists
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass

    def _write_file_sync(self, path: Path, content):
        """Synchronous file write with buffering."""
        mode = 'wb' if isinstance(content, bytes) else 'w'
        encoding = None if isinstance(content, bytes) else 'utf-8'

        with open(path, mode, encoding=encoding, buffering=self.BUFFER_SIZE) as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())

    async def _sync_filesystem(self, path: Path):
        """Sync filesystem to ensure all data is written to device."""
        await asyncio.to_thread(subprocess.run, ['sync'], check=True)

    def _fail(self, error_code: ExportError, message: str) -> ExportProgress:
        """Set failure state and return progress."""
        self._progress.state = ExportState.FAILED
        self._progress.error_code = error_code
        self._progress.error_message = message
        self._progress.completed_at = datetime.now()
        logger.error(f"Export failed: {error_code.value} - {message}")
        return self._progress

    async def _prepare_export_data(self, request: ExportRequest) -> dict:
        """Prepare all export data as dict of filename -> content."""
        data: dict = {}

        if request.export_type in [ExportType.TEST_RESULTS, ExportType.FULL_BACKUP]:
            # Get stored test results
            results = await self._get_test_results(request.result_ids)

            for fmt in request.formats:
                if fmt == ExportFormat.JSON:
                    for result in results:
                        result_id = result.get('id', 'unknown')
                        filename = f"results/{result_id}.json"
                        data[filename] = json.dumps(result, indent=2)

                elif fmt == ExportFormat.CSV:
                    csv_content = self._results_to_csv(results)
                    if csv_content:
                        data["results/all_results.csv"] = csv_content

                elif fmt == ExportFormat.MARKDOWN:
                    for result in results:
                        result_id = result.get('id', 'unknown')
                        filename = f"results/{result_id}.md"
                        data[filename] = self._result_to_markdown(result)

        if request.export_type in [ExportType.PROFILES, ExportType.FULL_BACKUP]:
            profiles = await self._get_profiles()
            if profiles:
                data["profiles/profiles.json"] = json.dumps(profiles, indent=2)

        # If no data, add a README
        if not data:
            data["README.txt"] = (
                "NetworkTester Export\n"
                f"Date: {datetime.now().isoformat()}\n"
                "\nNo test results or profiles found to export.\n"
            )

        return data

    async def _get_test_results(self, result_ids: Optional[List[str]] = None) -> List[dict]:
        """Get test results from storage."""
        # TODO: Integrate with actual results storage when available
        # For now, return empty list
        return []

    async def _get_profiles(self) -> List[dict]:
        """Get profiles from storage."""
        # TODO: Integrate with actual profile storage when available
        # For now, return empty list
        return []

    def _calculate_export_size(self, data: dict) -> int:
        """Calculate total size of export data in bytes."""
        total = 0
        for content in data.values():
            if isinstance(content, str):
                total += len(content.encode())
            else:
                total += len(content)
        return total

    def _results_to_csv(self, results: List[dict]) -> str:
        """Convert results to CSV format."""
        if not results:
            return ""

        output = io.StringIO()

        # Get all unique keys from all results
        all_keys = set()
        for result in results:
            all_keys.update(result.keys())

        fieldnames = sorted(all_keys)
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()

        for result in results:
            writer.writerow(result)

        return output.getvalue()

    def _result_to_markdown(self, result: dict) -> str:
        """Convert result to Markdown format."""
        lines = [
            f"# Test Result: {result.get('id', 'Unknown')}",
            "",
            f"**Test Type:** {result.get('test_type', 'Unknown')}",
            f"**Status:** {result.get('status', 'Unknown')}",
            f"**Date:** {result.get('timestamp', 'Unknown')}",
            "",
            "## Metrics",
            "",
        ]

        metrics = result.get('metrics', {})
        if isinstance(metrics, dict):
            for key, value in metrics.items():
                lines.append(f"- **{key}:** {value}")
        else:
            lines.append("No metrics available")

        return "\n".join(lines)


# Singleton instance (USB monitor set at app startup)
usb_export = USBExportService()


# =============================================================================
# Backward-compatible API for existing routes/export.py
# =============================================================================

class LegacyUSBExportService:
    """
    Legacy USB export service for backward compatibility with routes/export.py.
    This maintains the old API while using the new implementation internally.
    """

    async def get_mounted_usb_drives(self) -> List[dict]:
        """Get list of mounted USB drives.

        Returns:
            List[dict]: List of drive info dicts
        """
        try:
            from .usb_monitor import usb_monitor
            devices = usb_monitor.get_devices()
            return [
                {
                    "mount_point": d.mount_point,
                    "label": d.label or "USB Drive",
                    "total_bytes": d.total_bytes,
                    "free_bytes": d.free_bytes,
                    "filesystem": d.filesystem,
                    "is_writable": d.is_writable,
                }
                for d in devices
                if d.mount_point
            ]
        except ImportError:
            # If usb_monitor not available, try fallback
            return await self._get_usb_drives_fallback()

    async def _get_usb_drives_fallback(self) -> List[dict]:
        """Fallback method to get USB drives using /proc/mounts."""
        import shutil
        drives = []

        try:
            with open('/proc/mounts', 'r') as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2:
                        device, mount_point = parts[0], parts[1]
                        # Check if it looks like a USB mount
                        if '/media/' in mount_point or '/run/media/' in mount_point:
                            try:
                                total, used, free = shutil.disk_usage(mount_point)
                                drives.append({
                                    "mount_point": mount_point,
                                    "label": Path(mount_point).name,
                                    "total_bytes": total,
                                    "free_bytes": free,
                                    "filesystem": parts[2] if len(parts) > 2 else "unknown",
                                    "is_writable": os.access(mount_point, os.W_OK),
                                })
                            except OSError:
                                pass
        except Exception as e:
            logger.error(f"Failed to get USB drives: {e}")

        return drives

    async def export_to_usb(
        self,
        mount_point: str,
        export_data: dict,
        format: str = "json"
    ) -> str:
        """Export data to USB drive.

        Args:
            mount_point: USB mount point path
            export_data: Data to export
            format: Export format (json or csv)

        Returns:
            str: Path to exported file
        """
        mount_path = Path(mount_point)
        if not mount_path.exists():
            raise ValueError(f"Mount point does not exist: {mount_point}")

        # Create export directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        export_dir = mount_path / "NetworkTester_Export"
        export_dir.mkdir(exist_ok=True)

        if format == "json":
            filename = f"export_{timestamp}.json"
            filepath = export_dir / filename
            content = json.dumps(export_data, indent=2)
        elif format == "csv":
            filename = f"export_{timestamp}.csv"
            filepath = export_dir / filename
            # Convert to CSV
            tests = export_data.get("tests", [])
            if tests:
                output = io.StringIO()
                if tests:
                    keys = set()
                    for test in tests:
                        keys.update(test.keys())
                    writer = csv.DictWriter(output, fieldnames=sorted(keys))
                    writer.writeheader()
                    for test in tests:
                        writer.writerow(test)
                content = output.getvalue()
            else:
                content = "No tests to export"
        else:
            raise ValueError(f"Unsupported format: {format}")

        # Write atomically
        temp_path = filepath.with_suffix('.tmp')
        try:
            with open(temp_path, 'w', encoding='utf-8') as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            temp_path.rename(filepath)

            # Sync to ensure data is on disk
            subprocess.run(['sync'], check=True)

            return str(filepath)
        finally:
            if temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass

    async def safe_remove(self, mount_point: str) -> bool:
        """Safely eject USB drive.

        Args:
            mount_point: USB mount point path

        Returns:
            bool: True if successful
        """
        try:
            # Sync filesystem first
            subprocess.run(['sync'], check=True, timeout=10)

            # Try to unmount
            result = subprocess.run(
                ['umount', mount_point],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                logger.info(f"Successfully ejected {mount_point}")
                return True
            else:
                logger.error(f"Failed to unmount: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            logger.error(f"Timeout while ejecting {mount_point}")
            return False
        except Exception as e:
            logger.error(f"Failed to eject {mount_point}: {e}")
            return False


# Legacy singleton for backward compatibility
_legacy_usb_export = LegacyUSBExportService()


def get_usb_export_service() -> LegacyUSBExportService:
    """Get the USB export service (legacy API).

    Returns:
        LegacyUSBExportService: The legacy export service
    """
    return _legacy_usb_export
