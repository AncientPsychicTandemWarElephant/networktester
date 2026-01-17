# SOW-076: Agent Ping Display Accuracy

## Overview

Fix the agent ping display in the MainMenu StatusBar to show the actual network latency to the agent, rather than the HTTP round-trip time to the local kiosk-backend.

## Problem Statement

The StatusBar shows "CONNECTED 10.42.0.51 (200ms)" but the actual network ping to the agent is ~1.5ms. This is confusing because:

1. **Frontend measures wrong thing**: `getAgentStatus()` uses `performance.now()` around the call to the LOCAL kiosk-backend `/health` endpoint
2. **Backend already has correct value**: The `/health` response includes `agent.ping_ms` which is the actual HTTP round-trip from kiosk-backend → agent
3. **User sees inflated value**: 200ms includes browser HTTP overhead, backend processing time, and internal backend→agent round-trip

### Current Data Flow

```
Browser                    Kiosk-Backend              Agent
   │                            │                       │
   │ ──── GET /health ────────► │                       │
   │     (200ms total)          │ ── GET /health ─────► │
   │                            │    (5-20ms RTT)       │
   │                            │ ◄─── response ─────── │
   │ ◄─── response ──────────── │                       │
   │                            │                       │
   │  Frontend shows: 200ms  ← WRONG (includes everything)
   │  Backend has:    15ms   ← CORRECT (actual agent ping)
   │  ICMP ping:      1.5ms  ← Also correct (pure network)
```

## Solution

Modify `getAgentStatus()` to use the `agent.ping_ms` value from the backend response instead of measuring with `performance.now()`.

## Requirements

### REQ-1: Use Backend's Agent Ping Value

**File:** `kiosk-ui/src/api/kiosk-backend.ts`

**Current (incorrect):**
```typescript
export async function getAgentStatus(): Promise<AgentStatusResult> {
  const start = performance.now();
  try {
    const response = await api.get<HealthResponse>('/health', {
      timeout: 2000,
    });
    const pingMs = performance.now() - start;  // ← Measures wrong thing

    if (response.data.agent?.status === 'connected') {
      return {
        status: 'connected',
        ip: response.data.agent.ip,
        pingMs: Math.round(pingMs),  // ← Uses frontend measurement
      };
    }
    return { status: 'disconnected' };
  } catch (error) {
    // ...
  }
}
```

**New (correct):**
```typescript
export async function getAgentStatus(): Promise<AgentStatusResult> {
  try {
    const response = await api.get<HealthResponse>('/health', {
      timeout: 2000,
    });

    if (response.data.agent?.status === 'connected') {
      return {
        status: 'connected',
        ip: response.data.agent.ip,
        pingMs: response.data.agent.ping_ms,  // ← Use backend's value
      };
    }
    return { status: 'disconnected' };
  } catch (error) {
    // ...
  }
}
```

### REQ-2: Update HealthResponse Type

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/api/kiosk-backend.ts`

Update the `HealthResponse` interface (lines 23-30) to include `ping_ms`:

**Current (lines 23-30):**
```typescript
export interface HealthResponse {
  status: string;
  agent?: {
    status: string;
    ip: string;
  };
  version?: string;
}
```

**Updated (add ping_ms field):**
```typescript
export interface HealthResponse {
  status: string;
  agent?: {
    status: string;
    ip: string;
    ping_ms?: number;  // NEW: Actual HTTP round-trip to agent in ms
  };
  version?: string;
}
```

### REQ-3: Handle Missing Ping Value

If `ping_ms` is not present in the response, fall back to `undefined`:

```typescript
pingMs: response.data.agent.ping_ms ?? undefined,
```

### REQ-4: Settings Page Consistency

**File:** `kiosk-ui/src/pages/Settings/NetworkSection.tsx`

The Settings page has its own "TEST CONNECTION" button that also measures ping incorrectly:

```typescript
const startTime = performance.now();
await api.get('/health', { timeout: 2000 });
const pingMs = performance.now() - startTime;
```

This should also be updated to use the backend's agent ping value from the response.

### REQ-5: Label Live Ping as ICMP

**File:** `kiosk-ui/src/components/NetworkScan/LivePingPopup.tsx`

Update the popup title to clarify that it shows ICMP ping values:

**Current:**
```tsx
<h2 id="live-ping-title" className="text-xl font-bold">
  LIVE PING MONITOR
</h2>
```

**New:**
```tsx
<h2 id="live-ping-title" className="text-xl font-bold">
  LIVE PING MONITOR
  <span className="text-sm font-normal text-gray-400 ml-2">(ICMP)</span>
</h2>
```

This helps users understand the difference:
- **StatusBar**: Shows HTTP round-trip to agent API (~15ms)
- **Live Ping (ICMP)**: Shows actual ICMP ping latency (~1.5ms)

### REQ-6: Exclude Controller's Own Interfaces from Network Scan

**File:** `kiosk-ui/src/constants/known-devices.ts`

The KNOWN_DEVICES list currently includes the controller Pi's own USB-ETH adapter IPs:

```typescript
// Test Equipment Range: 10.42.0.50 - 10.42.0.59
{ ip: '10.42.0.50', name: 'Network Tester Controller (CH1)' },  // ← Remove (self)
{ ip: '10.42.0.51', name: 'Network Tester Agent', ports: '5201' },  // ← Keep (external device)
{ ip: '10.42.0.52', name: 'Controller USB-ETH CH2' },  // ← Remove (self)
{ ip: '10.42.0.53', name: 'Controller USB-ETH CH3' },  // ← Remove (self)
{ ip: '10.42.0.54', name: 'Controller USB-ETH CH4' },  // ← Remove (self)
```

These are the controller's own interfaces and should not appear as "discovered devices" in the Network Scan.

**Remove these entries:**
- `10.42.0.50` - Network Tester Controller (CH1/tether)
- `10.42.0.52` - Controller USB-ETH CH2
- `10.42.0.53` - Controller USB-ETH CH3
- `10.42.0.54` - Controller USB-ETH CH4

**Keep:**
- `10.42.0.51` - Network Tester Agent (this is the actual external device being tested)

**Updated section:**
```typescript
// Test Equipment Range: 10.42.0.50 - 10.42.0.59
// Note: Controller's own interfaces (10.42.0.50, 52-54) excluded - only external Agent listed
{ ip: '10.42.0.51', name: 'Network Tester Agent', ports: '5201' },
```

## Verification

After implementation:

| Location | Before | After |
|----------|--------|-------|
| StatusBar | "CONNECTED 10.42.0.51 (200ms)" | "CONNECTED 10.42.0.51 (15ms)" |
| Settings | "Connected (200.5ms ping)" | "Connected (15.2ms ping)" |
| Live Ping | "1.5ms" | "1.5ms" (unchanged, already correct) |

Note: The StatusBar ping (~15ms) and Live Ping (~1.5ms) will differ because:
- StatusBar: HTTP round-trip over TCP (includes HTTP overhead)
- Live Ping: ICMP ping (minimal overhead)

This is expected and correct behavior.

## Acceptance Criteria

1. [ ] `getAgentStatus()` uses `response.data.agent.ping_ms` instead of `performance.now()`
2. [ ] `HealthResponse` type includes `ping_ms` field
3. [ ] Settings page TEST CONNECTION uses backend's ping value
4. [ ] StatusBar shows realistic ping values (typically 5-30ms for HTTP, not 200ms+)
5. [ ] No regression in error handling when agent is disconnected
6. [ ] Live Ping popup title shows "(ICMP)" suffix
7. [ ] Controller's own interfaces (10.42.0.50, 52-54) do not appear in Network Scan
8. [ ] Agent (10.42.0.51) still appears in Network Scan

## Files to Modify

| File | Changes |
|------|---------|
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/api/kiosk-backend.ts` | Update HealthResponse interface (lines 23-30) to add ping_ms, update getAgentStatus() to use response.data.agent.ping_ms instead of performance.now() |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/Settings/NetworkSection.tsx` | Use backend's ping value for TEST CONNECTION button |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/NetworkScan/LivePingPopup.tsx` | Add "(ICMP)" suffix to popup title |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/constants/known-devices.ts` | Remove controller's own interfaces (10.42.0.50, 52-54) from KNOWN_DEVICES list |

## Test Cases

1. **Connected Agent**: StatusBar shows ping ~5-30ms (not 200ms+)
2. **Disconnected Agent**: StatusBar shows "DISCONNECTED" (no ping shown)
3. **Settings Test**: TEST CONNECTION shows realistic ping value
4. **Live Ping**: Continues to show ICMP ping (~1.5ms for local network)

## Priority

High - User-facing bug that causes confusion about network performance.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW |
| 1.1 | 2026-01-15 | Claude | Added REQ-5: Label Live Ping popup as ICMP |
| 1.2 | 2026-01-15 | Claude | Added REQ-6: Exclude controller's own interfaces from Network Scan |
| 1.3 | 2026-01-15 | Claude | Audit fix: Full absolute file paths, showed complete HealthResponse interface with current/updated comparison |
