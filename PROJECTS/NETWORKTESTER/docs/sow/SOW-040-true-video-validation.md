# SOW-040: True Video Validation Testing

## Overview

This specification replaces the bandwidth-simulation approach for video traffic types with actual video streaming and frame-level validation. When a user selects `video-hd` or `video-4k30`, the system will stream real encoded video data and validate frame integrity on the receiving end.

## Objectives

1. Stream actual H.264 encoded video test patterns
2. Validate frame integrity on the agent (receiver) side
3. Detect and report frame loss, corruption, and decode errors
4. Maintain backward compatibility with existing load test API
5. Provide video-specific metrics (frame loss rate, not just packet loss)

---

## Part 1: Architecture

### 1.1 Current vs Proposed

| Aspect | Current (Bandwidth Sim) | Proposed (True Video) |
|--------|------------------------|----------------------|
| Sender | iperf3 client with `-b 25M` | FFmpeg streaming H.264 via MPEG-TS/UDP |
| Receiver | iperf3 server | FFmpeg receiver + frame counter |
| Data | Random UDP packets | Encoded video frames with PTS metadata |
| Validation | Packet arrival count | Frame count + decode success + PTS gaps |
| Metrics | throughput, packet loss | frame loss, decode errors, frame jitter |

### 1.2 Data Flow

```
KIOSK (Sender)                              AGENT (Receiver)
┌─────────────────────┐                     ┌─────────────────────┐
│ Video Test Pattern  │                     │ Video Receiver      │
│ Generator (FFmpeg)  │                     │ (FFmpeg)            │
│                     │                     │                     │
│ - SMPTE color bars  │   MPEG-TS/UDP      │ - Receive stream    │
│ - Frame counter     │ ──────────────────►│ - Decode H.264      │
│   (drawtext filter) │   Port 5210-5219   │ - Count frames      │
│ - PTS timestamps    │                     │ - Detect PTS gaps   │
└─────────────────────┘                     └─────────────────────┘
         │                                           │
         ▼                                           ▼
┌─────────────────────┐                     ┌─────────────────────┐
│ Sender Report       │                     │ Validation Results  │
│ - frames_sent: N    │◄────────────────────│ - frames_received   │
│ - duration          │   Results API       │ - decode_errors     │
│ - bytes_sent        │                     │ - pts_gaps          │
└─────────────────────┘                     └─────────────────────┘
```

### 1.3 Video Profiles

| Profile | Resolution | FPS | Bitrate | Codec | Pi4 Support |
|---------|------------|-----|---------|-------|-------------|
| `video-hd` | 1920x1080 | 30 | 25 Mbps | H.264 | ✅ Full |
| `video-4k30` | 3840x2160 | 30 | 50 Mbps | H.264 | ✅ Full |
| `video-4k60` | 3840x2160 | 60 | 100 Mbps | H.264 | ⚠️ Best-effort* |

**\*Pi4 Hardware Limitation:** The Raspberry Pi 4's VideoCore VI hardware encoder maxes out at 1080p60 or 4K30. The `video-4k60` profile will attempt software encoding but may drop frames under load. For reliable 4K60 testing, use x86 hardware.

### 1.4 Port Allocation

To avoid conflicts with iperf3 (ports 5201-5209), video streaming uses:

| Service | Port Range | Notes |
|---------|------------|-------|
| iperf3 | 5201-5209 | Existing bandwidth tests |
| Video streaming | 5210-5219 | New video validation |

---

## Part 2: Coordination Protocol

### 2.1 Sequence Diagram

```
    KIOSK                                      AGENT
      │                                          │
      │  1. POST /video/start-receiver           │
      │     {port: 5210, duration: 10,           │
      │      profile: "video-hd"}                │
      │ ────────────────────────────────────────►│
      │                                          │
      │  2. Response: {receiver_id: "abc123",    │
      │                status: "listening"}      │
      │ ◄────────────────────────────────────────│
      │                                          │
      │  3. Start FFmpeg streaming               │
      │     (MPEG-TS/UDP to port 5210)           │
      │ ═══════════════════════════════════════►│
      │     ... video frames flowing ...         │
      │ ═══════════════════════════════════════►│
      │                                          │
      │  (duration elapses, FFmpeg stops)        │
      │                                          │
      │  4. GET /video/abc123/results            │
      │ ────────────────────────────────────────►│
      │                                          │
      │  5. Response: {frames_received: 298,     │
      │                frames_expected: 300,     │
      │                decode_errors: 0, ...}    │
      │ ◄────────────────────────────────────────│
      │                                          │
```

### 2.2 Startup Synchronization

To handle receiver startup delay:

1. Kiosk calls Agent's `/video/start-receiver` endpoint
2. Agent starts FFmpeg receiver, waits until listening
3. Agent returns `status: "listening"` only when ready
4. Kiosk waits 500ms additional buffer before starting stream
5. Kiosk starts FFmpeg streamer

### 2.3 Frames Expected Calculation

`frames_expected` is provided by the **sender** after streaming completes:

```python
# Sender reports actual frames sent (from FFmpeg stats)
sender_result = {
    "frames_sent": 298,  # Actual frames encoded and sent
    "duration_actual": 9.93,  # May differ slightly from requested
}

# This is passed to receiver for comparison
receiver_result["frames_expected"] = sender_result["frames_sent"]
```

**Not** calculated as `duration * fps` because:
- Encoder may drop frames under load
- Duration may not be exact
- Only actual sent frames should be expected

---

## Part 3: Frame Validation Method

### 3.1 Validation Approach (No OCR Required)

Instead of OCR-based frame number reading, we use **FFmpeg's frame counting and PTS analysis**:

| Method | What It Detects | How |
|--------|-----------------|-----|
| Frame Count | Missing frames | Compare `frames_received` vs `frames_sent` |
| Decode Success | Corrupted frames | FFmpeg reports decode errors |
| PTS Gaps | Discontinuities | Analyze presentation timestamps |
| Bitrate | Throughput | Measure received bits/second |

### 3.2 FFmpeg Receiver Command

```bash
# Receive MPEG-TS stream, decode, count frames
ffmpeg -i udp://0.0.0.0:5210?fifo_size=1000000 \
  -c:v rawvideo -f null - \
  -vstats_file /tmp/vstats.log \
  2>&1 | tee /tmp/ffmpeg_receiver.log
```

Parse output for:
- `frame=` count (frames successfully decoded)
- Error messages (decode failures)
- `speed=` (processing rate)

### 3.3 Metrics Extraction

```python
def parse_ffmpeg_output(log_path: str) -> dict:
    """Parse FFmpeg receiver output for metrics."""
    # Example FFmpeg output line:
    # frame=  298 fps= 30 q=-0.0 Lsize=N/A time=00:00:09.93 bitrate=N/A speed=1x

    with open(log_path) as f:
        content = f.read()

    # Extract frame count
    match = re.search(r'frame=\s*(\d+)', content)
    frames_received = int(match.group(1)) if match else 0

    # Count decode errors
    decode_errors = content.count('error') + content.count('Error')

    return {
        "frames_received": frames_received,
        "decode_errors": decode_errors,
    }
```

### 3.4 PTS Gap Detection

```python
def detect_pts_gaps(vstats_path: str, fps: int) -> list:
    """Detect missing frames via PTS gaps.

    Expected PTS increment = 1/fps seconds
    If gap > 1.5 * expected, frames were lost.
    """
    expected_increment = 1.0 / fps
    threshold = expected_increment * 1.5

    gaps = []
    prev_pts = None

    for line in open(vstats_path):
        pts = extract_pts(line)
        if prev_pts and (pts - prev_pts) > threshold:
            missing_count = int((pts - prev_pts) / expected_increment) - 1
            gaps.append({
                "after_pts": prev_pts,
                "gap_duration": pts - prev_pts,
                "estimated_missing": missing_count,
            })
        prev_pts = pts

    return gaps
```

---

## Part 4: Kiosk Implementation (Sender)

### 4.1 New Service: VideoStreamService

**Location:** `packages/kiosk-backend/src/services/video_stream.py`

```python
class VideoStreamService:
    """Service for streaming video test patterns."""

    async def start_stream(
        self,
        target_ip: str,
        port: int,
        profile: str,  # "video-hd", "video-4k30", "video-4k60"
        duration: int,
        namespace: str = None,
    ) -> dict:
        """Start video stream to target.

        Returns:
            dict with frames_sent, bytes_sent, duration_actual
        """

    def stop_stream(self) -> None:
        """Stop current stream."""

    def get_stream_stats(self) -> dict:
        """Get current stream statistics."""
```

### 4.2 Profile Configurations

```python
VIDEO_STREAM_PROFILES = {
    "video-hd": {
        "resolution": "1920x1080",
        "fps": 30,
        "bitrate": "25M",
        "gop_size": 30,  # 1-second I-frame interval
        "preset": "ultrafast",
        "tune": "zerolatency",
    },
    "video-4k30": {
        "resolution": "3840x2160",
        "fps": 30,
        "bitrate": "50M",
        "gop_size": 30,
        "preset": "ultrafast",
        "tune": "zerolatency",
    },
    "video-4k60": {
        "resolution": "3840x2160",
        "fps": 60,
        "bitrate": "100M",
        "gop_size": 60,
        "preset": "ultrafast",
        "tune": "zerolatency",
        "pi4_warning": "May drop frames on Raspberry Pi 4",
    },
}
```

### 4.3 FFmpeg Sender Command

```bash
# Generate test pattern and stream via MPEG-TS/UDP
ffmpeg -f lavfi -i "testsrc2=size=1920x1080:rate=30:duration=10" \
  -vf "drawtext=text='FRAME %{frame_num}':fontsize=72:x=10:y=10:fontcolor=white" \
  -c:v libx264 -preset ultrafast -tune zerolatency \
  -g 30 -keyint_min 30 \
  -b:v 25M -maxrate 25M -bufsize 50M \
  -f mpegts udp://AGENT_IP:5210?pkt_size=1316
```

Key parameters:
- `-g 30 -keyint_min 30`: GOP size = 30 frames (1 second at 30fps)
- `-f mpegts`: MPEG-TS container (better for UDP than raw H.264)
- `?pkt_size=1316`: Standard MPEG-TS packet size for UDP

---

## Part 5: Agent Implementation (Receiver)

### 5.1 New Service: VideoValidator

**Location:** `packages/agent/src/services/video_validator.py`

```python
class VideoValidator:
    """Service for receiving and validating video streams."""

    async def start_receiver(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> str:
        """Start video receiver.

        Returns:
            receiver_id for status queries
        """

    async def wait_for_completion(self, receiver_id: str) -> None:
        """Wait for receiver to finish."""

    async def get_results(self, receiver_id: str, frames_sent: int) -> dict:
        """Get validation results.

        Args:
            receiver_id: Receiver session ID
            frames_sent: Number of frames sender reports sending

        Returns:
            Video metrics dict
        """

    def stop_receiver(self, receiver_id: str) -> None:
        """Stop receiver."""
```

### 5.2 Agent API Endpoints

```python
@router.post("/video/start-receiver")
async def start_video_receiver(
    port: int = Body(...),
    duration: int = Body(...),
    profile: str = Body(...),
) -> dict:
    """Start video receiver on specified port.

    Returns:
        {receiver_id: str, status: "listening", port: int}
    """

@router.post("/video/{receiver_id}/results")
async def get_video_results(
    receiver_id: str,
    frames_sent: int = Body(...),
) -> dict:
    """Get validation results for receiver.

    Args:
        frames_sent: Number of frames the sender actually sent
    """

@router.post("/video/{receiver_id}/stop")
async def stop_video_receiver(receiver_id: str) -> dict:
    """Stop video receiver."""
```

---

## Part 6: Metrics & Response Format

### 6.1 Video Test Metrics

```python
{
    "port": "port1",
    "trafficType": "video-hd",
    "throughputMbps": 24.8,
    "status": "healthy",
    # Existing metrics (still available)
    "jitterMs": None,  # Not applicable for video (use frameJitterMs)
    "lossPercent": None,  # Not applicable (use frameLossPercent)
    # Video-specific metrics
    "videoMetrics": {
        "framesSent": 300,        # From sender
        "framesReceived": 298,    # From receiver
        "framesDecoded": 298,     # Successfully decoded
        "decodeErrors": 0,        # Frames that failed to decode
        "frameLossPercent": 0.67, # (300-298)/300 * 100
        "ptsGaps": [              # Detected discontinuities
            {"afterFrame": 141, "missingCount": 2}
        ],
        "gopSize": 30,            # I-frame interval used
        "avgBitrateKbps": 24800,  # Measured bitrate
        "frameJitterMs": 2.1,     # Variance in frame intervals
        "profile": "video-hd",
    }
}
```

### 6.2 Pass/Fail Criteria

| Metric | Pass | Degraded | Fail |
|--------|------|----------|------|
| Frame Loss | <1% | 1-5% | >5% |
| Decode Errors | 0 | 1-3 | >3 |
| Bitrate Accuracy | ±10% | ±20% | >±20% |

```python
def determine_video_status(metrics: dict) -> str:
    vm = metrics.get("videoMetrics", {})

    loss = vm.get("frameLossPercent", 0)
    errors = vm.get("decodeErrors", 0)

    if loss > 5 or errors > 3:
        return "failed"
    if loss > 1 or errors > 0:
        return "degraded"
    return "healthy"
```

---

## Part 7: Configuration Requirements

### 7.1 GOP Size (I-Frame Interval)

All profiles use a GOP size equal to FPS (1-second I-frame interval):

| Profile | FPS | GOP Size | I-Frame Interval |
|---------|-----|----------|------------------|
| video-hd | 30 | 30 | 1 second |
| video-4k30 | 30 | 30 | 1 second |
| video-4k60 | 60 | 60 | 1 second |

**Rationale:** Losing an I-frame corrupts all following P/B-frames until the next I-frame. 1-second intervals limit blast radius of packet loss.

### 7.2 Time Synchronization

For accurate latency measurement, both Kiosk and Agent should be NTP-synchronized:

```bash
# Verify NTP sync
timedatectl status | grep "synchronized"
# Should show: System clock synchronized: yes
```

**Note:** If NTP is not synchronized, latency metrics will be inaccurate but frame loss detection will still work.

### 7.3 Concurrent Streams

**Current limitation:** Single video stream at a time per port.

Multiple ports can run concurrent video tests (each on different port 5210-5219), but this is CPU-intensive and may cause frame drops on Pi4.

---

## Part 8: Dependencies & Prerequisites

### 8.1 Required Software

| Component | Kiosk | Agent | Version | Notes |
|-----------|-------|-------|---------|-------|
| FFmpeg | ✅ | ✅ | 4.x+ | With libx264 |
| Python | ✅ | ✅ | 3.9+ | Existing |

**No OCR/Tesseract required** - validation uses FFmpeg frame counting.

### 8.2 Installation

```bash
# On both Kiosk and Agent (Raspberry Pi)
sudo apt-get update
sudo apt-get install -y ffmpeg

# Verify installation
ffmpeg -version | head -1
# Should show: ffmpeg version 4.x or higher
```

### 8.3 Performance Estimates (Revised)

| Profile | Pi4 Encode CPU | Pi4 Decode CPU | Feasible |
|---------|---------------|----------------|----------|
| video-hd | ~30% | ~15% | ✅ Yes |
| video-4k30 | ~60% | ~40% | ✅ Yes |
| video-4k60 | >100% | ~70% | ⚠️ May drop frames |

---

## Part 9: Implementation Plan

### Phase 1: Agent Video Receiver (2 files)
1. Create `packages/agent/src/services/video_validator.py`
2. Add routes to `packages/agent/src/routes/video.py`
3. Parse FFmpeg output for metrics

### Phase 2: Kiosk Video Streamer (2 files)
1. Create `packages/kiosk-backend/src/services/video_stream.py`
2. Implement FFmpeg streaming with test pattern
3. Track frames sent

### Phase 3: Integration (1 file)
1. Modify `load_test.py` to route video profiles to new service
2. Call Agent's video endpoints instead of iperf3
3. Merge videoMetrics into response

### Phase 4: Testing
1. Create `scripts/test-video-true-validation.sh`
2. Test frame loss detection
3. Test decode error detection

---

## Part 10: Test Specifications

### VT-1: Video HD Full Test
```bash
# Run video-hd for 10 seconds
# Expected: ~300 frames sent and received
# Expected: frameLossPercent < 1% on healthy network
# Expected: decodeErrors = 0
```

### VT-2: Video 4K30 Full Test
```bash
# Run video-4k30 for 10 seconds
# Expected: ~300 frames, throughput ~50 Mbps
# Expected: frameLossPercent < 1%
```

### VT-3: Frame Loss Detection
```bash
# Simulate packet loss with tc netem
sudo tc qdisc add dev eth0 root netem loss 5%
# Run video-hd test
# Expected: frameLossPercent ~5%
# Expected: ptsGaps array populated
sudo tc qdisc del dev eth0 root
```

### VT-4: Decode Error Handling
```bash
# Run test, verify decode errors are counted
# Intentionally corrupt stream mid-test
# Expected: decodeErrors > 0
```

### VT-5: Metrics Response Structure
```bash
# Run any video test
# Verify response contains videoMetrics object
# Verify backward-compatible fields still present
```

### VT-6: FFmpeg Fallback
```bash
# Remove FFmpeg temporarily
# Run video test
# Expected: Falls back to iperf3 with warning
```

---

## Part 11: Backward Compatibility

### 11.1 API Compatibility

Existing fields remain in response:
- `throughputMbps` ✅ (calculated from video bitrate)
- `status` ✅ (healthy/degraded/failed)

New `videoMetrics` object is **additive** - only present for video profiles.

### 11.2 Fallback Behavior

```python
async def run_video_test(port_info: dict, duration: int) -> dict:
    if not is_ffmpeg_available():
        logger.warning(
            f"FFmpeg not available, falling back to bandwidth simulation "
            f"for {port_info['traffic_type']}"
        )
        return await run_iperf3_test(port_info, duration)

    # Proceed with true video validation
    ...
```

---

## Acceptance Criteria

### Must Pass

1. [ ] video-hd streams at ~25 Mbps with H.264/MPEG-TS
2. [ ] video-4k30 streams at ~50 Mbps with H.264/MPEG-TS
3. [ ] Frame count comparison detects frame loss
4. [ ] Decode errors are detected and reported
5. [ ] videoMetrics object included in API response
6. [ ] Existing API fields still present (backward compatible)
7. [ ] Fallback to iperf3 if FFmpeg unavailable
8. [ ] Coordination sequence works (receiver starts before sender)

### Should Pass

1. [ ] PTS gap detection identifies missing frames
2. [ ] Frame jitter calculation
3. [ ] video-4k60 works on capable hardware

### Documentation

1. [ ] FFmpeg installation documented
2. [ ] Pi4 limitations for 4K60 documented
3. [ ] NTP requirement noted

---

## Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Pi4 can't encode 4K60 | Medium | Document as "best-effort", recommend 4K30 |
| FFmpeg not installed | Medium | Fallback to iperf3 with warning log |
| Receiver not ready when sender starts | High | Coordination protocol with "listening" confirmation |
| Clock drift affects latency measurement | Low | Note NTP requirement; frame loss still accurate |

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-11 | Claude | Initial specification |
| 1.1 | 2026-01-11 | Claude | Address SOW checker feedback: remove OCR, add coordination sequence, clarify frames_expected, add GOP/NTP/port allocation |
