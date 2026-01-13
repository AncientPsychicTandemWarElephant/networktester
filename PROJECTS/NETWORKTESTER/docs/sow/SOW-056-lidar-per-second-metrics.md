# SOW-056: Lidar Validator Per-Second Metrics

## Overview

**Status**: PROPOSED
**Priority**: MEDIUM
**Estimated Complexity**: Low-Medium
**Affected Components**: Agent (lidar_validator.py)
**Dependencies**: SOW-045 (Lidar Traffic Validation), SOW-055 (RX Data Overlay)

## Problem Statement

The Lidar validator (SOW-045) currently tracks:
- Total packets received/lost
- Rotation-level statistics (complete/partial rotations)
- Inter-packet timing (microsecond precision)
- Gap events and sequence errors

**Missing**: Per-second time-bucketed metrics for throughput plotting.

Unlike the video validator (SOW-052) which has `per_second_metrics`, the lidar validator cannot provide time-series data for the RX overlay feature (SOW-055).

## Current vs Desired

### Current Data Structure

```python
# lidar_validator.py - get_results() returns:
{
    "packets_received": 4000,
    "packets_lost": 12,
    "loss_percent": 0.3,
    "rotations_complete": 198,
    "rotations_partial": 2,
    # NO per-second breakdown
}
```

### Desired Data Structure

```python
{
    "packets_received": 4000,
    "packets_lost": 12,
    "loss_percent": 0.3,
    "rotations_complete": 198,
    "rotations_partial": 2,
    # NEW: Per-second time-series
    "per_second_metrics": [
        {"elapsed_seconds": 0, "packets_received": 400, "bytes_received": 560000, "throughput_mbps": 4.48},
        {"elapsed_seconds": 1, "packets_received": 398, "bytes_received": 557200, "throughput_mbps": 4.46},
        {"elapsed_seconds": 2, "packets_received": 401, "bytes_received": 561400, "throughput_mbps": 4.49},
        # ... one entry per second of test duration
    ]
}
```

## User Story

As a network tester operator, I want to see per-second Lidar throughput data during cooldown, so I can identify exactly when packet loss or throughput drops occurred during the test.

## Proposed Solution

### Data Model Changes

Add time-bucket tracking to `ValidatorSession`:

```python
@dataclass
class ValidatorSession:
    # ... existing fields ...

    # NEW: Per-second metrics tracking
    per_second_buckets: Dict[int, Dict[str, int]] = field(default_factory=dict)
    # Key: elapsed second (0, 1, 2, ...)
    # Value: {"packets": N, "bytes": N}

    # Reference timestamp for bucketing
    first_packet_time: Optional[float] = None
```

### Packet Reception Changes

In the packet receive loop, bucket packets by elapsed second:

```python
# In _receive_loop() after successful packet parse

# Record first packet time for time-bucketing
if session.first_packet_time is None:
    session.first_packet_time = time.time()

# Calculate elapsed second
elapsed = time.time() - session.first_packet_time
bucket_second = int(elapsed)

# Initialize bucket if needed
if bucket_second not in session.per_second_buckets:
    session.per_second_buckets[bucket_second] = {"packets": 0, "bytes": 0}

# Accumulate
session.per_second_buckets[bucket_second]["packets"] += 1
session.per_second_buckets[bucket_second]["bytes"] += len(data)  # Full packet size including header
```

### Results Aggregation

In `get_results()`, convert buckets to per-second metrics:

```python
def get_results(self, validator_id: str, packets_sent: int) -> Dict[str, Any]:
    # ... existing code ...

    # NEW: Build per_second_metrics array
    profile_info = LIDAR_PROFILES.get(session.profile, {})
    packet_size = profile_info.get("packet_size_bytes", 1400)

    per_second_metrics = []
    for second in range(session.duration):
        bucket = session.per_second_buckets.get(second, {"packets": 0, "bytes": 0})

        # Calculate expected packets for this second
        rotation_hz = profile_info.get("rotation_hz", 20)
        packets_per_rotation = profile_info.get("packets_per_rotation", 200)
        expected_packets = rotation_hz * packets_per_rotation  # per second

        packets_received = bucket["packets"]
        bytes_received = bucket["bytes"]
        throughput_mbps = (bytes_received * 8) / 1_000_000  # bits to Mbps

        # Calculate loss for this second
        loss_percent = 0
        if expected_packets > 0:
            loss_percent = max(0, (expected_packets - packets_received) / expected_packets * 100)

        per_second_metrics.append({
            "elapsed_seconds": second,
            "packets_received": packets_received,
            "packets_expected": expected_packets,
            "bytes_received": bytes_received,
            "throughput_mbps": round(throughput_mbps, 2),
            "loss_percent": round(loss_percent, 2),
        })

    result["per_second_metrics"] = per_second_metrics
    return result
```

## Implementation Details

### Lidar Profile Reference

| Profile | Rotation Hz | Packets/Rotation | Packets/Second | Expected Mbps |
|---------|-------------|------------------|----------------|---------------|
| lidar-vlp16 | 20 | 40 | 800 | 6.4 |
| lidar-vlp32 | 20 | 80 | 1,600 | 12.8 |
| lidar-os1-64 | 20 | 200 | 4,000 | 38.0 |
| lidar-mid360 | 10 | 200 | 2,000 | 25.0 |

### Memory Considerations

For a 60-second test:
- 60 buckets × ~32 bytes per bucket = ~2KB overhead
- Negligible compared to existing `rotation_history` (100+ entries)

### Timing Precision

- Packets are bucketed by wall-clock time relative to first packet
- 1-second granularity is sufficient for plot overlay
- No sub-second precision needed (unlike inter-packet timing)

## Acceptance Criteria

1. [ ] `ValidatorSession` has `per_second_buckets` field
2. [ ] `first_packet_time` recorded on first packet reception
3. [ ] Each packet reception updates the appropriate second bucket
4. [ ] `get_results()` returns `per_second_metrics` array
5. [ ] Each entry has: `elapsed_seconds`, `packets_received`, `bytes_received`, `throughput_mbps`, `loss_percent`
6. [ ] Works with all lidar profiles (VLP-16, VLP-32, OS1-64, MID-360)
7. [ ] Empty seconds (no packets) show 0 values, not missing entries
8. [ ] Memory overhead < 5KB for 60-second test

## Edge Cases

1. **No packets received**: All buckets show 0 values
2. **Packets arrive before first_packet_time set**: Use current time as baseline
3. **Packets arrive after expected duration**: Extend buckets array as needed
4. **High packet rate (OS1-64 = 4000/sec)**: Ensure bucketing doesn't bottleneck reception

## Testing Plan

1. **VLP-16 test**: 10s, verify ~800 packets/second in metrics
2. **MID-360 test**: 10s, verify ~2000 packets/second, ~25 Mbps throughput
3. **Packet loss simulation**: Drop 10% packets, verify loss_percent reflects per-second
4. **Long duration**: 60s test, verify all 60 buckets populated
5. **Empty buckets**: Start traffic at t=5s, verify seconds 0-4 show 0 packets

## Files to Modify

| File | Changes |
|------|---------|
| `agent/src/services/lidar_validator.py` | Add `per_second_buckets`, bucketing logic, metrics aggregation |

## Integration with SOW-055

Once this SOW is complete, SOW-055 Phase 2 can:

1. Fetch lidar results during cooldown (already returns `per_second_metrics`)
2. Convert to RX overlay format:
   ```python
   rx_intervals = [
       {"start": m["elapsed_seconds"], "end": m["elapsed_seconds"] + 1, "throughput_mbps": m["throughput_mbps"]}
       for m in lidar_results["per_second_metrics"]
   ]
   ```
3. Pass to frontend for dashed overlay on throughput plot

## Estimated Effort

| Task | Effort |
|------|--------|
| Data model changes | 30 min |
| Packet bucketing logic | 1 hour |
| Results aggregation | 1 hour |
| Testing | 1 hour |
| **Total** | **3-4 hours** |

## Related SOWs

- SOW-045: Lidar Traffic Validation (base implementation)
- SOW-052: Video Validator Per-Second Metrics (pattern to follow)
- SOW-055: RX Data Overlay (consumer of this data)
