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
│                        │ 2. Collect RX data  │                   │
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
│              Cooldown: Comparing TX/RX... (3s)                  │
└─────────────────────────────────────────────────────────────────┘

Legend:
  ████ = TX (Transmit) - what we sent
  ▓▓▓▓ = RX (Receive) - what Agent received (dashed, slightly offset)
```

### Data Specifications

| Metric | Source | Description |
|--------|--------|-------------|
| TX Throughput | Kiosk Backend | iperf3 client `intervals[].sum.bits_per_second` (per-second) |
| TX Total | Kiosk Backend | iperf3 client `end.sum_sent.bytes` |
| RX Total | Kiosk Backend | iperf3 client `end.sum_received.bytes` (server acknowledged) |
| RX Intervals | Agent | One-shot iperf3 server JSON output (per-second) |
| Packet Loss | Calculated | (TX Bytes - RX Bytes) / TX Bytes × 100% |

### Visual Styling

| Element | Style | Notes |
|---------|-------|-------|
| TX Line | Solid, 2px | Current behavior |
| RX Line | Dashed, 2px | Same color as TX, dashed pattern |
| RX Offset | -2px vertical | Slight offset so lines don't overlap exactly |
| Legend | Bottom of plot | "TX (sent)" / "RX (received)" |
| Mismatch Indicator | Red highlight | If RX < TX by > 1%, highlight the gap |

## Implementation

### Phase 1: Agent One-Shot Server Mode

**Current Problem**: Agent runs iperf3 servers in daemon mode (`-D` flag) which:
- Does NOT capture JSON output
- Does NOT support `--logfile` for metrics (only connection logs)
- Cannot provide per-second interval data

**Solution**: Add one-shot server capability to Agent:

```python
# Agent: services/iperf3_service.py

def start_server_oneshot(self, port: int, duration: int) -> Tuple[bool, asyncio.subprocess.Process]:
    """Start iperf3 server in one-shot mode that captures JSON output.

    Args:
        port: Port to listen on (5201-5210)
        duration: Expected test duration (for timeout)

    Returns:
        (success, process) - process.stdout contains JSON after completion
    """
    cmd = [
        iperf3_path, "-s", "-p", str(port),
        "--one-off",  # Accept one connection then exit
        "-J",         # JSON output to stdout
    ]
    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    return True, process

async def get_server_results(self, process: asyncio.subprocess.Process) -> dict:
    """Wait for one-shot server to complete and return JSON results.

    Returns:
        {
            "intervals": [
                {"start": 0, "end": 1, "throughput_mbps": 944.0, "bytes": 118000000},
                ...
            ],
            "total_bytes": 1180000000,
            "avg_throughput_mbps": 942.0,
            "duration_seconds": 10
        }
    """
    stdout, stderr = await process.communicate()
    json_output = json.loads(stdout.decode())
    return self._parse_server_json(json_output)
```

**API Endpoint**:

```python
# Agent: api/iperf3.py

@router.post("/iperf3/start-oneshot")
async def start_oneshot_server(request: Iperf3OneshotRequest):
    """Start a one-shot iperf3 server that captures metrics.

    Returns server_id to retrieve results later.
    """
    server_id = str(uuid.uuid4())
    success, process = iperf3_service.start_server_oneshot(request.port, request.duration)
    # Store process reference for later retrieval
    oneshot_servers[server_id] = {"port": request.port, "process": process}
    return {"server_id": server_id, "port": request.port}

@router.get("/iperf3/oneshot-results/{server_id}")
async def get_oneshot_results(server_id: str):
    """Get results from completed one-shot server.

    Blocks until server completes (or timeout).
    """
    if server_id not in oneshot_servers:
        raise HTTPException(404, "Server not found")

    server_info = oneshot_servers[server_id]
    results = await iperf3_service.get_server_results(server_info["process"])
    del oneshot_servers[server_id]  # Cleanup
    return results
```

### Phase 2: Backend Integration

```python
# load_test.py - in run_event_chunked_test()

# BEFORE starting iperf3 clients, start one-shot servers on Agent
logger.info(f"Starting one-shot servers on Agent for segment {i}...")
oneshot_server_ids = {}
for port_info in segment_ports:
    if port_info["traffic_type"] in ("bulk-tcp", "bulk-udp"):
        resp = await agent_client.start_oneshot_server(
            port=port_info["iperf3_port"],
            duration=segment_duration + 5  # Buffer for completion
        )
        oneshot_server_ids[port_info["port"]] = resp["server_id"]
        add_log_entry(f"One-shot server started on port {port_info['iperf3_port']}", "debug")

# ... run iperf3 clients (existing code) ...

# AFTER segment traffic completes:
logger.info(f"Segment {i} traffic complete, entering cooldown...")
add_log_entry("Entering cooldown phase...", "info")
session.set_state("cooldown")

# Fetch RX metrics from Agent one-shot servers
rx_metrics = {}
for port_name, server_id in oneshot_server_ids.items():
    try:
        add_log_entry(f"Fetching RX metrics from Agent ({port_name})...", "debug")
        rx_data = await agent_client.get_oneshot_results(server_id, timeout=3.0)
        rx_metrics[port_name] = rx_data

        # Log summary
        avg_rx = rx_data.get("avg_throughput_mbps", 0)
        add_log_entry(f"RX data received: {port_name} avg {avg_rx:.1f} Mbps", "info")

    except asyncio.TimeoutError:
        add_log_entry(f"RX fetch timeout for {port_name}", "warning")
    except Exception as e:
        add_log_entry(f"Failed to fetch RX metrics for {port_name}: {e}", "warning")

# Calculate and log TX/RX comparison
for port_name, rx_data in rx_metrics.items():
    tx_total = session.get_tx_bytes(port_name)
    rx_total = rx_data.get("total_bytes", 0)
    if tx_total > 0:
        loss_pct = (tx_total - rx_total) / tx_total * 100
        if loss_pct > 1.0:
            add_log_entry(f"TX/RX mismatch on {port_name}: {loss_pct:.2f}% loss", "warning")
        else:
            add_log_entry(f"TX/RX match on {port_name}: {loss_pct:.2f}% loss", "info")

# Send RX metrics to frontend via session
session.update_rx_metrics(rx_metrics)
add_log_entry(f"Cooldown: displaying comparison for {COOLDOWN_SECONDS}s", "info")

# Cooldown delay (configurable)
COOLDOWN_SECONDS = 5
await asyncio.sleep(COOLDOWN_SECONDS)

add_log_entry("Cooldown complete, proceeding...", "info")
# Proceed to next segment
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
    {' '}Comparing TX/RX... ({cooldownRemaining}s)
  </div>
)}
```

### RX Interval Time Alignment

RX intervals from iperf3 server start at `t=0` relative to first packet received. To align with TX data:

1. **Backend records segment start time**: `segment_start_time = time.time()` when segment traffic begins
2. **Backend records iperf3 first packet time**: First interval's `start` time from server JSON
3. **Time offset calculation**: `offset = segment_elapsed_at_start` (time since test began)
4. **RX interval transformation**: Each RX interval's `start` and `end` are adjusted by adding `offset`

```python
# Example alignment in backend
segment_elapsed = test_elapsed_seconds  # e.g., 30s into test
rx_metrics = await agent_client.get_oneshot_results(server_id)

# Align RX intervals to test timeline
for interval in rx_metrics["intervals"]:
    interval["start"] += segment_elapsed
    interval["end"] += segment_elapsed
```

This ensures RX data points align temporally with TX data points on the plot.

## Required Log Entries

The following log entries MUST appear during cooldown:

| Phase | Log Entry | Level |
|-------|-----------|-------|
| Start | "Entering cooldown phase..." | info |
| Server Start | "One-shot server started on port {port}" | debug |
| Fetch Start | "Fetching RX metrics from Agent ({port})..." | debug |
| Fetch Success | "RX data received: {port} avg {X} Mbps" | info |
| Fetch Timeout | "RX fetch timeout for {port}" | warning |
| Fetch Error | "Failed to fetch RX metrics for {port}: {error}" | warning |
| Comparison OK | "TX/RX match on {port}: {X}% loss" | info |
| Comparison FAIL | "TX/RX mismatch on {port}: {X}% loss" | warning |
| Display | "Cooldown: displaying comparison for {X}s" | info |
| Complete | "Cooldown complete, proceeding..." | info |

## Acceptance Criteria

1. [ ] Agent has `/iperf3/start-oneshot` endpoint to start one-shot servers
2. [ ] Agent has `/iperf3/oneshot-results/{id}` endpoint to retrieve JSON results
3. [ ] Backend starts one-shot servers BEFORE running iperf3 clients
4. [ ] Backend fetches RX metrics after each segment's traffic stops
5. [ ] Backend sends RX metrics to frontend via session/poll response
6. [ ] Frontend displays RX data as dashed overlay on TX plot
7. [ ] 5-second cooldown between segments to display comparison
8. [ ] Cooldown indicator shown in UI
9. [ ] RX line uses same color as TX but dashed style
10. [ ] If RX < TX by more than `rx_mismatch_threshold` (default 1%), visual indicator of loss
11. [ ] Works with iperf3-based traffic types (bulk-tcp, bulk-udp)
12. [ ] `cooldown` state added to TestState type union
13. [ ] All required log entries appear during cooldown (see table above)

## Traffic Type Support

| Traffic Type | RX Overlay Support | Notes |
|--------------|-------------------|-------|
| bulk-tcp | YES | Full per-second interval overlay |
| bulk-udp | YES | Full per-second interval overlay |
| video-* | NO (Phase 2) | Video validator has `per_second_metrics` - future enhancement |
| lidar-* | NO (Phase 2) | Lidar validator needs time-bucketing - future enhancement |

**Note**: Video and Lidar validators already collect RX metrics:
- **Video**: Has `per_second_metrics` array with `frames_received`, `frame_loss_percent` (SOW-052)
- **Lidar**: Has `packets_received`, `rotations_complete` but NOT per-second time-series

Future SOW can add RX overlay for video/lidar by:
1. Converting video `per_second_metrics` to overlay format
2. Adding time-bucketing to lidar validator

## Edge Cases

1. **Agent unreachable**: Skip one-shot server start, log warning, run TX-only
2. **No RX data**: Show TX only with "RX data unavailable" note
3. **Plot mode change**: If next segment changes plot mode, still show cooldown with current mode
4. **Test stopped during cooldown**:
   - If RX data fetch completed: Display RX overlay, then transition to 'complete'
   - If RX data fetch in progress: Wait for fetch to complete (max 2s timeout), then display what we have
   - If RX data fetch not started: Skip RX overlay, transition to 'complete' immediately
5. **UDP traffic**: RX may be lower than TX (expected packet loss) - do not flag as error unless > 5%
6. **One-shot server timeout**: If server doesn't receive connection within `duration + 10s`, auto-cleanup

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| `cooldown_seconds` | 5 | Duration to display RX overlay |
| `rx_fetch_enabled` | true | Enable/disable RX fetching |
| `rx_mismatch_threshold` | 1% | Threshold to highlight TX/RX mismatch (TCP) |
| `udp_loss_warning_threshold` | 5% | Threshold to warn for UDP loss |
| `oneshot_server_timeout` | duration + 10s | Auto-cleanup timeout for one-shot servers |

## Testing Plan

1. **Basic test**: Run bulk TCP, verify RX matches TX (~99%+)
2. **UDP test**: Run bulk UDP, verify RX shows expected loss
3. **Multi-channel**: Run 2+ channels, verify each channel's RX shown
4. **Network issue**: Introduce packet loss, verify RX < TX highlighted
5. **Agent failure**: Disconnect Agent during cooldown, verify graceful handling
6. **Log verification**: Verify all required log entries appear
7. **One-shot cleanup**: Verify orphaned one-shot servers are cleaned up

## Files to Modify

| Component | File | Changes |
|-----------|------|---------|
| Agent | `api/iperf3.py` | Add `/iperf3/start-oneshot`, `/iperf3/oneshot-results/{id}` |
| Agent | `services/iperf3_service.py` | Add `start_server_oneshot()`, `get_server_results()` |
| Backend | `api/load_test.py` | Add one-shot server management, cooldown logic |
| Backend | `services/agent_client.py` | Add `start_oneshot_server()`, `get_oneshot_results()` |
| Frontend | `types/shared.ts` | Add 'cooldown' to TestState |
| Frontend | `useTestEngine.ts` | Handle RX metrics, cooldown state |
| Frontend | `ThroughputPlot.tsx` | Render RX overlay |

## Estimated Effort

| Phase | Effort |
|-------|--------|
| Agent One-Shot Mode | 4-5 hours |
| Backend Integration | 3-4 hours |
| Frontend Overlay | 3-4 hours |
| Testing | 2 hours |
| **Total** | **12-15 hours** |

## Future Enhancements (Phase 2)

### Video RX Overlay

The video validator already collects per-second metrics (SOW-052):
```python
per_second_metrics = [
    {'elapsed_seconds': 0, 'frames_received': 30, 'frame_loss_percent': 0.0},
    {'elapsed_seconds': 1, 'frames_received': 29, 'frame_loss_percent': 3.3},
    ...
]
```

Future work could:
1. Convert `frames_received` to estimated bitrate (frames × avg_frame_size)
2. Pass to frontend during cooldown
3. Overlay on quality plot

### Lidar RX Overlay

The lidar validator currently tracks rotation-level data but not time-bucketed. Future work could:
1. Add time-bucketing to lidar validator (aggregate packets into 1-second buckets)
2. Calculate throughput per second (packets × packet_size / 1s)
3. Pass to frontend during cooldown

## Related SOWs

- SOW-036: Event-Chunked Implementation
- SOW-052: Video Validator Per-Second Metrics
- SOW-054: Event Markers in Plot
- SOW-035: Adaptive Plot Visualization
