# SOW-036: Event-Chunked Test Method Implementation

## Overview

**Status**: NOT STARTED
**Priority**: HIGH
**Estimated Complexity**: Medium
**Affected Components**: Backend (load_test.py), Frontend (useTestEngine.ts)
**Dependencies**: SOW-034 Phase 1 (COMPLETE)

## Problem Statement

SOW-034 Phase 1 added the `test_method` field to the API, but the actual event-chunked behavior was never implemented. Currently:

1. Both `continuous` and `event-chunked` methods execute identical code paths
2. The `events` array is stored in config but never processed
3. No segment-based execution occurs
4. No per-segment metrics collection

### Evidence

**Current Implementation** (`load_test.py` lines 70-193):
```python
# Line 70-71: Always uses 5-second intervals regardless of test_method
INTERVAL_SECONDS = 5
num_intervals = max(1, total_duration // INTERVAL_SECONDS)

# Line 91: Same loop for all test methods
for interval in range(num_intervals):
    # ... runs 5-second tests regardless of events
```

**Test Confirmation** (2026-01-11):
```bash
# Started event-chunked test with events at 0s and 5s
POST /load-test/start {
  "test_method": "event-chunked",
  "events": [
    {"time": 0, "name": "Start", "channelConfigs": [...]},
    {"time": 5, "name": "Switch to UDP", "channelConfigs": [...]}
  ]
}

# Result: Events stored but ignored, same 5-second interval execution
```

## Requirements

### REQ-1: Event-Chunked Execution Logic

Implement `run_event_chunked_test()` that:

1. **Parses events into segments**: Convert timeline events into test segments
2. **Runs full test per segment**: Execute complete iperf3 test for each segment duration
3. **Applies channel configs per segment**: Use the channelConfigs from each event
4. **Reports segment-based metrics**: Return results per segment, not per interval

#### Segment Definition

```
Events:         [0s: Start]  [60s: Add Load]  [120s: Remove Load]  [180s: END]
                     |              |                |                  |
Segments:       |--Segment 0--|--Segment 1-----|---Segment 2-----|
                   (60 sec)       (60 sec)          (60 sec)
```

### REQ-2: Segment State Machine

Each segment progresses through states:

| State | Description |
|-------|-------------|
| `pending` | Segment not yet started |
| `testing` | iperf3 test running for this segment |
| `populated` | Metrics collected, segment complete |
| `failed` | Segment test failed |
| `skipped` | Segment skipped (early stop) |

### REQ-3: Channel Config Application

Each event can specify different traffic types per channel:

```json
{
  "time": 60,
  "name": "Add Video Stream",
  "channelConfigs": [
    {"channel": "CH 1", "trafficType": "bulk-tcp"},
    {"channel": "CH 2", "trafficType": "video-4k30"}
  ]
}
```

The backend must:
1. Parse `channelConfigs` from each event
2. Map frontend channel names to backend ports
3. Use appropriate iperf3 parameters for each traffic type
4. Support different traffic types on different ports simultaneously

### REQ-4: Metrics Response Structure

**Event-Chunked Response Format:**

```json
{
  "session_id": "load_xxx",
  "status": "running",
  "test_method": "event-chunked",
  "elapsed_seconds": 75.0,
  "total_seconds": 180,
  "current_segment": {
    "index": 1,
    "event_name": "Add Load",
    "start_time": 60,
    "end_time": 120,
    "state": "testing",
    "progress_percent": 25.0
  },
  "segments": [
    {
      "index": 0,
      "event_name": "Baseline",
      "start_time": 0,
      "end_time": 60,
      "state": "populated",
      "channels": [
        {
          "channel": "port1",
          "trafficType": "bulk-tcp",
          "throughputMbps": 940.5,
          "status": "healthy"
        }
      ],
      "aggregate": {
        "throughput_mbps": 940.5,
        "theoretical_max_mbps": 1000,
        "efficiency_percent": 94.05
      }
    },
    {
      "index": 1,
      "event_name": "Add Load",
      "start_time": 60,
      "end_time": 120,
      "state": "testing",
      "channels": null
    }
  ]
}
```

### REQ-5: Traffic Type Mapping

Map frontend traffic types to iperf3 parameters:

| Traffic Type | Protocol | Bandwidth | Streams | Notes |
|--------------|----------|-----------|---------|-------|
| `off` | - | - | - | Skip channel |
| `bulk-tcp` | TCP | max | 4 | Default TCP bulk transfer |
| `bulk-udp` | UDP | 1G | 1 | Default UDP bulk transfer |
| `video-hd` | UDP | 25M | 1 | HD video simulation |
| `video-4k30` | UDP | 50M | 1 | 4K@30fps simulation |
| `video-4k60` | UDP | 100M | 1 | 4K@60fps simulation |
| `lidar-vlp16` | UDP | 100M | 1 | Velodyne VLP-16 simulation |
| `lidar-os1` | UDP | 200M | 1 | Ouster OS1 simulation |

### REQ-6: Graceful Degradation

If event-chunked test encounters errors:

1. **Segment Failure**: Mark segment as `failed`, continue to next segment
2. **Agent Disconnect**: Attempt reconnect, fail segment if unsuccessful
3. **iperf3 Error**: Log error, mark segment as `failed`
4. **Early Stop**: Mark remaining segments as `skipped`, return partial results

## Implementation

### 6.1 Backend Changes

**File: `packages/kiosk-backend/src/api/load_test.py`**

```python
# Add after existing imports
from ..services.traffic_profiles import TRAFFIC_PROFILES
from ..services.agent_client import AgentClientError

# Add new function after run_load_test()
async def run_event_chunked_test(session_id: str) -> None:
    """Run event-chunked test with segment-based execution.

    Args:
        session_id: Test session ID
    """
    session_manager = get_session_manager()
    agent_client = get_agent_client()
    iperf3_runner = get_iperf3_runner()
    interface_manager = get_interface_manager()
    config_service = get_config_service()

    session = session_manager.get_session(session_id)
    if not session:
        return

    config = session.config
    total_duration = config.get("duration_seconds", 120)
    events = config.get("events", [])
    channel_configs = config.get("channel_configs", [])
    ports = config.get("ports", [])

    # Build segments from events
    segments = build_segments(events, total_duration, channel_configs)

    # Initialize results structure
    session.results = {
        "segments": [
            {
                "index": i,
                "event_name": seg["event_name"],
                "start_time": seg["start_time"],
                "end_time": seg["end_time"],
                "state": "pending",
                "channels": None,
                "aggregate": None,
            }
            for i, seg in enumerate(segments)
        ],
        "current_segment": None,
    }

    try:
        for i, segment in enumerate(segments):
            # Check if stopped
            current = session_manager.get_session(session_id)
            if not current or current.status != "running":
                # Mark remaining as skipped
                for j in range(i, len(segments)):
                    session.results["segments"][j]["state"] = "skipped"
                break

            segment_duration = segment["end_time"] - segment["start_time"]
            if segment_duration <= 0:
                continue

            # Update current segment
            session.results["current_segment"] = {
                "index": i,
                "event_name": segment["event_name"],
                "start_time": segment["start_time"],
                "end_time": segment["end_time"],
                "state": "testing",
                "progress_percent": 0,
            }
            session.results["segments"][i]["state"] = "testing"

            # Get channel configs for this segment
            seg_channels = segment.get("channel_configs", channel_configs)

            # Start iperf3 servers on Agent
            active_ports = []
            for j, port in enumerate(ports):
                port_config = interface_manager.get_port_config(port)
                if not port_config:
                    continue

                # Find traffic type for this channel
                traffic_type = "bulk-tcp"  # default
                for cc in seg_channels:
                    if channel_to_port(cc.get("channel", "")) == port:
                        traffic_type = cc.get("trafficType", "bulk-tcp")
                        break

                if traffic_type == "off":
                    continue

                iperf3_port = 5201 + j
                try:
                    await agent_client.start_iperf3_server(iperf3_port)
                    active_ports.append({
                        "port": port,
                        "iperf3_port": iperf3_port,
                        "traffic_type": traffic_type,
                        "port_config": port_config,
                    })
                except AgentClientError as e:
                    logger.error(f"Failed to start server for {port}: {e}")

            await asyncio.sleep(0.3)  # Server startup delay

            # Run tests for all active ports
            port_results = await run_segment_tests(
                active_ports,
                segment_duration,
                config_service.get_agent_ip(),
                iperf3_runner,
            )

            # Stop servers
            await agent_client.stop_all_iperf3_servers()

            # Calculate aggregate
            total_throughput = sum(r.get("throughputMbps", 0) for r in port_results)
            theoretical_max = len(active_ports) * 1000
            efficiency = (total_throughput / theoretical_max * 100) if theoretical_max > 0 else 0

            # Store segment results
            session.results["segments"][i] = {
                "index": i,
                "event_name": segment["event_name"],
                "start_time": segment["start_time"],
                "end_time": segment["end_time"],
                "state": "populated",
                "channels": port_results,
                "aggregate": {
                    "throughput_mbps": round(total_throughput, 2),
                    "theoretical_max_mbps": theoretical_max,
                    "efficiency_percent": round(efficiency, 2),
                },
            }

            logger.info(f"Segment {i} complete: {total_throughput:.1f} Mbps")

        # Mark session complete
        final_results = calculate_final_results(session.results["segments"])
        session_manager.complete_session(final_results)

    except Exception as e:
        logger.exception(f"Event-chunked test failed: {e}")
        session_manager.fail_session(str(e))


def build_segments(events: list, total_duration: int, default_configs: list) -> list:
    """Build test segments from timeline events.

    Args:
        events: Timeline events with time, name, channelConfigs
        total_duration: Total test duration in seconds
        default_configs: Default channel configurations

    Returns:
        List of segment definitions
    """
    if not events:
        # No events = single segment for entire duration
        return [{
            "event_name": "Full Test",
            "start_time": 0,
            "end_time": total_duration,
            "channel_configs": default_configs,
        }]

    # Sort events by time
    sorted_events = sorted(events, key=lambda e: e.get("time", 0))

    segments = []
    for i, event in enumerate(sorted_events):
        start_time = event.get("time", 0)

        # End time is next event's start or total duration
        if i + 1 < len(sorted_events):
            end_time = sorted_events[i + 1].get("time", total_duration)
        else:
            end_time = total_duration

        segments.append({
            "event_name": event.get("name", f"Event {i}"),
            "start_time": start_time,
            "end_time": end_time,
            "channel_configs": event.get("channelConfigs", default_configs),
        })

    return segments


async def run_segment_tests(
    active_ports: list,
    duration: int,
    agent_ip: str,
    iperf3_runner,
) -> list:
    """Run iperf3 tests for all ports in a segment.

    Args:
        active_ports: List of port configs with traffic types
        duration: Test duration in seconds
        agent_ip: Agent IP address
        iperf3_runner: iperf3 runner service

    Returns:
        List of port results
    """
    async def run_port_test(port_info: dict) -> dict:
        port = port_info["port"]
        iperf3_port = port_info["iperf3_port"]
        traffic_type = port_info["traffic_type"]
        port_config = port_info["port_config"]

        profile = TRAFFIC_PROFILES.get(traffic_type, TRAFFIC_PROFILES["bulk-tcp"])

        try:
            if profile["protocol"] == "udp":
                result = await iperf3_runner.run_udp_test(
                    server_ip=agent_ip,
                    port=iperf3_port,
                    duration=duration,
                    bandwidth=profile.get("bandwidth", "1G"),
                    namespace=port_config.get("namespace"),
                    bind_ip=port_config.get("ip"),
                )
            else:
                result = await iperf3_runner.run_tcp_test(
                    server_ip=agent_ip,
                    port=iperf3_port,
                    duration=duration,
                    parallel=profile.get("streams", 4),
                    namespace=port_config.get("namespace"),
                    bind_ip=port_config.get("ip"),
                )

            throughput = result.get("throughput_mbps", 0)
            status = "healthy" if throughput > 800 else "degraded" if throughput > 400 else "failed"

            return {
                "port": port,
                "trafficType": traffic_type,
                "throughputMbps": round(throughput, 2),
                "status": status,
            }

        except Exception as e:
            logger.error(f"Segment test failed for {port}: {e}")
            return {
                "port": port,
                "trafficType": traffic_type,
                "throughputMbps": 0,
                "status": "failed",
            }

    tasks = [run_port_test(p) for p in active_ports]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    return [r for r in results if isinstance(r, dict)]


def channel_to_port(channel: str) -> str:
    """Convert frontend channel name to backend port name.

    Args:
        channel: Frontend channel (e.g., "CH 1", "ch1")

    Returns:
        Backend port name (e.g., "port1")
    """
    # Handle various formats: "CH 1", "ch1", "CH1"
    channel_lower = channel.lower().replace(" ", "")
    if channel_lower.startswith("ch"):
        num = channel_lower[2:]
        return f"port{num}"
    return channel


def calculate_final_results(segments: list) -> dict:
    """Calculate final aggregate results from all segments.

    Args:
        segments: List of completed segment results

    Returns:
        Final results dict
    """
    populated = [s for s in segments if s.get("state") == "populated"]

    if not populated:
        return {"segments": segments, "aggregate": {}}

    total_throughput = sum(
        s.get("aggregate", {}).get("throughput_mbps", 0)
        for s in populated
    )
    avg_throughput = total_throughput / len(populated)

    return {
        "segments": segments,
        "aggregate": {
            "avg_throughput_mbps": round(avg_throughput, 2),
            "segments_completed": len(populated),
            "segments_total": len(segments),
        },
    }
```

**Modify `start_load_test()` to route to correct method:**

```python
@router.post("/load-test/start", status_code=201)
async def start_load_test(request: Request, body: LoadTestStartRequest):
    # ... existing validation code ...

    # Start the test in background - route based on test_method
    async def run_test():
        if body.test_method == TestMethod.EVENT_CHUNKED:
            await run_event_chunked_test(session.session_id)
        else:
            await run_load_test(session.session_id)  # existing continuous

    session_manager.start_session(run_test)

    return {
        "session_id": session.session_id,
        "status": "started",
        "config": session.config,
    }
```

**Modify `get_load_test_metrics()` to handle both formats:**

```python
@router.get("/load-test/{session_id}/metrics")
async def get_load_test_metrics(request: Request, session_id: str):
    # ... existing session lookup ...

    results = session.results
    test_method = session.config.get("test_method", "continuous")

    if test_method == "event-chunked":
        # Event-chunked response format
        return {
            "session_id": session.session_id,
            "status": session.status,
            "test_method": "event-chunked",
            "elapsed_seconds": round(session.elapsed_seconds, 2),
            "total_seconds": session.config.get("duration_seconds", 120),
            "current_segment": results.get("current_segment"),
            "segments": results.get("segments", []),
        }
    else:
        # Existing continuous response format
        # ... existing code ...
```

### 6.2 Traffic Profiles Configuration

**New File: `packages/kiosk-backend/src/services/traffic_profiles.py`**

```python
"""Traffic profile configurations for different test types."""

TRAFFIC_PROFILES = {
    "off": {
        "protocol": None,
        "bandwidth": None,
        "streams": 0,
    },
    "bulk-tcp": {
        "protocol": "tcp",
        "bandwidth": "0",  # max
        "streams": 4,
    },
    "bulk-udp": {
        "protocol": "udp",
        "bandwidth": "1G",
        "streams": 1,
    },
    "video-hd": {
        "protocol": "udp",
        "bandwidth": "25M",
        "streams": 1,
    },
    "video-4k30": {
        "protocol": "udp",
        "bandwidth": "50M",
        "streams": 1,
    },
    "video-4k60": {
        "protocol": "udp",
        "bandwidth": "100M",
        "streams": 1,
    },
    "lidar-vlp16": {
        "protocol": "udp",
        "bandwidth": "100M",
        "streams": 1,
    },
    "lidar-os1": {
        "protocol": "udp",
        "bandwidth": "200M",
        "streams": 1,
    },
}
```

## Test Plan

### Test Environment

- **Controller**: Raspberry Pi 4 (NickPi) @ 10.42.0.50
- **Agent**: Raspberry Pi @ 10.42.0.51
- **Interface**: eth2 (TP-Link USB-ETH) as tether
- **Backend API**: http://localhost:3001/api/v1

### Test Cases

#### TC-1: Basic Event-Chunked Execution

**Objective**: Verify event-chunked method runs segments sequentially

**Setup**:
```bash
# Start test with 3 events
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "traffic_type": "tcp",
    "duration_seconds": 30,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Baseline", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 10, "name": "Mid Test", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 20, "name": "Final", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }'
```

**Expected Results**:
- [ ] Session starts with status "started"
- [ ] 3 segments created (0-10s, 10-20s, 20-30s)
- [ ] Each segment executes sequentially
- [ ] Final response shows 3 populated segments

**Validation**:
```bash
# Poll metrics until complete
SESSION_ID="<session_id_from_start>"
curl http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | python3 -m json.tool
```

**Pass Criteria**:
```json
{
  "test_method": "event-chunked",
  "status": "completed",
  "segments": [
    {"index": 0, "state": "populated", "channels": [{"throughputMbps": ">0"}]},
    {"index": 1, "state": "populated", "channels": [{"throughputMbps": ">0"}]},
    {"index": 2, "state": "populated", "channels": [{"throughputMbps": ">0"}]}
  ]
}
```

---

#### TC-2: Traffic Type Switching

**Objective**: Verify different traffic types applied per segment

**Setup**:
```bash
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 20,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "TCP Phase", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 10, "name": "UDP Phase", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp"}]}
    ]
  }'
```

**Expected Results**:
- [ ] Segment 0 runs TCP test (uses TCP iperf3)
- [ ] Segment 1 runs UDP test (uses UDP iperf3)
- [ ] Both segments show throughput > 0

**Pass Criteria**:
```json
{
  "segments": [
    {"event_name": "TCP Phase", "channels": [{"trafficType": "bulk-tcp", "throughputMbps": ">800"}]},
    {"event_name": "UDP Phase", "channels": [{"trafficType": "bulk-udp", "throughputMbps": ">800"}]}
  ]
}
```

---

#### TC-3: Progress Tracking

**Objective**: Verify current_segment updates during execution

**Setup**:
```bash
# Start long test
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 60,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Phase 1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 30, "name": "Phase 2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }'

# Poll every 5 seconds during test
for i in {1..12}; do
  sleep 5
  echo "=== t=$((i*5))s ==="
  curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | \
    python3 -c "import sys,json; d=json.load(sys.stdin); print(f'Segment: {d.get(\"current_segment\", {}).get(\"index\", \"?\")} State: {d.get(\"current_segment\", {}).get(\"state\", \"?\")}')"
done
```

**Expected Results**:
- [ ] t=5s: current_segment.index=0, state="testing"
- [ ] t=15s: current_segment.index=0, state="testing"
- [ ] t=35s: current_segment.index=1, state="testing"
- [ ] t=65s: status="completed"

---

#### TC-4: Early Stop Handling

**Objective**: Verify remaining segments marked as skipped on stop

**Setup**:
```bash
# Start long test
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 90,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Phase 1", "channelConfigs": [...]},
      {"time": 30, "name": "Phase 2", "channelConfigs": [...]},
      {"time": 60, "name": "Phase 3", "channelConfigs": [...]}
    ]
  }'

# Wait 40 seconds (during Phase 2)
sleep 40

# Stop the test
curl -X POST http://localhost:3001/api/v1/load-test/$SESSION_ID/stop
```

**Expected Results**:
- [ ] Segment 0: state="populated"
- [ ] Segment 1: state="populated" or "testing"
- [ ] Segment 2: state="skipped"

---

#### TC-5: No Events Fallback

**Objective**: Verify graceful handling when no events provided

**Setup**:
```bash
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 10,
    "test_method": "event-chunked",
    "events": []
  }'
```

**Expected Results**:
- [ ] Single segment created (0-10s)
- [ ] Segment named "Full Test"
- [ ] Test completes successfully

---

#### TC-6: Continuous Method Unchanged

**Objective**: Verify continuous method still works as before

**Setup**:
```bash
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "traffic_type": "tcp",
    "duration_seconds": 15,
    "test_method": "continuous"
  }'
```

**Expected Results**:
- [ ] Uses 5-second intervals
- [ ] Returns `channels` array (not segments)
- [ ] `test_method` = "continuous" in response
- [ ] Metrics update every ~5 seconds

---

#### TC-7: Video Traffic Profile

**Objective**: Verify video traffic type uses correct bandwidth

**Setup**:
```bash
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 10,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "4K Video", "channelConfigs": [{"channel": "CH 1", "trafficType": "video-4k30"}]}
    ]
  }'
```

**Expected Results**:
- [ ] Uses UDP protocol
- [ ] Bandwidth limited to ~50 Mbps (not max)
- [ ] Throughput reported ~50 Mbps (not 940 Mbps)

---

#### TC-8: Segment Error Recovery

**Objective**: Verify test continues after segment failure

**Type**: MANUAL TEST (requires physical intervention)

**Setup**:
```bash
# Terminal 1: Start a long test with 3 segments
curl -X POST http://localhost:3001/api/v1/load-test/start \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 45,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Phase 1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 15, "name": "Phase 2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 30, "name": "Phase 3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }'

# Terminal 2: At t=20s (during Phase 2), stop Agent iperf3 service
ssh ntrevean@10.42.0.51 "sudo systemctl stop agent"

# Wait 5 seconds, then restart Agent
sleep 5
ssh ntrevean@10.42.0.51 "sudo systemctl start agent"

# Wait for test to complete and check results
sleep 30
curl -s http://localhost:3001/api/v1/load-test/$SESSION_ID/metrics | python3 -m json.tool
```

**Expected Results**:
- [ ] Phase 1 (Segment 0): state="populated" with throughput > 0
- [ ] Phase 2 (Segment 1): state="failed" (Agent was down)
- [ ] Phase 3 (Segment 2): state="populated" with throughput > 0 (recovered)
- [ ] Final results include all 3 segments with mixed states

---

### Automated Test Script

**File: `scripts/test-event-chunked.sh`**

```bash
#!/bin/bash
# Event-Chunked Test Method Validation Script
# Usage: ./scripts/test-event-chunked.sh

set -e

API_BASE="http://localhost:3001/api/v1"
PASS=0
FAIL=0

log() { echo "[$(date +%H:%M:%S)] $1"; }
pass() { ((PASS++)); log "PASS: $1"; }
fail() { ((FAIL++)); log "FAIL: $1"; }

# TC-1: Basic Event-Chunked
log "TC-1: Basic Event-Chunked Execution"
RESP=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 15,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "Seg1", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 5, "name": "Seg2", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 10, "name": "Seg3", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]}
    ]
  }')

SESSION_ID=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin).get('session_id',''))")
if [ -z "$SESSION_ID" ]; then
  fail "TC-1: Failed to start test"
else
  log "Started session: $SESSION_ID"
  sleep 20

  METRICS=$(curl -s "$API_BASE/load-test/$SESSION_ID/metrics")
  STATUS=$(echo $METRICS | python3 -c "import sys,json; print(json.load(sys.stdin).get('status',''))")
  METHOD=$(echo $METRICS | python3 -c "import sys,json; print(json.load(sys.stdin).get('test_method',''))")
  SEGMENTS=$(echo $METRICS | python3 -c "import sys,json; print(len(json.load(sys.stdin).get('segments',[])))")
  POPULATED=$(echo $METRICS | python3 -c "import sys,json; print(sum(1 for s in json.load(sys.stdin).get('segments',[]) if s.get('state')=='populated'))")

  if [ "$STATUS" = "completed" ] && [ "$METHOD" = "event-chunked" ] && [ "$SEGMENTS" = "3" ] && [ "$POPULATED" = "3" ]; then
    pass "TC-1: 3 segments completed"
  else
    fail "TC-1: status=$STATUS method=$METHOD segments=$SEGMENTS populated=$POPULATED"
  fi
fi

# TC-2: Traffic Type Switching
log "TC-2: Traffic Type Switching"
RESP=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 12,
    "test_method": "event-chunked",
    "events": [
      {"time": 0, "name": "TCP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-tcp"}]},
      {"time": 6, "name": "UDP", "channelConfigs": [{"channel": "CH 1", "trafficType": "bulk-udp"}]}
    ]
  }')

SESSION_ID=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin).get('session_id',''))")
sleep 15

METRICS=$(curl -s "$API_BASE/load-test/$SESSION_ID/metrics")
SEG0_TYPE=$(echo $METRICS | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('segments',[])[0].get('channels',[])[0].get('trafficType',''))")
SEG1_TYPE=$(echo $METRICS | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('segments',[])[1].get('channels',[])[0].get('trafficType',''))")

if [ "$SEG0_TYPE" = "bulk-tcp" ] && [ "$SEG1_TYPE" = "bulk-udp" ]; then
  pass "TC-2: Traffic types switched correctly"
else
  fail "TC-2: seg0=$SEG0_TYPE seg1=$SEG1_TYPE"
fi

# TC-6: Continuous Method Unchanged
log "TC-6: Continuous Method Unchanged"
RESP=$(curl -s -X POST "$API_BASE/load-test/start" \
  -H "Content-Type: application/json" \
  -d '{
    "ports": ["port1"],
    "duration_seconds": 10,
    "test_method": "continuous"
  }')

SESSION_ID=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin).get('session_id',''))")
sleep 12

METRICS=$(curl -s "$API_BASE/load-test/$SESSION_ID/metrics")
METHOD=$(echo $METRICS | python3 -c "import sys,json; print(json.load(sys.stdin).get('test_method',''))")
HAS_CHANNELS=$(echo $METRICS | python3 -c "import sys,json; print('channels' in json.load(sys.stdin))")
HAS_SEGMENTS=$(echo $METRICS | python3 -c "import sys,json; print('segments' in json.load(sys.stdin))")

if [ "$METHOD" = "continuous" ] && [ "$HAS_CHANNELS" = "True" ]; then
  pass "TC-6: Continuous method works"
else
  fail "TC-6: method=$METHOD has_channels=$HAS_CHANNELS"
fi

# Summary
echo ""
echo "========================================"
echo "Test Results: $PASS passed, $FAIL failed"
echo "========================================"

exit $FAIL
```

## Acceptance Criteria

### Implementation Complete When:

- [ ] `run_event_chunked_test()` function exists and is called for event-chunked method
- [ ] Events are parsed into segments with start/end times
- [ ] Each segment runs complete iperf3 test for its duration
- [ ] Channel configs from events are applied per segment
- [ ] Metrics response includes `segments[]` array for event-chunked
- [ ] `current_segment` shows progress during test
- [ ] Segment states transition: pending → testing → populated
- [ ] Early stop marks remaining segments as "skipped"
- [ ] Continuous method continues to work unchanged

### Validation Complete When:

- [ ] TC-1 through TC-8 all pass
- [ ] Automated test script runs successfully
- [ ] Manual UI testing confirms segment visualization

## Files Changed

| File | Change Type | Description |
|------|-------------|-------------|
| `packages/kiosk-backend/src/api/load_test.py` | MODIFIED | Add event-chunked execution logic |
| `packages/kiosk-backend/src/services/traffic_profiles.py` | NEW | Traffic type configurations |
| `packages/kiosk-backend/src/services/__init__.py` | MODIFIED | Export traffic_profiles |
| `scripts/test-event-chunked.sh` | NEW | Automated test script |

### 6.3 Services __init__.py Update

**File: `packages/kiosk-backend/src/services/__init__.py`**

Add the following export:

```python
# Add to existing imports
from .traffic_profiles import TRAFFIC_PROFILES

# Add to __all__ list (if present)
__all__ = [
    # ... existing exports ...
    "TRAFFIC_PROFILES",
]
```

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-11 | Claude | Initial SOW with implementation spec and test plan |
| 1.1 | 2026-01-11 | Claude | Audit fixes: removed `collecting` state from REQ-2, added AgentClientError import, fixed throughputMbps key name, expanded TC-8 with full manual test procedure, added __init__.py update snippet |
