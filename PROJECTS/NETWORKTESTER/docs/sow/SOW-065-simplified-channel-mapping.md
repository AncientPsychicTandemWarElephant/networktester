# SOW-065: Simplified Channel Mapping UI

## Overview

**Status**: DRAFT
**Priority**: HIGH
**Estimated Complexity**: Low
**Affected Components**: Frontend (Settings/NetworkSection), Backend (boot script)
**Dependencies**: SOW-064 (USB Ethernet Interface Mapping)

## Problem Statement

SOW-064 implemented MAC-based interface mapping with a configuration-heavy UI that includes:
- Editable MAC addresses, IPs, and labels
- Multiple action buttons (SCAN & APPLY, LEARN CURRENT, EDIT MAPPING)
- Complex status displays

This is over-engineered for the actual use case:
- IPs are fixed by convention (CH1=10.42.0.50, CH2=10.42.0.52, etc.)
- MACs only need to be learned once (when hardware is set up)
- After boot, the system should auto-configure without user intervention

## Proposed Solution

Simplify to a **status-only display** with a single **RE-LEARN** action:

1. **Auto-configure on boot**: Apply saved MAC→IP mapping automatically at startup
2. **Settings page**: Show status only, with RE-LEARN button for hardware changes
3. **Remove**: Edit popup, manual IP/MAC entry, SCAN & APPLY button

## Requirements

### REQ-1: Simplified UI Component

Replace complex ChannelMappingTable with simple AdapterStatus component:

```
┌─────────────────────────────────────────────────────────────┐
│ ADAPTER STATUS                                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   CH1 (Tether)    ✓  eth1    10.42.0.50                    │
│   CH2             ✓  eth3    10.42.0.52                    │
│   CH3             ✗  Not detected                          │
│   CH4             ✓  eth2    10.42.0.54                    │
│                                                             │
│   Agent           ✓  Reachable                             │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│   Adapters are auto-configured on boot.                    │
│                                                             │
│   [📷 RE-LEARN ADAPTERS]                                    │
│                                                             │
│   Only use if you replaced or swapped hardware.            │
└─────────────────────────────────────────────────────────────┘
```

### REQ-2: Status Row Display

Each channel row shows:

| Element | Description |
|---------|-------------|
| Channel name | "CH1", "CH2", etc. with optional label "(Tether)" for CH1 |
| Status icon | ✓ green = configured & up, ⚠ yellow = found but issue, ✗ red = not detected |
| Interface name | Current eth name (eth1, eth2, etc.) or "Not detected" |
| IP address | Configured IP or empty if not detected |

### REQ-3: Agent Status Row

Show agent reachability:
- "Agent ✓ Reachable" (green) if ping succeeds
- "Agent ✗ Unreachable" (red) if ping fails

### REQ-4: RE-LEARN Button

Single action button that:
1. Scans currently connected adapters
2. Assigns them to CH1, CH2, CH3, CH4 in detection order
3. Saves the MAC→Channel mapping to config file
4. Applies IPs immediately
5. Refreshes the status display

**Confirmation dialog**: "This will reassign all adapters to channels based on current detection order. Continue?"

### REQ-5: Auto-Configure on Boot

Add to `start-networktester.sh`:

```bash
# Auto-configure USB ethernet adapters
echo "Configuring USB ethernet adapters..."
curl -s -X POST http://localhost:3001/api/v1/system/interfaces/scan || true
```

This runs after the backend starts, applying saved MAC→IP mapping.

### REQ-6: Fixed IP Convention

IPs are hardcoded, not configurable:

| Channel | IP Address |
|---------|------------|
| CH1 | 10.42.0.50 |
| CH2 | 10.42.0.52 |
| CH3 | 10.42.0.53 |
| CH4 | 10.42.0.54 |
| Agent | 10.42.0.51 |

### REQ-7: Remove Unnecessary Components

Delete or deprecate:
- `EditMappingPopup.tsx` - No longer needed
- Edit-related props from ChannelMappingTable
- Manual MAC/IP input fields
- SCAN & APPLY button (now automatic on boot)
- Auto-configure checkbox (now always enabled)

## Implementation Plan

### Phase 1: Simplify Frontend

| Step | Task | Files |
|------|------|-------|
| 1.1 | Create new AdapterStatus component | `src/components/Settings/AdapterStatus.tsx` |
| 1.2 | Add ConfirmDialog for RE-LEARN | Use existing ConfirmDialog |
| 1.3 | Update NetworkSection to use AdapterStatus | `src/pages/Settings/NetworkSection.tsx` |
| 1.4 | Remove EditMappingPopup | `src/components/Settings/EditMappingPopup.tsx` |
| 1.5 | Update exports | `src/components/Settings/index.ts` |

### Phase 2: Boot-time Auto-Configure

| Step | Task | Files |
|------|------|-------|
| 2.1 | Add auto-configure to startup script | `scripts/start-networktester.sh` or Pi's startup |

### Phase 3: Cleanup

| Step | Task |
|------|------|
| 3.1 | Remove unused code from ChannelMappingTable or delete entirely |
| 3.2 | Update useInterfaceMapping hook if needed |

## Acceptance Criteria

- [ ] Settings page shows simple adapter status (CH1-CH4 + Agent)
- [ ] Each row shows: channel, status icon, interface name, IP
- [ ] Status icons correctly reflect: ✓ configured, ⚠ issue, ✗ missing
- [ ] Agent reachability shown with ✓/✗
- [ ] RE-LEARN button present with descriptive text
- [ ] RE-LEARN shows confirmation dialog before proceeding
- [ ] RE-LEARN scans adapters and assigns to channels in order
- [ ] RE-LEARN applies IPs immediately after learning
- [ ] No edit popup or manual MAC/IP entry fields
- [ ] No SCAN & APPLY button (auto on boot)
- [ ] Adapters auto-configured on system boot
- [ ] IPs follow fixed convention (CH1=.50, CH2=.52, CH3=.53, CH4=.54)

## UI Specifications

### Status Icons

| Icon | Color | Meaning |
|------|-------|---------|
| ✓ | Green (#22c55e) | Adapter found, IP configured, link up |
| ⚠ | Yellow (#f59e0b) | Adapter found but IP mismatch or link down |
| ✗ | Red (#ef4444) | Adapter not detected (MAC not found) |

### Component Dimensions

| Element | Size |
|---------|------|
| Status row height | 48px minimum |
| RE-LEARN button | min-h-[60px], full width or centered |
| Section padding | 16px (p-4) |

### Test IDs

| Element | Test ID |
|---------|---------|
| Container | `adapter-status` |
| Channel row | `adapter-row-ch1`, `adapter-row-ch2`, etc. |
| Agent row | `adapter-row-agent` |
| RE-LEARN button | `relearn-button` |
| Status icon | `status-icon-ch1`, etc. |

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Boot script fails silently | Low | Log output, system still works manually |
| RE-LEARN assigns wrong order | Medium | Clear instructions, confirmation dialog |
| Users expect edit capability | Low | Clear messaging that IPs are fixed |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-14 | Claude | Initial SOW |
