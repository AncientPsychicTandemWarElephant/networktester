"""USB device monitoring service using pyudev and udisks2.

SOW-109: USB Export Functionality
Monitors USB storage devices for export functionality.
Uses udisks2 D-Bus API for secure mounting.
"""

import asyncio
import logging
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, List, Callable
from enum import Enum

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
    mount_point: Optional[str]  # /media/usb0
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
        self._devices: dict[str, USBDeviceInfo] = {}
        self._listeners: List[Callable] = []
        self._running = False
        self._context = None
        self._monitor = None
        self._bus = None

    async def start(self):
        """Start monitoring USB devices."""
        if self._running:
            return

        self._running = True

        try:
            # Import pyudev and dbus lazily to allow running without them
            import pyudev
            import dbus

            self._context = pyudev.Context()
            self._bus = dbus.SystemBus()

            # Initial scan
            await self._scan_existing_devices()

            # Start udev monitor
            self._monitor = pyudev.Monitor.from_netlink(self._context)
            self._monitor.filter_by(subsystem='block', device_type='partition')

            # Run monitor in background
            asyncio.create_task(self._monitor_loop())
            logger.info("USB monitor started")

        except ImportError as e:
            logger.warning(f"USB monitoring unavailable (missing dependencies): {e}")
            self._running = False
        except Exception as e:
            logger.error(f"Failed to start USB monitor: {e}")
            self._running = False

    async def stop(self):
        """Stop monitoring."""
        self._running = False
        if self._monitor:
            self._monitor = None
        logger.info("USB monitor stopped")

    async def _scan_existing_devices(self):
        """Scan for already-connected USB devices."""
        if not self._context:
            return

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
        import dbus

        obj = self._bus.get_object('org.freedesktop.UDisks2', block_path)
        iface = dbus.Interface(obj, 'org.freedesktop.UDisks2.Filesystem')
        options = {'options': 'noexec,nosuid,nodev'}  # Security: no execution
        return str(iface.Mount(options))

    async def _mount_device_udisks2(self, device_path: str) -> bool:
        """Mount device using udisks2 D-Bus API (more secure than raw mount)."""
        if not self._bus:
            return False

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

        except Exception as e:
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
        import dbus

        obj = self._bus.get_object('org.freedesktop.UDisks2', block_path)
        iface = dbus.Interface(obj, 'org.freedesktop.UDisks2.Filesystem')
        iface.Unmount({})

    async def eject_device(self, device_path: str) -> bool:
        """Safely eject device using udisks2."""
        if not self._bus:
            return False

        try:
            block_path = self._device_to_dbus_path(device_path)

            # Run D-Bus call in thread to avoid blocking event loop
            await asyncio.to_thread(self._unmount_sync, block_path)

            if device_path in self._devices:
                self._devices[device_path].state = USBState.NOT_PRESENT
                self._devices[device_path].mount_point = None

            logger.info(f"Ejected {device_path}")
            return True

        except Exception as e:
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
