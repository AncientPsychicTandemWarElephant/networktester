# SOW-109: USB Export Functionality

## Overview

| Field | Value |
|-------|-------|
| **Priority** | P1 - High |
| **Effort** | Large (7-10 days) |
| **Dependencies** | SOW-011 (Results Storage), SOW-020 (Shared Results Page) |
| **Status** | Draft |

## Background

The NETWORKTESTER kiosk runs on Raspberry Pi hardware in production environments where network connectivity for data export may be unavailable. Users need a reliable way to export test results, reports, and configuration profiles to USB storage devices.

**Use Cases:**
- Compliance audits: Exporting test evidence for quality documentation
- Troubleshooting: Sharing detailed test data with support teams
- Backup: Preserving test profiles and configurations
- Reporting: Generating reports for stakeholders without network access

---

## Requirements

### REQ-1: USB Detection Service

Backend service for detecting and monitoring USB storage devices using pyudev and udisks2.

**NOTE:** Use udisks2 D-Bus API for mounting (not raw mount commands) for better security and systemd integration.

```python
# packages/kiosk-backend/src/services/usb_monitor.py

import asyncio
import pyudev
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, List, Callable
from enum import Enum
import logging
import dbus
import dbus.mainloop.glib

logger = logging.getLogger(__name__)

class USBState(Enum):
    NOT_PRESENT = "not_present"
    DETECTED = "detected"
    MOUNTING = "mounting"
    MOUNTED = "mounted"
    UNMOUNTING = "unmounting"
    ERROR = "error"

class USBError(Enum):
    NONE = "none"
    UNREADABLE_FILESYSTEM = "unreadable_filesystem"
    MOUNT_FAILED = "mount_failed"
    WRITE_PROTECTED = "write_protected"
    PERMISSION_DENIED = "permission_denied"
    DEVICE_BUSY = "device_busy"
    INSUFFICIENT_SPACE = "insufficient_space"
    UNKNOWN = "unknown"

@dataclass
class USBDeviceInfo:
    device_path: str           # /dev/sda1
    mount_point: Optional[str] # /media/usb0
    label: Optional[str]       # "MY_USB"
    filesystem: Optional[str]  # "vfat", "ntfs", "ext4"
    total_bytes: int
    free_bytes: int
    used_bytes: int
    state: USBState
    error: USBError
    is_writable: bool
    vendor: Optional[str]
    model: Optional[str]

class USBMonitor:
    """
    Monitors USB storage devices using pyudev and udisks2.
    Uses udisks2 D-Bus API for secure mounting.
    """

    SUPPORTED_FILESYSTEMS = {"vfat", "fat32", "ntfs", "ext4", "ext3", "exfat"}
    MOUNT_TIMEOUT = 10  # seconds

    def __init__(self):
        self._context = pyudev.Context()
        self._monitor: Optional[pyudev.Monitor] = None
        self._devices: dict[str, USBDeviceInfo] = {}
        self._listeners: List[Callable] = []
        self._running = False
        self._bus = dbus.SystemBus()

    async def start(self):
        """Start monitoring USB devices."""
        if self._running:
            return

        self._running = True

        # Initial scan
        await self._scan_existing_devices()

        # Start udev monitor
        self._monitor = pyudev.Monitor.from_netlink(self._context)
        self._monitor.filter_by(subsystem='block', device_type='partition')

        # Run monitor in background
        asyncio.create_task(self._monitor_loop())
        logger.info("USB monitor started")

    async def stop(self):
        """Stop monitoring."""
        self._running = False
        if self._monitor:
            self._monitor = None
        logger.info("USB monitor stopped")

    async def _scan_existing_devices(self):
        """Scan for already-connected USB devices."""
        for device in self._context.list_devices(subsystem='block', DEVTYPE='partition'):
            if self._is_usb_device(device):
                await self._handle_device_add(device)

    async def _monitor_loop(self):
        """Main monitoring loop."""
        while self._running:
            try:
                if self._monitor:
                    device = self._monitor.poll(timeout=1)
                    if device:
                        if device.action == 'add' and self._is_usb_device(device):
                            await self._handle_device_add(device)
                        elif device.action == 'remove':
                            await self._handle_device_remove(device)
            except Exception as e:
                logger.error(f"USB monitor error: {e}")
            await asyncio.sleep(0.1)

    def _is_usb_device(self, device) -> bool:
        """Check if device is a USB storage device."""
        parent = device.find_parent(subsystem='usb', device_type='usb_device')
        return parent is not None

    async def _handle_device_add(self, device):
        """Handle USB device insertion."""
        device_path = device.device_node
        if not device_path:
            return

        fs_type = device.get('ID_FS_TYPE', '')
        label = device.get('ID_FS_LABEL', 'USB Drive')
        vendor = device.get('ID_VENDOR', 'Unknown')
        model = device.get('ID_MODEL', 'USB Device')

        info = USBDeviceInfo(
            device_path=device_path,
            mount_point=None,
            label=label,
            filesystem=fs_type,
            total_bytes=0,
            free_bytes=0,
            used_bytes=0,
            state=USBState.DETECTED,
            error=USBError.NONE,
            is_writable=False,
            vendor=vendor,
            model=model,
        )

        # Check filesystem support
        if fs_type.lower() not in self.SUPPORTED_FILESYSTEMS:
            info.state = USBState.ERROR
            info.error = USBError.UNREADABLE_FILESYSTEM

        self._devices[device_path] = info
        await self._mount_device_udisks2(device_path)
        self._notify_listeners('add', info)

    async def _handle_device_remove(self, device):
        """Handle USB device removal."""
        device_path = device.device_node
        if device_path in self._devices:
            info = self._devices.pop(device_path)
            self._notify_listeners('remove', info)

    def _device_to_dbus_path(self, device_path: str) -> str:
        """
        Convert device path to D-Bus object path.
        /dev/sda1 -> /org/freedesktop/UDisks2/block_devices/sda1

        Note: udisks2 D-Bus paths use the device name without /dev/ prefix.
        Special characters in device names must be escaped per D-Bus spec,
        but standard device names (sda1, nvme0n1p1) don't need escaping.
        """
        if not device_path.startswith('/dev/'):
            raise ValueError(f"Invalid device path: {device_path}")

        device_name = device_path.replace('/dev/', '')
        # Validate device name contains only allowed chars
        if not all(c.isalnum() or c in '-_' for c in device_name):
            logger.warning(f"Device name may need D-Bus escaping: {device_name}")

        return f"/org/freedesktop/UDisks2/block_devices/{device_name}"

    def _mount_sync(self, block_path: str) -> str:
        """Synchronous D-Bus mount call (run via asyncio.to_thread)."""
        obj = self._bus.get_object('org.freedesktop.UDisks2', block_path)
        iface = dbus.Interface(obj, 'org.freedesktop.UDisks2.Filesystem')
        options = {'options': 'noexec,nosuid,nodev'}  # Security: no execution
        return str(iface.Mount(options))

    async def _mount_device_udisks2(self, device_path: str) -> bool:
        """Mount device using udisks2 D-Bus API (more secure than raw mount)."""
        try:
            block_path = self._device_to_dbus_path(device_path)

            # Run D-Bus call in thread to avoid blocking event loop
            mount_point = await asyncio.to_thread(self._mount_sync, block_path)

            if device_path in self._devices:
                self._devices[device_path].mount_point = mount_point
                self._devices[device_path].state = USBState.MOUNTED
                await self._update_device_stats(device_path)
                await self._check_writable(device_path)

            logger.info(f"Mounted {device_path} at {mount_point}")
            return True

        except dbus.DBusException as e:
            logger.error(f"Failed to mount {device_path}: {e}")
            if device_path in self._devices:
                self._devices[device_path].state = USBState.ERROR
                self._devices[device_path].error = USBError.MOUNT_FAILED
            return False

    async def _update_device_stats(self, device_path: str):
        """Update device space statistics."""
        if device_path not in self._devices:
            return

        info = self._devices[device_path]
        if not info.mount_point:
            return

        try:
            import shutil
            total, used, free = shutil.disk_usage(info.mount_point)
            info.total_bytes = total
            info.used_bytes = used
            info.free_bytes = free
        except Exception as e:
            logger.error(f"Failed to get disk usage: {e}")

    async def _check_writable(self, device_path: str):
        """Check if device is writable by attempting to create a test file."""
        if device_path not in self._devices:
            return

        info = self._devices[device_path]
        if not info.mount_point:
            return

        test_file = Path(info.mount_point) / '.networktester_write_test'
        try:
            test_file.write_text('test')
            test_file.unlink()
            info.is_writable = True
        except (PermissionError, OSError):
            info.is_writable = False
            info.error = USBError.WRITE_PROTECTED

    def _unmount_sync(self, block_path: str) -> None:
        """Synchronous D-Bus unmount call (run via asyncio.to_thread)."""
        obj = self._bus.get_object('org.freedesktop.UDisks2', block_path)
        iface = dbus.Interface(obj, 'org.freedesktop.UDisks2.Filesystem')
        iface.Unmount({})

    async def eject_device(self, device_path: str) -> bool:
        """Safely eject device using udisks2."""
        try:
            block_path = self._device_to_dbus_path(device_path)

            # Run D-Bus call in thread to avoid blocking event loop
            await asyncio.to_thread(self._unmount_sync, block_path)

            if device_path in self._devices:
                self._devices[device_path].state = USBState.NOT_PRESENT
                self._devices[device_path].mount_point = None

            logger.info(f"Ejected {device_path}")
            return True

        except dbus.DBusException as e:
            logger.error(f"Failed to eject {device_path}: {e}")
            return False

    def get_devices(self) -> List[USBDeviceInfo]:
        """Get list of detected USB devices."""
        return list(self._devices.values())

    def get_primary_device(self) -> Optional[USBDeviceInfo]:
        """Get the first writable mounted device."""
        for device in self._devices.values():
            if device.state == USBState.MOUNTED and device.is_writable:
                return device
        return None

    def add_listener(self, callback: Callable):
        """Add listener for device events."""
        self._listeners.append(callback)

    def _notify_listeners(self, event: str, device: USBDeviceInfo):
        """Notify all listeners of device event."""
        for listener in self._listeners:
            try:
                listener(event, device)
            except Exception as e:
                logger.error(f"Listener error: {e}")

# Singleton instance
usb_monitor = USBMonitor()
```

### REQ-2: Export Service with Atomic Writes

**NOTE:** Use atomic writes (write to temp file, then rename) to prevent data corruption if USB is removed mid-write.

```python
# packages/kiosk-backend/src/services/usb_export.py

import asyncio
import json
import csv
import io
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum
from datetime import datetime
import tempfile
import shutil
import logging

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

    def __init__(self, usb_monitor, results_storage, profile_storage):
        self._usb_monitor = usb_monitor
        self._results_storage = results_storage
        self._profile_storage = profile_storage
        self._progress = ExportProgress()
        self._cancelled = False
        self._current_task: Optional[asyncio.Task] = None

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
                self._progress.bytes_written += len(content.encode() if isinstance(content, str) else content)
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

    async def _write_file_atomic(self, target_path: Path, content: str | bytes):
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
                except:
                    pass

    def _write_file_sync(self, path: Path, content: str | bytes):
        """Synchronous file write with buffering."""
        mode = 'wb' if isinstance(content, bytes) else 'w'
        encoding = None if isinstance(content, bytes) else 'utf-8'

        with open(path, mode, encoding=encoding, buffering=self.BUFFER_SIZE) as f:
            f.write(content)
            f.flush()
            import os
            os.fsync(f.fileno())

    async def _sync_filesystem(self, path: Path):
        """Sync filesystem to ensure all data is written to device."""
        import subprocess
        await asyncio.to_thread(subprocess.run, ['sync'], check=True)

    def _fail(self, error_code: ExportError, message: str) -> ExportProgress:
        """Set failure state and return progress."""
        self._progress.state = ExportState.FAILED
        self._progress.error_code = error_code
        self._progress.error_message = message
        self._progress.completed_at = datetime.now()
        logger.error(f"Export failed: {error_code.value} - {message}")
        return self._progress

    async def _prepare_export_data(self, request: ExportRequest) -> dict[str, str]:
        """Prepare all export data as dict of filename -> content."""
        data = {}

        if request.export_type in [ExportType.TEST_RESULTS, ExportType.FULL_BACKUP]:
            results = await self._results_storage.list_all(ids=request.result_ids)

            for fmt in request.formats:
                if fmt == ExportFormat.JSON:
                    for result in results:
                        filename = f"results/{result.id}.json"
                        data[filename] = json.dumps(result.to_dict(), indent=2)

                elif fmt == ExportFormat.CSV:
                    csv_content = self._results_to_csv(results)
                    data["results/all_results.csv"] = csv_content

                elif fmt == ExportFormat.MARKDOWN:
                    for result in results:
                        filename = f"results/{result.id}.md"
                        data[filename] = self._result_to_markdown(result)

        if request.export_type in [ExportType.PROFILES, ExportType.FULL_BACKUP]:
            profiles = await self._profile_storage.list_all()
            data["profiles/profiles.json"] = json.dumps(profiles, indent=2)

        return data

    def _calculate_export_size(self, data: dict[str, str]) -> int:
        """Calculate total size of export data in bytes."""
        return sum(len(content.encode() if isinstance(content, str) else content)
                   for content in data.values())

    def _results_to_csv(self, results) -> str:
        """Convert results to CSV format."""
        output = io.StringIO()
        if not results:
            return ""

        writer = csv.DictWriter(output, fieldnames=list(results[0].to_dict().keys()))
        writer.writeheader()
        for result in results:
            writer.writerow(result.to_dict(flatten=True))

        return output.getvalue()

    def _result_to_markdown(self, result) -> str:
        """Convert result to Markdown format."""
        d = result.to_dict()
        lines = [
            f"# Test Result: {d.get('id', 'Unknown')}",
            "",
            f"**Test Type:** {d.get('test_type', 'Unknown')}",
            f"**Status:** {d.get('status', 'Unknown')}",
            f"**Date:** {d.get('timestamp', 'Unknown')}",
            "",
            "## Metrics",
            "",
        ]

        metrics = d.get('metrics', {})
        for key, value in metrics.items():
            lines.append(f"- **{key}:** {value}")

        return "\n".join(lines)

# Singleton
usb_export = USBExportService(None, None, None)  # Initialized at app startup
```

### REQ-3: USB Status API

```python
# packages/kiosk-backend/src/api/usb.py

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import Optional, List
from ..services.usb_monitor import usb_monitor, USBState, USBError
from ..services.usb_export import usb_export, ExportRequest, ExportType, ExportFormat, ExportState

router = APIRouter(prefix="/usb", tags=["usb"])

class USBDeviceResponse(BaseModel):
    device_path: str
    mount_point: Optional[str]
    label: Optional[str]
    filesystem: Optional[str]
    total_bytes: int
    free_bytes: int
    state: str
    error: str
    is_writable: bool
    vendor: Optional[str]
    model: Optional[str]

class USBStatusResponse(BaseModel):
    devices: List[USBDeviceResponse]
    has_writable_device: bool

@router.get("/status")
async def get_usb_status() -> USBStatusResponse:
    """Get USB device status."""
    devices = usb_monitor.get_devices()
    return USBStatusResponse(
        devices=[
            USBDeviceResponse(
                device_path=d.device_path,
                mount_point=d.mount_point,
                label=d.label,
                filesystem=d.filesystem,
                total_bytes=d.total_bytes,
                free_bytes=d.free_bytes,
                state=d.state.value,
                error=d.error.value,
                is_writable=d.is_writable,
                vendor=d.vendor,
                model=d.model,
            )
            for d in devices
        ],
        has_writable_device=usb_monitor.get_primary_device() is not None,
    )

@router.post("/{device_path}/eject")
async def eject_device(device_path: str):
    """Safely eject USB device."""
    # URL decode the device path
    import urllib.parse
    device_path = urllib.parse.unquote(device_path)

    success = await usb_monitor.eject_device(device_path)
    return {"success": success}
```

### REQ-4: Export API

```python
# packages/kiosk-backend/src/api/export.py

from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from ..services.usb_export import (
    usb_export, ExportRequest, ExportType, ExportFormat,
    ExportState, ExportProgress
)

router = APIRouter(prefix="/export", tags=["export"])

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

@router.post("/start")
async def start_export(request: StartExportRequest):
    """Start export to USB device."""
    export_request = ExportRequest(
        export_type=ExportType(request.export_type),
        formats=[ExportFormat(f) for f in request.formats],
        result_ids=request.result_ids,
        include_logs=request.include_logs,
    )

    # Start export in background
    import asyncio
    asyncio.create_task(usb_export.export(export_request))

    return {"status": "started"}

@router.post("/cancel")
async def cancel_export():
    """Cancel ongoing export."""
    usb_export.cancel()
    return {"status": "cancelled"}

@router.get("/progress")
async def get_export_progress() -> ExportProgressResponse:
    """Get current export progress."""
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
```

### REQ-5: Frontend USB Hook

```typescript
// packages/kiosk-ui/src/hooks/useUSBStatus.ts

import { useState, useEffect, useCallback } from 'react';
import { api } from '../api/kiosk-backend';

export interface USBDevice {
  devicePath: string;
  mountPoint: string | null;
  label: string | null;
  filesystem: string | null;
  totalBytes: number;
  freeBytes: number;
  state: 'not_present' | 'detected' | 'mounting' | 'mounted' | 'error';
  error: 'none' | 'unreadable_filesystem' | 'mount_failed' | 'write_protected' | 'permission_denied';
  isWritable: boolean;
  vendor: string | null;
  model: string | null;
}

export function useUSBStatus() {
  const [devices, setDevices] = useState<USBDevice[]>([]);
  const [hasWritableDevice, setHasWritableDevice] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const response = await api.get('/usb/status');
      setDevices(response.data.devices.map((d: any) => ({
        devicePath: d.device_path,
        mountPoint: d.mount_point,
        label: d.label,
        filesystem: d.filesystem,
        totalBytes: d.total_bytes,
        freeBytes: d.free_bytes,
        state: d.state,
        error: d.error,
        isWritable: d.is_writable,
        vendor: d.vendor,
        model: d.model,
      })));
      setHasWritableDevice(response.data.has_writable_device);
      setError(null);
    } catch (err) {
      setError('Failed to get USB status');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, 2000); // Poll every 2 seconds
    return () => clearInterval(interval);
  }, [refresh]);

  const ejectDevice = useCallback(async (devicePath: string) => {
    try {
      await api.post(`/usb/${encodeURIComponent(devicePath)}/eject`);
      await refresh();
      return true;
    } catch {
      return false;
    }
  }, [refresh]);

  const formatFreeSpace = (bytes: number): string => {
    if (bytes >= 1024 * 1024 * 1024) {
      return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(0)} MB`;
  };

  const getStatusMessage = (device: USBDevice): string => {
    switch (device.error) {
      case 'unreadable_filesystem':
        return `Unsupported format: ${device.filesystem || 'unknown'}`;
      case 'mount_failed':
        return 'Failed to mount device';
      case 'write_protected':
        return 'Device is write-protected';
      case 'permission_denied':
        return 'Permission denied';
      default:
        if (device.state === 'mounted' && device.isWritable) {
          return `Ready - ${formatFreeSpace(device.freeBytes)} free`;
        }
        return device.state;
    }
  };

  return {
    devices,
    primaryDevice: devices.find(d => d.state === 'mounted' && d.isWritable) || null,
    hasWritableDevice,
    isLoading,
    error,
    refresh,
    ejectDevice,
    formatFreeSpace,
    getStatusMessage,
  };
}
```

### REQ-6: Export Dialog Component

```typescript
// packages/kiosk-ui/src/components/Export/ExportDialog.tsx

import { useState, useEffect } from 'react';
import { useUSBStatus } from '../../hooks/useUSBStatus';
import { api } from '../../api/kiosk-backend';

export interface ExportDialogProps {
  onClose: () => void;
}

type ExportState = 'idle' | 'exporting' | 'completed' | 'failed';

export function ExportDialog({ onClose }: ExportDialogProps) {
  const { primaryDevice, hasWritableDevice, formatFreeSpace, getStatusMessage } = useUSBStatus();
  const [exportType, setExportType] = useState<'test_results' | 'profiles' | 'full_backup'>('test_results');
  const [formats, setFormats] = useState<string[]>(['json']);
  const [exportState, setExportState] = useState<ExportState>('idle');
  const [progress, setProgress] = useState({ percent: 0, currentFile: '' });
  const [error, setError] = useState<string | null>(null);

  const startExport = async () => {
    setExportState('exporting');
    setError(null);

    try {
      await api.post('/export/start', {
        export_type: exportType,
        formats,
      });

      // Poll for progress
      const pollInterval = setInterval(async () => {
        const res = await api.get('/export/progress');
        const p = res.data;

        setProgress({ percent: p.percent_complete, currentFile: p.current_file });

        if (p.state === 'completed') {
          clearInterval(pollInterval);
          setExportState('completed');
        } else if (p.state === 'failed') {
          clearInterval(pollInterval);
          setExportState('failed');
          setError(p.error_message || 'Export failed');
        }
      }, 500);

    } catch (err: any) {
      setExportState('failed');
      setError(err.response?.data?.detail || 'Failed to start export');
    }
  };

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
      <div className="bg-gray-800 rounded-lg p-6 w-[480px] max-h-[90vh] overflow-y-auto">
        <h2 className="text-2xl font-bold mb-4">Export to USB</h2>

        {/* USB Status */}
        <div className="mb-6 p-4 bg-gray-700 rounded-lg">
          <div className="flex items-center gap-3">
            <div className={`w-3 h-3 rounded-full ${
              hasWritableDevice ? 'bg-green-500' : 'bg-gray-500'
            }`} />
            <div>
              <div className="font-medium">
                {primaryDevice?.label || 'No USB Device'}
              </div>
              <div className="text-sm text-gray-400">
                {primaryDevice
                  ? getStatusMessage(primaryDevice)
                  : 'Insert a USB drive to export'
                }
              </div>
            </div>
          </div>
        </div>

        {/* Export Options */}
        {exportState === 'idle' && (
          <>
            <div className="mb-4">
              <label className="block text-sm text-gray-400 mb-2">Export Type</label>
              <select
                value={exportType}
                onChange={(e) => setExportType(e.target.value as any)}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              >
                <option value="test_results">Test Results</option>
                <option value="profiles">Profiles Only</option>
                <option value="full_backup">Full Backup</option>
              </select>
            </div>

            <div className="mb-6">
              <label className="block text-sm text-gray-400 mb-2">Formats</label>
              <div className="flex gap-4">
                {['json', 'csv', 'markdown'].map((fmt) => (
                  <label key={fmt} className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={formats.includes(fmt)}
                      onChange={(e) => {
                        if (e.target.checked) {
                          setFormats([...formats, fmt]);
                        } else {
                          setFormats(formats.filter(f => f !== fmt));
                        }
                      }}
                    />
                    {fmt.toUpperCase()}
                  </label>
                ))}
              </div>
            </div>
          </>
        )}

        {/* Progress */}
        {exportState === 'exporting' && (
          <div className="mb-6">
            <div className="mb-2 flex justify-between text-sm">
              <span>Exporting...</span>
              <span>{progress.percent}%</span>
            </div>
            <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-blue-500 transition-all"
                style={{ width: `${progress.percent}%` }}
              />
            </div>
            <div className="mt-2 text-sm text-gray-400 truncate">
              {progress.currentFile}
            </div>
          </div>
        )}

        {/* Success */}
        {exportState === 'completed' && (
          <div className="mb-6 p-4 bg-green-900/50 border border-green-700 rounded-lg">
            <div className="text-green-400 font-medium">Export Complete!</div>
            <div className="text-sm text-gray-400 mt-1">
              Files exported to USB drive. You can safely remove the device.
            </div>
          </div>
        )}

        {/* Error */}
        {exportState === 'failed' && error && (
          <div className="mb-6 p-4 bg-red-900/50 border border-red-700 rounded-lg">
            <div className="text-red-400 font-medium">Export Failed</div>
            <div className="text-sm text-gray-400 mt-1">{error}</div>
          </div>
        )}

        {/* Buttons */}
        <div className="flex gap-3 justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded"
          >
            {exportState === 'completed' ? 'Done' : 'Cancel'}
          </button>
          {exportState === 'idle' && (
            <button
              onClick={startExport}
              disabled={!hasWritableDevice || formats.length === 0}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Start Export
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
```

---

## File Locations

### New Files

| File | Description |
|------|-------------|
| `kiosk-backend/src/services/usb_monitor.py` | USB device detection with udisks2 |
| `kiosk-backend/src/services/usb_export.py` | Export service with atomic writes |
| `kiosk-backend/src/api/usb.py` | USB status endpoints |
| `kiosk-backend/src/api/export.py` | Export endpoints |
| `kiosk-ui/src/hooks/useUSBStatus.ts` | USB status hook |
| `kiosk-ui/src/components/Export/ExportDialog.tsx` | Export dialog |

### Modified Files

| File | Changes |
|------|---------|
| `kiosk-backend/src/main.py` | Register usb and export routers |
| `kiosk-ui/src/pages/TestResults/index.tsx` | Add export button |

---

## Dependencies

### Python

```
# Add to kiosk-backend/requirements.txt
pyudev>=0.24.0
dbus-python>=1.3.0
```

### System

```bash
# Required on Raspberry Pi
sudo apt install -y udisks2 python3-dbus
```

---

## Security Considerations

1. **Mount options**: Always mount with `noexec,nosuid,nodev` to prevent malicious code execution
2. **Path validation**: Validate all file paths to prevent directory traversal attacks
3. **Filename sanitization**: Remove special characters from exported filenames
4. **Size limits**: Limit export size to prevent DoS attacks
5. **Audit logging**: Log all export operations with timestamps

---

## Acceptance Criteria

### Core Functionality
- [ ] USB device detected within 3 seconds of insertion
- [ ] Mount/unmount works correctly with udisks2
- [ ] Export creates files on USB
- [ ] Atomic writes prevent corruption on removal
- [ ] Progress updates shown during export
- [ ] Safe eject functionality works

### Error Handling
- [ ] Clear error for unsupported filesystem
- [ ] Clear error for write-protected USB
- [ ] Clear error for insufficient space
- [ ] Graceful handling of USB removal during export

### User Experience
- [ ] Export button disabled when no USB present
- [ ] Progress bar shows accurate percentage
- [ ] Error messages are user-friendly
- [ ] Success message with safe eject reminder

---

## References

- SOW-011: Results Storage
- SOW-020: Shared Results Page
- [udisks2 Documentation](https://www.freedesktop.org/wiki/Software/udisks/)
- [pyudev Documentation](https://pyudev.readthedocs.io/)
