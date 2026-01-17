# SOW-094: Externalize Hardcoded Configuration

## Overview
Move hardcoded IP addresses and network configuration to external config files for deployment flexibility.

## Problem Statement
The codebase contains 25+ hardcoded IP address references across 13+ files:
- Agent IP: `10.42.0.51` (13 occurrences)
- Controller IPs: `10.42.0.50-54` (6 occurrences)
- Device database: 10 hardcoded device entries

This requires code changes for different deployments.

## Hardcoded Locations

### Agent IP (10.42.0.51)
| File | Lines |
|------|-------|
| `src/api/system.py` | 39, 201, 217, 303 |
| `src/api/health.py` | 129, 328 |
| `src/api/devices.py` | 378, 388 |
| `src/services/agent_client.py` | 41 |
| `src/services/config_service.py` | 25 |
| `src/services/coordinator.py` | 62, 85, 197 |
| `src/services/route_manager.py` | 98, 490, 500 |
| `src/services/agent_connection.py` | 39 |

### Controller/Port IPs
| File | Lines |
|------|-------|
| `src/api/health.py` | 41 |
| `src/services/interface_manager.py` | 57-60, 522-535, 560, 631 |

## Requirements

### R1: Create Configuration Schema
Create `packages/kiosk-backend/config/network.yaml`:

```yaml
# Network Configuration
network:
  agent:
    ip: "10.42.0.51"
    port: 8000
    timeout_seconds: 5

  controller:
    ip: "10.42.0.50"
    ports:
      port1:
        interface: "eth3"
        ip: "10.42.0.50"
      port2:
        interface: "eth1"
        ip: "10.42.0.52"
      port3:
        interface: "eth2"
        ip: "10.42.0.53"
      port4:
        interface: "eth4"
        ip: "10.42.0.54"

  known_devices:
    - name: "Agent"
      ip: "10.42.0.51"
      type: "agent"
    - name: "Controller"
      ip: "10.42.0.50"
      type: "controller"
```

### R2: Create Config Loader
Create `packages/kiosk-backend/src/config/loader.py`:

```python
import os
import yaml
from pathlib import Path
from functools import lru_cache
from pydantic import BaseModel

class AgentConfig(BaseModel):
    ip: str = "10.42.0.51"
    port: int = 8000
    timeout_seconds: int = 5

class PortConfig(BaseModel):
    interface: str
    ip: str

class ControllerConfig(BaseModel):
    ip: str = "10.42.0.50"
    ports: dict[str, PortConfig]

class NetworkConfig(BaseModel):
    agent: AgentConfig
    controller: ControllerConfig

@lru_cache
def load_network_config() -> NetworkConfig:
    """Load network config from YAML or environment."""
    config_path = Path(os.getenv("NETWORK_CONFIG", "config/network.yaml"))

    if config_path.exists():
        with open(config_path) as f:
            data = yaml.safe_load(f)
            return NetworkConfig(**data.get("network", {}))

    # Fall back to environment variables
    return NetworkConfig(
        agent=AgentConfig(
            ip=os.getenv("AGENT_IP", "10.42.0.51"),
            port=int(os.getenv("AGENT_PORT", "8000")),
        ),
        controller=ControllerConfig(
            ip=os.getenv("CONTROLLER_IP", "10.42.0.50"),
            ports={}  # Use defaults if not configured
        )
    )

# Convenience accessors
def get_agent_ip() -> str:
    return load_network_config().agent.ip

def get_agent_url() -> str:
    cfg = load_network_config().agent
    return f"http://{cfg.ip}:{cfg.port}"

def get_controller_ip() -> str:
    return load_network_config().controller.ip

def get_port_config(port: str) -> PortConfig | None:
    return load_network_config().controller.ports.get(port)
```

### R3: Update Services to Use Config
Replace all hardcoded IPs with config accessors:

```python
# Before
agent_ip = "10.42.0.51"

# After
from src.config.loader import get_agent_ip
agent_ip = get_agent_ip()
```

### R4: Add Environment Override Support
Support environment variables for containerized deployments:
- `AGENT_IP` - Override agent IP
- `AGENT_PORT` - Override agent port
- `CONTROLLER_IP` - Override controller IP
- `NETWORK_CONFIG` - Path to custom config file

### R5: Update Docker/Deployment
Add config volume mount to deployment scripts:
```yaml
volumes:
  - ./config:/app/config
environment:
  - NETWORK_CONFIG=/app/config/network.yaml
```

## Files to Modify
| File | Changes |
|------|---------|
| `config/network.yaml` | Create config file |
| `src/config/loader.py` | Create config loader |
| `src/api/system.py` | Use config accessors |
| `src/api/health.py` | Use config accessors |
| `src/api/devices.py` | Use config accessors |
| `src/services/agent_client.py` | Use config accessors |
| `src/services/config_service.py` | Use config accessors |
| `src/services/coordinator.py` | Use config accessors |
| `src/services/route_manager.py` | Use config accessors |
| `src/services/interface_manager.py` | Use config accessors |

## Acceptance Criteria
- [ ] network.yaml config file created
- [ ] Config loader with Pydantic validation
- [ ] All 25+ hardcoded IPs replaced with config calls
- [ ] Environment variable overrides working
- [ ] Docker deployment updated with config mount
- [ ] Existing functionality unchanged with default config

## Severity
**MEDIUM** - Deployment and configuration flexibility
