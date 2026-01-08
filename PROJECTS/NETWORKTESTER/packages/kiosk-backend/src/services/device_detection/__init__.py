"""Device detection and network scanning package."""

from .known_devices import KNOWN_DEVICES, get_device_config, get_all_known_devices
from .scanner import DeviceScanner, get_device_scanner
from .port_checker import check_tcp_port, check_udp_port, ping_device
from .watch_service import WatchService, get_watch_service, WatchSession
from .models import (
    DeviceStatus,
    PortStatus,
    ScanResult,
    DeviceScanResult,
    WatchResult,
)

__all__ = [
    "KNOWN_DEVICES",
    "get_device_config",
    "get_all_known_devices",
    "DeviceScanner",
    "get_device_scanner",
    "check_tcp_port",
    "check_udp_port",
    "ping_device",
    "WatchService",
    "get_watch_service",
    "WatchSession",
    "DeviceStatus",
    "PortStatus",
    "ScanResult",
    "DeviceScanResult",
    "WatchResult",
]
