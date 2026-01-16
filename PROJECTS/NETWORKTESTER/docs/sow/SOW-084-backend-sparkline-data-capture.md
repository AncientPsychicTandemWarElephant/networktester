# SOW-084: Backend Sparkline Data Capture

**Version:** 1.1
**Status:** Draft
**Depends On:** SOW-082 (Per-Segment Inline Plots)
**Priority:** High

## Overview

SOW-082 added frontend sparkline plots for Video, Lidar, and RS485 traffic types. This SOW specifies the backend changes needed to capture and return the required sparkline data, leveraging existing data where possible and adding only what's missing.

## Current State Analysis

### Video Validator (agent/src/services/video_validator.py)
- **Already Captured:** `per_second_metrics` from vstats parsing, `frames_received`, `decode_errors`
- **Missing:** `frameTimings[]` - inter-frame timing deltas need to be computed from vstats frame timestamps
- **Architecture:** Session-based (`ReceiverSession` dataclass), parses FFmpeg vstats for frame data

### Lidar Validator (agent/src/services/lidar_validator.py)
- **Already Captured:** `per_second_buckets`, `inter_packet_times_us`, `rotations_complete/partial`
- **Missing:** `scanTimings[]` - scan completion intervals need timestamp capture in `_finalize_rotation()`
- **Architecture:** Session-based (`ValidatorSession` dataclass), already tracks rotation completions

### RS485 Command Service (kiosk-backend/src/services/rs485_command.py)
- **Already Captured:** `rtt_times_us[]` in `CommandSession` dataclass (line 105)
- **Missing:** Raw array not exposed in `get_results()` - only aggregated `rtt_stats` returned
- **Architecture:** Already has data, just need to expose it with downsampling

## Frontend Type Contract (from SOW-082)

Backend responses MUST use camelCase to match frontend TypeScript interfaces:

```typescript
// From packages/kiosk-ui/src/components/TestResults/types.ts
export interface VideoPlotMetrics {
  frameCount: number;
  frameTimings: number[];      // Inter-frame intervals in ms
  avgJitterMs: number;
  maxJitterMs: number;
  droppedFrames: number;
  targetIntervalMs: number;
}

export interface LidarPlotMetrics {
  scanCount: number;
  expectedScans: number;
  scanTimings: number[];       // Inter-scan intervals in ms
  avgIntervalMs: number;
  packetsReceived: number;
  packetsExpected: number;
  packetsLost: number;
  lossPercent: number;
}

export interface Rs485PlotMetrics {
  commandCount: number;
  successCount: number;
  failCount: number;
  rttValues: number[];         // Individual RTT in ms
  medianRttMs: number;
  p95RttMs: number;
  maxRttMs: number;
  avgRttMs: number;
}

export type SegmentPlotData =
  | { type: 'video'; metrics: VideoPlotMetrics }
  | { type: 'lidar'; metrics: LidarPlotMetrics }
  | { type: 'rs485'; metrics: Rs485PlotMetrics }
  | { type: 'bulk'; metrics: null };
```

## Requirements

### REQ-1: Shared Downsampling Utility

**File:** `packages/shared/src/downsampling.py` (NEW)

Create a shared utility for downsampling large arrays:

```python
"""SOW-084: Downsampling utilities for sparkline data."""

MAX_SPARKLINE_POINTS = 500


def downsample(values: list, max_points: int = MAX_SPARKLINE_POINTS) -> list:
    """Downsample array to max_points using simple averaging.

    Args:
        values: Input array of numeric values
        max_points: Maximum output size (default 500)

    Returns:
        Downsampled array, or original if already within limit
    """
    if not values or len(values) <= max_points:
        return list(values)

    step = len(values) / max_points
    result = []
    for i in range(max_points):
        start = int(i * step)
        end = int((i + 1) * step)
        chunk = values[start:end]
        if chunk:
            result.append(round(sum(chunk) / len(chunk), 2))
    return result
```

### REQ-2: Video Frame Timing Capture

**File:** `packages/agent/src/services/video_validator.py`

Modify `_parse_vstats_per_second()` or add new method to compute frame timing deltas:

```python
def _compute_frame_timings(self, vstats_path: str, fps: int) -> list:
    """Compute inter-frame intervals in milliseconds from vstats.

    Args:
        vstats_path: Path to FFmpeg vstats file
        fps: Expected frames per second from profile

    Returns:
        list: Inter-frame intervals in ms
    """
    if not vstats_path or not os.path.exists(vstats_path):
        return []

    frame_times = []  # PTS or time values

    try:
        with open(vstats_path) as f:
            for line in f:
                # Parse time from vstats: time=00:00:00.03
                time_match = re.search(r'time=(\d+):(\d+):(\d+)\.(\d+)', line)
                if time_match:
                    hours = int(time_match.group(1))
                    mins = int(time_match.group(2))
                    secs = int(time_match.group(3))
                    frac = int(time_match.group(4)) / 100  # Centiseconds
                    total_secs = hours * 3600 + mins * 60 + secs + frac
                    frame_times.append(total_secs)
    except Exception as e:
        logger.warning(f"Failed to compute frame timings: {e}")
        return []

    # Calculate deltas
    if len(frame_times) < 2:
        return []

    timings = []
    for i in range(1, len(frame_times)):
        delta_ms = (frame_times[i] - frame_times[i-1]) * 1000
        timings.append(round(delta_ms, 2))

    return timings
```

**Update `get_results()` to include plot data:**

```python
def get_results(self, receiver_id: str, frames_sent: int) -> Dict[str, Any]:
    # ... existing code ...

    # SOW-084: Compute sparkline data
    frame_timings = self._compute_frame_timings(session.vstats_path, fps)
    target_interval_ms = 1000.0 / fps  # e.g., 33.33ms for 30fps

    # Calculate jitter stats
    jitter_values = []
    for t in frame_timings:
        jitter_values.append(abs(t - target_interval_ms))

    avg_jitter_ms = round(mean(jitter_values), 2) if jitter_values else 0
    max_jitter_ms = round(max(jitter_values), 2) if jitter_values else 0

    # Downsample for sparkline
    from shared.src.downsampling import downsample
    frame_timings_downsampled = downsample(frame_timings)

    result["plotData"] = {
        "type": "video",
        "metrics": {
            "frameCount": session.frames_received,
            "frameTimings": frame_timings_downsampled,
            "avgJitterMs": avg_jitter_ms,
            "maxJitterMs": max_jitter_ms,
            "droppedFrames": session.decode_errors,
            "targetIntervalMs": round(target_interval_ms, 2),
        }
    }

    return result
```

### REQ-3: Lidar Scan Timing Capture

**File:** `packages/agent/src/services/lidar_validator.py`

**Step 1:** Add scan timestamp tracking to `ValidatorSession`:

```python
@dataclass
class ValidatorSession:
    # ... existing fields ...

    # SOW-084: Scan completion timestamps for sparkline
    scan_completion_times: List[float] = field(default_factory=list)
```

**Step 2:** Capture timestamp in `_finalize_rotation()`:

```python
def _finalize_rotation(self, session: ValidatorSession) -> None:
    """Finalize a rotation and record statistics."""
    if not session.current_rotation:
        return

    rotation = session.current_rotation

    # SOW-084: Record scan completion time
    session.scan_completion_times.append(time.time())

    # ... existing rotation finalization code ...
```

**Step 3:** Update `get_results()` to include plot data:

```python
def get_results(self, validator_id: str, packets_sent: int) -> Dict[str, Any]:
    # ... existing code ...

    # SOW-084: Compute scan timings for sparkline
    scan_timings = []
    times = session.scan_completion_times
    if len(times) >= 2:
        for i in range(1, len(times)):
            delta_ms = (times[i] - times[i-1]) * 1000
            scan_timings.append(round(delta_ms, 2))

    from shared.src.downsampling import downsample
    scan_timings_downsampled = downsample(scan_timings)

    expected_interval_ms = profile_info.get("rotation_period_ms", 50)
    avg_interval_ms = round(mean(scan_timings), 2) if scan_timings else expected_interval_ms

    result["plotData"] = {
        "type": "lidar",
        "metrics": {
            "scanCount": session.rotations_complete + session.rotations_partial,
            "expectedScans": expected_rotations,
            "scanTimings": scan_timings_downsampled,
            "avgIntervalMs": avg_interval_ms,
            "packetsReceived": session.packets_received,
            "packetsExpected": packets_sent,
            "packetsLost": packets_lost,
            "lossPercent": round(loss_percent, 2),
        }
    }

    return result
```

### REQ-4: RS485 RTT Values Exposure

**File:** `packages/kiosk-backend/src/services/rs485_command.py`

**Update `get_results()` to expose existing RTT values:**

```python
def get_results(self, session_id: str) -> Dict[str, Any]:
    # ... existing code ...

    # Calculate RTT statistics (existing code)
    rtt_times = session.rtt_times_us
    if rtt_times:
        sorted_times = sorted(rtt_times)
        result["rtt_stats"] = {
            # ... existing stats ...
        }

        # SOW-084: Convert to ms and downsample for sparkline
        from shared.src.downsampling import downsample
        rtt_values_ms = [round(t / 1000, 2) for t in rtt_times]
        rtt_values_downsampled = downsample(rtt_values_ms)

        median_idx = len(sorted_times) // 2
        p95_idx = int(len(sorted_times) * 0.95) if len(sorted_times) >= 20 else -1

        result["plotData"] = {
            "type": "rs485",
            "metrics": {
                "commandCount": session.commands_sent,
                "successCount": session.responses_received,
                "failCount": session.commands_sent - session.responses_received,
                "rttValues": rtt_values_downsampled,
                "medianRttMs": round(sorted_times[median_idx] / 1000, 2),
                "p95RttMs": round(sorted_times[p95_idx] / 1000, 2) if p95_idx >= 0 else round(sorted_times[-1] / 1000, 2),
                "maxRttMs": round(sorted_times[-1] / 1000, 2),
                "avgRttMs": round(mean(rtt_times) / 1000, 2),
            }
        }
    else:
        result["plotData"] = {"type": "rs485", "metrics": None}

    return result
```

### REQ-5: API Response Integration

**File:** Load test result aggregation (kiosk-backend)

When building per-channel results for the frontend, include `plotData` from each traffic validator:

```python
# Per-channel result structure
channel_result = {
    "channel": channel_name,
    "trafficType": traffic_type,
    "throughputMbps": throughput,
    "status": "pass" if passed else "fail",
    "failureReason": failure_reason,
    # SOW-084: Include plot data from validator
    "plotData": validator_result.get("plotData"),  # Already structured correctly
}
```

### REQ-6: Bulk Traffic Handling

For bulk TCP (iperf3) traffic, return null metrics:

```python
# In iperf3 result handling
channel_result["plotData"] = {"type": "bulk", "metrics": None}
```

## Test Cases

### TC-1: Video Frame Timing
- Run 30-second video validation at 30fps (~900 frames)
- Verify `plotData.metrics.frameTimings` contains values
- Verify array is downsampled to ≤500 if >900 values
- Verify values are in ms and close to 33.33ms expected

### TC-2: Lidar Scan Timing
- Run 60-second lidar validation at 10Hz (~600 scans)
- Verify `plotData.metrics.scanTimings` contains values
- Verify values close to 100ms for MID-360 profile
- Verify `scanCount` matches expected

### TC-3: RS485 RTT Values
- Run RS485 test with 200 commands
- Verify `plotData.metrics.rttValues` contains values
- Verify `medianRttMs` and `p95RttMs` match aggregate stats
- Verify array is downsampled if >500 values

### TC-4: Downsampling
- Generate 1000+ data points
- Verify downsampled array has exactly 500 points
- Verify trend is preserved (visual check)

### TC-5: Frontend Integration
- Call load test results API
- Verify `plotData` is present on video/lidar/rs485 channels
- Verify bulk channels have `plotData.type === 'bulk'`
- Verify frontend renders sparklines without error

## Deliverables

1. `packages/shared/src/downsampling.py` - Shared downsampling utility
2. Updated `video_validator.py` with `_compute_frame_timings()` and `plotData` in results
3. Updated `lidar_validator.py` with `scan_completion_times` tracking and `plotData` in results
4. Updated `rs485_command.py` with `plotData` in results (exposing existing RTT data)
5. Updated API response handlers to include `plotData` field

## Acceptance Criteria

- [ ] Video results include `plotData.type === 'video'` with complete `VideoPlotMetrics`
- [ ] Lidar results include `plotData.type === 'lidar'` with complete `LidarPlotMetrics`
- [ ] RS485 results include `plotData.type === 'rs485'` with complete `Rs485PlotMetrics`
- [ ] Bulk traffic returns `plotData === { type: 'bulk', metrics: null }`
- [ ] All arrays downsampled to max 500 points
- [ ] All field names use camelCase matching frontend TypeScript interfaces
- [ ] Frontend sparkline plots render correctly with backend data
- [ ] Existing API responses remain backwards compatible (new fields are additive)
