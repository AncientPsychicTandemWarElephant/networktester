# SOW-052: Video Per-Second Metrics Collection

## Overview

**Status**: IMPLEMENTED
**Priority**: MEDIUM
**Estimated Complexity**: Medium
**Affected Components**: Agent (video_validator.py, video.py), Backend (agent_client.py), Frontend (useTestEngine.ts)
**Dependencies**: SOW-040 (True Video Validation)

## Problem Statement

Currently, the video validator on the Agent returns **aggregate totals** at the end of the test:
- Total frames received
- Overall frame loss percentage
- PTS gaps detected

This means we cannot plot how video quality varied **over time**. Users cannot see:
- When frame loss spiked
- How decoding performance changed during the test
- Correlation between network events and quality degradation

## Current Architecture

The VideoValidator uses **FFmpeg subprocess** to receive and decode video:

```
Controller                              Agent
    │                                     │
    ├─ start_video_receiver() ───────────>│
    │                                     │  ┌──────────────────────────┐
    │                                     │  │ FFmpeg Process           │
    ├─ [Send MPEG-TS/UDP] ───────────────>│  │ - Listen on UDP port     │
    │                                     │  │ - Decode H.264 stream    │
    │   ... test runs ...                 │  │ - Write vstats to file   │
    │                                     │  │ - Write log to file      │
    │                                     │  └──────────────────────────┘
    │                                     │
    │   (FFmpeg exits when stream ends)   │
    │                                     │  ┌──────────────────────────┐
    ├─ get_video_results() ──────────────>│  │ Parse FFmpeg logs        │
    │<─ {frames_received: 300,            │  │ - Extract frame count    │
    │    frame_loss_percent: 0.5,         │  │ - Calculate loss         │
    │    pts_gaps: [...]}                 │  │ - Detect PTS gaps        │
    │                                     │  └──────────────────────────┘
```

**Key constraint**: Python does NOT receive frames directly. FFmpeg handles all decoding.

## Proposed Solution

### Approach: Parse vstats for Per-Second Metrics

FFmpeg's vstats file contains per-frame timing information. We can parse this file
to reconstruct per-second metrics after the test completes.

**Alternative considered**: Using `-progress pipe:1` for real-time monitoring was
considered but rejected because:
1. Video tests are typically short (10-60 seconds)
2. Post-test parsing is simpler and more reliable
3. Real-time monitoring adds complexity without user benefit (plot is shown after anyway)

### New Architecture

```
Controller                              Agent
    │                                     │
    ├─ start_video_receiver() ───────────>│
    │                                     │  ┌──────────────────────────┐
    │                                     │  │ FFmpeg Process           │
    ├─ [Send MPEG-TS/UDP] ───────────────>│  │ -vstats_file vstats.log  │
    │                                     │  │ (records per-frame PTS)  │
    │   ... test runs ...                 │  └──────────────────────────┘
    │                                     │
    ├─ get_video_results() ──────────────>│
    │                                     │  ┌──────────────────────────┐
    │<─ {                                 │  │ Parse vstats.log         │
    │     frames_received: 300,           │  │ - Group frames by second │
    │     frame_loss_percent: 0.5,        │  │ - Calculate per-sec loss │
    │     pts_gaps: [...],                │  │ - Detect per-sec gaps    │
    │     per_second_metrics: [           │  └──────────────────────────┘
    │       {second: 0, frames: 30, gaps: 0},
    │       {second: 1, frames: 29, gaps: 1},
    │       ...
    │     ]
    │   }
```

## Requirements

### REQ-1: Parse vstats for Per-Second Frame Counts

Add vstats parsing to extract per-second metrics in `video_validator.py`:

```python
# In packages/agent/src/services/video_validator.py

def _parse_vstats_per_second(self, vstats_path: str, fps: int) -> list[dict]:
    """Parse vstats file to extract per-second metrics.

    vstats format example:
    frame=   0 q=0.0 PSNR=... size=... time=00:00:00.03 ...
    frame=   1 q=0.0 PSNR=... size=... time=00:00:00.06 ...

    Args:
        vstats_path: Path to FFmpeg vstats file
        fps: Expected frames per second from profile

    Returns:
        list: Per-second metrics [{second, frames_received, expected_frames, gaps}]
    """
    if not vstats_path or not os.path.exists(vstats_path):
        return []

    # Track frames per second
    frames_per_second: dict[int, int] = {}
    gaps_per_second: dict[int, int] = {}
    prev_frame_num = -1

    try:
        with open(vstats_path) as f:
            for line in f:
                # Parse frame number and time
                frame_match = re.search(r'frame=\s*(\d+)', line)
                time_match = re.search(r'time=(\d+):(\d+):(\d+)\.(\d+)', line)

                if frame_match and time_match:
                    frame_num = int(frame_match.group(1))
                    hours = int(time_match.group(1))
                    mins = int(time_match.group(2))
                    secs = int(time_match.group(3))

                    # Calculate second offset
                    second = hours * 3600 + mins * 60 + secs

                    # Count frame
                    frames_per_second[second] = frames_per_second.get(second, 0) + 1

                    # Detect gaps (frame number jumps > 1)
                    if prev_frame_num >= 0 and frame_num > prev_frame_num + 1:
                        gap_count = frame_num - prev_frame_num - 1
                        gaps_per_second[second] = gaps_per_second.get(second, 0) + gap_count

                    prev_frame_num = frame_num

    except Exception as e:
        logger.warning(f"Failed to parse vstats for per-second metrics: {e}")
        return []

    # Build result array
    if not frames_per_second:
        return []

    max_second = max(frames_per_second.keys())
    result = []

    for second in range(max_second + 1):
        frames = frames_per_second.get(second, 0)
        gaps = gaps_per_second.get(second, 0)
        expected = fps  # From profile

        result.append({
            'elapsed_seconds': second,
            'frames_received': frames,
            'expected_frames': expected,
            'frame_loss_percent': round((expected - frames) / expected * 100, 2) if expected > 0 else 0,
            'pts_gaps': gaps,
        })

    return result
```

### REQ-2: Include Per-Second Data in Results

Update `get_results()` in `video_validator.py` to include per-second data:

```python
# In packages/agent/src/services/video_validator.py

def get_results(self, receiver_id: str, frames_sent: int) -> Dict[str, Any]:
    """Get validation results for a receiver."""
    session = self._sessions.get(receiver_id)
    if not session:
        raise VideoValidatorError(f"Receiver {receiver_id} not found")

    # ... existing parsing logic ...

    profile_info = VIDEO_PROFILES.get(session.profile, {})
    fps = profile_info.get("fps", 30)

    # Parse PTS gaps from vstats file (existing)
    pts_gaps = self._parse_pts_gaps(session.vstats_path, fps) if session.vstats_path else []

    # NEW: Parse per-second metrics from vstats file
    per_second_metrics = self._parse_vstats_per_second(session.vstats_path, fps)

    result = {
        "receiver_id": receiver_id,
        "status": session.status,
        "profile": session.profile,
        "port": session.port,
        "frames_expected": frames_expected,
        "frames_received": session.frames_received,
        "frames_decoded": session.frames_received,
        "decode_errors": session.decode_errors,
        "frame_loss_percent": round(loss_percent, 2),
        "pts_gaps": pts_gaps,
        "gop_size": fps,
        "analysisMode": session.mode,
        # NEW: Per-second time-series data
        "per_second_metrics": per_second_metrics,
    }

    return result
```

### REQ-3: Agent API Returns Per-Second Data

No changes needed to `video.py` API - it already returns `validator.get_results()` directly.

Evidence: `packages/agent/src/api/video.py:128`
```python
results = validator.get_results(receiver_id, body.frames_sent)
return results
```

### REQ-4: Backend Passes Through Per-Second Data

Update agent_client to ensure per-second data is passed through (already compatible):

```python
# In packages/kiosk-backend/src/services/agent_client.py
# Method get_video_results() at line 349 already returns response.json() directly
# No changes needed - per_second_metrics will pass through automatically
```

### REQ-5: Backend Stores Per-Second Data in Segment Results

Update the segment runner to include per-second data in video segment results:

```python
# In packages/kiosk-backend/src/services/video_stream.py or segment runner
# When storing video results, include perSecondMetrics

async def finalize_video_segment(channel: str, results: dict) -> dict:
    """Process video segment results."""
    return {
        "channel": channel,
        "trafficType": "video-hd",  # or profile
        "throughputMbps": calculated_throughput,
        "status": status,
        "frameLossPercent": results.get("frame_loss_percent"),
        "ptsGaps": results.get("pts_gaps", []),
        # NEW: Include per-second metrics for plotting
        "perSecondMetrics": results.get("per_second_metrics", []),
    }
```

### REQ-6: Frontend Extracts Per-Second Data for Plotting

Update useTestEngine to populate metricsHistory from per-second data:

```typescript
// In packages/kiosk-ui/src/components/TestPage/hooks/useTestEngine.ts

interface VideoPerSecondMetric {
  elapsed_seconds: number;
  frames_received: number;
  expected_frames: number;
  frame_loss_percent: number;
  pts_gaps: number;
}

// When segment completes, extract per-second data for plotting
const handleSegmentComplete = (segmentResult: SegmentResult) => {
  if (segmentResult.perSecondMetrics && segmentResult.perSecondMetrics.length > 0) {
    // Convert to metricsHistory format for plotting
    const videoMetrics = segmentResult.perSecondMetrics.map((m: VideoPerSecondMetric) => ({
      channel: segmentResult.channel,
      timestamp: baseTimestamp + m.elapsed_seconds * 1000,
      throughputMbps: 0, // Video doesn't have throughput in same sense
      lossPercent: m.frame_loss_percent,
      status: m.frame_loss_percent > 5 ? 'degraded' : 'healthy',
    }));

    // Add to metricsHistory for quality mode plot
    addMetricsToHistory(videoMetrics);
  }
};
```

## Data Structure

### Per-Second Metric Object (from Agent)

```json
{
  "elapsed_seconds": 5,
  "frames_received": 28,
  "expected_frames": 30,
  "frame_loss_percent": 6.67,
  "pts_gaps": 2
}
```

### Full Results Response

```json
{
  "receiver_id": "abc12345",
  "status": "completed",
  "profile": "video-hd",
  "port": 5210,
  "frames_expected": 300,
  "frames_received": 298,
  "frames_decoded": 298,
  "decode_errors": 0,
  "frame_loss_percent": 0.67,
  "pts_gaps": [
    {"after_frame": 45, "gap_duration_ms": 66.7, "estimated_missing": 1}
  ],
  "gop_size": 30,
  "analysisMode": "realtime",
  "per_second_metrics": [
    {"elapsed_seconds": 0, "frames_received": 30, "expected_frames": 30, "frame_loss_percent": 0, "pts_gaps": 0},
    {"elapsed_seconds": 1, "frames_received": 29, "expected_frames": 30, "frame_loss_percent": 3.33, "pts_gaps": 1},
    {"elapsed_seconds": 2, "frames_received": 30, "expected_frames": 30, "frame_loss_percent": 0, "pts_gaps": 0}
  ]
}
```

## Implementation Plan

### Phase 1: Agent Video Validator Changes

| Step | Task | Files |
|------|------|-------|
| 1.1 | Implement `_parse_vstats_per_second()` method | `packages/agent/src/services/video_validator.py` |
| 1.2 | Update `get_results()` to include per_second_metrics | `packages/agent/src/services/video_validator.py` |
| 1.3 | Add unit tests for vstats parsing | `packages/agent/tests/test_video_validator.py` |

### Phase 2: Backend Integration

| Step | Task | Files |
|------|------|-------|
| 2.1 | Verify agent_client passes through data | `packages/kiosk-backend/src/services/agent_client.py` |
| 2.2 | Update segment results to include perSecondMetrics | `packages/kiosk-backend/src/services/video_stream.py` |
| 2.3 | Add integration test | `packages/kiosk-backend/tests/test_video_metrics.py` |

### Phase 3: Frontend Plotting

| Step | Task | Files |
|------|------|-------|
| 3.1 | Add TypeScript interface for VideoPerSecondMetric | `packages/kiosk-ui/src/types/plotMetrics.ts` |
| 3.2 | Extract per-second data in useTestEngine | `packages/kiosk-ui/src/components/TestPage/hooks/useTestEngine.ts` |
| 3.3 | Verify quality mode plot shows frame loss variance | Manual testing |

## Acceptance Criteria

- [ ] Agent parses vstats file to extract frames per second
- [ ] Results endpoint returns per_second_metrics array
- [ ] Per-second data shows frame loss variation over time
- [ ] Backend stores per-second data in segment results
- [ ] After video segment completes, quality plot shows per-second loss variance
- [ ] Frame loss spikes visible in plot
- [ ] PTS gaps per second visible (optional enhancement)
- [ ] No significant memory overhead from storing ~60 data points

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| vstats file not present | Low | Check file exists, return empty array if missing |
| vstats format varies by FFmpeg version | Medium | Use robust regex parsing, test on target Pi |
| Large vstats files for long tests | Low | Parse streaming, don't load entire file |
| Missing frames at start/end | Low | Expected - FFmpeg startup/teardown artifacts |

## Memory Considerations

For a 60-second video test:
- 60 per-second snapshots
- ~80 bytes per snapshot (JSON)
- Total: ~5KB per channel per segment
- Well within acceptable limits

## Comparison with Previous Version

| Aspect | Previous SOW | This Revision |
|--------|--------------|---------------|
| Architecture | Frame callback (wrong) | vstats parsing (correct) |
| Jitter | Assumed exists (wrong) | Removed (not available) |
| out_of_order | Included (wrong) | Removed (video concept doesn't apply) |
| File paths | Shorthand | Full paths from project root |
| Implementation | on_frame_received | _parse_vstats_per_second |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-13 | Claude | Initial SOW |
| 2.0 | 2026-01-13 | Claude | Complete rewrite after audit - fixed architecture model |
