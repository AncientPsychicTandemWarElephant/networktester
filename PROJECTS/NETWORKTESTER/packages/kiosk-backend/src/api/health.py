"""Health check endpoint."""

import asyncio
import logging
import os
import socket
import time
from datetime import datetime
from typing import Any

import psutil
from fastapi import APIRouter, Request

logger = logging.getLogger(__name__)

from ..services import (
    get_agent_client,
    get_interface_manager,
    get_config_service,
    get_iperf3_runner,
    get_route_manager,
    check_udp_buffers,
    check_storage_for_video_test,
    check_memory_pressure,
    get_interface_link_speed,
)
from ..services.agent_client import AgentClientError
from ..services.iperf3_runner import Iperf3RunnerError
from ..middleware import limiter

router = APIRouter()


def get_kiosk_ip() -> str:
    """Get Kiosk IP address.

    Tries to detect actual IP, falls back to configured default.

    Returns:
        str: Kiosk IP address
    """
    try:
        # Try to get IP from eth0 interface
        addrs = psutil.net_if_addrs()
        if "eth0" in addrs:
            for addr in addrs["eth0"]:
                if addr.family.name == "AF_INET":
                    return addr.address
    except Exception:
        pass
    return "10.42.0.50"  # Default fallback


def get_cpu_temperature() -> float:
    """Get CPU temperature in Celsius (SOW-085).

    Returns:
        float: Temperature in Celsius, or 0 if not available
    """
    try:
        # Try psutil sensors (Linux with hwmon)
        temps = psutil.sensors_temperatures()
        if 'cpu_thermal' in temps:  # Raspberry Pi
            return temps['cpu_thermal'][0].current
        if 'coretemp' in temps:  # Intel
            return temps['coretemp'][0].current

        # Fallback: Read directly from Raspberry Pi thermal zone
        thermal_path = '/sys/class/thermal/thermal_zone0/temp'
        if os.path.exists(thermal_path):
            with open(thermal_path) as f:
                return int(f.read().strip()) / 1000.0
    except Exception as e:
        logger.debug(f"Could not get CPU temperature: {e}")

    return 0.0


async def get_agent_ping_ms() -> float | None:
    """Measure ping latency to agent in milliseconds (SOW-085).

    Uses TCP health check timing for reliable measurement.

    Returns:
        float: Latency in ms, or None if unreachable
    """
    try:
        agent_client = get_agent_client()
        start = time.monotonic()
        await agent_client.health_check()
        end = time.monotonic()

        return round((end - start) * 1000, 1)
    except Exception:
        return None


def get_kiosk_info() -> dict:
    """Get Kiosk system information.

    Returns:
        dict: System info
    """
    boot_time = psutil.boot_time()
    uptime_seconds = time.time() - boot_time

    return {
        "hostname": socket.gethostname(),
        "ip": get_kiosk_ip(),
        "uptime_seconds": int(uptime_seconds),
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "memory_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage("/").percent,
        "cpu_temp": round(get_cpu_temperature(), 1),
    }


@router.get("/health")
@limiter.limit("60/minute")
async def health_check(request: Request):
    """Get Kiosk and Agent health status.

    Returns comprehensive health information including:
    - Kiosk system metrics
    - Agent connection status
    - USB-ETH adapter status

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Complete health information
    """
    agent_client = get_agent_client()
    interface_manager = get_interface_manager()
    config_service = get_config_service()

    # Get Agent IP from config
    agent_config = config_service.get_agent_config()
    agent_ip = agent_config.get("ip", "10.42.0.51")

    # Get Kiosk info
    kiosk_info = get_kiosk_info()

    # Get Agent status (SOW-070: Include route info)
    route_manager = get_route_manager()
    route_status = await route_manager.get_route_status()

    agent_status = {
        "status": "disconnected",
        "ip": agent_ip,
        "pingMs": None,
        "lastSeen": None,
        "apiVersion": None,
        "routeInterface": route_status.get('route_interface'),  # SOW-070
        "routeMethod": None,  # SOW-070
    }

    try:
        # SOW-104: Use get_agent_ping_ms() which measures actual round-trip time
        # agent_client.ping() returns bool, not milliseconds
        ping_ms = await get_agent_ping_ms()
        if ping_ms is None:
            raise AgentClientError("Agent unreachable")
        agent_health = await agent_client.health_check()

        agent_status = {
            "status": "connected",
            "ip": agent_ip,
            "pingMs": round(ping_ms, 1),
            "lastSeen": datetime.utcnow().isoformat() + "Z",
            "apiVersion": agent_health.get("api_version", "unknown"),
            "routeInterface": route_status.get('route_interface'),  # SOW-070
            "routeMethod": "existing",  # SOW-070
        }
    except AgentClientError:
        pass

    # Get interface status
    interfaces = interface_manager.get_all_interfaces()

    # SOW-106 R3.3: Check UDP buffers
    udp_check = check_udp_buffers()
    udp_buffer_status = {
        "status": "ok" if udp_check["passed"] else "warning",
        "rmem_max": udp_check["rmem_max"],
        "rmem_default": udp_check["rmem_default"],
        "message": udp_check["message"],
        "remediation": udp_check.get("remediation"),
    }

    # Determine overall health
    status = "healthy"
    if agent_status["status"] == "disconnected":
        status = "degraded"
    if kiosk_info["cpu_percent"] > 90 or kiosk_info["memory_percent"] > 90:
        status = "degraded"
    if kiosk_info["disk_percent"] > 95:
        status = "unhealthy"

    return {
        "status": status,
        "apiVersion": "1.0.0",
        "kioskVersion": "1.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "kiosk": kiosk_info,
        "agent": agent_status,
        "interfaces": interfaces,
        "checks": {
            "udp_buffers": udp_buffer_status,  # SOW-106 R3.3
        },
    }


@router.get("/interfaces/system")
@limiter.limit("60/minute")
async def get_system_interfaces(request: Request):
    """Get all ethernet interfaces on the system.

    SOW-046: Returns all eth* interfaces for user configuration in Settings.
    Unlike /health which returns configured interface status, this returns
    all ethernet interfaces the OS can see.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: List of system interfaces with name, ip, status, speed, mac
    """
    interface_manager = get_interface_manager()
    interfaces = interface_manager.get_system_interfaces()

    return {
        "interfaces": interfaces,
        "count": len(interfaces),
    }


@router.get("/system/info")
@limiter.limit("30/minute")
async def get_system_info(request: Request):
    """Get system information for the Settings page.

    SOW-046: Returns system info including hostname, uptime, memory, and disk usage.
    SOW-085: Added agent_version, temperature, kiosk_ip, agent_ip, agent_ping_ms.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: System information
    """
    import platform
    import psutil
    import socket
    from datetime import datetime

    try:
        # Get uptime
        boot_time = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot_time
        uptime_str = f"{uptime.days}d {uptime.seconds // 3600}h {(uptime.seconds % 3600) // 60}m"

        # Get memory info
        memory = psutil.virtual_memory()
        memory_total_gb = round(memory.total / (1024 ** 3), 1)
        memory_used_gb = round(memory.used / (1024 ** 3), 1)

        # Get disk info
        disk = psutil.disk_usage('/')
        disk_total_gb = round(disk.total / (1024 ** 3), 1)
        disk_used_gb = round(disk.used / (1024 ** 3), 1)

        # SOW-085: Get agent version
        agent_version = "unknown"
        try:
            agent_client = get_agent_client()
            agent_health = await agent_client.health_check()
            agent_version = agent_health.get("api_version", "unknown")
        except Exception:
            pass

        # SOW-085: Get agent ping
        agent_ping_ms = await get_agent_ping_ms()

        # SOW-085: Get IPs
        config_service = get_config_service()
        agent_ip = config_service.get_agent_ip()

        return {
            "hostname": socket.gethostname(),
            "platform": platform.system(),
            "platformRelease": platform.release(),
            "architecture": platform.machine(),
            "uptime": uptime_str,
            "memory": {
                "totalGb": memory_total_gb,
                "usedGb": memory_used_gb,
                "percent": memory.percent,
            },
            "disk": {
                "totalGb": disk_total_gb,
                "usedGb": disk_used_gb,
                "percent": disk.percent,
            },
            "cpuPercent": psutil.cpu_percent(interval=0.1),
            # SOW-085: New fields
            "agentVersion": agent_version,
            "temperature": round(get_cpu_temperature(), 1),
            "kioskIp": get_kiosk_ip(),
            "agentIp": agent_ip,
            "agentPingMs": agent_ping_ms,
        }
    except Exception as e:
        logger.error(f"Failed to get system info: {e}")
        return {
            "error": str(e),
        }


@router.get("/preflight")
@limiter.limit("10/minute")
async def preflight_check(
    request: Request,
    extended: bool = False,
):
    """Run comprehensive preflight checks before testing.

    SOW-096: Parallelized preflight checks for faster startup.
    SOW-107 REQ-17: Extended checks with storage, UDP buffer, link speed, thermal.

    Phase 1 (parallel): Agent connectivity + Network interfaces
    Phase 2 (parallel): iperf3 availability + Connectivity test (if agent ok)
    Phase 3 (if extended): Storage, UDP buffer, link speed, thermal checks

    Performs system checks to verify:
    - Backend API is responsive
    - Agent is connected and healthy
    - Network interfaces are available
    - iperf3 servers can be started
    - Data can be transmitted between Kiosk and Agent
    - [extended] Storage space for video tests
    - [extended] UDP buffer configuration for Lidar tests
    - [extended] Link speed detection
    - [extended] Thermal status

    Args:
        request: HTTP request (for rate limiting)
        extended: If True, run additional SOW-106 system checks

    Returns:
        dict: Preflight check results with pass/fail for each check
    """
    agent_client = get_agent_client()
    interface_manager = get_interface_manager()
    config_service = get_config_service()
    iperf3_runner = get_iperf3_runner()

    checks: dict[str, dict[str, Any]] = {}
    all_passed = True

    # Check 1: Backend API (always passes if we get here)
    checks["backend_api"] = {
        "name": "Backend API",
        "status": "pass",
        "message": "API is responsive",
    }

    # Get agent IP for all checks
    agent_config = config_service.get_agent_config()
    agent_ip = agent_config.get("ip", "10.42.0.51")

    # SOW-096: Phase 1 - Run agent connectivity and network interface checks in parallel
    async def check_agent_connectivity() -> dict[str, Any]:
        """Check agent connectivity."""
        try:
            # SOW-104: Use get_agent_ping_ms() which measures actual round-trip time
            ping_ms = await get_agent_ping_ms()
            if ping_ms is None:
                raise AgentClientError("Agent unreachable")
            agent_health = await agent_client.health_check()
            return {
                "name": "Agent Connection",
                "status": "pass",
                "message": f"Connected to agent at {agent_ip} (ping: {ping_ms:.1f}ms)",
                "details": {
                    "ip": agent_ip,
                    "pingMs": round(ping_ms, 2),
                    "apiVersion": agent_health.get("api_version", "unknown"),
                },
            }
        except AgentClientError as e:
            return {
                "name": "Agent Connection",
                "status": "fail",
                "message": f"Cannot connect to agent at {agent_ip}: {e}",
            }

    async def check_network_interfaces() -> tuple[dict[str, Any], list[str]]:
        """Check network interfaces. Returns (check_result, interfaces_up)."""
        # Note: USB-ETH adapters may be detected but show DOWN if no cable connected
        # This is not a blocking failure - tests can proceed with connected interfaces
        # eth0-eth3 map to CH 1-4
        interfaces = interface_manager.get_all_interfaces()
        interfaces_up = []
        interfaces_down = []
        interfaces_detected = []

        for iface, status in interfaces.items():
            if iface == "eth0" or iface == "eth5":
                continue  # Skip eth0 (Pi onboard, unused) and eth5 - channels are eth1-eth4
            # Check if interface exists (not "missing")
            if status.get("status") != "missing":
                interfaces_detected.append(iface)
            if status.get("status") == "up":
                interfaces_up.append(iface)
            else:
                interfaces_down.append(iface)

        if interfaces_up:
            return {
                "name": "Network Interfaces",
                "status": "pass",
                "message": f"{len(interfaces_up)} interface(s) available: {', '.join(interfaces_up)}",
                "details": {
                    "up": interfaces_up,
                    "down": interfaces_down,
                },
            }, interfaces_up
        elif interfaces_detected:
            # Interfaces exist but no cables connected - warn but allow
            return {
                "name": "Network Interfaces",
                "status": "warn",
                "message": f"{len(interfaces_detected)} adapter(s) detected but no cables connected",
                "details": {
                    "up": interfaces_up,
                    "down": interfaces_down,
                    "detected": interfaces_detected,
                },
            }, interfaces_up
        else:
            return {
                "name": "Network Interfaces",
                "status": "fail",
                "message": "No USB-ETH adapters detected",
                "details": {
                    "up": interfaces_up,
                    "down": interfaces_down,
                },
            }, interfaces_up

    # SOW-096: Run Phase 1 checks in parallel
    agent_result, (interface_result, interfaces_up) = await asyncio.gather(
        check_agent_connectivity(),
        check_network_interfaces(),
    )

    checks["agent_connection"] = agent_result
    checks["network_interfaces"] = interface_result

    if agent_result["status"] == "fail":
        all_passed = False
    if interface_result["status"] == "fail":
        all_passed = False

    # SOW-096: Phase 2 - Run iperf3 and connectivity checks in parallel (if agent is connected)
    agent_connected = agent_result["status"] == "pass"

    async def check_iperf3_availability() -> dict[str, Any]:
        """Check iperf3 availability on agent."""
        if not agent_connected:
            return {
                "name": "iperf3 on Agent",
                "status": "skip",
                "message": "Skipped - agent not connected",
            }
        try:
            iperf3_status = await agent_client.get_iperf3_status()
            return {
                "name": "iperf3 on Agent",
                "status": "pass",
                "message": "iperf3 is available on agent",
                "details": iperf3_status,
            }
        except AgentClientError as e:
            return {
                "name": "iperf3 on Agent",
                "status": "fail",
                "message": f"iperf3 not available: {e}",
            }

    async def check_connectivity() -> dict[str, Any]:
        """Run connectivity test (quick 2-second iperf3 test via tether)."""
        if not agent_connected:
            return {
                "name": "Connectivity Test",
                "status": "skip",
                "message": "Skipped - agent not connected",
            }

        test_port = 5201

        try:
            # Start iperf3 server on agent
            await agent_client.start_iperf3_server(test_port)
            await asyncio.sleep(0.3)  # Brief delay for server to start

            # Run a quick 2-second TCP test via tether (no namespace, default eth0)
            result = await iperf3_runner.run_tcp_test(
                server_ip=agent_ip,
                port=test_port,
                duration=2,
                parallel=1,
                namespace=None,  # Use default namespace (tether/eth0)
                bind_ip=None,    # Let OS choose (will use eth0)
            )

            throughput = result.get("throughput_mbps", 0)

            # Stop the server
            await agent_client.stop_iperf3_server(test_port)

            if throughput > 0:
                return {
                    "name": "Connectivity Test",
                    "status": "pass",
                    "message": f"Data transfer verified: {throughput:.1f} Mbps via tether",
                    "details": {
                        "interface": "eth0 (tether)",
                        "throughputMbps": round(throughput, 2),
                        "testDuration": 2,
                        "usbEthAdaptersUp": len(interfaces_up),
                    },
                }
            else:
                return {
                    "name": "Connectivity Test",
                    "status": "fail",
                    "message": "No data transferred via tether",
                }

        except (AgentClientError, Iperf3RunnerError) as e:
            # Try to stop server anyway
            try:
                await agent_client.stop_iperf3_server(test_port)
            except Exception:
                pass

            return {
                "name": "Connectivity Test",
                "status": "fail",
                "message": f"Connectivity test failed: {e}",
            }
        except Exception as e:
            # Try to stop server anyway
            try:
                await agent_client.stop_iperf3_server(test_port)
            except Exception:
                pass

            return {
                "name": "Connectivity Test",
                "status": "fail",
                "message": f"Unexpected error: {e}",
            }

    # SOW-096: Run Phase 2 checks in parallel
    iperf3_result, connectivity_result = await asyncio.gather(
        check_iperf3_availability(),
        check_connectivity(),
    )

    checks["iperf3_agent"] = iperf3_result
    checks["connectivity_test"] = connectivity_result

    if iperf3_result["status"] == "fail":
        all_passed = False
    if connectivity_result["status"] in ("fail", "skip"):
        all_passed = False

    # SOW-107 REQ-17: Phase 3 - Extended checks (if requested)
    warnings = []
    if extended:
        # Check storage space
        storage_check = await check_storage_for_video_test(
            events=[{"channelConfigs": [{"trafficType": "video-hd"}]}],  # Worst-case estimate
            duration_seconds=300,  # 5 min test
        )
        checks["storage_space"] = {
            "name": "Storage Space",
            "status": "pass" if storage_check["passed"] else "warn",
            "message": storage_check["message"],
            "details": {
                "availableGb": round(storage_check["available_gb"], 1),
                "requiredGb": round(storage_check["required_gb"], 1),
            },
        }
        if not storage_check["passed"]:
            warnings.append("Storage space may be insufficient for video tests")

        # Check UDP buffers
        udp_check = check_udp_buffers()
        checks["udp_buffer"] = {
            "name": "UDP Buffer Size",
            "status": "pass" if udp_check["passed"] else "warn",
            "message": udp_check["message"],
            "details": {
                "rmemMax": udp_check["rmem_max"],
                "rmemDefault": udp_check["rmem_default"],
                "required": 8388608,  # 8MB
            },
            "remediation": udp_check.get("remediation"),
        }
        if not udp_check["passed"]:
            warnings.append("UDP buffers may cause Lidar packet loss")

        # Check link speed detection
        link_speeds = {}
        for port in ["port1", "port2", "port3", "port4"]:
            iface = interface_manager.get_interface_for_port(port)
            if iface:
                speed = get_interface_link_speed(iface)
                link_speeds[port] = speed if speed > 0 else "unknown"
            else:
                link_speeds[port] = "not_configured"

        detected_count = sum(1 for s in link_speeds.values() if isinstance(s, int) and s > 0)
        checks["link_speed"] = {
            "name": "Link Speed Detection",
            "status": "pass" if detected_count > 0 else "warn",
            "message": f"Detected link speed on {detected_count} channel(s)",
            "details": link_speeds,
        }

        # Check thermal status
        cpu_temp = get_cpu_temperature()
        thermal_status = "pass"
        thermal_message = f"CPU: {cpu_temp:.0f}°C (OK)"
        if cpu_temp > 80:
            thermal_status = "fail"
            thermal_message = f"CPU: {cpu_temp:.0f}°C (CRITICAL - throttling likely)"
            all_passed = False
        elif cpu_temp > 70:
            thermal_status = "warn"
            thermal_message = f"CPU: {cpu_temp:.0f}°C (warm - monitor during tests)"
            warnings.append("CPU temperature elevated")

        checks["thermal_status"] = {
            "name": "Thermal Status",
            "status": thermal_status,
            "message": thermal_message,
            "details": {
                "cpuTemp": round(cpu_temp, 1),
                "warningThreshold": 70,
                "criticalThreshold": 80,
            },
        }

        # Check memory pressure
        memory_check = check_memory_pressure()
        checks["memory_pressure"] = {
            "name": "Memory Pressure",
            "status": "pass" if memory_check["passed"] else "warn",
            "message": memory_check["message"],
            "details": {
                "usedPercent": memory_check["used_percent"],
                "availableMb": memory_check["available_mb"],
            },
        }
        if not memory_check["passed"]:
            warnings.append("Memory usage is high")

    response = {
        "overall": "pass" if all_passed else "fail",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "checks": checks,
        "ready_to_test": all_passed,
    }

    if extended and warnings:
        response["warnings"] = warnings
        response["warningCount"] = len(warnings)

    return response
