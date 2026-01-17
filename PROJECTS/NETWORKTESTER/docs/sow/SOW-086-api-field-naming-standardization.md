# SOW-086: API Field Naming Standardization

## Overview

Standardize field naming conventions across all backend API responses to use **camelCase** for JSON fields, aligning with JavaScript/TypeScript frontend conventions and eliminating the current mixed snake_case/camelCase inconsistencies.

## Problem Statement

The kiosk-backend API responses currently use inconsistent field naming:

1. **Mixed conventions in load_test.py**:
   - Legacy streaming endpoints use `throughput_mbps` (snake_case)
   - Event-chunked endpoints use `throughputMbps` (camelCase)
   - Some responses mix both in the same structure

2. **Frontend workarounds**:
   - TestResults/index.tsx has fallback logic: `(ch.throughputMbps as number) || (ch.throughput_mbps as number) || 0`
   - This indicates API inconsistency forcing defensive coding

3. **Affected fields**:
   - `throughput_mbps` → `throughputMbps`
   - `jitter_ms` → `jitterMs`
   - `packet_loss_percent` → `packetLossPercent`
   - `ping_ms` → `pingMs`
   - `latency_ms` → `latencyMs`
   - `avg_throughput_mbps` → `avgThroughputMbps`
   - `speed_gbps` → `speedGbps`

## Design Principle

**API Response Convention**: All JSON field names in API responses MUST use camelCase.

**Internal Python Convention**: Internal Python variables and function parameters continue using snake_case per PEP 8.

**Boundary**: The conversion from snake_case to camelCase happens at the API response construction point.

## Changes Required

### 1. load_test.py Standardization

**File**: `packages/kiosk-backend/src/api/load_test.py`

Replace all snake_case JSON field names with camelCase in API response dictionaries:

| Line(s) | Current | New |
|---------|---------|-----|
| 355 | `"throughput_mbps": 0` | `"throughputMbps": 0` |
| 383, 389, 435 | `"throughput_mbps": 0` | `"throughputMbps": 0` |
| 429 | `"throughput_mbps": round(throughput, 2)` | `"throughputMbps": round(throughput, 2)` |
| 469, 496, 506 | `"throughput_mbps": round(...)` | `"throughputMbps": round(...)` |
| 512-515 | `"avg_latency_ms"`, `"packet_loss_percent"`, `"jitter_ms"` | `"avgLatencyMs"`, `"packetLossPercent"`, `"jitterMs"` |
| 1157, 1347 | `"throughput_mbps": 0`, `"avg_throughput_mbps"` | `"throughputMbps": 0`, `"avgThroughputMbps"` |
| 1632, 1644, 1664 | `avg_throughput_mbps`, `throughputMbps` mix | Standardize to `throughputMbps` |
| 1711, 1741-1742 | `"throughput_mbps"` | `"throughputMbps"` |
| 1932, 1946 | `"throughput_mbps"` | `"throughputMbps"` |

### 2. health.py Standardization

**File**: `packages/kiosk-backend/src/api/health.py`

| Location | Current | New |
|----------|---------|-----|
| /health endpoint | `"ping_ms"` | `"pingMs"` |
| /system/info | `"agent_ping_ms"` | `"agentPingMs"` |
| /preflight | `"throughput_mbps"` | `"throughputMbps"` |

### 3. production_test.py Standardization

**File**: `packages/kiosk-backend/src/api/production_test.py`

| Line(s) | Current | New |
|---------|---------|-----|
| 73, 84, 120, 128, 138 | `throughput_mbps` | `throughputMbps` |

### 4. devices.py Standardization

**File**: `packages/kiosk-backend/src/api/devices.py`

| Location | Current | New |
|----------|---------|-----|
| ping responses | `"ping_ms"` | `"pingMs"` |

### 5. system.py Standardization

**File**: `packages/kiosk-backend/src/api/system.py`

| Location | Current | New |
|----------|---------|-----|
| route status | `"latency_ms"` | `"latencyMs"` |

### 6. Frontend Cleanup

**File**: `packages/kiosk-ui/src/pages/TestResults/index.tsx`

Remove fallback logic once backend is standardized:

```typescript
// Before
throughputMbps: (ch.throughputMbps as number) || (ch.throughput_mbps as number) || 0,

// After
throughputMbps: ch.throughputMbps ?? 0,
```

**File**: `packages/kiosk-ui/src/hooks/useSettings.ts`

Update field mappings for system info:

```typescript
// Before
agentPing: data.agent_ping_ms ?? null,

// After
agentPing: data.agentPingMs ?? null,
```

### 7. Internal Services (NO CHANGE)

The following files use snake_case for internal Python processing. These do NOT need changes as they are not API response boundaries:

- `services/iperf3_runner.py` - Internal result parsing
- `services/coordinator.py` - Internal thresholds
- `services/results_storage.py` - Database columns (remain snake_case)
- `models/schemas.py` - Internal Pydantic models

**Note**: Database column names remain `throughput_mbps` (snake_case). The conversion to camelCase happens when constructing API responses.

## Test IDs

Not applicable - this is a data format change, not a UI component change.

## Acceptance Criteria

1. All API endpoints return JSON with camelCase field names
2. No API response contains `_mbps`, `_ms`, or `_percent` suffixed fields
3. Frontend fallback logic for mixed conventions is removed
4. All existing integration tests pass (may require test updates)
5. Grep for `"throughput_mbps"` in API files returns zero results
6. Grep for `"jitter_ms"` in API files returns zero results
7. Grep for `"packet_loss_percent"` in API files returns zero results

## Migration Strategy

1. Update all backend API response dictionaries
2. Update frontend type definitions if needed
3. Remove frontend fallback/workaround code
4. Run full test suite to catch any missed conversions

## Risk Assessment

**Low Risk**: This is a naming standardization with no logic changes.

**Mitigation**: Search-and-replace with careful review of each occurrence to avoid changing internal Python variables (which should remain snake_case).

## Files Modified

- `packages/kiosk-backend/src/api/load_test.py`
- `packages/kiosk-backend/src/api/health.py`
- `packages/kiosk-backend/src/api/production_test.py`
- `packages/kiosk-backend/src/api/devices.py`
- `packages/kiosk-backend/src/api/system.py`
- `packages/kiosk-ui/src/pages/TestResults/index.tsx`
- `packages/kiosk-ui/src/hooks/useSettings.ts`
