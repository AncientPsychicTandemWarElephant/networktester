# SOW-055: RX Data Overlay with Segment Cooldown

## Overview

**Status**: PROPOSED
**Priority**: MEDIUM
**Estimated Complexity**: Medium
**Affected Components**: Agent API, Kiosk Backend, Frontend (ThroughputPlot, useTestEngine)
**Dependencies**: SOW-036 (Event-Chunked Implementation)

## Problem Statement

Currently, the throughput plot only shows TX (transmit) data from the kiosk-backend's perspective (iperf3 client sending to Agent). There's no visibility into what the Agent actually received. This makes it difficult to:

1. Verify data integrity (was everything received?)
2. Identify packet loss or network issues
3. Compare send vs receive throughput

## User Story

As a network tester operator, I want to see RX (receive) data overlaid on the TX plot at the end of each segment, so I can verify data integrity and identify any discrepancies between what was sent and what was received.

## Proposed Solution

### Segment Cooldown Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                        SEGMENT TIMELINE                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────┐  ┌─────────────┐  ┌────────────────┐  │
│  │   TRAFFIC RUNNING    │  │  COOLDOWN   │  │  NEXT SEGMENT  │  │
│  │   (TX data plotted)  │──▶│  (5 sec)    │──▶│  (or complete) │  │
│  │                      │  │             │  │                │  │
│  └──────────────────────┘  └─────────────┘  └────────────────┘  │
│                                   │                              │
│                                   ▼                              │
│                        ┌─────────────────────┐                   │
│                        │ 1. Stop traffic     │                   │
│                        │ 2. Fetch RX from    │                   │
│                        │    Agent            │                   │
│                        │ 3. Overlay RX on    │                   │
│                        │    plot             │                   │
│                        │ 4. Display 3-5 sec  │                   │
│                        │ 5. Proceed to next  │                   │
│                        └─────────────────────┘                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Visual Design

```
┌─────────────────────────────────────────────────────────────────┐
│ Throughput (Mbps)          SEGMENT COMPLETE - Comparing TX/RX   │
│ 1000 ┤────────────────────────────────────────────────────────  │
│      │    ████████████████████████████████  ← TX (solid)        │
│  800 ┤    ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓    ← RX (dashed)      │
│      │                                                          │
│  600 ┤                                                          │
│      │                                                          │
│  400 ┤                                                          │
│      │                                                          │
│  200 ┤                                                          │
│      │                                                          │
│    0 ┼──────────────────────────────────────────────────► Time  │
│       ════════════════════════════════════                      │
│              Cooldown: Fetching RX data... (3s)                 │
└─────────────────────────────────────────────────────────────────┘

Legend:
  ████ = TX (Transmit) - what we sent
  ▓▓▓▓ = RX (Receive) - what Agent received (dashed, slightly offset)
```

### Data Specifications

| Metric | Source | Description |
|--------|--------|-------------|
| TX Throughput | Kiosk Backend | iperf3 client send rate (already plotted) |
| RX Throughput | Agent | iperf3 server receive rate (new) |
| TX Bytes | Kiosk Backend | Total bytes sent |
| RX Bytes | Agent | Total bytes received |
| Packet Loss | Calculated | (TX Bytes - RX Bytes) / TX Bytes × 100% |

### Visual Styling

| Element | Style | Notes |
|---------|-------|-------|
| TX Line | Solid, 2px | Current behavior |
| RX Line | Dashed, 2px | Same color as TX, dashed pattern |
| RX Offset | -2px vertical | Slight offset so lines don't overlap exactly |
| Legend | Bottom of plot | "TX (sent)" / "RX (received)" |
| Mismatch Indicator | Red highlight | If RX < TX by > 1%, highlight the gap |

### RX Interval Time Alignment

RX intervals from iperf3 server start at `t=0` relative to first packet received. To align with TX data:

1. **Backend records segment start time**: `segment_start_time = time.time()` when segment traffic begins
2. **Backend records iperf3 first packet time**: First interval's `start` time from server JSON
3. **Time offset calculation**: `offset = segment_start_time + (first_packet_delay)`
4. **RX interval transformation**: Each RX interval's `start` and `end` are adjusted by adding `offset`

```python
# Example alignment in backend
segment_start = time.time()
# ... run traffic ...
rx_metrics = await agent_client.get_server_metrics(port)
# Align RX intervals to segment timeline
for interval in rx_metrics["intervals"]:
    interval["start"] += segment_start
    interval["end"] += segment_start
```

This ensures RX data points align temporally with TX data points on the plot.

## Implementation

### Phase 1: Agent API Endpoint

Add endpoint to fetch iperf3 server-side metrics:

```python
# Agent: /api/v1/iperf3/server-metrics
@router.get("/iperf3/server-metrics/{port}")
async def get_server_metrics(port: int):
    """Get receive metrics from iperf3 server.

    Returns:
        {
            "port": 5201,
            "intervals": [
                {"start": 0, "end": 1, "bytes": 118000000, "throughput_mbps": 944.0},
                {"start": 1, "end": 2, "bytes": 117500000, "throughput_mbps": 940.0},
                ...
            ],
            "total_bytes": 1180000000,
            "avg_throughput_mbps": 942.0,
            "duration_seconds": 10
        }
    """
```

**Implementation Strategy**: The Agent's iperf3_service already runs iperf3 servers with `--json` output. During test execution:

1. **Server starts with**: `iperf3 -s -p {port} --json --logfile /tmp/iperf3_server_{port}.json`
2. **After test completes**: Parse the JSON logfile to extract interval data
3. **Data structure**: iperf3 JSON output contains `intervals[].sum.bytes` and `intervals[].sum.bits_per_second`
4. **Cleanup**: Delete logfile after metrics are fetched

If `--logfile` proves unreliable, fallback is to:
- Run iperf3 server in foreground with output capture
- Parse stdout JSON after test completes

### Phase 2: Backend Cooldown Integration

```python
# load_test.py - in run_event_chunked_test()

# After segment traffic completes:
logger.info(f"Segment {i} traffic complete, entering cooldown...")

# 1. Stop iperf3 traffic
await agent_client.stop_all_iperf3_servers()

# 2. Fetch RX metrics from Agent
rx_metrics = {}
for port_info in active_ports:
    port = port_info["iperf3_port"]
    try:
        rx_data = await agent_client.get_server_metrics(port)
        rx_metrics[port_info["port"]] = rx_data
    except Exception as e:
        logger.warning(f"Failed to fetch RX metrics for port {port}: {e}")

# 3. Send RX metrics to frontend via session
session.update_rx_metrics(rx_metrics)

# 4. Cooldown delay (configurable)
COOLDOWN_SECONDS = 5
await asyncio.sleep(COOLDOWN_SECONDS)

# 5. Proceed to next segment
```

### Phase 3: Frontend State and Types

```typescript
// types/shared.ts - add 'cooldown' to TestState
type TestState = 'idle' | 'running' | 'cooldown' | 'complete' | 'error';
//                                    ^^^^^^^^^ NEW

// useTestEngine.ts - handle cooldown state
// Set testState to 'cooldown' when backend reports cooldown phase
// Set testState back to 'running' when next segment starts
```

### Phase 4: Frontend RX Metrics Handling

```typescript
// useTestEngine.ts - handle RX metrics
interface RxMetrics {
  port: string;
  intervals: Array<{
    start: number;
    end: number;
    throughput_mbps: number;
  }>;
  total_bytes: number;
  avg_throughput_mbps: number;
}

// In poll response handling:
if (data.rx_metrics) {
  setRxData(data.rx_metrics);
  setShowRxOverlay(true);
}

// ThroughputPlot.tsx - render RX overlay
{showRxOverlay && rxData && (
  <g className="rx-overlay">
    {/* Render dashed lines for each channel's RX data */}
    {Object.entries(rxData).map(([port, metrics]) => (
      <path
        key={`rx-${port}`}
        d={generateLinePath(metrics.intervals, xScale, yScale)}
        stroke={getChannelColor(port)}
        strokeWidth={2}
        strokeDasharray="6,3"
        fill="none"
        opacity={0.8}
      />
    ))}
  </g>
)}
```

### Phase 5: Cooldown UI Indicator

```typescript
// Show cooldown status in UI
{testState === 'cooldown' && (
  <div className="absolute bottom-4 left-1/2 transform -translate-x-1/2
                  bg-blue-900/80 px-4 py-2 rounded-lg text-sm">
    <span className="animate-pulse">⏳</span>
    {' '}Fetching RX data... ({cooldownRemaining}s)
  </div>
)}
```

## Acceptance Criteria

1. [ ] Agent has endpoint to return iperf3 server-side interval metrics
2. [ ] Backend fetches RX metrics after each segment's traffic stops
3. [ ] Backend sends RX metrics to frontend via session/poll response
4. [ ] Frontend displays RX data as dashed overlay on TX plot
5. [ ] 5-second cooldown between segments to display comparison
6. [ ] Cooldown indicator shown in UI
7. [ ] RX line uses same color as TX but dashed style
8. [ ] If RX < TX by more than `rx_mismatch_threshold` (default 1%), visual indicator of loss
9. [ ] Works with iperf3-based traffic types (bulk-tcp, bulk-udp)
10. [ ] `cooldown` state added to TestState type union
11. [ ] Video/Lidar traffic types skip RX overlay (use their own validators)

## Edge Cases

1. **Agent unreachable**: Skip RX fetch, log warning, continue to next segment
2. **No RX data**: Show TX only with "RX data unavailable" note
3. **Plot mode change**: If next segment changes plot mode, still show cooldown with current mode
4. **Test stopped during cooldown**:
   - If RX data fetch completed: Display RX overlay, then transition to 'complete'
   - If RX data fetch in progress: Wait for fetch to complete (max 2s timeout), then display what we have
   - If RX data fetch not started: Skip RX overlay, transition to 'complete' immediately
5. **UDP traffic**: RX may be lower than TX (expected packet loss) - do not flag as error unless > 5%

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `cooldown_seconds` | 5 | Duration to display RX overlay |
| `rx_fetch_enabled` | true | Enable/disable RX fetching |
| `rx_mismatch_threshold` | 1% | Threshold to highlight TX/RX mismatch |

## Testing Plan

1. **Basic test**: Run bulk TCP, verify RX matches TX (~99%+)
2. **UDP test**: Run bulk UDP, verify RX shows expected loss
3. **Multi-channel**: Run 2+ channels, verify each channel's RX shown
4. **Network issue**: Introduce packet loss, verify RX < TX highlighted
5. **Agent failure**: Disconnect Agent during cooldown, verify graceful handling

## Files to Modify

| Component | File | Changes |
|-----------|------|---------|
| Agent | `api/iperf3.py` | Add `/iperf3/server-metrics/{port}` endpoint |
| Agent | `services/iperf3_service.py` | Store interval data during test |
| Backend | `api/load_test.py` | Add cooldown logic, RX fetch |
| Backend | `services/agent_client.py` | Add `get_server_metrics()` method |
| Frontend | `useTestEngine.ts` | Handle RX metrics, cooldown state |
| Frontend | `ThroughputPlot.tsx` | Render RX overlay |

## Estimated Effort

| Phase | Effort |
|-------|--------|
| Agent API | 3-4 hours |
| Backend Integration | 2-3 hours |
| Frontend Overlay | 3-4 hours |
| Testing | 2 hours |
| **Total** | **10-13 hours** |

## Open Questions

1. ~~**iperf3 server metrics**: Does iperf3 server mode provide per-second interval data?~~ **RESOLVED**: Use `--json --logfile` flag on server, parse JSON after test completes.
2. **UDP validation**: For UDP, should we use separate validation (packet counting) rather than iperf3? **Answer**: Use iperf3 for now; UDP packet loss > 5% triggers warning (not error).
3. ~~**Video/Lidar**: These use custom validators, not iperf3. How do we get RX metrics for them?~~ **RESOLVED**: Out of scope - video/lidar traffic types skip RX overlay, rely on their own validation.

## Related SOWs

- SOW-036: Event-Chunked Implementation
- SOW-054: Event Markers in Plot
- SOW-035: Adaptive Plot Visualization
