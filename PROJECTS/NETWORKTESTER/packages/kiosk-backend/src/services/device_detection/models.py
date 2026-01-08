"""Data models for device detection."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Any


class DeviceStatus(str, Enum):
    """Device status values."""

    ONLINE = "online"
    OFFLINE = "offline"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


class PortStatus(str, Enum):
    """Port status values."""

    OPEN = "open"
    CLOSED = "closed"
    TIMEOUT = "timeout"
    ERROR = "error"


@dataclass
class PortCheckResult:
    """Result of a port check."""

    port: int
    protocol: str  # "tcp" or "udp"
    status: PortStatus
    latency_ms: Optional[float] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        result = {"status": self.status.value}
        if self.latency_ms is not None:
            result["latency_ms"] = round(self.latency_ms, 2)
        return result


@dataclass
class DeviceScanResult:
    """Result of scanning a single device."""

    ip: str
    name: str
    type: str
    status: DeviceStatus
    ping_ms: Optional[float] = None
    ports: dict[str, PortCheckResult] = field(default_factory=dict)
    is_known: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "ip": self.ip,
            "name": self.name,
            "type": self.type,
            "status": self.status.value,
            "ping_ms": round(self.ping_ms, 2) if self.ping_ms is not None else None,
            "ports": {
                port: port_result.to_dict()
                for port, port_result in self.ports.items()
            },
        }
        return result


@dataclass
class ScanSummary:
    """Summary of scan results."""

    total_devices: int = 0
    online: int = 0
    offline: int = 0
    degraded: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_devices": self.total_devices,
            "online": self.online,
            "offline": self.offline,
            "degraded": self.degraded,
        }


@dataclass
class ScanResult:
    """Complete scan result."""

    scan_id: str
    started_at: datetime
    status: str  # "running", "completed", "failed"
    duration_ms: float = 0
    summary: ScanSummary = field(default_factory=ScanSummary)
    devices: list[DeviceScanResult] = field(default_factory=list)
    unknown_devices: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "scan_id": self.scan_id,
            "started_at": self.started_at.isoformat() + "Z",
            "status": self.status,
            "duration_ms": round(self.duration_ms, 2),
            "summary": self.summary.to_dict(),
            "devices": [d.to_dict() for d in self.devices],
            "unknown_devices": self.unknown_devices,
        }


@dataclass
class StatusChange:
    """Record of a status change."""

    timestamp: datetime
    from_status: DeviceStatus
    to_status: DeviceStatus

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "timestamp": self.timestamp.isoformat() + "Z",
            "from_status": self.from_status.value,
            "to_status": self.to_status.value,
        }


@dataclass
class WatchResult:
    """Result of a watch session."""

    watch_id: str
    device_ip: str
    poll_interval_ms: int
    status: str  # "watching", "stopped"
    polls_completed: int = 0
    last_poll: Optional[datetime] = None
    current_device_status: Optional[DeviceScanResult] = None
    status_changes: list[StatusChange] = field(default_factory=list)
    duration_seconds: float = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "watch_id": self.watch_id,
            "device_ip": self.device_ip,
            "poll_interval_ms": self.poll_interval_ms,
            "status": self.status,
            "polls_completed": self.polls_completed,
            "last_poll": self.last_poll.isoformat() + "Z" if self.last_poll else None,
            "status_changes": [sc.to_dict() for sc in self.status_changes],
        }

        if self.current_device_status:
            result["current_device_status"] = self.current_device_status.to_dict()

        if self.status == "stopped":
            result["total_polls"] = self.polls_completed
            result["duration_seconds"] = round(self.duration_seconds, 2)

        return result
