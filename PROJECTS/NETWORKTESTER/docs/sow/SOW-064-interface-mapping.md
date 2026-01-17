# SOW-064: USB Ethernet Interface Mapping

## Overview

**Status**: DRAFT
**Priority**: HIGH
**Estimated Complexity**: Medium
**Affected Components**: Backend (new API endpoints, interface service), Frontend (Settings page)
**Dependencies**: None

## Problem Statement

USB ethernet adapters get assigned unpredictable interface names (eth1, eth2, etc.) based on:
- Detection order at boot
- USB port they're plugged into
- Driver binding timing

This causes channel assignments to shuffle randomly, breaking test configurations. Currently, IPs must be manually reassigned via SSH after every reboot or adapter change.

## Proposed Solution

Implement MAC address-based channel mapping:
1. Each USB ethernet adapter has a unique, permanent MAC address
2. Store a mapping of Channel → MAC → IP in config
3. On "Scan & Apply", match detected adapters by MAC and assign correct IPs
4. Expose this via Settings UI for easy management

## Requirements

### REQ-1: Backend - Interface Scanning Service

Create `src/services/interface_manager.py` (extend existing) with:

```python
class InterfaceManager:
    def scan_usb_ethernet(self) -> list[InterfaceInfo]:
        """Scan for USB ethernet interfaces.

        Returns list of:
        - interface_name: str (e.g., "eth1")
        - mac_address: str (e.g., "00:e0:4c:68:02:ec")
        - ip_address: str | None
        - is_up: bool
        - usb_path: str (e.g., "1-1.3.2")
        """

    def apply_mapping(self, mapping: dict) -> ApplyResult:
        """Apply saved MAC→IP mapping to current interfaces.

        For each channel in mapping:
        1. Find interface with matching MAC
        2. Flush existing IPs
        3. Assign configured IP
        4. Bring interface up

        Returns success/failure per channel.
        """

    def rebind_driver(self, usb_path: str) -> bool:
        """Rebind cdc_ncm driver for ASIX adapters that don't auto-create interfaces."""
```

### REQ-2: Backend - API Endpoints

Add to `src/api/system.py` (or new file):

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/system/interfaces` | GET | Get current interface status |
| `/api/v1/system/interfaces/scan` | POST | Scan and apply saved mapping |
| `/api/v1/system/interfaces/mapping` | GET | Get saved channel mapping |
| `/api/v1/system/interfaces/mapping` | PUT | Save channel mapping |
| `/api/v1/system/interfaces/learn` | POST | Learn current state as new mapping |

#### GET /api/v1/system/interfaces Response
```json
{
  "interfaces": [
    {
      "name": "eth1",
      "mac": "00:e0:4c:68:02:ec",
      "ip": "10.42.0.50",
      "is_up": true,
      "channel": "CH1"
    }
  ],
  "agent_reachable": true,
  "agent_ip": "10.42.0.51"
}
```

#### PUT /api/v1/system/interfaces/mapping Request
```json
{
  "channels": {
    "CH1": { "mac": "00:e0:4c:68:02:ec", "ip": "10.42.0.50", "label": "Tether" },
    "CH2": { "mac": "c8:a3:62:e2:2f:ef", "ip": "10.42.0.52", "label": "" },
    "CH3": { "mac": "9c:69:d3:1f:f4:01", "ip": "10.42.0.53", "label": "" },
    "CH4": { "mac": "c8:a3:62:e3:1b:31", "ip": "10.42.0.54", "label": "" }
  },
  "agent_ip": "10.42.0.51"
}
```

#### POST /api/v1/system/interfaces/scan Response
```json
{
  "success": true,
  "results": [
    { "channel": "CH1", "status": "configured", "interface": "eth1", "ip": "10.42.0.50" },
    { "channel": "CH2", "status": "configured", "interface": "eth3", "ip": "10.42.0.52" },
    { "channel": "CH3", "status": "not_found", "interface": null, "ip": null },
    { "channel": "CH4", "status": "configured", "interface": "eth2", "ip": "10.42.0.54" }
  ],
  "agent_reachable": true
}
```

### REQ-3: Config Storage

Store mapping in `/home/ntrevean/networktester/config/interface_mapping.json`:

```json
{
  "version": 1,
  "channels": {
    "CH1": { "mac": "00:e0:4c:68:02:ec", "ip": "10.42.0.50", "label": "Tether" },
    "CH2": { "mac": "c8:a3:62:e2:2f:ef", "ip": "10.42.0.52", "label": "" },
    "CH3": { "mac": "9c:69:d3:1f:f4:01", "ip": "10.42.0.53", "label": "" },
    "CH4": { "mac": "c8:a3:62:e3:1b:31", "ip": "10.42.0.54", "label": "" }
  },
  "agent_ip": "10.42.0.51",
  "auto_configure_on_boot": true
}
```

### REQ-4: Frontend - Settings Network Section

Update `src/pages/Settings/NetworkSection.tsx` to add Channel Mapping UI:

```
┌─────────────────────────────────────────────────────────────────┐
│ CHANNEL MAPPING                                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────┬───────────────────┬─────────────┬────────┬───────┐ │
│  │ Channel │ MAC Address       │ IP          │ Label  │Status │ │
│  ├─────────┼───────────────────┼─────────────┼────────┼───────┤ │
│  │ CH 1    │ 00:e0:4c:68:02:ec │ 10.42.0.50  │ Tether │  ✓    │ │
│  │ CH 2    │ c8:a3:62:e2:2f:ef │ 10.42.0.52  │        │  ✓    │ │
│  │ CH 3    │ 9c:69:d3:1f:f4:01 │ 10.42.0.53  │        │  ✗    │ │
│  │ CH 4    │ c8:a3:62:e3:1b:31 │ 10.42.0.54  │        │  ✓    │ │
│  └─────────┴───────────────────┴─────────────┴────────┴───────┘ │
│                                                                  │
│  Agent IP: 10.42.0.51  [✓ Reachable]                            │
│                                                                  │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │  SCAN & APPLY   │  │  LEARN CURRENT  │  │  EDIT MAPPING   │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  │
│                                                                  │
│  [ ] Auto-configure on boot                                      │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### REQ-5: Frontend - Button Actions

| Button | Action |
|--------|--------|
| SCAN & APPLY | POST `/api/v1/system/interfaces/scan` - Apply saved mapping to current interfaces |
| LEARN CURRENT | POST `/api/v1/system/interfaces/learn` - Save current interface state as mapping |
| EDIT MAPPING | Open popup to manually edit MAC/IP/Label for each channel |

### REQ-6: Status Indicators

| Icon | Meaning |
|------|---------|
| ✓ (green) | Interface found, IP configured, link up |
| ⚠ (yellow) | Interface found but no link or IP issue |
| ✗ (red) | MAC not found in any interface |

### REQ-7: Edit Mapping Popup

Allow manual editing of channel mapping:

```
┌─────────────────────────────────────────────────────────────────┐
│ EDIT CHANNEL MAPPING                                       [X]  │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Channel 1                                                       │
│  MAC:   [00:e0:4c:68:02:ec    ]                                 │
│  IP:    [10.42.0.50           ]                                 │
│  Label: [Tether               ]                                 │
│                                                                  │
│  Channel 2                                                       │
│  MAC:   [c8:a3:62:e2:2f:ef    ]                                 │
│  IP:    [10.42.0.52           ]                                 │
│  Label: [                     ]                                 │
│                                                                  │
│  ... (CH3, CH4)                                                  │
│                                                                  │
│  Agent IP: [10.42.0.51        ]                                 │
│                                                                  │
│  ┌─────────────────┐                    ┌─────────────────┐     │
│  │     CANCEL      │                    │      SAVE       │     │
│  └─────────────────┘                    └─────────────────┘     │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### REQ-8: Boot-time Auto-Configure (Optional)

If `auto_configure_on_boot` is enabled:
- Add systemd service or startup script hook
- Run interface scan & apply after network-online.target
- Log results to `/tmp/interface-config.log`

## Implementation Plan

### Phase 1: Backend Service & API

| Step | Task | Files |
|------|------|-------|
| 1.1 | Extend InterfaceManager with scan/apply methods | `src/services/interface_manager.py` |
| 1.2 | Add config file read/write for mapping | `src/services/interface_manager.py` |
| 1.3 | Create system API endpoints | `src/api/system.py` |
| 1.4 | Register routes in main app | `src/api/__init__.py` |

### Phase 2: Frontend UI

| Step | Task | Files |
|------|------|-------|
| 2.1 | Add ChannelMappingTable component | `src/components/Settings/ChannelMappingTable.tsx` |
| 2.2 | Add EditMappingPopup component | `src/components/Settings/EditMappingPopup.tsx` |
| 2.3 | Integrate into NetworkSection | `src/pages/Settings/NetworkSection.tsx` |
| 2.4 | Add API hooks | `src/hooks/useInterfaceMapping.ts` |

### Phase 3: Testing & Polish

| Step | Task |
|------|------|
| 3.1 | Test scan with various adapter configurations |
| 3.2 | Test LEARN saves correct mapping |
| 3.3 | Test SCAN & APPLY restores after reboot |
| 3.4 | Test edit popup validation |

## Acceptance Criteria

- [ ] GET /api/v1/system/interfaces returns current interface status
- [ ] POST /api/v1/system/interfaces/scan applies saved mapping
- [ ] POST /api/v1/system/interfaces/learn saves current state
- [ ] PUT /api/v1/system/interfaces/mapping saves manual edits
- [ ] Settings UI shows channel mapping table with status
- [ ] SCAN & APPLY button configures interfaces correctly
- [ ] LEARN CURRENT button saves current adapters to mapping
- [ ] EDIT MAPPING popup allows manual MAC/IP/Label editing
- [ ] Status icons correctly reflect interface state
- [ ] Agent reachability shown in UI
- [ ] Mapping persists across app restarts

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Interface naming inconsistent | Medium | Use MAC matching, not interface names |
| Driver rebind fails | Low | Fall back to manual instructions |
| IP conflicts | Medium | Validate IPs before applying |
| Permissions for ip commands | Medium | Run backend with appropriate sudo/capabilities |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-14 | Claude | Initial SOW |
