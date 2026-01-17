"""Configuration and preset management endpoints.

SOW-105: Added deployment config endpoints for centralized configuration.
"""

from fastapi import APIRouter, HTTPException, Request

from ..models.schemas import ConfigUpdateRequest, PresetCreateRequest
from ..models.errors import create_error_response, CONFIG_ERROR
from ..services import get_config_service
from ..services.config_service import ConfigError
from ..middleware import limiter
from ..config.loader import (
    load_config,
    reload_config,
    get_known_devices,
    get_systems_under_test,
)

router = APIRouter()


# =============================================================================
# SOW-105: Deployment Configuration Endpoints
# =============================================================================

@router.get("/deployment-config")
@limiter.limit("100/minute")
async def get_deployment_config(request: Request):
    """Get deployment configuration for frontend.

    Returns deployment-specific settings from config.json including
    known devices, systems under test, and default values.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Deployment configuration
    """
    config = load_config()
    return {
        "knownDevices": get_known_devices(),
        "systemsUnderTest": get_systems_under_test(),
        "defaults": config.get("defaults", {}),
    }


@router.post("/deployment-config/reload")
@limiter.limit("10/minute")
async def reload_deployment_config(request: Request):
    """Force reload deployment config from disk.

    Use after editing config.json to apply changes without restart.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Reload status with config version
    """
    config = reload_config()
    return {
        "status": "reloaded",
        "configVersion": config.get("configVersion", "unknown"),
        "agentIp": config.get("network", {}).get("agent", {}).get("ip"),
    }


# =============================================================================
# User Configuration Endpoints (existing)
# =============================================================================


@router.get("/config")
@limiter.limit("100/minute")
async def get_config(request: Request):
    """Get current configuration.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Current configuration
    """
    try:
        config_service = get_config_service()
        return config_service.get_config()
    except ConfigError as e:
        error = create_error_response(CONFIG_ERROR, str(e))
        raise HTTPException(status_code=500, detail=error.model_dump())


@router.put("/config")
@limiter.limit("10/minute")
async def update_config(
    request: Request,
    body: ConfigUpdateRequest,
):
    """Update configuration.

    Args:
        request: HTTP request (for rate limiting)
        body: Configuration updates

    Returns:
        dict: Updated configuration
    """
    config_service = get_config_service()

    try:
        updates = body.model_dump(exclude_none=True)
        updated = config_service.update_config(updates)
        return updated
    except ConfigError as e:
        error = create_error_response(CONFIG_ERROR, str(e))
        raise HTTPException(status_code=500, detail=error.model_dump())


@router.get("/presets")
@limiter.limit("100/minute")
async def get_presets(request: Request):
    """List test presets.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: List of presets
    """
    config_service = get_config_service()
    return {"presets": config_service.get_presets()}


@router.post("/presets", status_code=201)
@limiter.limit("10/minute")
async def create_preset(
    request: Request,
    body: PresetCreateRequest,
):
    """Create a test preset.

    Args:
        request: HTTP request (for rate limiting)
        body: Preset configuration

    Returns:
        dict: Created preset
    """
    config_service = get_config_service()

    try:
        preset = config_service.create_preset(
            name=body.name,
            test_type=body.test_type,
            config=body.config,
        )
        return preset
    except ConfigError as e:
        error = create_error_response(CONFIG_ERROR, str(e))
        raise HTTPException(status_code=400, detail=error.model_dump())


@router.get("/presets/{preset_id}")
@limiter.limit("100/minute")
async def get_preset(
    request: Request,
    preset_id: str,
):
    """Get a specific preset.

    Args:
        request: HTTP request (for rate limiting)
        preset_id: Preset identifier

    Returns:
        dict: Preset configuration
    """
    config_service = get_config_service()
    preset = config_service.get_preset(preset_id)

    if not preset:
        raise HTTPException(status_code=404, detail=f"Preset {preset_id} not found")

    return preset


@router.delete("/presets/{preset_id}")
@limiter.limit("10/minute")
async def delete_preset(
    request: Request,
    preset_id: str,
):
    """Delete a preset.

    Args:
        request: HTTP request (for rate limiting)
        preset_id: Preset identifier

    Returns:
        dict: Deletion status
    """
    config_service = get_config_service()

    if config_service.delete_preset(preset_id):
        return {"deleted": True, "preset_id": preset_id}
    else:
        raise HTTPException(status_code=404, detail=f"Preset {preset_id} not found")
