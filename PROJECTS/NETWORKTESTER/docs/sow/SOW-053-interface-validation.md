# SOW-053: Interface Validation Before Traffic Tests

## Overview

**Status**: IMPLEMENTED
**Priority**: HIGH
**Affected Components**: Backend (load_test.py), Frontend (TestPageLayout.tsx, ChannelStatusTable.tsx, types)

## Problem Statement

When running load tests with multiple channels configured, disconnected interfaces were showing fake throughput data (~950 Mbps) because:
1. iperf3 binds to a specific IP but Linux routes traffic through default gateway
2. All channels appeared to have similar high throughput even when physically disconnected
3. The plot showed activity for all channels, making it impossible to distinguish connected vs disconnected

## Requirements

### REQ-1: Backend Interface Validation

Before running any traffic test (iperf3, video, RS485, lidar), validate the interface is UP.

**Location**: `packages/kiosk-backend/src/api/load_test.py`

```python
# In run_port_test() - event-chunked method
interface_manager = get_interface_manager()
if not interface_manager.is_port_up(port):
    return {
        "port": port,
        "channel": port.replace("port", "CH "),
        "throughput_mbps": 0,
        "status": "disconnected",
        "error": f"Interface {interface_name} is not connected",
    }
```

### REQ-2: Continuous Method Validation

Same validation in the continuous test method's `run_port_interval()`.

**Location**: `packages/kiosk-backend/src/api/load_test.py`

```python
# In run_port_interval()
if not interface_manager.is_port_up(port):
    return {"port": port, "throughput_mbps": 0, "status": "disconnected"}
```

### REQ-3: Frontend Type Updates

Add 'disconnected' to all status type unions.

**Files**:
- `packages/kiosk-ui/src/components/LoadTest/types.ts` - ChannelMetrics.status
- `packages/kiosk-ui/src/components/TestPage/types.ts` - ChannelMetrics.status, UnifiedChannelResult.status
- `packages/kiosk-ui/src/types/plotMetrics.ts` - ChannelMetricsSnapshot.status

### REQ-4: Plot Filtering

Filter out disconnected channels from plot data.

**Location**: `packages/kiosk-ui/src/components/TestPage/TestPageLayout.tsx`

```typescript
const excludedStatuses = ['failed', 'pending', 'idle', 'off', 'error', 'disconnected'];
const snapshots = channelMetrics
  .filter(m => m.throughputMbps > 0 && !excludedStatuses.includes(m.status || ''))
```

### REQ-5: Channel Table Display

Show "N/C" (Not Connected) for disconnected channels with orange styling.

**Location**: `packages/kiosk-ui/src/components/LoadTest/ChannelStatusTable.tsx`

- Status color: `text-orange-400` for disconnected
- Row background: `bg-orange-500/10` for disconnected
- ACTUAL column: Show "N/C" instead of throughput value

## Acceptance Criteria

- [ ] Backend checks interface status before running traffic tests
- [ ] Disconnected interfaces return status "disconnected" with 0 throughput
- [ ] Frontend TypeScript types include 'disconnected' status
- [ ] Plot does not show data points for disconnected channels
- [ ] Channel table shows "N/C" in orange for disconnected channels
- [ ] Only connected channels appear on the plot

## Files Modified

| File | Changes |
|------|---------|
| `packages/kiosk-backend/src/api/load_test.py` | Added interface validation in run_port_test() and run_port_interval() |
| `packages/kiosk-ui/src/components/LoadTest/types.ts` | Added 'disconnected' to ChannelMetrics.status |
| `packages/kiosk-ui/src/components/TestPage/types.ts` | Added 'disconnected' to ChannelMetrics.status and UnifiedChannelResult.status |
| `packages/kiosk-ui/src/types/plotMetrics.ts` | Added 'disconnected' to ChannelMetricsSnapshot.status |
| `packages/kiosk-ui/src/components/TestPage/TestPageLayout.tsx` | Added 'disconnected' to excludedStatuses filter |
| `packages/kiosk-ui/src/components/LoadTest/ChannelStatusTable.tsx` | Added disconnected status display with orange styling |
