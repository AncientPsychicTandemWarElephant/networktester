# SOW-051: Real-time iperf3 Throughput Streaming

## Overview

**Status**: IMPLEMENTED
**Priority**: HIGH
**Estimated Complexity**: Medium
**Affected Components**: Backend (iperf3_runner.py, load_test.py, session_manager.py)
**Dependencies**: SOW-036 (Event-Chunked Implementation)

## Problem Statement

Currently, the UI shows a flat "940 Mbps" line during bulk-tcp tests because:

1. iperf3 runs with `-J` (JSON mode) which outputs all data **at the end** of the test
2. During the test, the UI displays **estimated** throughput values (940 Mbps for bulk-tcp)
3. The per-second interval data is only available after iperf3 completes
4. Users see no real throughput variance until test completion

This creates a poor user experience where the throughput plot appears static and the table shows unchanging values.

## Current Architecture

```
Controller                              Agent
    │                                     │
    ├─ Start iperf3 server ──────────────>│
    │                                     │
    ├─ Run iperf3 client ─────────────────│
    │   (with -J -i 1)                    │
    │   [BLOCKING - waits for completion] │
    │                                     │
    │<─ JSON output (all at once) ────────│
    │                                     │
    ├─ Parse JSON, extract intervals      │
    │                                     │
    └─ Return results to session          │
```

The `-i 1` flag generates per-second intervals, but `-J` mode buffers everything until completion.

## Proposed Solution

### Primary Approach: `--json-stream` Mode

iperf3 supports `--json-stream` which outputs **line-delimited JSON** - each line is a complete JSON object emitted in real-time. This is superior to text parsing because:

- No regex required - standard JSON parsing
- Structured data with all fields (throughput, retransmissions, jitter, loss)
- Works identically for TCP and UDP
- Less fragile than text parsing

### Fallback Approach: Text Parsing

If `--json-stream` is not available (older iperf3 versions), fall back to parsing text output with `-i 1` (no `-J` flag).

### New Architecture

```
Controller                              Agent
    │                                     │
    ├─ Start iperf3 server ──────────────>│
    │                                     │
    ├─ Run iperf3 client ─────────────────│
    │   (with --json-stream -i 1)         │
    │                                     │
    │   ┌─ Read stdout line-by-line ──────│
    │   │  Parse JSON: {"interval": {...}}│
    │   │  Extract throughput_mbps        │
    │   │  Update session.live_metrics    │
    │   │                                 │
    │   │  Next line...                   │
    │   │  Update session.live_metrics    │
    │   │                                 │
    │   └─ Continue until completion      │
    │                                     │
    └─ Return final results to session    │
```

## Requirements

### REQ-1: JSON Stream Parsing

Add a JSON stream parser to `iperf3_runner.py`:

```python
from typing import Any, Optional
import json
import logging

logger = logging.getLogger(__name__)

def parse_json_stream_line(line: str) -> Optional[dict[str, Any]]:
    """Parse a single line from iperf3 --json-stream output.

    The --json-stream output emits one JSON object per line:
    - Start object: {"start": {...}}
    - Interval objects: {"intervals": [{"sum": {"bits_per_second": ...}}]}
    - End object: {"end": {...}}

    Args:
        line: A single line from iperf3 stdout

    Returns:
        Parsed interval data or None if not an interval line
    """
    line = line.strip()
    if not line:
        return None

    try:
        data = json.loads(line)
    except json.JSONDecodeError as e:
        logger.debug(f"Non-JSON line from iperf3: {line[:100]}")
        return None

    # Extract interval data if present
    if "intervals" in data:
        intervals = data["intervals"]
        if intervals and len(intervals) > 0:
            interval = intervals[0]
            sum_data = interval.get("sum", {})

            result = {
                "start": sum_data.get("start", 0),
                "end": sum_data.get("end", 0),
                "throughput_mbps": round(sum_data.get("bits_per_second", 0) / 1_000_000, 2),
                "bytes": sum_data.get("bytes", 0),
                "retransmits": sum_data.get("retransmits"),  # TCP only
                "jitter_ms": sum_data.get("jitter_ms"),      # UDP only
                "lost_packets": sum_data.get("lost_packets"),  # UDP only
                "packets": sum_data.get("packets"),          # UDP only
            }
            return result

    return None
```

### REQ-2: Text Output Parsing (Fallback)

Add text parsing as fallback for older iperf3 versions:

```python
import re

# TCP format: "[  5]   0.00-1.00   sec   112 MBytes   941 Mbits/sec    0   3.01 MBytes"
# UDP format: "[  5]   0.00-1.00   sec   112 MBytes   941 Mbits/sec  0.023 ms  0/1000 (0%)"
TCP_INTERVAL_PATTERN = re.compile(
    r'\[\s*\d+\]\s+'                          # Stream ID: [  5]
    r'(\d+\.?\d*)-(\d+\.?\d*)\s+sec\s+'       # Interval: 0.00-1.00 sec
    r'[\d.]+\s+[KMG]?Bytes\s+'                # Transfer: 112 MBytes
    r'([\d.]+)\s+([KMG]?)bits/sec'            # Bitrate: 941 Mbits/sec
)

UDP_INTERVAL_PATTERN = re.compile(
    r'\[\s*\d+\]\s+'                          # Stream ID: [  5]
    r'(\d+\.?\d*)-(\d+\.?\d*)\s+sec\s+'       # Interval: 0.00-1.00 sec
    r'[\d.]+\s+[KMG]?Bytes\s+'                # Transfer: 112 MBytes
    r'([\d.]+)\s+([KMG]?)bits/sec\s+'         # Bitrate: 941 Mbits/sec
    r'([\d.]+)\s+ms\s+'                       # Jitter: 0.023 ms
    r'(\d+)/(\d+)'                            # Lost/Total packets: 0/1000
)

def parse_text_interval_line(line: str, is_udp: bool = False) -> Optional[dict[str, Any]]:
    """Parse a single iperf3 text interval output line.

    Args:
        line: A single line from iperf3 stdout
        is_udp: True if UDP test (different output format)

    Returns:
        Parsed interval data or None if not an interval line
    """
    if is_udp:
        match = UDP_INTERVAL_PATTERN.search(line)
        if match:
            value = float(match.group(3))
            unit = match.group(4)
            multipliers = {'': 1e-6, 'K': 1e-3, 'M': 1, 'G': 1000}
            throughput_mbps = value * multipliers.get(unit, 1)

            return {
                "start": float(match.group(1)),
                "end": float(match.group(2)),
                "throughput_mbps": round(throughput_mbps, 2),
                "jitter_ms": float(match.group(5)),
                "lost_packets": int(match.group(6)),
                "packets": int(match.group(7)),
            }
    else:
        match = TCP_INTERVAL_PATTERN.search(line)
        if match:
            value = float(match.group(3))
            unit = match.group(4)
            multipliers = {'': 1e-6, 'K': 1e-3, 'M': 1, 'G': 1000}
            throughput_mbps = value * multipliers.get(unit, 1)

            return {
                "start": float(match.group(1)),
                "end": float(match.group(2)),
                "throughput_mbps": round(throughput_mbps, 2),
            }

    # Log unparsed lines for debugging (but not headers/blank lines)
    if line.strip() and not line.startswith('-') and 'Interval' not in line:
        logger.debug(f"Unparsed iperf3 line: {line.strip()[:80]}")

    return None
```

### REQ-3: Streaming Process Execution

Add streaming execution functions that support both JSON stream and text fallback:

```python
from typing import Callable, Awaitable, Optional, Any
import asyncio

# Type alias for interval callback - supports both sync and async
IntervalCallback = Callable[[dict[str, Any]], Awaitable[None] | None]

async def run_tcp_test_streaming(
    server_ip: str,
    port: int,
    duration: int,
    parallel: int = 4,
    namespace: Optional[str] = None,
    bind_ip: Optional[str] = None,
    on_interval: Optional[IntervalCallback] = None,
) -> dict[str, Any]:
    """Run TCP throughput test with real-time interval streaming.

    Attempts --json-stream first, falls back to text parsing if unavailable.

    Args:
        server_ip: iperf3 server IP
        port: iperf3 server port
        duration: Test duration in seconds
        parallel: Number of parallel streams
        namespace: Network namespace (optional)
        bind_ip: Bind address (optional)
        on_interval: Callback for each interval (called with throughput data)

    Returns:
        dict with throughput_mbps, intervals, min_mbps, max_mbps
    """
    iperf3_path = shutil.which("iperf3")
    if not iperf3_path:
        raise Iperf3RunnerError("iperf3 not found")

    # Try --json-stream first
    use_json_stream = await _check_json_stream_support(iperf3_path)

    if use_json_stream:
        cmd = [iperf3_path, "-c", server_ip, "-p", str(port),
               "-t", str(duration), "-P", str(parallel),
               "-i", "1", "--json-stream"]
        parser = parse_json_stream_line
    else:
        # Fallback to text parsing
        cmd = [iperf3_path, "-c", server_ip, "-p", str(port),
               "-t", str(duration), "-P", str(parallel), "-i", "1"]
        parser = lambda line: parse_text_interval_line(line, is_udp=False)

    if bind_ip:
        cmd.extend(["-B", bind_ip])

    if namespace:
        cmd = ["sudo", "ip", "netns", "exec", namespace] + cmd

    logger.info(f"Running TCP streaming test: {' '.join(cmd)}")

    intervals = []
    unparsed_count = 0

    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        async for line in process.stdout:
            line_str = line.decode('utf-8', errors='ignore')
            interval = parser(line_str)

            if interval:
                intervals.append(interval)
                if on_interval:
                    # Support both sync and async callbacks
                    result = on_interval(interval)
                    if asyncio.iscoroutine(result):
                        await result
            else:
                unparsed_count += 1

        await process.wait()

        if unparsed_count > duration * 2:  # More than 2 unparsed lines per second
            logger.warning(f"High unparsed line count: {unparsed_count}")

        if process.returncode != 0:
            stderr = await process.stderr.read()
            raise Iperf3RunnerError(f"iperf3 failed: {stderr.decode()}")

    except Exception as e:
        logger.error(f"Streaming test failed: {e}")
        raise Iperf3RunnerError(f"Streaming test failed: {e}")

    # Calculate final results
    if intervals:
        throughputs = [i['throughput_mbps'] for i in intervals]
        return {
            'throughput_mbps': round(sum(throughputs) / len(throughputs), 2),
            'intervals': intervals,
            'min_mbps': round(min(throughputs), 2),
            'max_mbps': round(max(throughputs), 2),
        }

    return {'throughput_mbps': 0, 'intervals': [], 'error': 'No intervals captured'}


async def run_udp_test_streaming(
    server_ip: str,
    port: int,
    duration: int,
    bandwidth: str = "1G",
    namespace: Optional[str] = None,
    bind_ip: Optional[str] = None,
    on_interval: Optional[IntervalCallback] = None,
) -> dict[str, Any]:
    """Run UDP test with real-time interval streaming.

    Similar to TCP but includes jitter and packet loss metrics.

    Args:
        server_ip: iperf3 server IP
        port: iperf3 server port
        duration: Test duration in seconds
        bandwidth: Target bandwidth (e.g., "1G", "500M")
        namespace: Network namespace (optional)
        bind_ip: Bind address (optional)
        on_interval: Callback for each interval

    Returns:
        dict with throughput_mbps, jitter_ms, loss_percent, intervals
    """
    iperf3_path = shutil.which("iperf3")
    if not iperf3_path:
        raise Iperf3RunnerError("iperf3 not found")

    use_json_stream = await _check_json_stream_support(iperf3_path)

    if use_json_stream:
        cmd = [iperf3_path, "-c", server_ip, "-p", str(port),
               "-u", "-t", str(duration), "-b", bandwidth,
               "-i", "1", "--json-stream"]
        parser = parse_json_stream_line
    else:
        cmd = [iperf3_path, "-c", server_ip, "-p", str(port),
               "-u", "-t", str(duration), "-b", bandwidth, "-i", "1"]
        parser = lambda line: parse_text_interval_line(line, is_udp=True)

    if bind_ip:
        cmd.extend(["-B", bind_ip])

    if namespace:
        cmd = ["sudo", "ip", "netns", "exec", namespace] + cmd

    logger.info(f"Running UDP streaming test: {' '.join(cmd)}")

    intervals = []

    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        async for line in process.stdout:
            line_str = line.decode('utf-8', errors='ignore')
            interval = parser(line_str)

            if interval:
                intervals.append(interval)
                if on_interval:
                    result = on_interval(interval)
                    if asyncio.iscoroutine(result):
                        await result

        await process.wait()

        if process.returncode != 0:
            stderr = await process.stderr.read()
            raise Iperf3RunnerError(f"iperf3 failed: {stderr.decode()}")

    except Exception as e:
        logger.error(f"Streaming UDP test failed: {e}")
        raise Iperf3RunnerError(f"Streaming UDP test failed: {e}")

    # Calculate final results including UDP-specific metrics
    if intervals:
        throughputs = [i['throughput_mbps'] for i in intervals]
        jitters = [i.get('jitter_ms', 0) for i in intervals if i.get('jitter_ms') is not None]
        total_lost = sum(i.get('lost_packets', 0) for i in intervals)
        total_packets = sum(i.get('packets', 0) for i in intervals)

        return {
            'throughput_mbps': round(sum(throughputs) / len(throughputs), 2),
            'min_mbps': round(min(throughputs), 2),
            'max_mbps': round(max(throughputs), 2),
            'jitter_ms': round(sum(jitters) / len(jitters), 3) if jitters else 0,
            'loss_percent': round(total_lost / total_packets * 100, 2) if total_packets > 0 else 0,
            'lost_packets': total_lost,
            'total_packets': total_packets,
            'intervals': intervals,
        }

    return {'throughput_mbps': 0, 'intervals': [], 'error': 'No intervals captured'}


async def _check_json_stream_support(iperf3_path: str) -> bool:
    """Check if iperf3 supports --json-stream option.

    Args:
        iperf3_path: Path to iperf3 binary

    Returns:
        True if --json-stream is supported
    """
    try:
        process = await asyncio.create_subprocess_exec(
            iperf3_path, "--help",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await process.communicate()
        return b"--json-stream" in stdout
    except Exception:
        return False
```

### REQ-4: Session Live Metrics Storage

Add live metrics storage to `session_manager.py`:

```python
# In TestSession class

class TestSession:
    def __init__(
        self,
        session_id: str,
        session_type: str,
        config: dict[str, Any],
    ):
        # Existing fields...
        self.session_id = session_id
        self.session_type = session_type
        self.config = config
        self.status = "created"
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.results: dict[str, Any] = {}
        self.progress: dict[str, Any] = {}
        self.events: list[dict[str, Any]] = []
        self._task: Optional[asyncio.Task] = None

        # NEW: Live metrics for real-time updates
        self._live_metrics: dict[str, dict[str, Any]] = {}  # port -> latest metrics
        self._live_metrics_lock = asyncio.Lock()

    async def update_live_metrics(self, port: str, metrics: dict[str, Any]) -> None:
        """Update live metrics for a port.

        Thread-safe update within asyncio context.

        Args:
            port: Port identifier (e.g., "port1")
            metrics: Metrics dict with throughputMbps, timestamp, etc.
        """
        async with self._live_metrics_lock:
            self._live_metrics[port] = {
                **metrics,
                "updated_at": time.time(),
            }

    def update_live_metrics_sync(self, port: str, metrics: dict[str, Any]) -> None:
        """Synchronous version for use in non-async callbacks.

        Note: Should only be called from within the same event loop.

        Args:
            port: Port identifier
            metrics: Metrics dict
        """
        self._live_metrics[port] = {
            **metrics,
            "updated_at": time.time(),
        }

    def get_live_metrics(self) -> list[dict[str, Any]]:
        """Get current live metrics for all ports.

        Returns:
            List of metrics dicts with port field included
        """
        return [
            {"port": port, **metrics}
            for port, metrics in self._live_metrics.items()
        ]

    def clear_live_metrics(self) -> None:
        """Clear all live metrics (called on test completion)."""
        self._live_metrics.clear()
```

### REQ-5: Segment Runner Integration

Update `load_test.py` to use streaming functions:

```python
async def run_segment_tests_async(
    ports: list[str],
    channel_configs: list[dict],
    duration: int,
    segment_index: int,
    session: TestSession,  # Pass session for live updates
) -> list[dict]:
    """Run segment tests with real-time metrics streaming.

    Args:
        ports: List of port identifiers
        channel_configs: Channel configurations with traffic types
        duration: Test duration in seconds
        segment_index: Current segment index
        session: Test session for live metric updates

    Returns:
        List of test results per port
    """
    iperf3_runner = get_iperf3_runner()
    agent_client = get_agent_client()
    interface_manager = get_interface_manager()
    config_service = get_config_service()

    async def run_port_test(port: str) -> dict:
        # Get port config...
        port_config = interface_manager.get_port_config(port)
        channel_config = next((c for c in channel_configs if c.get("port") == port), None)
        traffic_type = channel_config.get("trafficType", "bulk-tcp") if channel_config else "bulk-tcp"

        # Define interval callback for live updates
        def on_interval(interval: dict) -> None:
            """Called for each iperf3 interval - updates session live metrics."""
            session.update_live_metrics_sync(port, {
                "throughputMbps": interval["throughput_mbps"],
                "jitterMs": interval.get("jitter_ms"),
                "lossPercent": interval.get("lost_packets", 0) / max(interval.get("packets", 1), 1) * 100
                    if interval.get("packets") else None,
                "timestamp": time.time(),
                "status": "testing",
            })

        # Run test with streaming
        profile = TRAFFIC_PROFILES.get(traffic_type, TRAFFIC_PROFILES["bulk-tcp"])

        if profile["protocol"] == "udp":
            result = await iperf3_runner.run_udp_test_streaming(
                server_ip=agent_ip,
                port=iperf3_port,
                duration=duration,
                bandwidth=profile.get("bandwidth", "1G"),
                namespace=port_config.get("namespace"),
                bind_ip=port_config.get("ip"),
                on_interval=on_interval,
            )
        else:
            result = await iperf3_runner.run_tcp_test_streaming(
                server_ip=agent_ip,
                port=iperf3_port,
                duration=duration,
                parallel=profile.get("streams", 4),
                namespace=port_config.get("namespace"),
                bind_ip=port_config.get("ip"),
                on_interval=on_interval,
            )

        throughput = result.get("throughput_mbps", 0)
        status = "healthy" if throughput > 800 else "degraded" if throughput > 400 else "failed"

        return {
            "port": port,
            "trafficType": traffic_type,
            "throughputMbps": round(throughput, 2),
            "status": status,
            "jitterMs": result.get("jitter_ms"),
            "lossPercent": result.get("loss_percent"),
            "intervals": result.get("intervals", []),
        }

    tasks = [run_port_test(p) for p in ports]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Clear live metrics after segment completes
    session.clear_live_metrics()

    return [r for r in results if isinstance(r, dict)]
```

### REQ-6: Metrics Endpoint Returns Live Data

Update the `/metrics` endpoint to return live data during tests:

```python
@router.get("/load-test/{session_id}/metrics")
@limiter.limit("60/minute")
async def get_load_test_metrics(
    request: Request,
    session_id: str,
):
    """Get live load test metrics.

    During testing: Returns real-time metrics from streaming iperf3.
    After completion: Returns final aggregated results.
    """
    session_manager = get_session_manager()
    session = session_manager.get_session(session_id)

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    results = session.results
    test_method = session.config.get("test_method", "continuous")

    if test_method == "event-chunked":
        segments = results.get("segments", [])

        # Find current testing segment
        current_segment = next(
            (s for s in segments if s.get("state") == "testing"),
            None
        )

        # If testing, include live metrics
        if current_segment:
            live_metrics = session.get_live_metrics()

            if live_metrics:
                # Merge live metrics into current segment
                current_segment_copy = {**current_segment}
                current_segment_copy["channels"] = [
                    {
                        "port": m["port"],
                        "throughputMbps": m.get("throughputMbps", 0),
                        "jitterMs": m.get("jitterMs"),
                        "lossPercent": m.get("lossPercent"),
                        "status": "testing",
                    }
                    for m in live_metrics
                ]

                # Return with live data
                segments_copy = [
                    current_segment_copy if s.get("index") == current_segment.get("index") else s
                    for s in segments
                ]

                return {
                    "session_id": session.session_id,
                    "status": session.status,
                    "test_method": "event-chunked",
                    "elapsed_seconds": round(session.elapsed_seconds, 2),
                    "total_seconds": session.config.get("duration_seconds", 120),
                    "current_segment": current_segment.get("index"),
                    "segments": segments_copy,
                    "live": True,  # Flag indicating live data
                }

        # Return normal response if not testing or no live metrics
        return {
            "session_id": session.session_id,
            "status": session.status,
            "test_method": "event-chunked",
            "elapsed_seconds": round(session.elapsed_seconds, 2),
            "total_seconds": session.config.get("duration_seconds", 120),
            "current_segment": results.get("current_segment"),
            "segments": segments,
        }

    # Continuous method - existing logic...
```

### REQ-7: Graceful Fallback on Failure

If streaming fails mid-test, fall back to blocking JSON mode:

```python
async def run_tcp_test_with_fallback(
    server_ip: str,
    port: int,
    duration: int,
    parallel: int = 4,
    namespace: Optional[str] = None,
    bind_ip: Optional[str] = None,
    on_interval: Optional[IntervalCallback] = None,
) -> dict[str, Any]:
    """Run TCP test with streaming, falling back to blocking mode on failure.

    Args:
        Same as run_tcp_test_streaming

    Returns:
        Test results dict
    """
    try:
        return await run_tcp_test_streaming(
            server_ip=server_ip,
            port=port,
            duration=duration,
            parallel=parallel,
            namespace=namespace,
            bind_ip=bind_ip,
            on_interval=on_interval,
        )
    except Iperf3RunnerError as e:
        logger.warning(f"Streaming test failed, falling back to blocking mode: {e}")

        # Fall back to existing blocking JSON method
        return await run_tcp_test(
            server_ip=server_ip,
            port=port,
            duration=duration,
            parallel=parallel,
            namespace=namespace,
            bind_ip=bind_ip,
        )
```

## Implementation Plan

### Phase 1: Parser Functions

| Step | Task | Files |
|------|------|-------|
| 1.1 | Add `parse_json_stream_line()` function | `packages/kiosk-backend/src/services/iperf3_runner.py` |
| 1.2 | Add `parse_text_interval_line()` with TCP/UDP patterns | `packages/kiosk-backend/src/services/iperf3_runner.py` |
| 1.3 | Add `_check_json_stream_support()` helper | `packages/kiosk-backend/src/services/iperf3_runner.py` |
| 1.4 | Add unit tests for parsers | `packages/kiosk-backend/tests/test_iperf3_streaming.py` |

### Phase 2: Streaming Execution

| Step | Task | Files |
|------|------|-------|
| 2.1 | Add `run_tcp_test_streaming()` function | `packages/kiosk-backend/src/services/iperf3_runner.py` |
| 2.2 | Add `run_udp_test_streaming()` function | `packages/kiosk-backend/src/services/iperf3_runner.py` |
| 2.3 | Add `run_tcp_test_with_fallback()` wrapper | `packages/kiosk-backend/src/services/iperf3_runner.py` |
| 2.4 | Keep existing `run_tcp_test()` and `run_udp_test()` for compatibility | `packages/kiosk-backend/src/services/iperf3_runner.py` |

### Phase 3: Session Integration

| Step | Task | Files |
|------|------|-------|
| 3.1 | Add `_live_metrics` dict and lock to `TestSession` | `packages/kiosk-backend/src/services/session_manager.py` |
| 3.2 | Add `update_live_metrics()` and `update_live_metrics_sync()` | `packages/kiosk-backend/src/services/session_manager.py` |
| 3.3 | Add `get_live_metrics()` and `clear_live_metrics()` | `packages/kiosk-backend/src/services/session_manager.py` |

### Phase 4: Load Test Integration

| Step | Task | Files |
|------|------|-------|
| 4.1 | Update `run_segment_tests_async()` to use streaming | `packages/kiosk-backend/src/api/load_test.py` |
| 4.2 | Pass session to segment runner for live updates | `packages/kiosk-backend/src/api/load_test.py` |
| 4.3 | Update metrics endpoint to return live data | `packages/kiosk-backend/src/api/load_test.py` |

### Phase 5: Testing & Validation

| Step | Task | Files |
|------|------|-------|
| 5.1 | Manual test: Verify --json-stream works on Pi | SSH to Pi |
| 5.2 | Manual test: Verify text fallback works | SSH to Pi |
| 5.3 | End-to-end test: Plot shows real variance | UI testing |
| 5.4 | End-to-end test: Table updates every second | UI testing |
| 5.5 | End-to-end test: Log shows real throughput | UI testing |

## Acceptance Criteria

- [ ] iperf3 `--json-stream` mode detected and used when available
- [ ] Falls back to text parsing on older iperf3 versions
- [ ] Throughput plot shows real per-second variance during test (not flat line)
- [ ] Table updates with real throughput values every ~1 second
- [ ] Log shows actual measured throughput (e.g., "932 Mbps", "948 Mbps")
- [ ] UDP tests show jitter and packet loss in real-time
- [ ] Final results still include all interval data
- [ ] No performance degradation from streaming
- [ ] Graceful fallback to blocking mode on streaming failure
- [ ] Existing `run_tcp_test()` / `run_udp_test()` functions unchanged (backward compatible)

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| `--json-stream` not available | Low | Automatic fallback to text parsing |
| Text parsing regex fails | Low | Logging + fallback to JSON mode |
| Streaming fails mid-test | Medium | `run_tcp_test_with_fallback()` wrapper |
| Race condition in live metrics | Low | asyncio.Lock for async updates |
| High CPU from parsing | Very Low | One line per second per channel |

## Performance Considerations

- JSON parsing overhead: ~microseconds per line (negligible)
- Text regex matching: ~microseconds per line (negligible)
- One line per second per channel = minimal CPU
- asyncio.Lock contention: minimal (one update per second per port)
- Memory: storing ~60 intervals max per port (60 second window)
- No additional network overhead (already polling every second)

## Migration Notes

- **Existing functions preserved**: `run_tcp_test()` and `run_udp_test()` remain unchanged
- **New streaming functions added**: `run_tcp_test_streaming()`, `run_udp_test_streaming()`
- **Fallback wrapper available**: `run_tcp_test_with_fallback()` for safe migration
- **Incremental adoption**: Can migrate segment tests one at a time

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-13 | Claude | Initial SOW |
| 1.1 | 2026-01-13 | Claude | Added --json-stream as primary approach, text as fallback |
| 1.2 | 2026-01-13 | Claude | Added UDP format handling, fallback mechanism, thread safety |
| 1.3 | 2026-01-13 | Claude | Fixed callback type annotations, test file paths |
