# SOW-041: Deferred Video Analysis

## Overview

This specification extends SOW-040 (True Video Validation) to handle scenarios where video load exceeds the Agent's real-time processing capability. When the combined video streams require more CPU than available, the system buffers video to disk during streaming and performs frame analysis after each event phase completes.

## Problem Statement

The Raspberry Pi 4 has limited decode capacity:

| Profile | Decode Speed | Effective Load |
|---------|--------------|----------------|
| video-hd (1080p@30) | ~1.0x realtime | 1.0 |
| video-4k30 (4K@30) | ~0.46x realtime | 2.2 |
| video-4k60 (4K@60) | ~0.22x realtime | 4.5 |

When total video load exceeds 1.0, real-time analysis fails with:
- Dropped frames (receiver can't keep up)
- Decode errors (buffer overflows)
- Inaccurate metrics

## Solution

**Deferred Analysis Mode**: Buffer raw MPEG-TS streams to disk, then analyze offline after streaming completes.

```
REAL-TIME MODE (load <= 1.0):
UDP stream -> Decode -> Count frames -> Results (immediate)

DEFERRED MODE (load > 1.0):
UDP stream -> Write to file -> [stream ends] -> Decode file -> Results (delayed)
```

---

## Part 1: Deferred Mode Triggers

### 1.1 Video Load Calculation

```typescript
const VIDEO_DECODE_LOAD: Record<string, number> = {
  "video-hd": 1.0,      // Baseline: 1080p@30fps
  "video-4k30": 2.2,    // 4K@30fps: 1/0.46 = 2.2x load
  "video-4k60": 4.5,    // 4K@60fps: ~4.5x load
};

function calculateVideoLoad(ports: PortConfig[]): number {
  return ports
    .filter(p => isVideoProfile(p.trafficType))
    .reduce((sum, p) => sum + (VIDEO_DECODE_LOAD[p.trafficType] || 0), 0);
}

function requiresDeferredAnalysis(ports: PortConfig[]): boolean {
  return calculateVideoLoad(ports) > 1.0;
}
```

### 1.2 Trigger Conditions

Deferred mode activates when total load exceeds 1.0 (load > 1.0).
Load exactly equal to 1.0 uses real-time mode.

| Scenario | Load | Mode |
|----------|------|------|
| 1x video-hd | 1.0 | Real-time |
| 2x video-hd | 2.0 | Deferred |
| 1x video-4k30 | 2.2 | Deferred |
| 1x video-hd + 1x video-4k30 | 3.2 | Deferred |
| 4x video-4k60 | 18.0 | Deferred |

---

## Part 2: Storage Management

### 2.1 Storage Requirements

| Profile | Bitrate | Per Second | 10s | 60s |
|---------|---------|------------|-----|-----|
| video-hd | 25 Mbps | 3.125 MB/s | 31 MB | 188 MB |
| video-4k30 | 50 Mbps | 6.25 MB/s | 63 MB | 375 MB |
| video-4k60 | 100 Mbps | 12.5 MB/s | 125 MB | 750 MB |

### 2.2 Storage Query

Before each event, query Agent for available storage:

```python
# Agent endpoint
GET /system/storage

# Response
{
  "available_bytes": 5368709120,      # 5 GB free
  "temp_path": "/tmp/video_buffer",
  "min_reserved_bytes": 104857600,    # 100 MB reserved for system
  "usable_bytes": 5263851520          # available - reserved
}
```

### 2.3 Maximum Event Duration

```python
def calculate_max_event_duration(
    event_ports: List[PortConfig],
    usable_bytes: int,
    safety_margin: float = 0.8  # Use only 80% of available
) -> int:
    """Calculate max duration before storage fills up."""

    video_ports = [p for p in event_ports if is_video_profile(p.traffic_type)]
    if not video_ports:
        return 86400  # 24 hours - effectively unlimited

    # Total bytes per second for all video streams
    bytes_per_sec = sum(
        VIDEO_BITRATES_MBPS[p.traffic_type] * 1_000_000 / 8
        for p in video_ports
    )

    effective_bytes = usable_bytes * safety_margin
    return int(effective_bytes / bytes_per_sec)
```

### 2.4 Auto-Split for Long Events

When requested duration exceeds storage capacity, automatically split into sub-events:

```
User requests: Event 1, 90s, 2x video-4k30

Storage calculation:
- Available: 500 MB
- Rate: 2 x 6.25 MB/s = 12.5 MB/s
- Max duration: 500 * 0.8 / 12.5 = 32s

Auto-split result:
- Event 1 (1/3): 32s streaming + analysis
- Event 1 (2/3): 32s streaming + analysis
- Event 1 (3/3): 26s streaming + analysis
```

The event name is appended with "(1/N)", "(2/N)" etc. to indicate auto-split parts.

### 2.5 Cleanup After Analysis

After each analysis phase completes:
1. Delete buffer files: `/tmp/video_buffer/buffer_{receiver_id}.ts`
2. Verify storage reclaimed
3. Log cleanup: `Freed {bytes} from {count} buffer files`

---

## Part 3: Event Execution Flow

### 3.1 Phase Sequence

```
DEFERRED MODE EVENT FLOW
========================

PHASE 1: PRE-CHECK (before each event)
  |-- GET /system/storage
  |-- Calculate max duration for this event's video load
  |-- If duration > max: split into sub-events
  +-- Report to frontend: { requiresAnalysis, estimatedAnalysisTime }

PHASE 2: STREAMING (per sub-event)
  |-- POST /video/start-receiver { mode: "deferred" }
  |   +-- Agent: ffmpeg -i udp://... -c copy /tmp/buffer.ts
  |-- Kiosk streams video normally
  |-- No CPU-intensive decode during this phase
  +-- Buffer files grow on disk

PHASE 3: ANALYSIS (per sub-event, sequential per stream)
  |-- POST /video/{id}/analyze
  |   +-- Agent: ffmpeg -i /tmp/buffer.ts -f null - 2>&1
  |-- Poll GET /video/{id}/analyze/progress
  |   +-- { status, frames_processed, frames_total, percent }
  |-- On completion: parse results (frames, errors, PTS gaps)
  +-- On failure: prompt user [Retry] [Skip] [Abort]

PHASE 4: CLEANUP (per sub-event)
  |-- DELETE /video/{id}/buffer
  |-- Verify storage freed
  +-- Ready for next sub-event

REPEAT PHASES 2-4 for each sub-event
```

### 3.2 Buffering Phase Failures

If buffering fails during streaming:
- **Disk full**: Abort stream, cleanup partial buffer, report `storage_exhausted` error
- **Network timeout**: Keep partial buffer, attempt partial analysis or discard
- **FFmpeg crash**: Retry up to 3 times, then skip or abort

### 3.3 Timing Estimates

Analysis time depends on decode speed. When multiple streams are buffered, analyze sequentially (one at a time) to avoid CPU contention:

```python
def estimate_analysis_time(event_ports: List[PortConfig], duration: int) -> int:
    """Estimate total analysis duration for all video streams."""
    DECODE_SPEEDS = {
        "video-hd": 1.0,
        "video-4k30": 0.46,
        "video-4k60": 0.22,
    }

    total_time = 0
    for port in event_ports:
        if is_video_profile(port.traffic_type):
            decode_speed = DECODE_SPEEDS.get(port.traffic_type, 1.0)
            total_time += duration / decode_speed
    return int(total_time)
```

| Profile | 10s Stream | Analysis Time |
|---------|------------|---------------|
| video-hd | 10s | ~10s |
| video-4k30 | 10s | ~22s |
| video-4k60 | 10s | ~45s |
| 2x video-4k30 | 10s | ~44s (sequential) |

---

## Part 4: Agent API Extensions

### 4.1 Storage Endpoint

```python
@router.get("/system/storage")
async def get_storage_info() -> dict:
    """Get available storage for video buffering."""

    temp_path = "/tmp/video_buffer"
    os.makedirs(temp_path, exist_ok=True)

    stat = os.statvfs(temp_path)
    available = stat.f_frsize * stat.f_bavail
    reserved = 100 * 1024 * 1024  # 100 MB

    return {
        "available_bytes": available,
        "temp_path": temp_path,
        "min_reserved_bytes": reserved,
        "usable_bytes": max(0, available - reserved),
    }
```

### 4.2 Modified Start Receiver

```python
@router.post("/video/start-receiver")
async def start_video_receiver(
    port: int,
    duration: int,
    profile: str,
    mode: str = "realtime",  # NEW: "realtime" | "deferred"
) -> dict:
    """Start video receiver.

    Args:
        mode: "realtime" for live decode, "deferred" for buffer-to-disk
    """
    receiver_id = generate_uuid()

    if mode == "deferred":
        # Buffer to file, no decode
        # Larger fifo_size (5MB) for deferred mode - no decode CPU pressure
        buffer_path = f"/tmp/video_buffer/buffer_{receiver_id}.ts"
        cmd = [
            "ffmpeg", "-y",
            "-i", f"udp://0.0.0.0:{port}?fifo_size=5000000",
            "-c", "copy",  # No transcode, just copy
            buffer_path,
        ]
    else:
        # Real-time decode (existing SOW-040 behavior)
        cmd = [...]

    return {
        "receiver_id": receiver_id,
        "status": "buffering" if mode == "deferred" else "listening",
        "mode": mode,
        "buffer_path": buffer_path if mode == "deferred" else None,
    }
```

### 4.3 Analyze Buffer Endpoint

```python
@router.post("/video/{receiver_id}/analyze")
async def start_analysis(receiver_id: str) -> dict:
    """Start analysis of buffered video."""
    session = get_session(receiver_id)

    # Validate buffer file
    if not session.buffer_path or not os.path.exists(session.buffer_path):
        raise HTTPException(404, "Buffer file not found")

    file_size = os.path.getsize(session.buffer_path)
    if file_size == 0:
        raise HTTPException(400, "Buffer file is empty")

    # Estimate frames from file size and profile
    profile = VIDEO_PROFILES.get(session.profile, {})
    bitrate_bps = profile.get("bitrate_mbps", 25) * 1_000_000
    fps = profile.get("fps", 30)
    estimated_duration = file_size * 8 / bitrate_bps
    frames_total = int(estimated_duration * fps)

    session.frames_total = frames_total
    session.analysis_status = "analyzing"

    # Start background analysis task
    asyncio.create_task(analyze_buffer(session))

    return {
        "receiver_id": receiver_id,
        "status": "analyzing",
        "buffer_size_bytes": file_size,
        "frames_total": frames_total,
    }

@router.get("/video/{receiver_id}/analyze/progress")
async def get_analysis_progress(receiver_id: str) -> dict:
    """Get analysis progress."""
    session = get_session(receiver_id)

    return {
        "receiver_id": receiver_id,
        "status": session.analysis_status,  # "analyzing" | "completed" | "failed"
        "frames_processed": session.frames_processed,
        "frames_total": session.frames_total,
        "percent": session.analysis_percent,
        "error": session.analysis_error,
    }

@router.post("/video/{receiver_id}/analyze/retry")
async def retry_analysis(receiver_id: str) -> dict:
    """Retry failed analysis."""
    ...

@router.post("/video/{receiver_id}/analyze/skip")
async def skip_analysis(receiver_id: str) -> dict:
    """Skip analysis and return partial/no results."""
    ...
```

### 4.4 Buffer Cleanup Endpoint

```python
@router.delete("/video/{receiver_id}/buffer")
async def delete_buffer(receiver_id: str) -> dict:
    """Delete buffer file and free storage."""
    session = get_session(receiver_id)

    bytes_freed = 0
    if session.buffer_path and os.path.exists(session.buffer_path):
        bytes_freed = os.path.getsize(session.buffer_path)
        os.remove(session.buffer_path)

    return {
        "receiver_id": receiver_id,
        "bytes_freed": bytes_freed,
    }
```

---

## Part 5: Frontend Integration (Minimal UI Changes)

### 5.1 Extended TimelineEvent Interface

Add optional fields to existing interface (backward compatible):

```typescript
interface TimelineEvent {
  time: number;
  name: string;
  channelConfigs: ChannelConfig[];
  // NEW: Optional analysis metadata
  requiresAnalysis?: boolean;
  estimatedAnalysisTime?: number;  // seconds
  isAutoSplitPart?: boolean;
  autoSplitInfo?: {
    partNumber: number;
    totalParts: number;
    originalEventName: string;
  };
}
```

### 5.2 Warning Banner (Using Existing Component)

Display when test plan requires deferred analysis using existing `WarningBanner` component:

```tsx
<WarningBanner
  variant="info"
  message="Deferred video analysis required. Video will be buffered and analyzed after each event."
  visible={planRequiresDeferred}
/>
```

Extended message shown in timeline panel or popup:

```
This test includes video load (3.2x) exceeding real-time capacity.
Video analysis will run after streaming completes.

Timeline Impact:
- Event 1: 40s stream + ~88s analysis
- Event 2: 15s (no video)

Total: 2m 23s (streaming: 55s + analysis: 88s)
Storage: up to 375 MB (cleared between events)
```

### 5.3 Timeline Visualization (Minimal Changes)

Add analysis markers to existing timeline using emoji overlay:

```
Standard event (no video):
[start]═══════●═══════●═══════[end]
              Event1   Event2

Event with deferred analysis:
[start]═══════●🔍═════●═══════[end]
              Event1  Event2
              + analysis
```

The `🔍` marker appears after events requiring deferred analysis.
Tapping the marker shows analysis time estimate in existing EventInfoPopup.

### 5.4 Time Display During Analysis

Replace elapsed/duration display during analysis phase:

```
Normal:     ▶ 0:45/5:00
Analysis:   🔍 Analyzing: 45% (135/300 frames)
```

### 5.5 Analysis Progress (Inline)

During analysis phase, show progress in the time display area:

```tsx
// When testPhase === 'analyzing'
<span className="text-blue-400">
  🔍 Analyzing: {percent}% ({framesProcessed}/{framesTotal})
</span>
```

### 5.6 Failure Dialog

On analysis failure, show options using existing modal patterns:

```tsx
<ConfirmDialog
  title="Analysis Failed"
  message={`Error analyzing video on port ${port}: ${error}`}
  actions={[
    { label: "Retry", onClick: handleRetry, variant: "primary" },
    { label: "Skip", onClick: handleSkip, variant: "secondary" },
    { label: "Abort Test", onClick: handleAbort, variant: "danger" },
  ]}
/>
```

---

## Part 6: Results Integration

### 6.1 Metrics Response

Deferred analysis produces the same metrics as real-time (SOW-040 compatible):

```json
{
  "port": "port1",
  "trafficType": "video-4k30",
  "throughputMbps": 49.2,
  "status": "healthy",
  "videoMetrics": {
    "framesSent": 300,
    "framesReceived": 298,
    "framesDecoded": 298,
    "decodeErrors": 0,
    "frameLossPercent": 0.67,
    "ptsGaps": [],
    "gopSize": 30,
    "avgBitrateKbps": 49200,
    "profile": "video-4k30",
    "analysisMode": "deferred",
    "analysisDuration": 21.5
  }
}
```

### 6.2 Additional Fields

| Field | Type | Description |
|-------|------|-------------|
| `analysisMode` | string | "realtime" or "deferred" |
| `analysisDuration` | number | Seconds spent in analysis phase |
| `bufferSizeBytes` | number | Size of buffer file (deferred only) |

### 6.3 Sub-Event Result Aggregation

When an event is split into parts, aggregate results:

```python
def aggregate_sub_event_results(sub_results: List[dict]) -> dict:
    """Aggregate results from auto-split sub-events."""
    return {
        "framesSent": sum(r["framesSent"] for r in sub_results),
        "framesReceived": sum(r["framesReceived"] for r in sub_results),
        "framesDecoded": sum(r["framesDecoded"] for r in sub_results),
        "decodeErrors": sum(r["decodeErrors"] for r in sub_results),
        "frameLossPercent": calculate_from_totals(...),
        "ptsGaps": concatenate_with_offset(...),
        "analysisDuration": sum(r["analysisDuration"] for r in sub_results),
        "subEventCount": len(sub_results),
    }
```

---

## Part 7: Edge Cases

### 7.1 Agent Disconnection During Analysis

If Kiosk loses connection to Agent during analysis:

1. Retry connection up to 3 times with exponential backoff
2. If Agent reconnects, resume polling (analysis continues on Agent)
3. If Agent unreachable after retries, show "Agent Disconnected" dialog
4. User options: Wait & Retry, Skip, Abort

### 7.2 Buffer File Corruption

Before analysis, validate buffer file:

```python
# Check file exists and has content
if not os.path.exists(buffer_path):
    raise HTTPException(404, "Buffer file not found")

if os.path.getsize(buffer_path) == 0:
    raise HTTPException(400, "Buffer file is empty")

# Optionally verify MPEG-TS container integrity
# ffprobe -v error -i buffer.ts
```

### 7.3 Disk Speed Limitations

SD cards on Raspberry Pi may have write speeds below 12.5 MB/s (video-4k60 rate).

When storage is queried, also check write speed capability and warn if video rate exceeds it.

---

## Part 8: Configuration

### 8.1 Agent Configuration

```json
{
  "video_buffer": {
    "temp_path": "/tmp/video_buffer",
    "min_reserved_bytes": 104857600,
    "max_buffer_size_bytes": 1073741824,
    "cleanup_on_startup": true
  }
}
```

### 8.2 Kiosk Configuration

```json
{
  "deferred_analysis": {
    "enabled": true,
    "load_threshold": 1.0,
    "storage_safety_margin": 0.8,
    "progress_poll_interval_ms": 500
  }
}
```

---

## Part 9: Test Specifications

### DVA-1: Single 4K Stream Triggers Deferred Mode
```
Setup: 1x video-4k30 on port1
Expected: mode="deferred", analysis phase after streaming
Verify: Metrics match real-time equivalent
```

### DVA-2: Multiple HD Streams Trigger Deferred Mode
```
Setup: 2x video-hd on port1, port2
Expected: mode="deferred" (load=2.0)
Verify: Both streams analyzed sequentially, metrics accurate
```

### DVA-3: Auto-Split Long Event
```
Setup: 90s event, 2x video-4k30, 500MB storage
Expected: Split into 3 sub-events (~32s each)
Verify:
  - Each sub-event streams then analyzes
  - Storage cleared after each sub-event analysis
  - Total storage used never exceeds limit
  - Event names show "(1/3)", "(2/3)", "(3/3)"
```

### DVA-4: Storage Exhaustion Prevention
```
Setup: Request duration exceeding storage
Expected: Auto-split or warning
Verify: Never fills disk completely
```

### DVA-5: Analysis Failure Recovery
```
Setup: Corrupt buffer file mid-analysis
Expected: Failure dialog with Retry/Skip/Abort
Verify: Retry works, Skip continues test
```

### DVA-6: Cleanup After Analysis
```
Setup: Complete deferred analysis
Expected: Buffer files deleted
Verify: Storage reclaimed, verified via /system/storage
```

### DVA-7: Progress Reporting
```
Setup: Long 4K analysis
Expected: Progress updates every 500ms
Verify: Percent, frames_processed accurate
```

### DVA-8: Mixed Mode Test Plan
```
Setup: Event 1 with 1x video-hd (real-time), Event 2 with 2x video-hd (deferred)
Expected: Event 1 uses real-time analysis, Event 2 uses deferred
Verify: Both events complete successfully with appropriate modes
```

### DVA-9: Cancel Analysis
```
Setup: Start 4K analysis (long duration)
Action: User clicks cancel
Expected: Analysis process terminated, partial results discarded
Verify: Buffer file cleaned up, test can continue
```

---

## Acceptance Criteria

### Must Pass
1. [ ] 4K streams (video-4k30, video-4k60) automatically use deferred mode
2. [ ] Multiple HD streams (load > 1.0) use deferred mode
3. [ ] Storage queried before each event
4. [ ] Long events auto-split based on storage
5. [ ] Analysis produces same metrics as real-time (SOW-040 compatible)
6. [ ] Buffer files cleaned up after analysis
7. [ ] Progress reported during analysis
8. [ ] Retry/Skip options on failure
9. [ ] Timeline shows analysis indicator (🔍) after video events

### Should Pass
1. [ ] Accurate time estimates for analysis
2. [ ] Warning banner with timeline impact
3. [ ] Storage never exhausted during test
4. [ ] Agent disconnection recovery

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-11 | Claude | Initial specification |
| 1.1 | 2026-01-11 | Claude | Address SOW checker feedback, align profile names with SOW-040 (video-4k30), minimize UI changes, add edge cases |
