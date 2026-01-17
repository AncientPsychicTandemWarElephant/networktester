"""System API endpoints for interface management.

SOW-064: USB Ethernet Interface Mapping API
"""

import logging
from dataclasses import asdict
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..models.schemas import CamelCaseModel

from ..services.interface_manager import get_interface_manager
from ..services.route_manager import get_route_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/system")


# =============================================================================
# Request/Response Models
# =============================================================================

class ChannelConfigModel(BaseModel):
    """Configuration for a single channel."""
    mac: str = Field(..., description="MAC address of the adapter")
    ip: str = Field(..., description="IP address to assign")
    label: str = Field("", description="Optional label (e.g., 'Tether')")


class InterfaceMappingRequest(BaseModel):
    """Request body for saving interface mapping."""
    channels: dict[str, ChannelConfigModel] = Field(
        ...,
        description="Channel configurations keyed by channel name (CH1, CH2, etc.)"
    )
    agent_ip: str = Field("10.42.0.51", description="Agent IP address")
    auto_configure_on_boot: bool = Field(False, description="Auto-configure on boot")


class InterfaceStatusResponse(BaseModel):
    """Response for interface status."""
    name: str
    mac: str
    ip: Optional[str]
    is_up: bool
    channel: Optional[str]
    usb_path: Optional[str] = None


class InterfacesResponse(BaseModel):
    """Response for GET /system/interfaces."""
    interfaces: list[InterfaceStatusResponse]
    agent_reachable: bool
    agent_ip: str


class ScanResultItem(BaseModel):
    """Single result from scan operation."""
    channel: str
    status: str  # "configured", "not_found", "error"
    interface: Optional[str]
    ip: Optional[str]
    error: Optional[str] = None


class AgentRoutingInfo(CamelCaseModel):
    """SOW-070: Agent routing information."""
    success: bool
    interface: Optional[str] = None
    method: Optional[str] = None  # "existing", "config", or "discovery"
    latency_ms: Optional[float] = None
    error: Optional[str] = None


class ScanResponse(CamelCaseModel):
    """Response for POST /system/interfaces/scan."""
    success: bool
    results: list[ScanResultItem]
    agent_reachable: bool
    agent_routing: Optional[AgentRoutingInfo] = None  # SOW-070


class MappingResponse(CamelCaseModel):
    """Response for GET /system/interfaces/mapping."""
    version: int = 1
    channels: dict[str, ChannelConfigModel]
    agent_ip: str
    auto_configure_on_boot: bool


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    detail: Optional[str] = None


# =============================================================================
# API Endpoints
# =============================================================================

@router.get(
    "/interfaces",
    response_model=InterfacesResponse,
    responses={500: {"model": ErrorResponse}},
    summary="Get current interface status",
    description="SOW-064 REQ-2: Get status of all USB ethernet interfaces with channel mapping info."
)
async def get_interfaces():
    """Get current interface status with channel mapping.

    Returns current state of all eth* interfaces including:
    - MAC address
    - IP address
    - Link state
    - Assigned channel (if any)
    - Agent reachability
    """
    try:
        manager = get_interface_manager()
        status = manager.get_interface_status_with_mapping()
        return status
    except Exception as e:
        logger.error(f"Failed to get interface status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/interfaces/scan",
    response_model=ScanResponse,
    responses={500: {"model": ErrorResponse}},
    summary="Scan and apply saved mapping",
    description="SOW-064 REQ-2: Apply saved MAC→IP mapping to current interfaces. SOW-070: Also ensures agent routing."
)
async def scan_and_apply():
    """Scan for interfaces and apply saved mapping.

    For each channel in the saved mapping:
    1. Find interface with matching MAC address
    2. Flush existing IPs
    3. Assign configured IP
    4. Bring interface up
    5. SOW-070: Ensure agent is routable

    Returns success/failure status per channel.
    """
    try:
        manager = get_interface_manager()
        results = manager.apply_mapping()

        # Convert dataclass results to dicts
        result_dicts = [asdict(r) for r in results]

        # SOW-070: Ensure agent routing after interfaces are configured
        route_manager = get_route_manager()
        route_result = await route_manager.ensure_agent_route()

        # Determine overall success
        success = all(r['status'] == 'configured' for r in result_dicts) if result_dicts else False

        return {
            "success": success,
            "results": result_dicts,
            "agent_reachable": route_result.success,
            "agent_routing": {
                "success": route_result.success,
                "interface": route_result.interface,
                "method": route_result.method,
                "latencyMs": round(route_result.latency_ms, 2) if route_result.latency_ms else None,
                "error": route_result.error,
            },
        }
    except Exception as e:
        logger.error(f"Failed to scan and apply mapping: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/interfaces/mapping",
    response_model=MappingResponse,
    responses={500: {"model": ErrorResponse}},
    summary="Get saved channel mapping",
    description="SOW-064 REQ-2: Get the saved MAC→IP channel mapping configuration."
)
async def get_mapping():
    """Get saved channel mapping configuration.

    Returns the stored mapping of channels to MAC addresses and IPs.
    """
    try:
        manager = get_interface_manager()
        mapping = manager.load_mapping()

        if not mapping:
            # Return empty mapping with defaults
            return {
                "version": 1,
                "channels": {},
                "agent_ip": "10.42.0.51",
                "auto_configure_on_boot": False,
            }

        # Convert channels to proper format
        channels = {}
        for ch_name, ch_config in mapping.get('channels', {}).items():
            channels[ch_name] = ChannelConfigModel(
                mac=ch_config.get('mac', ''),
                ip=ch_config.get('ip', ''),
                label=ch_config.get('label', ''),
            )

        return {
            "version": mapping.get('version', 1),
            "channels": channels,
            "agent_ip": mapping.get('agent_ip', '10.42.0.51'),
            "auto_configure_on_boot": mapping.get('auto_configure_on_boot', False),
        }
    except Exception as e:
        logger.error(f"Failed to get mapping: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put(
    "/interfaces/mapping",
    response_model=MappingResponse,
    responses={
        400: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    summary="Save channel mapping",
    description="SOW-064 REQ-2: Save MAC→IP channel mapping configuration."
)
async def save_mapping(request: InterfaceMappingRequest):
    """Save channel mapping configuration.

    Saves the mapping of channels to MAC addresses and IPs.
    This mapping is used by the scan/apply endpoint.
    """
    try:
        manager = get_interface_manager()

        # Convert Pydantic models to dict
        channels = {
            ch_name: {
                'mac': ch_config.mac,
                'ip': ch_config.ip,
                'label': ch_config.label,
            }
            for ch_name, ch_config in request.channels.items()
        }

        mapping = {
            'version': 1,
            'channels': channels,
            'agent_ip': request.agent_ip,
            'auto_configure_on_boot': request.auto_configure_on_boot,
        }

        manager.save_mapping(mapping)

        return {
            "version": 1,
            "channels": request.channels,
            "agent_ip": request.agent_ip,
            "auto_configure_on_boot": request.auto_configure_on_boot,
        }
    except Exception as e:
        logger.error(f"Failed to save mapping: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/interfaces/learn",
    response_model=MappingResponse,
    responses={500: {"model": ErrorResponse}},
    summary="Learn current state as new mapping",
    description="SOW-064 REQ-2: Save current interface state as the new channel mapping."
)
async def learn_current():
    """Learn current interface state and save as mapping.

    Scans current interfaces and saves their MAC/IP associations
    as the new channel mapping.
    """
    try:
        manager = get_interface_manager()
        mapping = manager.learn_current_mapping()

        # Convert to response format
        channels = {}
        for ch_name, ch_config in mapping.get('channels', {}).items():
            channels[ch_name] = ChannelConfigModel(
                mac=ch_config.get('mac', ''),
                ip=ch_config.get('ip', ''),
                label=ch_config.get('label', ''),
            )

        return {
            "version": mapping.get('version', 1),
            "channels": channels,
            "agent_ip": mapping.get('agent_ip', '10.42.0.51'),
            "auto_configure_on_boot": mapping.get('auto_configure_on_boot', False),
        }
    except Exception as e:
        logger.error(f"Failed to learn current mapping: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/interfaces/relearn",
    response_model=ScanResponse,
    responses={500: {"model": ErrorResponse}},
    summary="Re-learn adapters and apply IPs",
    description="SOW-065: Combined operation that learns current adapters and applies IPs in one step. SOW-070: Also ensures agent routing."
)
async def relearn_and_apply():
    """Re-learn adapters and apply IPs immediately.

    SOW-065: Combined operation for the RE-LEARN button:
    1. Scans currently connected adapters
    2. Assigns them to CH1-CH4 in detection order
    3. Saves the MAC→Channel mapping
    4. Applies IPs immediately
    5. SOW-070: Ensures agent routing
    6. Returns status for each channel
    """
    try:
        manager = get_interface_manager()

        # Step 1-3: Learn current state (scans, assigns, saves)
        mapping = manager.learn_current_mapping()

        # Step 4: Apply the IPs immediately
        results = manager.apply_mapping(mapping)

        # Convert dataclass results to dicts
        result_dicts = [asdict(r) for r in results]

        # SOW-070: Ensure agent routing after interfaces are configured
        route_manager = get_route_manager()
        route_result = await route_manager.ensure_agent_route()

        # Determine overall success
        success = all(r['status'] == 'configured' for r in result_dicts) if result_dicts else False

        return {
            "success": success,
            "results": result_dicts,
            "agent_reachable": route_result.success,
            "agent_routing": {
                "success": route_result.success,
                "interface": route_result.interface,
                "method": route_result.method,
                "latencyMs": round(route_result.latency_ms, 2) if route_result.latency_ms else None,
                "error": route_result.error,
            },
        }
    except Exception as e:
        logger.error(f"Failed to relearn and apply: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# SOW-070: Agent Routing Endpoints
# =============================================================================

class RouteResultResponse(CamelCaseModel):
    """Response for fix-agent-route endpoint."""
    success: bool
    interface: Optional[str] = None
    method: Optional[str] = None
    latency_ms: Optional[float] = None
    error: Optional[str] = None
    attempts: list[str] = []


@router.post(
    "/fix-agent-route",
    response_model=RouteResultResponse,
    responses={500: {"model": ErrorResponse}},
    summary="Fix agent routing",
    description="SOW-070: Manually trigger agent route fix. Useful for troubleshooting or after hardware changes."
)
async def fix_agent_route():
    """Manually trigger agent route fix.

    SOW-070: Attempts to establish a route to the agent device:
    1. Checks if agent is already reachable
    2. Tries configured tether interface
    3. Falls back to discovery mode (tries each USB interface)
    4. Updates config if discovery finds new interface

    Use this endpoint for troubleshooting or after USB adapter changes.
    """
    try:
        route_manager = get_route_manager()
        result = await route_manager.ensure_agent_route()

        return {
            "success": result.success,
            "interface": result.interface,
            "method": result.method,
            "latencyMs": round(result.latency_ms, 2) if result.latency_ms else None,
            "error": result.error,
            "attempts": result.attempts,
        }
    except Exception as e:
        logger.error(f"Failed to fix agent route: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/agent-route",
    responses={500: {"model": ErrorResponse}},
    summary="Get agent route status",
    description="SOW-070: Get current agent routing status including interface and latency."
)
async def get_agent_route():
    """Get current agent route status.

    SOW-070: Returns current routing information for the agent connection.
    """
    try:
        route_manager = get_route_manager()
        status = await route_manager.get_route_status()
        return status
    except Exception as e:
        logger.error(f"Failed to get agent route status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# SOW-107 REQ-6: Link Speed Detection
# =============================================================================

class LinkSpeedResponse(CamelCaseModel):
    """Response for link speed detection."""
    detected: bool
    link_speed_mbps: int
    threshold_mbps: int
    source: str  # "ethtool", "psutil", or "default"


@router.get(
    "/link-speed",
    response_model=LinkSpeedResponse,
    responses={500: {"model": ErrorResponse}},
    summary="Detect link speed",
    description="SOW-107 REQ-6: Detect link speed for bandwidth percentage calculation."
)
async def get_link_speed(port: Optional[str] = None):
    """Detect link speed for a port.

    SOW-107 REQ-6: Returns detected link speed in Mbps (100, 1000, 2500, 10000).
    Used for bandwidth percentage auto-calculation.

    Args:
        port: Optional port name (port1, port2, etc.). Defaults to tether/port1.

    Returns:
        Link speed information including source (ethtool, psutil, or default).
    """
    from ..services import get_interface_link_speed, calculate_threshold

    try:
        manager = get_interface_manager()

        # Get interface name for the port
        target_port = port or "port1"
        interface = manager.get_interface_for_port(target_port)

        if not interface:
            # Fallback to default
            return {
                "detected": False,
                "linkSpeedMbps": 1000,
                "thresholdMbps": 940,  # 94% of 1000
                "source": "default",
            }

        # Try to get link speed
        link_speed = get_interface_link_speed(interface)

        if link_speed > 0:
            return {
                "detected": True,
                "linkSpeedMbps": link_speed,
                "thresholdMbps": calculate_threshold(link_speed),
                "source": "ethtool",
            }
        else:
            # Fallback to default
            return {
                "detected": False,
                "linkSpeedMbps": 1000,
                "thresholdMbps": 940,
                "source": "default",
            }
    except Exception as e:
        logger.error(f"Failed to get link speed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/link-speed/all",
    responses={500: {"model": ErrorResponse}},
    summary="Get all port link speeds",
    description="SOW-107 REQ-6: Get link speeds for all configured ports."
)
async def get_all_link_speeds():
    """Get link speeds for all configured ports.

    Returns link speed detection results for all ports.
    """
    from ..services import get_interface_link_speed, calculate_threshold

    try:
        manager = get_interface_manager()

        results = {}
        for port in ["port1", "port2", "port3", "port4"]:
            interface = manager.get_interface_for_port(port)

            if not interface:
                results[port] = {
                    "detected": False,
                    "linkSpeedMbps": 1000,
                    "thresholdMbps": 940,
                    "source": "not_configured",
                    "interface": None,
                }
                continue

            link_speed = get_interface_link_speed(interface)

            if link_speed > 0:
                results[port] = {
                    "detected": True,
                    "linkSpeedMbps": link_speed,
                    "thresholdMbps": calculate_threshold(link_speed),
                    "source": "ethtool",
                    "interface": interface,
                }
            else:
                results[port] = {
                    "detected": False,
                    "linkSpeedMbps": 1000,
                    "thresholdMbps": 940,
                    "source": "default",
                    "interface": interface,
                }

        return {
            "ports": results,
            "detectedCount": sum(1 for r in results.values() if r["detected"]),
        }
    except Exception as e:
        logger.error(f"Failed to get all link speeds: {e}")
        raise HTTPException(status_code=500, detail=str(e))
