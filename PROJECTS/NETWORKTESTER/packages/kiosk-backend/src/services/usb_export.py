"""USB export service for exporting data to USB drives."""

import asyncio
import json
import logging
import os
import subprocess
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Any, AsyncGenerator

logger = logging.getLogger(__name__)


@dataclass
class USBDriveEvent:
    """USB drive event."""

    action: str  # "inserted" or "removed"
    device_path: str
    mount_point: Optional[str] = None
    label: Optional[str] = None
    size_gb: Optional[float] = None


class USBExportService:
    """Monitor for USB drives and handle export."""

    USB_MOUNT_BASE = "/media/networktester"
    EXPORT_FILENAME_TEMPLATE = "networktester_export_{timestamp}.{format}"

    def __init__(self):
        """Initialize USB export service."""
        self._monitoring = False
        self._monitor_task: Optional[asyncio.Task] = None

    async def watch_for_usb(self) -> AsyncGenerator[USBDriveEvent, None]:
        """Watch for USB drive insertion/removal.

        Yields:
            USBDriveEvent: Drive events
        """
        # Use udevadm to monitor for USB block devices
        try:
            proc = await asyncio.create_subprocess_exec(
                "udevadm", "monitor", "--kernel", "--subsystem-match=block",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            while True:
                line = await proc.stdout.readline()
                if not line:
                    break

                line = line.decode().strip()
                if "add" in line and ("sd" in line or "mmcblk" in line):
                    # New block device added
                    device_path = self._extract_device_path(line)
                    if device_path and await self._is_usb_device(device_path):
                        # Wait for device to settle
                        await asyncio.sleep(1)
                        mount_point = await self._auto_mount(device_path)

                        yield USBDriveEvent(
                            action="inserted",
                            device_path=device_path,
                            mount_point=mount_point,
                            label=self._get_device_label(device_path),
                            size_gb=self._get_device_size_gb(device_path),
                        )

                elif "remove" in line and ("sd" in line or "mmcblk" in line):
                    device_path = self._extract_device_path(line)
                    if device_path:
                        yield USBDriveEvent(
                            action="removed",
                            device_path=device_path,
                        )

        except Exception as e:
            logger.error(f"USB monitoring error: {e}")

    async def get_mounted_usb_drives(self) -> list[dict[str, Any]]:
        """Get list of currently mounted USB drives.

        Returns:
            list: Mounted USB drives
        """
        drives = []

        try:
            # Check /media mount points
            if os.path.exists("/media"):
                for user_dir in os.listdir("/media"):
                    media_path = os.path.join("/media", user_dir)
                    if os.path.isdir(media_path):
                        for drive in os.listdir(media_path):
                            drive_path = os.path.join(media_path, drive)
                            if os.path.ismount(drive_path):
                                # Get space info
                                stat = os.statvfs(drive_path)
                                free_gb = (stat.f_bavail * stat.f_frsize) / (1024**3)
                                total_gb = (stat.f_blocks * stat.f_frsize) / (1024**3)

                                drives.append({
                                    "mount_point": drive_path,
                                    "label": drive,
                                    "free_gb": round(free_gb, 2),
                                    "total_gb": round(total_gb, 2),
                                })
        except Exception as e:
            logger.error(f"Error listing USB drives: {e}")

        return drives

    async def export_to_usb(
        self,
        mount_point: str,
        data: dict[str, Any],
        format: str = "json",
    ) -> str:
        """Export data to mounted USB drive.

        Args:
            mount_point: USB drive mount point
            data: Data to export
            format: Export format (json or csv)

        Returns:
            str: Path to exported file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.EXPORT_FILENAME_TEMPLATE.format(
            timestamp=timestamp,
            format=format,
        )
        filepath = os.path.join(mount_point, filename)

        try:
            if format == "json":
                with open(filepath, "w") as f:
                    json.dump(data, f, indent=2)
            elif format == "csv":
                csv_content = self._dict_to_csv(data)
                with open(filepath, "w") as f:
                    f.write(csv_content)
            else:
                raise ValueError(f"Unsupported format: {format}")

            # Sync to ensure data is written
            subprocess.run(["sync"], check=True, timeout=10)

            logger.info(f"Exported data to {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Export failed: {e}")
            raise

    async def safe_remove(self, mount_point: str) -> bool:
        """Safely unmount USB drive.

        Args:
            mount_point: Drive mount point

        Returns:
            bool: True if safely removed
        """
        try:
            # Sync first
            subprocess.run(["sync"], check=True, timeout=10)

            # Unmount
            result = subprocess.run(
                ["umount", mount_point],
                capture_output=True,
                timeout=10,
            )

            if result.returncode == 0:
                logger.info(f"Safely removed {mount_point}")
                return True
            else:
                logger.error(f"Failed to unmount: {result.stderr.decode()}")
                return False

        except Exception as e:
            logger.error(f"Safe remove failed: {e}")
            return False

    def _extract_device_path(self, udev_line: str) -> Optional[str]:
        """Extract device path from udevadm output."""
        # Line format: "KERNEL[...] add /devices/.../block/sda1"
        parts = udev_line.split()
        for part in parts:
            if part.startswith("/devices/") and "/block/" in part:
                device_name = part.split("/")[-1]
                return f"/dev/{device_name}"
        return None

    async def _is_usb_device(self, device_path: str) -> bool:
        """Check if device is a USB device."""
        try:
            result = subprocess.run(
                ["udevadm", "info", "--query=property", "--name=" + device_path],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return "ID_BUS=usb" in result.stdout
        except Exception:
            return False

    async def _auto_mount(self, device_path: str) -> Optional[str]:
        """Attempt to auto-mount device.

        Args:
            device_path: Device path (e.g., /dev/sda1)

        Returns:
            str: Mount point or None
        """
        # Create mount point
        device_name = os.path.basename(device_path)
        mount_point = os.path.join(self.USB_MOUNT_BASE, device_name)

        try:
            os.makedirs(mount_point, exist_ok=True)

            result = subprocess.run(
                ["mount", device_path, mount_point],
                capture_output=True,
                timeout=10,
            )

            if result.returncode == 0:
                return mount_point
            else:
                logger.warning(f"Auto-mount failed: {result.stderr.decode()}")
                return None

        except Exception as e:
            logger.error(f"Auto-mount error: {e}")
            return None

    def _get_device_label(self, device_path: str) -> Optional[str]:
        """Get device label."""
        try:
            result = subprocess.run(
                ["blkid", "-o", "value", "-s", "LABEL", device_path],
                capture_output=True,
                text=True,
                timeout=5,
            )
            label = result.stdout.strip()
            return label if label else None
        except Exception:
            return None

    def _get_device_size_gb(self, device_path: str) -> Optional[float]:
        """Get device size in GB."""
        try:
            result = subprocess.run(
                ["blockdev", "--getsize64", device_path],
                capture_output=True,
                text=True,
                timeout=5,
            )
            size_bytes = int(result.stdout.strip())
            return round(size_bytes / (1024**3), 2)
        except Exception:
            return None

    def _dict_to_csv(self, data: dict[str, Any]) -> str:
        """Convert export data to CSV format."""
        tests = data.get("tests", [])
        if not tests:
            return "No tests to export"

        # CSV header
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
            port_results = test.get("port_results", [])
            ports_tested = len(port_results)
            ports_passed = sum(1 for p in port_results if p.get("result") == "pass")
            ports_failed = ports_tested - ports_passed

            row = [
                str(test.get("id", "")),
                test.get("test_type", ""),
                test.get("started_at", ""),
                test.get("completed_at", "") or "",
                test.get("status", ""),
                test.get("overall_result", ""),
                str(ports_tested),
                str(ports_passed),
                str(ports_failed),
            ]
            lines.append(",".join(row))

        return "\n".join(lines)


# Singleton instance
_usb_export_service: Optional[USBExportService] = None


def get_usb_export_service() -> USBExportService:
    """Get global USB export service instance.

    Returns:
        USBExportService: Singleton instance
    """
    global _usb_export_service
    if _usb_export_service is None:
        _usb_export_service = USBExportService()
    return _usb_export_service
