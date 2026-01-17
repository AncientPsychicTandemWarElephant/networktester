# SOW-033: Load Test API Alignment

## Overview

**Status**: IMPLEMENTED (Phase 1)
**Priority**: CRITICAL
**Estimated Complexity**: Medium
**Affected Components**: Frontend (useTestEngine, types.ts), Backend (load_test.py)

## Problem Statement

The Load Test feature was non-functional due to mismatches between frontend and backend:

1. **API Contract Mismatch**: Frontend sends `{duration, channelConfigs[]}` but backend expects `{duration_seconds, ports[], traffic_type}`
2. **Port Name Mismatch**: Frontend uses `ch1` format but backend expects `eth1` format
3. **Metrics Response Mismatch**: Backend returns `ports[]` but frontend expects `channels[]`
4. **Timeline Events**: Full UI exists but backend has no per-event traffic update support (Phase 2)

**Note**: `/emergency-stop` endpoint already exists in `emergency_stop.py` - no implementation needed.

## Implementation Status

### Phase 1: Critical Fixes (COMPLETE)

| Step | Component | Change | File | Status |
|------|-----------|--------|------|--------|
| 1.1 | Frontend | Add `toBackendPort()` helper | `types.ts` | ✅ DONE |
| 1.2 | Frontend | Fix start request payload | `useTestEngine.ts` | ✅ DONE |
| 1.3 | Backend | Add `channels[]` to metrics response | `load_test.py` | ✅ DONE |
| 1.4 | Frontend | Remove unused `applyEventConfigs` | `useTestEngine.ts` | ✅ DONE |
| 1.5 | Backend | `/emergency-stop` endpoint | `emergency_stop.py` | ✅ EXISTS |
| 1.6 | Frontend | Stop handler | `useTestEngine.ts` | ✅ DONE |
| 1.7 | Backend | 5-second interval testing | `load_test.py` | ✅ DONE |

### What Was Implemented

**Frontend (`types.ts`)**:
```typescript
export function toBackendPort(channel: ChannelName | string): string {
  const num = channel.replace(/\D/g, '');
  return `eth${num}`;
}
```

**Frontend (`useTestEngine.ts`)**:
```typescript
const response = await api.post('/load-test/start', {
  duration_seconds: plan.duration,
  ports: ports.length > 0 ? ports : ['eth1'],
  traffic_type: trafficType,
  traffic_pattern: 'constant',
  parallel_streams: 4,
});
```

**Backend (`load_test.py`)**:
- Added `port_to_channel()` helper function
- Added `channels[]` field to metrics response
- Implemented 5-second interval testing with live metrics

## Current API Contract

### Start Test Request

```typescript
POST /load-test/start
{
  "duration_seconds": 300,
  "ports": ["eth1", "eth2"],
  "traffic_type": "tcp" | "udp",
  "traffic_pattern": "constant",
  "parallel_streams": 4,
  "test_method": "continuous"  // NEW in SOW-034: 'continuous' | 'event-chunked'
}
```

**Note**: `test_method` field will be added in SOW-034. Currently defaults to 'continuous'.

### Metrics Response

```json
{
  "session_id": "load_xxx",
  "status": "running",
  "elapsed_seconds": 45.2,
  "total_seconds": 300,
  "test_method": "continuous",
  "channels": [
    {
      "channel": "ch1",
      "throughputMbps": 945,
      "status": "active"
    },
    {
      "channel": "ch2",
      "throughputMbps": 812,
      "status": "active"
    }
  ],
  "aggregate": {
    "throughput_mbps": 1757,
    "theoretical_max_mbps": 2000,
    "efficiency_percent": 87.85
  },
  "ports": [...],
  "metrics": {
    "interval": 5,
    "total_intervals": 60
  }
}
```

## Channel to Port Mapping

| UI Display | Frontend API Format | Backend Port | Namespace |
|------------|---------------------|--------------|-----------|
| CH 1 | ch1 | eth1 | ns-eth1 |
| CH 2 | ch2 | eth2 | ns-eth2 |
| CH 3 | ch3 | eth3 | ns-eth3 |
| CH 4 | ch4 | eth4 | ns-eth4 |

**Mapping Functions:**
- `toApiChannelName("CH 1")` → `"ch1"` (for metrics matching)
- `toBackendPort("CH 1")` → `"eth1"` (for API requests)
- `fromApiChannelName("ch1")` → `"CH 1"` (for display)

## Traffic Type Mapping

| UI Traffic Type | Backend Traffic Type |
|-----------------|---------------------|
| bulk-tcp | tcp |
| bulk-udp | udp |
| video-* | tcp |
| lidar-* | udp |
| rs485-* | tcp |
| off | (skip channel) |

## Phase 2: Enhanced Features (SOW-034)

The following features are deferred to SOW-034:

| Step | Component | Change | File |
|------|-----------|--------|------|
| 2.1 | Backend | Add `test_method` to start request schema | `schemas.py` |
| 2.2 | Backend | Add `test_method` to metrics response | `load_test.py` |
| 2.3 | Backend | Implement event-chunked test method | `load_test.py` |
| 2.4 | Backend | Add `/traffic/update` endpoint | `traffic.py` (new) |
| 2.5 | Backend | Support per-channel traffic types | `schemas.py`, `load_test.py` |
| 2.6 | Frontend | Connect events to `/traffic/update` | `useTestEngine.ts` |

## Acceptance Criteria

### Phase 1 (COMPLETE):

- [x] User can click "RUN PLAN" and test starts without error
- [x] Metrics display shows non-zero values during test
- [x] Timer counts up correctly to duration
- [x] Timeline events appear in log at correct times (visual only)
- [x] "STOP" button stops test and returns to idle state
- [x] Test completes automatically when duration reached

### Verification Steps

1. Start Load Test page
2. Select a profile with events
3. Click "RUN PLAN"
4. Verify: Test state changes to "running"
5. Verify: Metrics update every 500ms with real values
6. Verify: Events log at scheduled times
7. Wait for completion OR click "STOP"
8. Verify: State returns to "idle" or "completed"

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Backend changes break other frontends | Medium | Add `channels[]` alongside `ports[]`, don't remove |
| Traffic type mapping loses granularity | Low | Phase 2 adds per-channel support |
| Events not functional | Accepted | Documented as "visual markers" for Phase 1 |

## Dependencies

- Backend must be restarted after changes
- Kiosk UI must be rebuilt and deployed
- Agent service should be running for actual tests

## Testing

### Manual Test Script

```bash
# 1. Test emergency stop endpoint
curl -X POST http://localhost:3001/api/v1/emergency-stop

# 2. Test start with correct payload
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{"duration_seconds": 60, "ports": ["eth1"], "traffic_type": "tcp"}'

# 3. Test metrics with channels field
curl http://localhost:3001/api/v1/load-test/{session_id}/metrics
# Should return: { ..., "channels": [...], ... }
```

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-10 | Claude | Initial SOW based on gap analysis |
| 1.1 | 2026-01-10 | Claude | Corrected after code review: emergency-stop exists, fixed port mapping chain |
| 2.0 | 2026-01-10 | Claude | Marked Phase 1 as COMPLETE, added test_method field for SOW-034 integration |
