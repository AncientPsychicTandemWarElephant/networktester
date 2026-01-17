# SOW-106: Stress Test Hardening

## Overview

This specification captures remaining recommendations from stress testing (SOW-038, SOW-041, Brix stress tests) that were documented but not yet implemented in code. These changes will prevent predictable failures and improve the user experience.

**Priority**: P1 (Reliability)
**Effort**: Medium (2-3 days)
**Dependencies**: None

## Background

Stress testing revealed several edge cases that cause test failures or confusing results:

| Issue | Source | Impact |
|-------|--------|--------|
| Tests start without sufficient storage | SOW-041 | 300s video tests fail mid-capture |
| Wrong thresholds for 100M links | Brix stress | Tests "fail" at 94 Mbps (correct for link) |
| UDP buffers not checked | SOW-046/047 | Lidar tests fail intermittently |
| Analysis time not shown pre-test | SOW-041 | Users don't know test will take extra time |
| Input sanitization not verified | SOW-038 | Potential XSS in event names |

## Objectives

1. Prevent tests from starting when they will predictably fail
2. Adjust pass/fail criteria based on actual hardware capabilities
3. Surface system configuration issues before they cause failures
4. Improve pre-test information for users
5. Harden input handling against injection attacks

---

## Part 1: Pre-Test Storage Validation

### 1.1 Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| R1.1 | Check available storage on agent before starting deferred video tests | P0 |
| R1.2 | Calculate required storage based on profile bitrate and duration | P0 |
| R1.3 | Block test start if available storage < 2× required buffer | P0 |
| R1.4 | Show clear error message with required vs available storage | P0 |
| R1.5 | Add storage check to pre-test system checks UI | P1 |

### 1.2 Storage Calculation Formula

```python
# From SOW-041 stress test findings
COMPRESSION_FACTOR = 0.786  # Actual vs theoretical buffer size

def calculate_required_storage_mb(events: list, duration: int) -> float:
    """Calculate total storage needed for all video events."""
    total_mb = 0
    for event in events:
        for config in event.channel_configs:
            if config.traffic_type.startswith("video-"):
                bitrate_mbps = get_profile_bitrate(config.traffic_type)
                event_duration = get_event_duration(event, duration)
                buffer_mb = (event_duration * bitrate_mbps / 8) * COMPRESSION_FACTOR
                total_mb += buffer_mb
    return total_mb

# Profile bitrates (from types/profiles.ts)
PROFILE_BITRATES = {
    "video-hd": 25,      # 1080p30
    "video-4k30": 50,    # 4K30
    "video-4k60": 100,   # 4K60
}
```

### 1.3 Implementation

**Backend: `kiosk-backend/src/api/load_test.py`**

```python
async def check_storage_for_video_test(events: list, duration: int) -> tuple[bool, str]:
    """
    Check if agent has sufficient storage for video test.

    Returns:
        (passed, message) - True if sufficient, False with error message if not
    """
    required_mb = calculate_required_storage_mb(events, duration)
    if required_mb == 0:
        return True, "No video events - storage check skipped"

    # Get available storage from agent
    available_mb = await get_agent_storage_mb()

    # Require 2x buffer for safety margin
    required_with_margin = required_mb * 2

    if available_mb < required_with_margin:
        return False, (
            f"Insufficient storage: {available_mb:.0f} MB available, "
            f"{required_with_margin:.0f} MB required "
            f"({required_mb:.0f} MB buffer × 2 safety margin)"
        )

    return True, f"Storage OK: {available_mb:.0f} MB available, {required_mb:.0f} MB required"
```

**Agent: `agent/src/api/system.py`**

```python
@router.get("/storage")
async def get_storage_info():
    """Get available storage on agent."""
    import shutil
    total, used, free = shutil.disk_usage("/")
    return {
        "total_mb": total // (1024 * 1024),
        "used_mb": used // (1024 * 1024),
        "free_mb": free // (1024 * 1024),
    }
```

### 1.4 Error Response

```json
{
  "error": {
    "code": "INSUFFICIENT_STORAGE",
    "message": "Insufficient storage: 500 MB available, 1200 MB required",
    "details": {
      "available_mb": 500,
      "required_mb": 600,
      "required_with_margin_mb": 1200,
      "safety_factor": 2
    }
  }
}
```

---

## Part 2: Dynamic Throughput Thresholds

### 2.1 Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| R2.1 | Detect link speed for each interface (10/100/1000 Mbps) | P0 |
| R2.2 | Store link speed in interface mapping config | P1 |
| R2.3 | Adjust pass/fail threshold based on link speed | P0 |
| R2.4 | Display detected link speed in UI | P1 |
| R2.5 | Allow manual override of link speed per channel | P2 |

### 2.2 Link Speed Detection

```python
# Backend: services/interface_manager.py

import subprocess
import re

def get_interface_link_speed(interface: str) -> int:
    """
    Get link speed in Mbps for an interface.

    Returns:
        Link speed in Mbps (10, 100, 1000) or 0 if unknown
    """
    try:
        result = subprocess.run(
            ["ethtool", interface],
            capture_output=True,
            text=True,
            timeout=5
        )
        # Parse "Speed: 1000Mb/s" or "Speed: 100Mb/s"
        match = re.search(r"Speed:\s*(\d+)Mb/s", result.stdout)
        if match:
            return int(match.group(1))
    except Exception:
        pass
    return 0  # Unknown
```

### 2.3 Threshold Calculation

```python
# Current static threshold
DEFAULT_THRESHOLD = 900  # Assumes gigabit

# New dynamic threshold calculation
def calculate_threshold(link_speed_mbps: int, efficiency: float = 0.94) -> int:
    """
    Calculate pass/fail threshold based on link speed.

    Args:
        link_speed_mbps: Detected link speed (10, 100, 1000)
        efficiency: Expected efficiency (default 94% for TCP)

    Returns:
        Threshold in Mbps
    """
    if link_speed_mbps <= 0:
        return DEFAULT_THRESHOLD  # Fallback to gigabit assumption

    return int(link_speed_mbps * efficiency)

# Examples:
# 1000 Mbps link → 940 Mbps threshold
# 100 Mbps link → 94 Mbps threshold
# 10 Mbps link → 9 Mbps threshold
```

### 2.4 Interface Mapping Extension

```json
{
  "interfaces": {
    "CH 1": {
      "interface": "eth4",
      "ip": "10.42.0.50",
      "mac": "c8:a3:62:e3:1b:31",
      "link_speed_mbps": 1000,
      "threshold_mbps": 940
    },
    "CH 2": {
      "interface": "eth1",
      "ip": "10.42.0.52",
      "mac": "00:e0:4c:68:02:ec",
      "link_speed_mbps": 100,
      "threshold_mbps": 94
    }
  }
}
```

### 2.5 UI Display

Show link speed in Channel Status Table:

| Channel | Interface | IP | Link | Threshold | Status |
|---------|-----------|-----|------|-----------|--------|
| CH 1 | eth4 | 10.42.0.50 | 1G | 940 Mbps | ✅ |
| CH 2 | eth1 | 10.42.0.52 | 100M | 94 Mbps | ✅ |

---

## Part 3: UDP Buffer Startup Check

### 3.1 Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| R3.1 | Check UDP buffer settings on kiosk-backend startup | P0 |
| R3.2 | Log WARNING if rmem_max < 8MB | P0 |
| R3.3 | Include UDP buffer status in /health endpoint | P1 |
| R3.4 | Show warning banner in UI if buffers misconfigured | P1 |
| R3.5 | Provide remediation command in warning message | P0 |

### 3.2 Implementation

**IMPORTANT:** For Lidar tests, this check MUST be blocking, not just a warning. Small UDP buffers cause 0.5-1% packet loss and intermittent failures (see CLAUDE.md Lidar section).

**Backend: `kiosk-backend/src/services/system_checks.py`**

```python
REQUIRED_RMEM_MAX = 8388608  # 8MB
REQUIRED_RMEM_DEFAULT = 4194304  # 4MB

def check_udp_buffers(block_for_lidar: bool = False) -> dict:
    """
    Check if UDP receive buffers are configured for high-throughput Lidar.

    Returns:
        {
            "passed": bool,
            "rmem_max": int,
            "rmem_default": int,
            "message": str,
            "remediation": str | None
        }
    """
    try:
        with open("/proc/sys/net/core/rmem_max") as f:
            rmem_max = int(f.read().strip())
        with open("/proc/sys/net/core/rmem_default") as f:
            rmem_default = int(f.read().strip())
    except Exception as e:
        return {
            "passed": False,
            "rmem_max": 0,
            "rmem_default": 0,
            "message": f"Failed to read UDP buffer settings: {e}",
            "remediation": None
        }

    passed = rmem_max >= REQUIRED_RMEM_MAX and rmem_default >= REQUIRED_RMEM_DEFAULT

    if passed:
        return {
            "passed": True,
            "rmem_max": rmem_max,
            "rmem_default": rmem_default,
            "message": f"UDP buffers OK: rmem_max={rmem_max // 1024 // 1024}MB",
            "remediation": None
        }

    return {
        "passed": False,
        "rmem_max": rmem_max,
        "rmem_default": rmem_default,
        "message": (
            f"UDP buffers too small for Lidar: rmem_max={rmem_max // 1024}KB "
            f"(need {REQUIRED_RMEM_MAX // 1024 // 1024}MB)"
        ),
        "remediation": (
            "sudo sysctl -w net.core.rmem_max=8388608 && "
            "sudo sysctl -w net.core.rmem_default=4194304"
        )
    }
```

**Startup logging: `kiosk-backend/src/main.py`**

```python
@app.on_event("startup")
async def startup_checks():
    # Existing startup code...

    # Check UDP buffers
    udp_check = check_udp_buffers()
    if not udp_check["passed"]:
        logger.warning(f"UDP buffer issue: {udp_check['message']}")
        logger.warning(f"To fix: {udp_check['remediation']}")
```

### 3.3 Health Endpoint Extension

```json
GET /api/v1/health

{
  "status": "healthy",
  "checks": {
    "agent": { "status": "connected", "latency_ms": 15 },
    "udp_buffers": {
      "status": "warning",
      "message": "UDP buffers too small for Lidar",
      "remediation": "sudo sysctl -w net.core.rmem_max=8388608"
    }
  }
}
```

### 3.4 UI Warning Banner

When UDP buffers are misconfigured, show warning on Load Test page:

```
⚠️ UDP buffers not configured for Lidar tests. Run: sudo sysctl -w net.core.rmem_max=8388608
```

---

## Part 4: Analysis Time UI Display

### 4.1 Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| R4.1 | Calculate total estimated analysis time before test starts | P1 |
| R4.2 | Display estimate prominently in test config screen | P1 |
| R4.3 | Show estimate in footer during config state | P2 |
| R4.4 | Format time as human-readable (e.g., "~2 min 15 sec") | P1 |

### 4.2 Existing Calculation

Already implemented in `LoadTest/types.ts`:

```typescript
export const VIDEO_DECODE_SPEED: Record<string, number> = {
  'video-hd': 4.8,    // 1080p30: 4.8x realtime
  'video-4k30': 2.7,  // 4K30: 2.7x realtime
  'video-4k60': 1.4,  // 4K60: 1.4x realtime
};

export function estimateAnalysisTime(event: TimelineEvent, durationSeconds: number): number {
  // ... calculates total analysis time
}
```

### 4.3 UI Implementation

**Component: `TestPageHeader.tsx` or new `AnalysisTimeEstimate.tsx`**

```tsx
interface AnalysisTimeEstimateProps {
  events: TimelineEvent[];
  duration: number;
}

function AnalysisTimeEstimate({ events, duration }: AnalysisTimeEstimateProps) {
  const totalAnalysisTime = useMemo(() => {
    return calculateTotalAnalysisTime(events, duration);
  }, [events, duration]);

  if (totalAnalysisTime === 0) return null;

  const formatted = formatDuration(totalAnalysisTime);

  return (
    <div className="flex items-center gap-2 text-sm text-amber-400">
      <ClockIcon className="w-4 h-4" />
      <span>Post-test analysis: ~{formatted}</span>
    </div>
  );
}

function formatDuration(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return secs > 0 ? `${mins}m ${secs}s` : `${mins}m`;
}
```

### 4.4 Display Location

Show in the test config screen header, below the profile name:

```
┌──────────────────────────────────────────────┐
│ Load Test                                    │
│ Profile: Video Stress Test                   │
│ Duration: 5 min │ Events: 3                  │
│ ⏱️ Post-test analysis: ~2 min 15 sec         │  ← NEW
└──────────────────────────────────────────────┘
```

---

## Part 5: Input Sanitization Hardening

### 5.1 Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| R5.1 | Sanitize event names to prevent XSS | P0 |
| R5.2 | Reject or escape HTML tags in event names | P0 |
| R5.3 | Reject shell metacharacters in event names | P0 |
| R5.4 | Add automated tests for injection attempts | P1 |
| R5.5 | Log sanitization actions for audit trail | P2 |

### 5.2 Sanitization Function

**Backend: `kiosk-backend/src/utils/sanitize.py`**

```python
import re
import html

# Characters that could be dangerous in shell or SQL contexts
# Also includes newlines (could break log parsing) and null bytes (string termination)
DANGEROUS_CHARS = re.compile(r'[;&|`$(){}[\]<>\'\"\\]')
CONTROL_CHARS = re.compile(r'[\x00-\x1f\x7f]')  # Null, newlines, tabs, etc.

# HTML tag pattern
HTML_TAG = re.compile(r'<[^>]+>')

def sanitize_event_name(name: str, max_length: int = 50) -> str:
    """
    Sanitize event name for safe storage and display.

    - Removes HTML tags
    - Escapes HTML entities
    - Removes shell metacharacters
    - Removes control characters (null bytes, newlines, etc.)
    - Truncates to max length

    Args:
        name: Raw event name from user input
        max_length: Maximum allowed length

    Returns:
        Sanitized event name
    """
    if not name:
        return "Unnamed Event"

    # Strip HTML tags
    clean = HTML_TAG.sub('', name)

    # Remove dangerous shell characters
    clean = DANGEROUS_CHARS.sub('', clean)

    # Remove control characters (null bytes, newlines, tabs, etc.)
    clean = CONTROL_CHARS.sub('', clean)

    # Escape remaining HTML entities
    clean = html.escape(clean)

    # Truncate
    if len(clean) > max_length:
        clean = clean[:max_length-3] + "..."

    return clean.strip() or "Unnamed Event"
```

### 5.3 Application Points

Apply sanitization in `load_test.py` during request validation:

```python
def validate_events(events: list[EventConfig]) -> list[EventConfig]:
    """Validate and sanitize event configurations."""
    sanitized = []
    for event in events:
        sanitized.append(EventConfig(
            time=event.time,
            name=sanitize_event_name(event.name),  # Sanitize input
            channelConfigs=event.channelConfigs
        ))
    return sanitized
```

### 5.4 Test Cases

**File: `tests/test_input_sanitization.py`**

```python
import pytest
from src.utils.sanitize import sanitize_event_name

class TestEventNameSanitization:
    """SOW-106 R5: Input sanitization tests from SOW-038."""

    def test_xss_script_tag(self):
        """E1: XSS in event name."""
        dirty = "<script>alert(1)</script>"
        clean = sanitize_event_name(dirty)
        assert "<script>" not in clean
        assert "alert" not in clean

    def test_sql_injection(self):
        """E2: SQL injection attempt."""
        dirty = "'; DROP TABLE sessions; --"
        clean = sanitize_event_name(dirty)
        assert ";" not in clean
        assert "DROP" in clean  # Word is fine, just no semicolons

    def test_command_injection(self):
        """E3: Command injection attempt."""
        dirty = "; rm -rf /"
        clean = sanitize_event_name(dirty)
        assert ";" not in clean
        assert "|" not in clean
        assert "`" not in clean

    def test_html_entities(self):
        """HTML entities are escaped."""
        dirty = "Test <b>bold</b> & stuff"
        clean = sanitize_event_name(dirty)
        assert "<b>" not in clean
        assert "&amp;" in clean or "&" not in clean

    def test_max_length(self):
        """Names are truncated to max length."""
        dirty = "A" * 100
        clean = sanitize_event_name(dirty, max_length=50)
        assert len(clean) <= 50

    def test_empty_after_sanitization(self):
        """Empty names get default value."""
        dirty = "<><><>"
        clean = sanitize_event_name(dirty)
        assert clean == "Unnamed Event"

    def test_normal_names_unchanged(self):
        """Normal names pass through unchanged."""
        normal = "Baseline TCP Test"
        assert sanitize_event_name(normal) == normal
```

---

## Part 6: System Checks Integration

### 6.1 Pre-Test System Checks

Consolidate all pre-test checks into a single validation:

```python
async def run_pre_test_checks(request: StartLoadTestRequest) -> list[CheckResult]:
    """
    Run all pre-test system checks.

    Returns list of check results, any failure blocks test start.
    """
    checks = []

    # 1. Agent connectivity (existing)
    checks.append(await check_agent_connection())

    # 2. Storage for video tests (Part 1)
    if has_video_events(request.events):
        checks.append(await check_storage_for_video_test(
            request.events,
            request.duration_seconds
        ))

    # 3. UDP buffers for Lidar tests (Part 3)
    if has_lidar_events(request.events):
        checks.append(check_udp_buffers())

    # 4. Link speed detection (Part 2)
    for port in request.ports:
        checks.append(await check_link_speed(port))

    return checks
```

### 6.2 UI System Check Display

Show checks in pre-test UI:

```
System Checks:
✅ Agent connected (15ms latency)
✅ Storage: 12.4 GB available (1.2 GB required)
⚠️ UDP buffers: 208 KB (8 MB recommended for Lidar)
✅ CH1 link: 1000 Mbps (threshold: 940 Mbps)
✅ CH2 link: 100 Mbps (threshold: 94 Mbps)
```

---

## Part 7: Memory Management for Long-Running Tests

**CRITICAL:** This section addresses a gap discovered in code review - the existing code has no memory bounds for long-running tests (2+ hours).

### 7.1 Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| R7.1 | Bound interval data collection to prevent unbounded memory growth | P0 |
| R7.2 | Implement periodic pruning of live metrics (keep last N minutes) | P0 |
| R7.3 | Add memory monitoring during test execution | P1 |
| R7.4 | Gracefully degrade to summary-only mode if memory pressure detected | P2 |

### 7.2 Problem Analysis

Current memory issues in codebase:
- `session_manager.py`: `_live_metrics` dict grows unbounded during tests
- `metrics_stream.py`: `message_buffer` accumulates up to 100 messages but no cleanup of old sessions
- `iperf3_runner.py`: `intervals` list can grow to thousands of entries for 2-hour tests

### 7.3 Implementation

**Bounded Interval Collection (`iperf3_runner.py`):**

```python
MAX_INTERVALS_IN_MEMORY = 600  # 10 minutes at 1-second intervals

class Iperf3Runner:
    def _collect_interval(self, interval_data: dict):
        """Collect interval data with memory bounds."""
        self._intervals.append(interval_data)

        # Prune oldest intervals if over limit
        if len(self._intervals) > MAX_INTERVALS_IN_MEMORY:
            # Move old intervals to summary (running average)
            pruned = self._intervals[:100]  # Remove oldest 100
            self._update_running_summary(pruned)
            self._intervals = self._intervals[100:]

    def _update_running_summary(self, intervals: list):
        """Update running summary with pruned intervals."""
        if not hasattr(self, '_running_summary'):
            self._running_summary = {'count': 0, 'total_bytes': 0, 'total_seconds': 0}

        for interval in intervals:
            self._running_summary['count'] += 1
            self._running_summary['total_bytes'] += interval.get('bytes', 0)
            self._running_summary['total_seconds'] += interval.get('seconds', 1)
```

**Periodic Live Metrics Cleanup (`session_manager.py`):**

```python
METRICS_RETENTION_SECONDS = 300  # Keep last 5 minutes

async def _cleanup_stale_metrics(self):
    """Periodically clean up old metrics data."""
    while self._running:
        await asyncio.sleep(60)  # Run every minute

        now = time.time()
        cutoff = now - METRICS_RETENTION_SECONDS

        for session_id in list(self._live_metrics.keys()):
            metrics = self._live_metrics.get(session_id, {})
            if metrics.get('last_update', 0) < cutoff:
                # Session is stale, remove it
                del self._live_metrics[session_id]
                logger.info(f"Cleaned up stale metrics for session {session_id}")
```

**Memory Monitor (`services/memory_monitor.py`):**

```python
import psutil

MEMORY_WARNING_THRESHOLD = 0.80  # 80% usage
MEMORY_CRITICAL_THRESHOLD = 0.90  # 90% usage

def check_memory_pressure() -> dict:
    """Check current memory usage and return status."""
    memory = psutil.virtual_memory()

    status = "ok"
    if memory.percent >= MEMORY_CRITICAL_THRESHOLD * 100:
        status = "critical"
    elif memory.percent >= MEMORY_WARNING_THRESHOLD * 100:
        status = "warning"

    return {
        "status": status,
        "percent_used": memory.percent,
        "available_mb": memory.available // (1024 * 1024),
        "total_mb": memory.total // (1024 * 1024),
    }
```

---

## Part 8: Agent Reconnection with Retry

**CRITICAL:** This section addresses agent disconnect handling, which currently causes data loss mid-test.

### 8.1 Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| R8.1 | Implement automatic retry with exponential backoff on agent disconnect | P0 |
| R8.2 | Preserve partial results when agent connection is lost | P0 |
| R8.3 | Resume test from last known state after reconnection | P1 |
| R8.4 | Surface connection status prominently during test | P1 |

### 8.2 Implementation

**Agent Client Retry (`services/agent/base_client.py`):**

```python
import asyncio
from typing import TypeVar, Callable
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T')

async def retry_with_backoff(
    func: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    on_retry: Callable[[int, Exception], None] = None
) -> T:
    """
    Retry a function with exponential backoff.

    Args:
        func: Async function to retry
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay in seconds
        max_delay: Maximum delay between retries
        on_retry: Callback for retry events (retry_num, exception)

    Raises:
        Last exception if all retries fail
    """
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return await func()
        except Exception as e:
            last_exception = e

            if attempt == max_retries:
                break

            delay = min(base_delay * (2 ** attempt), max_delay)
            logger.warning(
                f"Attempt {attempt + 1}/{max_retries + 1} failed: {e}. "
                f"Retrying in {delay:.1f}s..."
            )

            if on_retry:
                on_retry(attempt + 1, e)

            await asyncio.sleep(delay)

    raise last_exception


class AgentClient:
    async def poll_metrics_with_retry(self, session_id: str) -> dict:
        """Poll metrics with automatic retry on connection errors."""

        def on_retry(attempt: int, error: Exception):
            self._emit_event('connection_retry', {
                'attempt': attempt,
                'error': str(error),
                'session_id': session_id
            })

        return await retry_with_backoff(
            lambda: self._poll_metrics(session_id),
            max_retries=3,
            base_delay=1.0,
            on_retry=on_retry
        )
```

**Partial Result Preservation (`api/load_test.py`):**

```python
async def save_partial_results(session_id: str, reason: str):
    """Save whatever results we have when test is interrupted."""
    session = session_manager.get_session(session_id)
    if not session:
        return

    partial_result = {
        "session_id": session_id,
        "status": "interrupted",
        "interrupt_reason": reason,
        "completed_events": session.completed_events,
        "partial_metrics": session.current_metrics,
        "timestamp": datetime.now().isoformat(),
    }

    # Save to results storage
    await results_storage.save_partial_result(partial_result)

    logger.info(f"Saved partial results for session {session_id}: {reason}")
```

---

## Acceptance Criteria

### Must Pass (P0)

- [ ] R1.1-R1.4: Video tests blocked if insufficient storage
- [ ] R2.1, R2.3: Thresholds adjust based on detected link speed
- [ ] R3.1-R3.2: UDP buffer check blocks Lidar tests if misconfigured
- [ ] R5.1-R5.3: XSS/injection attempts sanitized in event names
- [ ] R7.1-R7.2: Memory bounded for long-running tests (2+ hours)
- [ ] R8.1-R8.2: Agent disconnect handled with retry and partial result preservation

### Should Pass (P1)

- [ ] R1.5: Storage check visible in system checks UI
- [ ] R2.2, R2.4: Link speed stored in config and shown in UI
- [ ] R3.3-R3.4: UDP buffer status in health endpoint and UI banner
- [ ] R4.1-R4.2: Analysis time estimate shown before test starts
- [ ] R5.4: Automated sanitization tests pass
- [ ] R7.3: Memory monitoring during test execution
- [ ] R8.3-R8.4: Test resume after reconnection, connection status in UI

### Nice to Have (P2)

- [ ] R2.5: Manual link speed override in settings
- [ ] R4.3: Analysis time in footer during config
- [ ] R5.5: Sanitization logged for audit
- [ ] R7.4: Graceful degradation to summary-only mode under memory pressure

---

## Implementation Order

1. **Phase 1: Critical Blocking Issues**
   - R1: Pre-test storage validation (prevents failed video tests)
   - R5: Input sanitization (security)
   - R3: UDP buffer checks - **BLOCKING for Lidar** (prevents intermittent failures)

2. **Phase 2: Reliability**
   - R7: Memory management (prevents crashes on long tests)
   - R8: Agent reconnection (prevents data loss)

3. **Phase 3: User Experience**
   - R2: Dynamic thresholds (prevents false failures)
   - R4: Analysis time display (sets expectations)

4. **Phase 4: Observability**
   - R6: System checks integration

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-17 | Claude | Initial specification from stress test findings |
