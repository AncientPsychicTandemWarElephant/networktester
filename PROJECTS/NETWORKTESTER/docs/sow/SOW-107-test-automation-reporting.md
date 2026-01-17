# SOW-107: Test Automation & Reporting Infrastructure

## Overview

This SOW captures unimplemented recommendations from completed testing SOWs (SOW-051, SOW-067, SOW-103) related to test automation, reporting, and threshold codification.

**Priority**: P1 (Quality of Life)
**Effort**: Medium (3-4 days)
**Dependencies**: SOW-106 (Stress Test Hardening)

## Background

During stress testing phases, several valuable features were identified but not implemented:
- Automated stress test report generation (SOW-067 REQ-7)
- Bandwidth percentage auto-calculation (SOW-067 future enhancement)
- Per-traffic-type pass/fail thresholds (SOW-103 Categories A-L)
- Automated category test orchestration (SOW-103)
- Pre-flight check UI integration (SOW-051)

## Requirements

### Part 1: StressTestReport Generation

**Source**: SOW-067 REQ-7

#### REQ-1: StressTestReport Schema

**NOTE:** Schema must align with existing `TestResult` in `results_storage.py` and `TestResultsState` in `types.ts`.

```typescript
interface StressTestReport {
  // Correlation fields (ADDED - required for linking to stored results)
  id: string;
  sessionId: string;              // Links to session_manager session
  schemaVersion: string;          // For future schema evolution (e.g., "1.0")

  // Test identification
  timestamp: string;
  profileName: string;
  profileId?: string;
  testMethod: 'continuous' | 'event-chunked';  // ADDED - distinguish test types
  duration: number;

  // Per-channel breakdown (ADDED - needed for multi-channel tests)
  channels: Array<{
    channel: string;              // "CH 1", "CH 2", etc.
    trafficType: string;
    avgThroughput: number;
    status: 'pass' | 'fail' | 'warn';
  }>;

  // Segment-level data for event-chunked tests (ADDED)
  segments?: Array<{
    eventIndex: number;
    eventName: string;
    startTime: number;
    endTime: number;
    status: 'pass' | 'fail' | 'skip';
    metrics: Record<string, number>;
  }>;

  // Configuration snapshot for reproducibility (ADDED)
  config: {
    ports: string[];
    events: Array<{ time: number; name: string }>;
    thresholds: Record<string, number>;
  };

  summary: {
    totalEvents: number;
    completedEvents: number;
    failedEvents: number;
    passRate: number;
  };

  anomalies: Array<{
    eventIndex: number;
    eventName: string;
    channel?: string;             // ADDED - which channel had the anomaly
    type: 'throughput_low' | 'latency_high' | 'packet_loss' | 'timeout' | 'error';
    expected: number;
    actual: number;
    deviation: number;
    timestamp: string;
  }>;

  metrics: {
    avgThroughput: number;
    minThroughput: number;
    maxThroughput: number;
    avgLatency: number;
    maxLatency: number;
    totalPacketLoss: number;
  };

  recommendations: string[];
  verdict: 'PASS' | 'FAIL' | 'WARN';
}
```

#### REQ-2: Report Generation Endpoint
- **Endpoint**: `POST /api/test/report/generate`
- **Input**: `{ sessionId: string }`
- **Output**: `StressTestReport`
- Analyzes completed test session data
- Auto-generates anomalies based on threshold violations
- Produces recommendations based on failure patterns

#### REQ-3: Report Export Formats

**JSON Export** (machine-readable):
```json
{
  "id": "report-2026-01-17-001",
  "schemaVersion": "1.0",
  "timestamp": "2026-01-17T14:30:00Z",
  "profileName": "HD Video + RS485",
  "verdict": "PASS",
  "summary": {
    "totalEvents": 12,
    "completedEvents": 12,
    "failedEvents": 0,
    "passRate": 100.0
  },
  "metrics": {
    "avgThroughput": 94.2,
    "minThroughput": 88.5,
    "maxThroughput": 98.1,
    "avgLatency": 12.3,
    "maxLatency": 45.0,
    "totalPacketLoss": 0.02
  },
  "anomalies": []
}
```

**Markdown Export** (human-readable):
```markdown
# Stress Test Report: HD Video + RS485
**Date:** 2026-01-17 14:30:00
**Verdict:** ✅ PASS

## Summary
| Metric | Value |
|--------|-------|
| Total Events | 12 |
| Completed | 12 |
| Failed | 0 |
| Pass Rate | 100% |

## Performance Metrics
- **Avg Throughput:** 94.2 Mbps
- **Min/Max Throughput:** 88.5 / 98.1 Mbps
- **Avg Latency:** 12.3 ms
- **Max Latency:** 45.0 ms
- **Total Packet Loss:** 0.02%

## Anomalies
_No anomalies detected._

## Recommendations
- System performance is within expected parameters.
```

**CSV Export** (spreadsheet analysis):
```csv
id,timestamp,profileName,verdict,totalEvents,completedEvents,failedEvents,passRate,avgThroughput,minThroughput,maxThroughput,avgLatency,maxLatency,totalPacketLoss
report-2026-01-17-001,2026-01-17T14:30:00Z,HD Video + RS485,PASS,12,12,0,100.0,94.2,88.5,98.1,12.3,45.0,0.02
```

**Export Endpoint**: `GET /api/test/report/{sessionId}/export?format=json|markdown|csv`

Returns appropriate `Content-Type` and `Content-Disposition` headers for download.

#### REQ-4: Report UI Display
- Results page shows report summary card
- Expandable anomalies list with event links
- Export buttons for each format
- Verdict badge (PASS/FAIL/WARN) prominently displayed

---

### Part 2: Bandwidth Percentage Auto-Calculation

**Source**: SOW-067 Future Enhancement

#### REQ-5: bandwidthPercent Field
Add `bandwidthPercent` field to traffic event schema:
```typescript
interface TrafficEvent {
  // Existing fields...
  bandwidthMbps?: number;      // Absolute value
  bandwidthPercent?: number;   // Percentage of link speed (1-100)
}
```

#### REQ-6: Link Speed Detection

**NOTE:** Link speed is queried from the **kiosk-backend** (which queries the agent internally), not directly from agent.

- **Endpoint**: `GET /api/v1/system/link-speed`
- **Implementation**: Kiosk-backend queries agent for interface status, extracts link speed
- Returns detected link speed in Mbps (100, 1000, 2500, 10000)
- Cache result for session duration
- Fallback to config default (1000 Mbps) if detection fails

#### REQ-7: Auto-Calculation Logic
```typescript
function resolveBandwidth(event: TrafficEvent, linkSpeed: number): number {
  if (event.bandwidthMbps) return event.bandwidthMbps;
  if (event.bandwidthPercent) return (event.bandwidthPercent / 100) * linkSpeed;
  return linkSpeed * 0.8; // Default 80%
}
```

#### REQ-8: UI Support
- Profile editor shows both fields
- Tooltip explains: "Use % for portable profiles that adapt to link speed"
- Preview shows calculated Mbps based on current link speed

---

### Part 3: Pass/Fail Threshold Codification

**Source**: SOW-103 Categories A-L

#### REQ-9: Traffic Type Thresholds
Codify pass/fail thresholds per traffic type:
```typescript
const TRAFFIC_THRESHOLDS: Record<TrafficType, ThresholdConfig> = {
  iperf3_tcp: {
    minThroughputPercent: 95,  // ≥95% of target
    maxLatencyMs: 50,
    maxPacketLossPercent: 0.1,
  },
  iperf3_udp: {
    minThroughputPercent: 90,
    maxLatencyMs: 20,
    maxPacketLossPercent: 1.0,
  },
  rs485: {
    minResponseRate: 99.5,     // ≥99.5% responses
    maxResponseTimeMs: 100,
  },
  lidar: {
    minPacketRate: 99.0,       // ≥99% packets received
    maxJitterMs: 5,
  },
  video: {
    minFrameRate: 95,          // ≥95% of target FPS
    maxDecodeErrors: 0,
  },
};
```

#### REQ-10: Threshold Configuration File
- Store thresholds in `/config/thresholds.json`
- Allow per-installation overrides
- Validate thresholds on load

#### REQ-11: Threshold-Based Verdict
Auto-calculate test verdict based on thresholds:
```typescript
function calculateVerdict(results: TestResults, thresholds: ThresholdConfig): Verdict {
  const violations = checkViolations(results, thresholds);
  if (violations.critical.length > 0) return 'FAIL';
  if (violations.warning.length > 0) return 'WARN';
  return 'PASS';
}
```

---

### Part 4: Automated Category Testing

**Source**: SOW-103 Categories A-L

#### REQ-12: Test Category Schema
```typescript
interface TestCategory {
  id: string;                    // e.g., 'A', 'B', 'C'
  name: string;                  // e.g., 'Single Channel iPerf3 TCP'
  description: string;
  profiles: string[];            // Profile IDs to run
  channels: number[];            // Required channels
  estimatedDuration: number;     // Minutes
  prerequisites: string[];       // Category IDs that must pass first
}
```

#### REQ-13: Category Test Runner
- **Endpoint**: `POST /api/test/category/run`
- **Input**: `{ categoryId: string }`
- Runs all profiles in category sequentially
- Collects results into category report
- Respects prerequisites (fails fast if prereq failed)

#### REQ-14: Full Suite Runner
- **Endpoint**: `POST /api/test/suite/run`
- **Input**: `{ categories: string[] }` (or all if empty)
- Runs categories in dependency order
- Generates suite-level report
- Estimated time: 4-6 hours for full suite

**Python Skeleton: `kiosk-backend/src/services/category_runner.py`**

```python
from dataclasses import dataclass, field
from typing import Optional, List
import asyncio
import time
import logging

logger = logging.getLogger(__name__)

@dataclass
class ProfileResult:
    profile_id: str
    passed: bool
    duration_seconds: float
    error: Optional[str] = None

@dataclass
class CategoryResult:
    category_id: str
    passed: bool
    profiles_run: int
    profiles_passed: int
    duration_seconds: float
    error: Optional[str] = None
    profile_results: List[ProfileResult] = field(default_factory=list)

class CategoryRunner:
    """Runs test categories with dependency resolution, retry, and timeout handling."""

    PROFILE_TIMEOUT_SECONDS = 1800  # 30 minutes per profile max
    RETRY_ATTEMPTS = 2  # Retry failed profiles once

    def __init__(self, categories: dict, load_test_service):
        self.categories = categories
        self.load_test = load_test_service
        self.results: dict[str, CategoryResult] = {}
        self._cancelled = False

    def cancel(self):
        """Cancel ongoing suite run."""
        self._cancelled = True

    async def run_category(self, category_id: str) -> CategoryResult:
        """Run a single category with error handling and duration tracking."""
        start_time = time.monotonic()
        category = self.categories.get(category_id)

        if not category:
            return CategoryResult(category_id, False, 0, 0, 0, "Category not found")

        # Check prerequisites
        for prereq in category.get("prerequisites", []):
            if prereq not in self.results or not self.results[prereq].passed:
                return CategoryResult(
                    category_id, False, 0, 0, 0,
                    f"Prerequisite {prereq} not satisfied"
                )

        # Run profiles sequentially with retry and timeout
        profiles_passed = 0
        profile_results = []

        for profile_id in category["profiles"]:
            if self._cancelled:
                return CategoryResult(
                    category_id, False, len(profile_results), profiles_passed,
                    time.monotonic() - start_time, "Cancelled by user",
                    profile_results
                )

            profile_result = await self._run_profile_with_retry(profile_id)
            profile_results.append(profile_result)

            if profile_result.passed:
                profiles_passed += 1
            else:
                logger.warning(f"Profile {profile_id} failed: {profile_result.error}")

        duration = time.monotonic() - start_time
        passed = profiles_passed == len(category["profiles"])

        return CategoryResult(
            category_id, passed,
            len(category["profiles"]), profiles_passed, duration,
            None if passed else f"{len(category['profiles']) - profiles_passed} profile(s) failed",
            profile_results
        )

    async def _run_profile_with_retry(self, profile_id: str) -> ProfileResult:
        """Run a single profile with timeout and retry on failure."""
        for attempt in range(self.RETRY_ATTEMPTS):
            start_time = time.monotonic()
            try:
                # Run with timeout
                result = await asyncio.wait_for(
                    self.load_test.run_profile(profile_id),
                    timeout=self.PROFILE_TIMEOUT_SECONDS
                )
                duration = time.monotonic() - start_time

                if result.passed:
                    return ProfileResult(profile_id, True, duration)

                # Failed but don't retry if it's a real test failure (not infrastructure)
                if attempt < self.RETRY_ATTEMPTS - 1:
                    logger.info(f"Retrying profile {profile_id} (attempt {attempt + 2})")
                    await asyncio.sleep(5)  # Brief pause before retry
                    continue

                return ProfileResult(profile_id, False, duration, "Test assertions failed")

            except asyncio.TimeoutError:
                duration = time.monotonic() - start_time
                logger.error(f"Profile {profile_id} timed out after {self.PROFILE_TIMEOUT_SECONDS}s")
                return ProfileResult(profile_id, False, duration, "Timeout exceeded")

            except Exception as e:
                duration = time.monotonic() - start_time
                logger.exception(f"Profile {profile_id} error: {e}")
                if attempt < self.RETRY_ATTEMPTS - 1:
                    await asyncio.sleep(5)
                    continue
                return ProfileResult(profile_id, False, duration, str(e))

        # Should not reach here
        return ProfileResult(profile_id, False, 0, "Unknown error")

    async def run_suite(self, category_ids: list[str]) -> list[CategoryResult]:
        """Run multiple categories in dependency order."""
        self._cancelled = False
        results = []

        for cat_id in self._resolve_order(category_ids):
            if self._cancelled:
                break
            result = await self.run_category(cat_id)
            self.results[cat_id] = result
            results.append(result)

        return results

    def _resolve_order(self, category_ids: list[str]) -> list[str]:
        """Topologically sort categories by prerequisites."""
        # Simple implementation - assumes no circular dependencies
        ordered = []
        remaining = set(category_ids)

        while remaining:
            # Find categories with satisfied prerequisites
            ready = []
            for cat_id in remaining:
                prereqs = self.categories.get(cat_id, {}).get("prerequisites", [])
                if all(p in ordered or p not in remaining for p in prereqs):
                    ready.append(cat_id)

            if not ready:
                # Circular dependency - just add remaining in order
                ordered.extend(sorted(remaining))
                break

            ordered.extend(sorted(ready))
            remaining -= set(ready)

        return ordered
```

#### REQ-15: Category UI
- New "Test Suites" tab in Load Test
- Category cards showing status, duration, prerequisites
- "Run All" button for full suite
- Progress indicator showing current category/profile

**UI Mockup: Category Test Panel**

```
┌────────────────────────────────────────────────────────────────┐
│ Test Suites                               [RUN ALL] [RESET]    │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │ Category A      │  │ Category B      │  │ Category C      │ │
│  │ ✅ PASSED       │  │ ⏳ RUNNING      │  │ ⏸️ PENDING      │ │
│  │                 │  │                 │  │                 │ │
│  │ Single CH TCP   │  │ Single CH UDP   │  │ Multi-CH TCP    │ │
│  │ 3 profiles      │  │ 2 profiles      │  │ 4 profiles      │ │
│  │ ~15 min         │  │ ~10 min         │  │ ~20 min         │ │
│  │                 │  │                 │  │                 │ │
│  │ Prereqs: None   │  │ Prereqs: A      │  │ Prereqs: A, B   │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│                                                                │
│  Progress: Category B - Profile 1/2 (Video HD Test)            │
│  ████████████░░░░░░░░░░░░░░ 35%                                │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

---

### Part 5: Pre-Flight Check UI Integration

**Source**: SOW-051

#### REQ-16: Pre-Flight Check Panel
Add pre-flight checks before test start:
```typescript
interface PreFlightCheck {
  id: string;
  name: string;
  status: 'pending' | 'checking' | 'pass' | 'fail' | 'warn';
  message?: string;
}

const PRE_FLIGHT_CHECKS: PreFlightCheck[] = [
  { id: 'agent_connection', name: 'Agent Connection' },
  { id: 'channel_status', name: 'Channel Status' },
  { id: 'storage_space', name: 'Storage Space' },      // From SOW-106
  { id: 'udp_buffer', name: 'UDP Buffer Size' },       // From SOW-106
  { id: 'link_speed', name: 'Link Speed Detection' },
  { id: 'thermal_status', name: 'Thermal Status' },
];
```

#### REQ-17: Pre-Flight Endpoint

**NOTE:** A preflight endpoint already exists at `/api/v1/preflight`. This REQ extends it with additional checks from SOW-106.

- **Existing Endpoint**: `GET /api/v1/preflight` (basic agent/backend checks)
- **Extended Endpoint**: `GET /api/v1/preflight?extended=true` (adds SOW-106 checks)
- Runs all checks in parallel
- Returns array of check results with status, message, details
- Blocks test start if any critical check fails
- Existing checks to keep: `agent_connection`, `backend_api`, `network_interfaces`
- New checks to add: `storage_space`, `udp_buffer`, `link_speed`, `thermal_status`

#### REQ-18: Pre-Flight UI
- Shows checklist before test starts
- Green checkmarks for passed checks
- Red X with message for failures
- "Run Checks" button to re-verify
- "Start Test" disabled until critical checks pass

**UI Mockup: Pre-Flight Checklist**

```
┌────────────────────────────────────────────────────────────────┐
│ Pre-Flight Checks                            [RUN CHECKS]      │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  ✅ Agent Connection         Connected (15ms)                  │
│  ✅ Channel Status           4/4 channels ready                │
│  ✅ Storage Space            12.4 GB available (1.2 GB needed) │
│  ⚠️ UDP Buffer Size          208 KB (8 MB recommended)         │
│     └─ Run: sudo sysctl -w net.core.rmem_max=8388608          │
│  ✅ Link Speed Detection     CH1: 1G, CH2: 100M               │
│  ✅ Thermal Status           CPU: 52°C (OK)                    │
│                                                                │
│  ─────────────────────────────────────────────────────────────│
│  ⚠️ 1 warning - Lidar tests may have packet loss              │
│                                                                │
│                    [START TEST]  (enabled)                     │
└────────────────────────────────────────────────────────────────┘
```

---

## Acceptance Criteria

### Part 1: StressTestReport
- [ ] REQ-1: StressTestReport schema defined in types
- [ ] REQ-2: Report generation endpoint returns valid report
- [ ] REQ-3: Export in JSON, Markdown, CSV formats works
- [ ] REQ-4: Results page displays report with anomalies

### Part 2: Bandwidth Percentage
- [ ] REQ-5: bandwidthPercent field added to schema
- [ ] REQ-6: Link speed detection endpoint works
- [ ] REQ-7: Auto-calculation produces correct values
- [ ] REQ-8: Profile editor supports both fields

### Part 3: Thresholds
- [ ] REQ-9: All traffic type thresholds defined
- [ ] REQ-10: Thresholds loadable from config file
- [ ] REQ-11: Verdict calculation uses thresholds

### Part 4: Category Testing
- [ ] REQ-12: Test categories defined for A-L
- [ ] REQ-13: Category runner executes profiles in order
- [ ] REQ-14: Full suite runner respects dependencies
- [ ] REQ-15: Category UI shows status and progress

### Part 5: Pre-Flight
- [ ] REQ-16: Pre-flight checks defined
- [ ] REQ-17: Pre-flight endpoint runs all checks
- [ ] REQ-18: UI blocks test until checks pass

---

## Test Plan

### Unit Tests
- Report generation with mock data
- Bandwidth calculation edge cases (0%, 100%, missing link speed)
- Threshold violation detection
- Category dependency resolution

### Integration Tests
- Full report generation from real test session
- Link speed detection on various hardware
- Category runner with 2-3 profiles
- Pre-flight checks with simulated failures

### Manual Tests
- Export reports and verify formatting
- Run full test suite on Brix hardware
- Verify pre-flight blocks on storage full

---

## Implementation Notes

### File Locations
- Types: `packages/kiosk-ui/src/types/reporting.ts`
- Thresholds: `packages/kiosk-backend/config/thresholds.json`
- Categories: `packages/kiosk-backend/config/test-categories.json`
- Report generator: `packages/kiosk-backend/src/services/report_generator.py`
- Pre-flight service: `packages/kiosk-backend/src/services/preflight.py`

### UI Components
- `StressTestReportCard` - Summary display
- `AnomaliesList` - Expandable anomaly details
- `CategoryTestPanel` - Category selection and status
- `PreFlightChecklist` - Check status display

---

## References

- SOW-051: Extended Load Validation & HD Video Testing
- SOW-067: Bandwidth Override Stress Testing
- SOW-103: 4-Channel Brix Stress Testing
- SOW-106: Stress Test Hardening (prerequisite)
