# SOW-105: Clean Configuration File

## Overview

Create a single, clean configuration file that externalizes all deployment-specific settings. Replaces the partial implementation from SOW-094 with a simpler, more practical approach.

**Priority**: P1 (Deployment Flexibility)
**Effort**: Medium (1.5-2 days)
**Replaces**: SOW-094 (partial implementation)

## Background

SOW-094 created `loader.py` but never created the actual config file. IPs remain hardcoded across the codebase. This SOW takes a cleaner approach with a single JSON config file.

### Current Configuration Sprawl (Complete Audit)

Configuration is currently scattered across **20+ locations**:

#### Backend Configuration Sources

| File | Hardcoded Values | Notes |
|------|------------------|-------|
| `kiosk-backend/src/config/loader.py` | `DEFAULT_AGENT_IP = "10.42.0.51"`, `DEFAULT_AGENT_PORT = 8080` | Existing loader, needs config file |
| `kiosk-backend/src/services/interface_manager.py` | `PORT_INTERFACE_MAP` dict with IPs (10.42.0.50-54), `CHANNEL_IPS` | Channel-to-IP mapping |
| `kiosk-backend/src/services/agent/base_client.py` | `"http://10.42.0.51:8080"` in `get_agent_url()` fallback | Agent connection |
| `kiosk-backend/src/services/traffic_profiles.py` | Port numbers (5201), bandwidth defaults, Lidar configs | Test parameters |
| `kiosk-backend/src/services/config_service.py` | Reads `settings.json`, `presets.json` | User preferences |
| `~/networktester/config/interface_mapping.json` | MAC addresses, channel mappings, `auto_configure_on_boot` | **MUST MERGE** |

#### Frontend Configuration Sources

| File | Hardcoded Values | Notes |
|------|------------------|-------|
| `kiosk-ui/src/constants/network.ts` | `NETWORK_CONFIG` with all IPs, channels, interfaces | Network settings |
| `kiosk-ui/src/constants/known-devices.ts` | `KNOWN_DEVICES` array (17 devices with IPs/ports) | Device discovery |
| `kiosk-ui/src/constants/channels.ts` | Channel definitions | Channel labels |
| `kiosk-ui/src/components/Settings/types.ts` | `DEFAULT_SETTINGS.network.agentIp = '10.42.0.51'`, port 8080 | Settings defaults |
| `kiosk-ui/src/hooks/useSettings.ts` | Uses `DEFAULT_SETTINGS` | Settings management |
| `kiosk-ui/src/hooks/useConfig.ts` | Fetches from `/api/v1/config` | Existing config hook |

#### Runtime Configuration

| Source | Description | Notes |
|--------|-------------|-------|
| `localStorage: networktester_settings` | User settings including agentIp, thresholds | User preferences |
| `localStorage: networktester-profiles` | Custom test profiles | Profile storage |

### Key Insight: interface_mapping.json Must Be Merged

The existing `~/networktester/config/interface_mapping.json` contains MAC-to-channel mappings that are critical for USB-ETH adapter identification. **This cannot be a separate file** - it creates a dual-config problem where two files control the same IPs.

**Solution:** Merge `interface_mapping.json` contents INTO `config.json`.

## Requirements

### REQ-1: Single Config File

Create `packages/kiosk-backend/config/config.json`:

**IMPORTANT:** Port must be `8080` (not 8000) to match existing codebase. Includes MAC addresses from `interface_mapping.json`.

```json
{
  "$schema": "./config.schema.json",
  "schemaVersion": "1.0",
  "configVersion": "2024-01-17",

  "network": {
    "agent": {
      "ip": "10.42.0.51",
      "port": 8080,
      "iperf3Port": 5201
    },
    "controller": {
      "ip": "10.42.0.50"
    },
    "channels": {
      "DIAG": {
        "interface": "eth0",
        "ip": "10.42.0.40",
        "mac": "2c:cf:67:36:1a:8a",
        "role": "diagnostics",
        "description": "Onboard Pi ethernet (diagnostics only)",
        "namespace": null
      },
      "CH 1": {
        "interface": "eth4",
        "ip": "10.42.0.50",
        "mac": "c8:a3:62:e3:1b:31",
        "role": "tether",
        "description": "Tether to Agent",
        "namespace": null
      },
      "CH 2": {
        "interface": "eth1",
        "ip": "10.42.0.52",
        "mac": "00:e0:4c:68:02:ec",
        "role": "test",
        "description": "USB-ETH adapter",
        "namespace": null
      },
      "CH 3": {
        "interface": "eth2",
        "ip": "10.42.0.53",
        "mac": "c8:a3:62:e2:2f:ef",
        "role": "test",
        "description": "USB-ETH adapter",
        "namespace": null
      },
      "CH 4": {
        "interface": "eth3",
        "ip": "10.42.0.54",
        "mac": "9c:69:d3:1f:f4:01",
        "role": "test",
        "description": "USB-ETH adapter",
        "namespace": null
      }
    },
    "autoConfigureOnBoot": true
  },

  "knownDevices": [
    { "name": "Agent", "ip": "10.42.0.51", "type": "agent", "ports": "8080, 5201" },
    { "name": "Controller CH1", "ip": "10.42.0.50", "type": "controller" },
    { "name": "Front Camera", "ip": "10.42.0.11", "type": "camera", "protocol": "RTSP", "ports": "554, 1000, 1002" },
    { "name": "Rear Camera", "ip": "10.42.0.13", "type": "camera", "protocol": "RTSP", "ports": "554" },
    { "name": "Payload Camera", "ip": "10.42.0.12", "type": "camera", "protocol": "RTSP", "ports": "554" },
    { "name": "Robot Control", "ip": "10.42.0.1", "type": "plc", "protocol": "TCP" },
    { "name": "Argus Lidar", "ip": "10.42.0.201", "type": "lidar", "protocol": "UDP", "ports": "2368, 56300, 56400" },
    { "name": "TCP-RS485 Bridge", "ip": "10.42.0.10", "type": "serial", "protocol": "TCP", "ports": "1002, 1003" }
  ],

  "systemsUnderTest": [
    { "id": "front-camera", "label": "Front Camera", "ip": "10.42.0.11", "protocol": "RTSP 554" },
    { "id": "rear-camera", "label": "Rear Camera", "ip": "10.42.0.13", "protocol": "RTSP 554" },
    { "id": "payload-camera", "label": "Payload Camera", "ip": "10.42.0.12", "protocol": "RTSP 554" },
    { "id": "robot-control", "label": "Robot Control", "ip": "10.42.0.1", "protocol": "TCP" },
    { "id": "lidar", "label": "Argus Lidar", "ip": "10.42.0.201", "protocol": "UDP" }
  ],

  "defaults": {
    "linkSpeedMbps": 1000,
    "testDurationSeconds": 300,
    "throughputThresholdMbps": 900
  }
}
```

### REQ-2: Config Loader with Cache Invalidation

Update `packages/kiosk-backend/src/config/loader.py`:

**Key additions:**
- Cache invalidation for hot-reload scenarios
- Port default is 8080 (matching existing codebase)
- Channel MAC lookup for interface detection

```python
import json
import os
from pathlib import Path
from functools import lru_cache
from typing import Optional
import logging

logger = logging.getLogger(__name__)

# Default path relative to this file
DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "config.json"
CONFIG_PATH = Path(os.getenv("CONFIG_PATH", str(DEFAULT_CONFIG_PATH)))

_config_cache: Optional[dict] = None

def load_config() -> dict:
    """Load config from JSON file with caching."""
    global _config_cache
    if _config_cache is not None:
        return _config_cache

    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH) as f:
                _config_cache = json.load(f)
                logger.info(f"Loaded config from {CONFIG_PATH}")
                return _config_cache
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file: {e}")
    else:
        logger.warning(f"Config file not found at {CONFIG_PATH}, using defaults")

    _config_cache = {}
    return _config_cache

def clear_config_cache():
    """Clear cached config - call when config file changes."""
    global _config_cache
    _config_cache = None
    logger.info("Config cache cleared")

def reload_config() -> dict:
    """Force reload config from disk."""
    clear_config_cache()
    return load_config()

def get_agent_ip() -> str:
    return load_config().get("network", {}).get("agent", {}).get("ip", "10.42.0.51")

def get_agent_port() -> int:
    return load_config().get("network", {}).get("agent", {}).get("port", 8080)  # Default 8080!

def get_agent_url() -> str:
    return f"http://{get_agent_ip()}:{get_agent_port()}"

def get_channel_config(channel: str) -> dict:
    return load_config().get("network", {}).get("channels", {}).get(channel, {})

def get_channel_by_mac(mac: str) -> Optional[str]:
    """Find channel name by MAC address - for USB-ETH adapter detection."""
    channels = load_config().get("network", {}).get("channels", {})
    mac_lower = mac.lower()
    for channel_name, channel_config in channels.items():
        if channel_config.get("mac", "").lower() == mac_lower:
            return channel_name
    return None

def get_known_devices() -> list:
    return load_config().get("knownDevices", [])

def get_systems_under_test() -> list:
    return load_config().get("systemsUnderTest", [])

def get_default(key: str, fallback=None):
    return load_config().get("defaults", {}).get(key, fallback)

def get_auto_configure_on_boot() -> bool:
    return load_config().get("network", {}).get("autoConfigureOnBoot", True)
```

### REQ-3: Frontend Config Endpoint

Add endpoints to serve config to frontend and support hot-reload:

```python
# packages/kiosk-backend/src/api/config.py
from fastapi import APIRouter
from src.config.loader import load_config, reload_config

router = APIRouter(prefix="/config", tags=["config"])

@router.get("")
async def get_config():
    """Return deployment configuration for frontend."""
    config = load_config()
    return {
        "knownDevices": config.get("knownDevices", []),
        "systemsUnderTest": config.get("systemsUnderTest", []),
        "defaults": config.get("defaults", {}),
    }

@router.post("/reload")
async def reload_config_endpoint():
    """
    Force reload config from disk.
    Use after editing config.json to apply changes without restart.
    """
    config = reload_config()
    return {
        "status": "reloaded",
        "configVersion": config.get("configVersion", "unknown"),
        "agentIp": config.get("network", {}).get("agent", {}).get("ip"),
    }
```

**Note:** The reload endpoint allows config changes without restarting the backend. Call `POST /config/reload` after editing `config.json`.

### REQ-4: Frontend Config Hook

Create hook to fetch config:

```typescript
// packages/kiosk-ui/src/hooks/useDeploymentConfig.ts
import { useQuery } from '@tanstack/react-query';
import { api } from '../api/kiosk-backend';

export interface DeploymentConfig {
  knownDevices: Array<{ name: string; ip: string; type: string; protocol?: string }>;
  systemsUnderTest: Array<{ id: string; label: string; ip: string; protocol: string }>;
  defaults: {
    linkSpeedMbps: number;
    testDurationSeconds: number;
    throughputThresholdMbps: number;
  };
}

export function useDeploymentConfig() {
  return useQuery({
    queryKey: ['deployment-config'],
    queryFn: async () => {
      const response = await api.get('/config');
      return response.data as DeploymentConfig;
    },
    staleTime: Infinity, // Config doesn't change during session
  });
}
```

### REQ-5: Replace Hardcoded Constants

Update frontend to use config with fallback values:

```typescript
// packages/kiosk-ui/src/constants/fallbacks.ts
/**
 * Fallback values used when backend config endpoint is unavailable.
 * These should match the default values in config.json.
 */
export const FALLBACK_SYSTEMS: Array<{ id: string; label: string; ip: string; protocol: string }> = [
  { id: 'front-camera', label: 'Front Camera', ip: '10.42.0.11', protocol: 'RTSP 554' },
  { id: 'rear-camera', label: 'Rear Camera', ip: '10.42.0.13', protocol: 'RTSP 554' },
  { id: 'payload-camera', label: 'Payload Camera', ip: '10.42.0.12', protocol: 'RTSP 554' },
  { id: 'robot-control', label: 'Robot Control', ip: '10.42.0.1', protocol: 'TCP' },
  { id: 'lidar', label: 'Argus Lidar', ip: '10.42.0.201', protocol: 'UDP' },
  { id: 'custom', label: 'Custom...', ip: '', protocol: '' },  // Always include custom option
];

export const FALLBACK_KNOWN_DEVICES = [
  { name: 'Agent', ip: '10.42.0.51', type: 'agent' },
  { name: 'Controller CH1', ip: '10.42.0.50', type: 'controller' },
];

export const FALLBACK_DEFAULTS = {
  linkSpeedMbps: 1000,
  testDurationSeconds: 300,
  throughputThresholdMbps: 900,
};
```

```typescript
// Usage in components (SystemSelector.tsx)
import { FALLBACK_SYSTEMS } from '../../constants/fallbacks';

const { data: config, isLoading, error } = useDeploymentConfig();

// Use config if available, fallback otherwise
const systemsUnderTest = config?.systemsUnderTest ?? FALLBACK_SYSTEMS;

// Optionally show warning if using fallback
{error && (
  <div className="text-yellow-500 text-xs">Using offline defaults</div>
)}
```

### REQ-6: Environment Override

Support environment variable for config path:

```python
import os
from pathlib import Path

# Default path relative to this file
DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "config.json"
CONFIG_PATH = Path(os.getenv("CONFIG_PATH", str(DEFAULT_CONFIG_PATH)))
```

### REQ-7: JSON Schema

Create `config/config.schema.json` for validation and editor IntelliSense:

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "NetworkTester Configuration",
  "type": "object",
  "required": ["network"],
  "properties": {
    "$schema": { "type": "string" },
    "schemaVersion": { "type": "string" },
    "configVersion": { "type": "string" },
    "network": {
      "type": "object",
      "required": ["agent", "channels"],
      "properties": {
        "agent": {
          "type": "object",
          "required": ["ip", "port"],
          "properties": {
            "ip": { "type": "string", "format": "ipv4" },
            "port": { "type": "integer", "minimum": 1, "maximum": 65535 },
            "iperf3Port": { "type": "integer", "minimum": 1, "maximum": 65535, "default": 5201 }
          }
        },
        "controller": {
          "type": "object",
          "properties": {
            "ip": { "type": "string", "format": "ipv4" }
          }
        },
        "channels": {
          "type": "object",
          "additionalProperties": {
            "type": "object",
            "required": ["ip"],
            "properties": {
              "interface": { "type": "string" },
              "ip": { "type": "string", "format": "ipv4" },
              "mac": { "type": "string", "pattern": "^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$" },
              "role": { "type": "string", "enum": ["tether", "test", "diagnostics"] },
              "description": { "type": "string", "description": "Human-readable description of channel" },
              "namespace": { "type": ["string", "null"], "description": "Network namespace, null for default" }
            }
          }
        },
        "autoConfigureOnBoot": { "type": "boolean" }
      }
    },
    "knownDevices": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["name", "ip"],
        "properties": {
          "name": { "type": "string" },
          "ip": { "type": "string", "format": "ipv4" },
          "type": { "type": "string" },
          "protocol": { "type": "string" },
          "ports": { "type": "string", "description": "Comma-separated list of ports, e.g. '554, 1000'" }
        }
      }
    },
    "systemsUnderTest": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "label", "ip"],
        "properties": {
          "id": { "type": "string" },
          "label": { "type": "string" },
          "ip": { "type": "string", "format": "ipv4" },
          "protocol": { "type": "string" }
        }
      }
    },
    "defaults": {
      "type": "object",
      "properties": {
        "linkSpeedMbps": { "type": "integer", "minimum": 10, "maximum": 100000 },
        "testDurationSeconds": { "type": "integer", "minimum": 1 },
        "throughputThresholdMbps": { "type": "integer", "minimum": 1 }
      }
    }
  }
}
```

**Usage:**
- Editors (VS Code) auto-complete when `"$schema": "./config.schema.json"` is present
- Optional runtime validation in loader.py using `jsonschema` library

### REQ-8: Deprecation and Migration

**Files to Deprecate (mark with warning comments, remove in future):**

```typescript
// kiosk-ui/src/constants/known-devices.ts
/**
 * @deprecated Use useDeploymentConfig().knownDevices instead.
 * This file will be removed in a future version.
 * Values are now loaded from config.json via backend API.
 */
export const KNOWN_DEVICES = [...]; // Keep as fallback only
```

```typescript
// kiosk-ui/src/constants/network.ts
/**
 * @deprecated Use useDeploymentConfig() or backend loader.py instead.
 * Network configuration is now centralized in config.json.
 */
```

**File to Migrate and Delete:**
- `~/networktester/config/interface_mapping.json` → Merge into `config.json`, then delete

**Migration Script:**

```python
#!/usr/bin/env python3
"""
Migration script: interface_mapping.json → config.json

Usage: python migrate_config.py [--dry-run]
"""
import json
import shutil
from pathlib import Path
from datetime import datetime
import argparse

OLD_CONFIG = Path.home() / "networktester" / "config" / "interface_mapping.json"
NEW_CONFIG = Path.home() / "networktester" / "packages" / "kiosk-backend" / "config" / "config.json"
BACKUP_DIR = Path.home() / "networktester" / "config" / "backups"

def migrate(dry_run: bool = False):
    """Migrate interface_mapping.json to config.json format."""

    # Step 1: Read old config
    if not OLD_CONFIG.exists():
        print(f"[SKIP] Old config not found: {OLD_CONFIG}")
        return False

    with open(OLD_CONFIG) as f:
        old_data = json.load(f)

    print(f"[READ] Loaded {OLD_CONFIG}")
    print(f"       Found {len(old_data.get('interfaces', {}))} interfaces")

    # Step 2: Load or create new config
    if NEW_CONFIG.exists():
        with open(NEW_CONFIG) as f:
            new_data = json.load(f)
        print(f"[READ] Loaded existing {NEW_CONFIG}")
    else:
        new_data = {
            "$schema": "./config.schema.json",
            "schemaVersion": "1.0",
            "configVersion": datetime.now().strftime("%Y-%m-%d"),
            "network": {"agent": {"ip": "10.42.0.51", "port": 8080}, "channels": {}},
            "knownDevices": [],
            "systemsUnderTest": [],
            "defaults": {"linkSpeedMbps": 1000, "testDurationSeconds": 300}
        }
        print(f"[CREATE] New config structure")

    # Step 3: Merge channel/MAC data
    channel_mapping = {
        "port1": "CH 1", "port2": "CH 2", "port3": "CH 3", "port4": "CH 4"
    }

    for port_id, port_data in old_data.get("interfaces", {}).items():
        channel_name = channel_mapping.get(port_id, port_id)
        channel_config = {
            "interface": port_data.get("interface", ""),
            "ip": port_data.get("ip", ""),
            "mac": port_data.get("mac", ""),
            "role": "tether" if channel_name == "CH 1" else "test",
            "description": port_data.get("description", ""),
            "namespace": port_data.get("namespace")
        }
        new_data["network"]["channels"][channel_name] = channel_config
        print(f"[MERGE] {port_id} -> {channel_name}: {channel_config['mac']}")

    # Step 4: Preserve auto_configure_on_boot
    if "auto_configure_on_boot" in old_data:
        new_data["network"]["autoConfigureOnBoot"] = old_data["auto_configure_on_boot"]

    # Step 5: Update version
    new_data["configVersion"] = datetime.now().strftime("%Y-%m-%d")

    if dry_run:
        print("\n[DRY-RUN] Would write:")
        print(json.dumps(new_data, indent=2))
        return True

    # Step 6: Backup old config
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_name = f"interface_mapping_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    backup_path = BACKUP_DIR / backup_name
    shutil.copy(OLD_CONFIG, backup_path)
    print(f"[BACKUP] {OLD_CONFIG} -> {backup_path}")

    # Step 7: Write new config
    NEW_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    with open(NEW_CONFIG, 'w') as f:
        json.dump(new_data, f, indent=2)
    print(f"[WRITE] {NEW_CONFIG}")

    # Step 8: Remove old config (optional - uncomment when confident)
    # OLD_CONFIG.unlink()
    # print(f"[DELETE] {OLD_CONFIG}")
    print(f"[NOTE] Old config preserved. Delete manually after verification:")
    print(f"       rm {OLD_CONFIG}")

    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate interface_mapping.json to config.json")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without making changes")
    args = parser.parse_args()

    success = migrate(dry_run=args.dry_run)
    exit(0 if success else 1)
```

**Usage:**
```bash
# Preview changes
python scripts/migrate_config.py --dry-run

# Execute migration
python scripts/migrate_config.py

# Verify and delete old file
cat ~/networktester/packages/kiosk-backend/config/config.json
rm ~/networktester/config/interface_mapping.json
```

**Hook Consolidation:**
- `useConfig.ts` (fetches `/api/v1/config`) - Keep but extend to use deployment config
- `useDeploymentConfig.ts` - New, fetches `/config`
- `useSettings.ts` - Keep for localStorage user preferences only

**Relationship clarification:**
| Hook | Purpose | Source |
|------|---------|--------|
| `useDeploymentConfig` | Deployment-specific IPs, devices, defaults | Backend config.json |
| `useSettings` | User preferences (brightness, thresholds) | localStorage |
| `useConfig` | Legacy - should delegate to useDeploymentConfig | Backend API |

---

## Files to Create/Modify

| File | Action |
|------|--------|
| `kiosk-backend/config/config.json` | CREATE - Main config file (merges interface_mapping) |
| `kiosk-backend/config/config.schema.json` | CREATE (optional) - JSON schema |
| `kiosk-backend/src/config/loader.py` | UPDATE - JSON loader with cache invalidation |
| `kiosk-backend/src/api/config.py` | CREATE - Config endpoint |
| `kiosk-backend/src/main.py` | UPDATE - Register config router |
| `kiosk-backend/src/services/interface_manager.py` | UPDATE - Use loader.get_channel_config() |
| `kiosk-backend/src/services/agent/base_client.py` | UPDATE - Use loader.get_agent_url() |
| `kiosk-ui/src/hooks/useDeploymentConfig.ts` | CREATE - Config hook |
| `kiosk-ui/src/hooks/useConfig.ts` | UPDATE - Delegate to useDeploymentConfig |
| `kiosk-ui/src/constants/known-devices.ts` | DEPRECATE - Add warning, keep as fallback |
| `kiosk-ui/src/constants/network.ts` | DEPRECATE - Add warning, keep as fallback |
| `kiosk-ui/src/components/Settings/types.ts` | UPDATE - DEFAULT_SETTINGS uses config |
| `kiosk-ui/src/components/InterferenceTest/constants.ts` | UPDATE - Use config |
| `kiosk-ui/src/components/NetworkScan/DeviceTable.tsx` | UPDATE - Use config |
| `~/networktester/config/interface_mapping.json` | MIGRATE then DELETE |

---

## Test Plan

### Unit Tests
- Config loader returns correct values for all sections
- Environment variable override takes precedence
- Missing config file returns empty dict (graceful degradation)
- Invalid JSON produces clear error message

### Integration Tests
- `/config` endpoint returns expected structure
- Frontend hook receives config from backend
- Components display config-driven values correctly

### Manual Tests
1. Change `agent.ip` in config.json, verify backend uses new value
2. Change `knownDevices`, verify Network Scan shows updated list
3. Set `CONFIG_PATH` env var, verify alternate file is loaded
4. Delete config.json, verify fallback defaults are used

---

## Acceptance Criteria

- [ ] `config/config.json` created with all deployment settings
- [ ] Backend loads config and serves via `/config` endpoint
- [ ] Frontend fetches config on startup
- [ ] `SYSTEMS_UNDER_TEST` populated from config
- [ ] Known devices populated from config
- [ ] Default values (link speed, duration, threshold) from config
- [ ] Environment variable override works

---

## Benefits

1. **Single source of truth** - All deployment IPs in one file
2. **No code changes for new deployments** - Just edit JSON
3. **Frontend/backend sync** - Both read same config
4. **Validation ready** - JSON schema can validate config
5. **Simple** - JSON is easier than YAML, no extra dependencies
