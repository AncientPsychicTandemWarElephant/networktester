# SOW-043: Kiosk UI Alignment & Stale Code Cleanup

## Overview

This specification addresses stale code, outdated documentation, and misaligned features discovered during a deep analysis of the kiosk-ui codebase. The focus is on the MainMenu (landing page) and Load Test page, ensuring the UI correctly reflects current hardware configuration and provides consistent behavior across test modes.

## Problem Statement

After hardware changes (USB-ETH adapter reconfiguration, namespace removal), several UI components contain:
- Outdated comments that contradict actual code
- Hardcoded IP addresses that may not match deployment
- Inconsistent preflight check behavior across test modes
- Stale terminology and configuration references

---

## Part 1: Interface Mapping Comment Fix

### 1.1 Issue

**File:** `packages/kiosk-ui/src/pages/LoadTest/index.tsx`

Line 235 contains an outdated comment that contradicts the actual mapping at lines 247-254:

```typescript
// Line 235 (WRONG):
// Mapping: eth0 -> CH 1, eth1 -> CH 2, eth2 -> CH 3, eth3 -> CH 4

// Lines 247-254 (CORRECT):
const interfaceToChannel: Record<string, number> = {
  'eth2': 1,  // TP-Link (tether to Agent)
  'eth3': 2,  // TP-Link adapter #2
  'eth1': 3,  // TP-Link adapter #3
  'eth4': 4,  // Additional adapter (if present)
};
```

### 1.2 Fix

Update line 235 comment to match the actual mapping:

```typescript
// SOW-043: Updated interface mapping (2026-01-12)
// Channel mapping matches CLAUDE.md USB-ETH Interface Mapping:
//   CH 1 = eth2 (TP-Link USB-ETH) @ 10.42.0.50 - Tether to Agent
//   CH 2 = eth3 (TP-Link USB-ETH) @ 10.42.0.52
//   CH 3 = eth1 (TP-Link USB-ETH) @ 10.42.0.53
//   CH 4 = eth4 (Additional adapter) @ 10.42.0.54 (if present)
// Note: eth0 (Pi onboard ethernet) is no longer used
```

---

## Part 2: Centralized Network Configuration

### 2.1 Issue

Hardcoded IP addresses are scattered across multiple files:

| File | Line | Current Value |
|------|------|---------------|
| `hooks/useConfig.ts` | 5-6 | `kioskIp: '10.42.0.50', agentIp: '10.42.0.51'` |
| `pages/MainMenu.tsx` | 23 | Text: "on 10.42.0.x" |
| `pages/NetworkScan/index.tsx` | 22-39 | 14 hardcoded KNOWN_DEVICES |
| `pages/Settings/NetworkSection.tsx` | 48 | Placeholder IP |

### 2.2 Fix

Create a centralized network configuration constant:

```typescript
// File: packages/kiosk-ui/src/constants/network.ts

// SOW-043: Centralized network configuration
// These values match the standard robotics IP addressing scheme

export const NETWORK_CONFIG = {
  // Test Equipment Range: 10.42.0.50 - 10.42.0.59
  kiosk: {
    ip: '10.42.0.50',
    name: 'Network Tester Controller',
  },
  agent: {
    ip: '10.42.0.51',
    name: 'Network Tester Agent',
    iperf3Port: 5201,
  },
  channels: {
    'CH 1': { ip: '10.42.0.50', interface: 'eth2', description: 'Tether to Agent' },
    'CH 2': { ip: '10.42.0.52', interface: 'eth3', description: 'USB-ETH Adapter #2' },
    'CH 3': { ip: '10.42.0.53', interface: 'eth1', description: 'USB-ETH Adapter #3' },
    'CH 4': { ip: '10.42.0.54', interface: 'eth4', description: 'Additional Adapter' },
  },
  subnet: '10.42.0',
  scanRange: { start: 1, end: 255 },
} as const;

export type ChannelName = keyof typeof NETWORK_CONFIG.channels;
```

### 2.3 Update Affected Files

1. **useConfig.ts** - Import defaults from NETWORK_CONFIG
2. **MainMenu.tsx** - Use NETWORK_CONFIG.subnet for display text
3. **NetworkScan/index.tsx** - Generate KNOWN_DEVICES from NETWORK_CONFIG
4. **Settings/NetworkSection.tsx** - Use NETWORK_CONFIG for placeholders

---

## Part 3: Preflight Checks for All Test Modes

### 3.1 Issue

**File:** `packages/kiosk-ui/src/components/TestPage/hooks/useTestEngine.ts:262`

Preflight checks only run for Load Test mode:

```typescript
useEffect(() => {
  if (mode !== 'load') return;  // ← Production & Interference skip validation!
  runPreflightChecks();
}, [mode, runPreflightChecks]);
```

This means Production Test and Interference Test start without verifying:
- Backend connectivity
- Agent connection status
- Network interfaces are up
- iperf3 is running on Agent

### 3.2 Fix

Enable preflight checks for all test modes that use the TestPageLayout:

```typescript
// File: packages/kiosk-ui/src/components/TestPage/hooks/useTestEngine.ts

useEffect(() => {
  // SOW-043: Run preflight checks for all test modes
  // Previously only 'load' mode ran checks, leaving production/interference unvalidated
  if (mode === 'load' || mode === 'production') {
    runPreflightChecks();
  }
  // Note: Interference test uses separate useChannelInterference hook
}, [mode, runPreflightChecks]);
```

### 3.3 Preflight Check Requirements by Mode

| Mode | Backend Check | Agent Check | Interface Check | iperf3 Check |
|------|---------------|-------------|-----------------|--------------|
| Load Test | Yes | Yes | Yes | Yes |
| Production Test | Yes | Yes | Yes | Yes |
| Interference Test | N/A (uses own hook) | N/A | N/A | N/A |

---

## Part 4: MainMenu Agent Status Display

### 4.1 Current Behavior

The MainMenu displays agent connection status via `useAgentStatus()` hook which:
- Polls `/api/v1/health` every 5 seconds
- Checks `response.data.agent?.status === 'connected'`
- Displays status in StatusBar component

### 4.2 Issue

The status display text on MainMenu contains hardcoded references:

```tsx
// Line 14: Hardcoded "tether" reference
description: 'Verify tether & Brix module ports',

// Line 23: Hardcoded IP range
<p>Testing connectivity on 10.42.0.x network</p>
```

### 4.3 Fix

Update MainMenu to use centralized configuration:

```tsx
// File: packages/kiosk-ui/src/pages/MainMenu.tsx

import { NETWORK_CONFIG } from '../constants/network';

// Line 14: Updated description
description: 'Verify channel & module connectivity',

// Line 23: Dynamic IP range
<p>Testing connectivity on {NETWORK_CONFIG.subnet}.x network</p>
```

---

## Part 5: KNOWN_DEVICES Consolidation

### 5.1 Issue

**File:** `packages/kiosk-ui/src/pages/NetworkScan/index.tsx:22-39`

14 devices are hardcoded in a static array that duplicates information from CLAUDE.md:

```typescript
const KNOWN_DEVICES = [
  { ip: '10.42.0.1', name: 'Controller PC' },
  { ip: '10.42.0.10', name: 'Robot TCP-RS485' },
  // ... 12 more entries
];
```

### 5.2 Fix

Generate KNOWN_DEVICES from a centralized source:

```typescript
// File: packages/kiosk-ui/src/constants/known-devices.ts

// SOW-043: Known devices on the robotics network
// Source: CLAUDE.md § Standard Robotics IP Addresses

export const KNOWN_DEVICES: Array<{ ip: string; name: string; ports?: string }> = [
  // Controller Range: 10.42.0.1 - 10.42.0.10
  { ip: '10.42.0.1', name: 'Controller PC' },
  { ip: '10.42.0.10', name: 'Robot TCP-RS485', ports: '1002, 1003' },

  // Camera Primary Range: 10.42.0.11 - 10.42.0.19
  { ip: '10.42.0.11', name: 'Front Camera', ports: '554, 1000, 1002' },
  { ip: '10.42.0.12', name: 'Payload Camera' },
  { ip: '10.42.0.13', name: 'Rear Camera', ports: '554' },

  // Auxiliary Range: 10.42.0.20 - 10.42.0.49
  { ip: '10.42.0.20', name: 'Auxiliary TCP-Serial', ports: '1002' },

  // Test Equipment Range: 10.42.0.50 - 10.42.0.59
  { ip: '10.42.0.50', name: 'Network Tester Controller (CH1)' },
  { ip: '10.42.0.51', name: 'Network Tester Agent', ports: '5201' },
  { ip: '10.42.0.52', name: 'Controller USB-ETH CH2' },
  { ip: '10.42.0.53', name: 'Controller USB-ETH CH3' },
  { ip: '10.42.0.54', name: 'Controller USB-ETH CH4' },

  // Magneto Range: 10.42.0.100
  { ip: '10.42.0.100', name: 'Magneto (LattePanda)' },
  { ip: '10.42.0.101', name: "Magneto's Femto" },

  // Camera Companion Range: 10.42.0.111 - 10.42.0.119
  { ip: '10.42.0.111', name: 'Scope 4K Femto', ports: '1002, 1003' },
  { ip: '10.42.0.113', name: 'Monic PWM PCB', ports: '1002' },

  // Specialized Sensor Range: 10.42.0.201+
  { ip: '10.42.0.201', name: 'Argus Lidar', ports: '2368, 56300, 56400' },
  { ip: '10.42.0.202', name: 'Argus TCP2Serial/IMU', ports: '1002, 1003' },
  { ip: '10.42.0.205', name: 'Sonobotics UT Module' },
  { ip: '10.42.0.206', name: 'Thornetix UT Module', ports: '3134' },
];
```

---

## Part 6: File Changes Summary

| File | Changes |
|------|---------|
| `src/constants/network.ts` | NEW: Centralized network configuration |
| `src/constants/known-devices.ts` | NEW: Known devices array (moved from NetworkScan) |
| `src/pages/LoadTest/index.tsx` | Fix interface mapping comment (line 235) |
| `src/pages/MainMenu.tsx` | Use NETWORK_CONFIG for IP display |
| `src/pages/NetworkScan/index.tsx` | Import KNOWN_DEVICES from constants |
| `src/hooks/useConfig.ts` | Use NETWORK_CONFIG for defaults |
| `src/components/TestPage/hooks/useTestEngine.ts` | Enable preflight for production mode |

---

## Part 7: Test Specifications

### KUIA-1: Interface Mapping Comment Accuracy
```
Setup: Read LoadTest/index.tsx
Expected: Comment at line 235 matches actual interfaceToChannel mapping
Verify: eth2 -> CH 1, eth3 -> CH 2, eth1 -> CH 3, eth4 -> CH 4
```

### KUIA-2: NETWORK_CONFIG Constant Exists
```
Setup: Import from constants/network.ts
Expected: NETWORK_CONFIG.kiosk.ip === '10.42.0.50'
Expected: NETWORK_CONFIG.agent.ip === '10.42.0.51'
Expected: NETWORK_CONFIG.channels['CH 1'].interface === 'eth2'
```

### KUIA-3: Preflight Runs for Production Mode
```
Setup: Start Production Test
Expected: Preflight checks execute before test starts
Verify: Backend, Agent, Interface, and iperf3 checks run
```

### KUIA-4: MainMenu Uses Dynamic Config
```
Setup: Render MainMenu
Expected: IP range text uses NETWORK_CONFIG.subnet
Verify: No hardcoded "10.42.0.x" strings remain
```

### KUIA-5: NetworkScan Uses Centralized Devices
```
Setup: Render NetworkScan page
Expected: KNOWN_DEVICES imported from constants/known-devices.ts
Verify: Device list matches CLAUDE.md Standard Robotics IP Addresses
```

### KUIA-6: useConfig Uses NETWORK_CONFIG Defaults
```
Setup: Call useConfig() when backend unavailable
Expected: Falls back to NETWORK_CONFIG values
Verify: kioskIp and agentIp match NETWORK_CONFIG
```

---

## Acceptance Criteria

### Must Pass
1. [ ] Interface mapping comment matches actual code in LoadTest/index.tsx
2. [ ] NETWORK_CONFIG constant created with correct values
3. [ ] Preflight checks run for both 'load' and 'production' modes
4. [ ] MainMenu displays IP range from NETWORK_CONFIG
5. [ ] KNOWN_DEVICES consolidated into constants file
6. [ ] No hardcoded 10.42.0.x IPs in component files (only in constants)

### Should Pass
1. [ ] useConfig defaults reference NETWORK_CONFIG
2. [ ] TypeScript types exported for ChannelName
3. [ ] Build passes without errors

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-12 | Claude | Initial specification based on kiosk-ui analysis |
