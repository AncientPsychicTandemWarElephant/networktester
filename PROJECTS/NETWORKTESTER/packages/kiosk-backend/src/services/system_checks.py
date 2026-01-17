"""
SOW-106 R3: System checks for pre-test validation.

Provides functions to check system configuration before running tests.
"""

import logging
import subprocess
import re
from typing import Optional
import shutil

logger = logging.getLogger(__name__)

# =============================================================================
# SOW-106 R3: UDP Buffer Constants
# =============================================================================

# Required for high-throughput Lidar (MID-360, OS1-64)
# See CLAUDE.md "Lidar Traffic Simulation" section
REQUIRED_RMEM_MAX = 8388608  # 8MB
REQUIRED_RMEM_DEFAULT = 4194304  # 4MB

# Remediation command
UDP_BUFFER_REMEDIATION = (
    "sudo sysctl -w net.core.rmem_max=8388608 && "
    "sudo sysctl -w net.core.rmem_default=4194304"
)


def check_udp_buffers(block_for_lidar: bool = False) -> dict:
    """
    Check if UDP receive buffers are configured for high-throughput Lidar.

    IMPORTANT: For Lidar tests, this check is BLOCKING, not just a warning.
    Small UDP buffers cause 0.5-1% packet loss and intermittent failures.

    Args:
        block_for_lidar: If True, treat insufficient buffers as a blocking error

    Returns:
        {
            "passed": bool,
            "rmem_max": int,
            "rmem_default": int,
            "message": str,
            "remediation": str | None
        }
    """
    try:
        with open("/proc/sys/net/core/rmem_max") as f:
            rmem_max = int(f.read().strip())
        with open("/proc/sys/net/core/rmem_default") as f:
            rmem_default = int(f.read().strip())
    except FileNotFoundError:
        # Running on non-Linux system
        return {
            "passed": True,
            "rmem_max": 0,
            "rmem_default": 0,
            "message": "UDP buffer check skipped (non-Linux system)",
            "remediation": None
        }
    except Exception as e:
        return {
            "passed": False,
            "rmem_max": 0,
            "rmem_default": 0,
            "message": f"Failed to read UDP buffer settings: {e}",
            "remediation": None
        }

    passed = rmem_max >= REQUIRED_RMEM_MAX and rmem_default >= REQUIRED_RMEM_DEFAULT

    if passed:
        return {
            "passed": True,
            "rmem_max": rmem_max,
            "rmem_default": rmem_default,
            "message": f"UDP buffers OK: rmem_max={rmem_max // 1024 // 1024}MB",
            "remediation": None
        }

    # Failed - buffers too small
    return {
        "passed": False,
        "rmem_max": rmem_max,
        "rmem_default": rmem_default,
        "message": (
            f"UDP buffers too small for Lidar: rmem_max={rmem_max // 1024}KB "
            f"(need {REQUIRED_RMEM_MAX // 1024 // 1024}MB)"
        ),
        "remediation": UDP_BUFFER_REMEDIATION
    }


# =============================================================================
# SOW-106 R2: Link Speed Detection
# =============================================================================


def get_interface_link_speed(interface: str) -> int:
    """
    Get link speed in Mbps for an interface.

    Args:
        interface: Network interface name (e.g., "eth0", "eth1")

    Returns:
        Link speed in Mbps (10, 100, 1000) or 0 if unknown
    """
    try:
        result = subprocess.run(
            ["ethtool", interface],
            capture_output=True,
            text=True,
            timeout=5
        )
        # Parse "Speed: 1000Mb/s" or "Speed: 100Mb/s"
        match = re.search(r"Speed:\s*(\d+)Mb/s", result.stdout)
        if match:
            return int(match.group(1))
    except FileNotFoundError:
        # ethtool not installed
        logger.warning(f"ethtool not found, cannot detect link speed for {interface}")
    except subprocess.TimeoutExpired:
        logger.warning(f"ethtool timed out for {interface}")
    except Exception as e:
        logger.warning(f"Failed to get link speed for {interface}: {e}")

    return 0  # Unknown


def calculate_threshold(link_speed_mbps: int, efficiency: float = 0.94) -> int:
    """
    Calculate pass/fail threshold based on link speed.

    Args:
        link_speed_mbps: Detected link speed (10, 100, 1000)
        efficiency: Expected efficiency (default 94% for TCP)

    Returns:
        Threshold in Mbps
    """
    DEFAULT_THRESHOLD = 900  # Fallback assumes gigabit

    if link_speed_mbps <= 0:
        return DEFAULT_THRESHOLD

    return int(link_speed_mbps * efficiency)


# =============================================================================
# SOW-106 R1: Storage Validation
# =============================================================================

# From SOW-041 stress test findings
COMPRESSION_FACTOR = 0.786  # Actual vs theoretical buffer size

# Profile bitrates (from types/profiles.ts)
PROFILE_BITRATES_MBPS = {
    "video-hd": 25,      # Legacy HD
    "video-4k": 50,      # Legacy 4K
    "video-720p30": 10,  # 720p30
    "video-1080p30": 25, # 1080p30
    "video-1080p60": 35, # 1080p60
    "video-4k30": 50,    # 4K30
    "video-4k60": 100,   # 4K60
}


def calculate_required_storage_mb(events: list, duration_seconds: int) -> float:
    """
    Calculate total storage needed for all video events.

    Args:
        events: List of timeline events with channelConfigs
        duration_seconds: Total test duration

    Returns:
        Required storage in MB
    """
    total_mb = 0.0

    for i, event in enumerate(events):
        event_time = event.get("time", 0)
        channel_configs = event.get("channelConfigs", [])

        # Calculate event duration (time until next event or test end)
        # This is a simplified calculation - actual implementation would
        # need the full event list to compute segment durations
        for config in channel_configs:
            traffic_type = config.get("trafficType", "")
            if traffic_type.startswith("video-"):
                bitrate_mbps = PROFILE_BITRATES_MBPS.get(traffic_type, 25)
                # Estimate: assume event lasts ~30s average (will be refined per-segment)
                event_duration = 30
                buffer_mb = (event_duration * bitrate_mbps / 8) * COMPRESSION_FACTOR
                total_mb += buffer_mb

    return total_mb


def get_available_storage_mb(path: str = "/") -> float:
    """
    Get available storage in MB.

    Args:
        path: Filesystem path to check

    Returns:
        Available storage in MB
    """
    try:
        total, used, free = shutil.disk_usage(path)
        return free / (1024 * 1024)
    except Exception as e:
        logger.error(f"Failed to get disk usage: {e}")
        return 0


async def check_storage_for_video_test(
    events: list,
    duration_seconds: int,
    safety_factor: float = 2.0
) -> dict:
    """
    Check if sufficient storage is available for video test.

    Args:
        events: Timeline events with channelConfigs
        duration_seconds: Total test duration
        safety_factor: Multiply required by this for safety margin

    Returns:
        {
            "passed": bool,
            "available_mb": float,
            "required_mb": float,
            "required_with_margin_mb": float,
            "message": str
        }
    """
    required_mb = calculate_required_storage_mb(events, duration_seconds)

    if required_mb == 0:
        return {
            "passed": True,
            "available_mb": 0,
            "required_mb": 0,
            "required_with_margin_mb": 0,
            "message": "No video events - storage check skipped"
        }

    available_mb = get_available_storage_mb("/")
    required_with_margin = required_mb * safety_factor

    if available_mb < required_with_margin:
        return {
            "passed": False,
            "available_mb": available_mb,
            "required_mb": required_mb,
            "required_with_margin_mb": required_with_margin,
            "message": (
                f"Insufficient storage: {available_mb:.0f} MB available, "
                f"{required_with_margin:.0f} MB required "
                f"({required_mb:.0f} MB buffer x {safety_factor:.0f} safety margin)"
            )
        }

    return {
        "passed": True,
        "available_mb": available_mb,
        "required_mb": required_mb,
        "required_with_margin_mb": required_with_margin,
        "message": f"Storage OK: {available_mb:.0f} MB available, {required_mb:.0f} MB required"
    }


# =============================================================================
# SOW-106 R7: Memory Monitor
# =============================================================================

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    logger.warning("psutil not available - memory monitoring disabled")

MEMORY_WARNING_THRESHOLD = 0.80  # 80% usage
MEMORY_CRITICAL_THRESHOLD = 0.90  # 90% usage


def check_memory_pressure() -> dict:
    """
    Check current memory usage and return status.

    Returns:
        {
            "status": "ok" | "warning" | "critical",
            "percent_used": float,
            "available_mb": int,
            "total_mb": int
        }
    """
    if not PSUTIL_AVAILABLE:
        return {
            "status": "unknown",
            "percent_used": 0,
            "available_mb": 0,
            "total_mb": 0,
            "message": "psutil not available"
        }

    memory = psutil.virtual_memory()

    status = "ok"
    if memory.percent >= MEMORY_CRITICAL_THRESHOLD * 100:
        status = "critical"
    elif memory.percent >= MEMORY_WARNING_THRESHOLD * 100:
        status = "warning"

    return {
        "status": status,
        "percent_used": memory.percent,
        "available_mb": memory.available // (1024 * 1024),
        "total_mb": memory.total // (1024 * 1024),
    }


# =============================================================================
# Consolidated Pre-Test Checks
# =============================================================================


def has_video_events(events: list) -> bool:
    """Check if any events have video traffic type."""
    for event in events:
        for config in event.get("channelConfigs", []):
            traffic_type = config.get("trafficType", "")
            if traffic_type.startswith("video-"):
                return True
    return False


def has_lidar_events(events: list) -> bool:
    """Check if any events have Lidar traffic type."""
    for event in events:
        for config in event.get("channelConfigs", []):
            traffic_type = config.get("trafficType", "")
            if traffic_type.startswith("lidar-"):
                return True
    return False


async def run_pre_test_checks(
    events: list,
    duration_seconds: int,
    check_agent: bool = True
) -> list[dict]:
    """
    Run all pre-test system checks.

    Args:
        events: Timeline events
        duration_seconds: Total test duration
        check_agent: Whether to check agent connectivity

    Returns:
        List of check results
    """
    checks = []

    # 1. Memory check (always run)
    memory_check = check_memory_pressure()
    checks.append({
        "name": "memory",
        "passed": memory_check["status"] != "critical",
        "status": memory_check["status"],
        "message": f"Memory: {memory_check['percent_used']:.1f}% used",
        "details": memory_check
    })

    # 2. Storage for video tests (R1)
    if has_video_events(events):
        storage_check = await check_storage_for_video_test(events, duration_seconds)
        checks.append({
            "name": "storage",
            "passed": storage_check["passed"],
            "status": "ok" if storage_check["passed"] else "failed",
            "message": storage_check["message"],
            "details": storage_check
        })

    # 3. UDP buffers for Lidar tests (R3) - BLOCKING
    if has_lidar_events(events):
        udp_check = check_udp_buffers(block_for_lidar=True)
        checks.append({
            "name": "udp_buffers",
            "passed": udp_check["passed"],
            "status": "ok" if udp_check["passed"] else "failed",
            "message": udp_check["message"],
            "details": udp_check,
            "remediation": udp_check.get("remediation")
        })

    return checks
