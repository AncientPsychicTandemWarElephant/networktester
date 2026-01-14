# SOW-062: Results Page Redesign

## Overview

**Status**: DRAFT
**Priority**: HIGH
**Estimated Complexity**: High
**Affected Components**: Frontend (TestResults page, new components), Backend (history API, results storage)
**Dependencies**: Existing results_storage.py, history.py

## Problem Statement

The current results page is outdated and insufficient for professional test reporting:

1. **Data loss**: Results use `location.state` - navigating away loses data
2. **No persistence awareness**: Page doesn't fetch from database, only accepts passed data
3. **Limited visualization**: Basic charts, no detailed plots for analysis
4. **No asset tracking**: Can't record what device was tested
5. **Poor discoverability**: No way to browse historical results from main menu
6. **Not optimized for kiosk**: Small touch targets, no distance visibility

## Proposed Solution

Complete redesign of the Results Page with:
- Large PASS/FAIL banner visible from distance
- Asset identification fields (Asset ID, Device Type, Notes)
- 8 detailed plots for comprehensive analysis
- Event timeline visualization
- Fetch from history API by test_id (integer)
- New Results Index page accessible from Main Menu

## Scope

### In Scope (Phase 1)
- Load Test results
- Interference Test results

### Out of Scope (Future SOW)
- Production Test results (separate flow currently)
- Network Scan results (discovery-focused, not test results)

## Requirements

### REQ-1: PASS/FAIL Banner

Full-width banner showing test result with specific visual requirements:

| Property | Value |
|----------|-------|
| Height | 150px |
| Font Size | 72px minimum |
| Font Weight | 800 (extra-bold) |
| PASS Background | #22c55e (green-500) |
| FAIL Background | #ef4444 (red-500) |
| Text Color | white |

Auto-navigate to results page when test completes.

### REQ-2: Asset Identification

Editable fields on results page using native Chromium touch keyboard (`inputMode="text"`):

| Field | Type | Max Length | Validation |
|-------|------|------------|------------|
| Asset ID | Text input | 64 chars | Any characters |
| Device Type | Dropdown | N/A | Enum values only |
| Notes | Text area | 2000 chars | Any characters |

**Device Type Enum Values:**
- `BRIX Module (4-port)`
- `BRIX Module (8-port)`
- `Fiber Tether`
- `Network Switch`
- `Custom`

Changes saved to database immediately on blur via PATCH API.

### REQ-3: Key Metrics Cards

4 summary cards below header, content varies by test type:

**Load Test:**
| Card 1 | Card 2 | Card 3 | Card 4 |
|--------|--------|--------|--------|
| Aggregate Mbps | Peak Mbps | Packet Loss % | Duration |

**Interference Test:**
| Card 1 | Card 2 | Card 3 | Card 4 |
|--------|--------|--------|--------|
| Headroom % | Breaking Point | Feedback Count | Duration |

### REQ-4: Event Timeline Visualization

Visual timeline showing what ran on each channel:
```
TIME    0s      15s      30s      45s      60s
CH 1    ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ Bulk TCP
CH 2    ░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ Video 4K60
CH 3    ░░░░░░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░ Lidar MID-360
CH 4    ░░░░░░░░░░░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ RS485

LEGEND: ▓ Active  ░ Idle  ▲ Event  ⚠ Warning  ✗ Failure
```

### REQ-5: Detailed Plots

8 plots for comprehensive analysis:

| # | Plot | When Shown | Description |
|---|------|------------|-------------|
| 1 | Throughput Over Time | Always | Per-channel + aggregate line chart |
| 2 | Packet Loss Over Time | Always | Shows when/where loss occurred |
| 3 | Latency Over Time | Always | Latency trends throughout test |
| 4 | Latency Distribution | Always | Histogram showing jitter visibility |
| 5 | Jitter Over Time | UDP traffic | Real-time traffic quality |
| 6 | Lidar Scan Completeness | Lidar traffic | Packets per rotation |
| 7 | Video Bitrate Stability | Video traffic | Stream consistency |
| 8 | RS485 Round-Trip Time | RS485 traffic | Command/response timing |

Each plot includes:
- Clear axis labels
- Threshold lines where applicable
- Summary statistics below (Mean, P95, P99, Max)

### REQ-6: Port Details Table

| Column | Description |
|--------|-------------|
| PORT | Channel identifier (CH 1, CH 2, etc.) |
| STATUS | ✓ PASS or ✗ FAIL with color |
| LINK | Detected link speed (100 Mbps, 1 Gbps) |
| THROUGHPUT | Achieved throughput |
| LOSS | Packet loss percentage |
| TRAFFIC | Traffic type used |

Includes TOTAL row with aggregates.

### REQ-7: Failure Analysis Section

Only shown when test result is FAIL:
- Which port(s) failed
- Expected vs Actual values
- Failure timeline (when issues started)
- Possible causes list

### REQ-8: Event Log

Timestamped text log using defined schema:

```typescript
interface TestEvent {
  timestamp_ms: number;     // Milliseconds from test start
  type: 'start' | 'info' | 'warning' | 'error' | 'end';
  channel?: string;         // e.g., "CH 1" (optional)
  message: string;          // Human-readable message
}
```

Display format:
```
00:00:00.000  ● Test session started
00:00:00.012  ● CH1 Bulk TCP started (target: 1000 Mbps)
00:00:32.445  ⚠ CH3 packet loss exceeded 1% threshold
00:01:00.005  ○ Test session ended - FAIL (1 port failed)
```

Icon mapping:
- `start` → ● (green)
- `info` → ● (blue)
- `warning` → ⚠ (yellow)
- `error` → ✗ (red)
- `end` → ○ (gray)

### REQ-9: Fetch by Test ID

Results page must support two entry modes:
1. **From test completion**: Receive data via `location.state` (existing)
2. **From history**: Fetch from API via `?id=xxx` URL param (new)

```typescript
// On mount, check for test ID param
const [searchParams] = useSearchParams();
const testId = searchParams.get('id');

if (testId) {
  // Fetch from history API
  const result = await fetch(`/api/v1/history/${testId}`);
} else if (location.state) {
  // Use passed data (from test completion)
}
```

**Note**: Uses integer `test_id` to match existing database schema and API.

### REQ-10: Backend - Single Result Endpoint

Existing endpoint (already implemented in history.py:113):

```
GET /api/v1/history/{test_id}

Path Parameters:
  test_id: integer (primary key from test_runs table)

Response (extended with new fields):
{
  "id": 123,
  "test_type": "load",
  "started_at": "2026-01-14T15:23:45Z",
  "completed_at": "2026-01-14T15:26:15Z",
  "status": "completed",
  "overall_result": "pass",
  "asset_id": "ROV-042",           // NEW
  "device_type": "BRIX Module (4-port)",  // NEW
  "notes": "Testing after repair",  // NEW
  "config": { ... },
  "port_results": [ ... ],
  "metrics_history": [ ... ],       // NEW - for plots
  "events": [ ... ]                 // NEW - for event log
}
```

### REQ-11: Backend - Update Asset Info

New PATCH endpoint to update asset identification:

```
PATCH /api/v1/history/{test_id}

Path Parameters:
  test_id: integer

Body (all fields optional):
{
  "asset_id": "ROV-042",              // max 64 chars
  "device_type": "BRIX Module (4-port)",  // must be valid enum
  "notes": "Updated notes"            // max 2000 chars
}

Validation:
- asset_id: string, max 64 characters
- device_type: must be one of enum values (see REQ-2)
- notes: string, max 2000 characters

Response:
  200 OK: { "updated": true }
  400 Bad Request: { "error": "VALIDATION_ERROR", "message": "..." }
  404 Not Found: { "error": "TEST_NOT_FOUND", "message": "..." }
```

### REQ-12: Database Schema Updates

Add columns to `test_runs` table (not `test_results`):

```sql
-- Asset identification fields
ALTER TABLE test_runs ADD COLUMN asset_id TEXT;
ALTER TABLE test_runs ADD COLUMN device_type TEXT;
ALTER TABLE test_runs ADD COLUMN notes TEXT;

-- Time-series data for plots (JSON array of samples)
ALTER TABLE test_runs ADD COLUMN metrics_history_json TEXT;

-- Event log (JSON array of TestEvent objects)
ALTER TABLE test_runs ADD COLUMN events_json TEXT;
```

**metrics_history_json schema:**
```json
[
  {
    "timestamp_ms": 0,
    "channels": {
      "CH 1": { "throughput_mbps": 950, "loss_percent": 0.0, "latency_ms": 1.2, "jitter_ms": 0.3 },
      "CH 2": { "throughput_mbps": 40, "loss_percent": 0.0, "latency_ms": 1.1, "jitter_ms": 0.2 }
    },
    "aggregate": { "throughput_mbps": 990, "loss_percent": 0.0 }
  },
  // ... sample every 1 second
]
```

**events_json schema:**
```json
[
  { "timestamp_ms": 0, "type": "start", "message": "Test session started" },
  { "timestamp_ms": 12, "type": "info", "channel": "CH 1", "message": "Bulk TCP started (target: 1000 Mbps)" },
  { "timestamp_ms": 32445, "type": "warning", "channel": "CH 3", "message": "Packet loss exceeded 1% threshold" }
]
```

### REQ-13: Results Index Page (Main Menu Access)

New page at `/results` route showing all historical tests:
- Touch-friendly list (60px row height minimum)
- Columns: Test Type icon, Date/Time, Asset ID, Key Metric, PASS/FAIL badge
- Filters: Test Type chips, Pass/Fail toggle
- Pagination: **Default 20 per page**, configurable via URL param `?limit=N`
- Tap row → navigate to Results page with `?id={test_id}`

### REQ-14: Main Menu Changes

- Move Settings button to footer
- Add "Results" as 4th main button
- Results button navigates to Results Index page

### REQ-15: Auto-Navigate on Test Complete

When any test completes:
1. Automatically navigate to Results page
2. Pass test_id and full result data via location.state
3. Big PASS/FAIL banner immediately visible

### REQ-16: Error Handling

**404 - Test Not Found:**
```tsx
<div className="error-state">
  <h2>Test Not Found</h2>
  <p>The requested test (ID: {testId}) was not found.</p>
  <button onClick={() => navigate('/results')}>Back to Results</button>
  <button onClick={() => navigate('/')}>Back to Menu</button>
</div>
```

**Network Error:**
```tsx
<div className="error-state">
  <h2>Unable to Load Results</h2>
  <p>Could not connect to the server.</p>
  <button onClick={retry}>Retry</button>
  <button onClick={() => navigate('/')}>Back to Menu</button>
</div>
```

**Schema Mismatch (missing fields):**
- Display available fields with graceful degradation
- Hide sections that require missing data
- No crash or blank screen

## Section Order (Scrollable Page)

1. PASS/FAIL Banner (150px)
2. Header Info (Asset, Date, Duration)
3. Key Metrics (4 cards)
4. Event Timeline (visual)
5. Throughput Over Time (plot)
6. Port Details Table
7. Packet Loss Over Time (plot)
8. Latency Over Time (plot)
9. Latency Distribution (histogram)
10. Jitter Over Time (plot, conditional)
11. Traffic-Specific Plots (Lidar/Video/RS485, conditional)
12. Failure Analysis (conditional)
13. Event Log (text)
14. Notes (editable)
15. Footer (Back + Export PDF - see SOW-063)

## Implementation Plan

### Phase 1: Backend Foundation

| Step | Task | Files |
|------|------|-------|
| 1.1 | Add asset columns to test_runs table | `services/results_storage.py` |
| 1.2 | Add metrics_history_json column | `services/results_storage.py` |
| 1.3 | Add events_json column | `services/results_storage.py` |
| 1.4 | Update save_result to store metrics history | `services/results_storage.py` |
| 1.5 | Update get_test_result to return new fields | `services/results_storage.py` |
| 1.6 | Create PATCH /history/{test_id} endpoint | `routes/history.py` |
| 1.7 | Add validation for PATCH body | `routes/history.py` |

### Phase 2: Results Page Refactor

| Step | Task | Files |
|------|------|-------|
| 2.1 | Create PassFailBanner component | `components/TestResults/PassFailBanner.tsx` |
| 2.2 | Create HeaderInfo component with editable fields | `components/TestResults/HeaderInfo.tsx` |
| 2.3 | Create MetricsCards component | `components/TestResults/MetricsCards.tsx` |
| 2.4 | Create EventTimeline component | `components/TestResults/EventTimeline.tsx` |
| 2.5 | Refactor ThroughputPlot for detailed view | `components/TestResults/ThroughputPlot.tsx` |
| 2.6 | Create PacketLossPlot component | `components/TestResults/PacketLossPlot.tsx` |
| 2.7 | Create LatencyPlot component | `components/TestResults/LatencyPlot.tsx` |
| 2.8 | Create LatencyHistogram component | `components/TestResults/LatencyHistogram.tsx` |
| 2.9 | Create JitterPlot component | `components/TestResults/JitterPlot.tsx` |
| 2.10 | Create LidarScanPlot component | `components/TestResults/LidarScanPlot.tsx` |
| 2.11 | Create VideoBitratePlot component | `components/TestResults/VideoBitratePlot.tsx` |
| 2.12 | Create RS485RttPlot component | `components/TestResults/RS485RttPlot.tsx` |
| 2.13 | Create PortDetailsTable component | `components/TestResults/PortDetailsTable.tsx` |
| 2.14 | Create FailureAnalysisPanel component | `components/TestResults/FailureAnalysisPanel.tsx` |
| 2.15 | Create EventLogPanel component | `components/TestResults/EventLogPanel.tsx` |
| 2.16 | Create NotesEditor component | `components/TestResults/NotesEditor.tsx` |
| 2.17 | Rewrite Results page to compose all sections | `pages/TestResults/index.tsx` |
| 2.18 | Add test_id URL param support | `pages/TestResults/index.tsx` |
| 2.19 | Add error handling states | `pages/TestResults/index.tsx` |

### Phase 3: Results Index Page

| Step | Task | Files |
|------|------|-------|
| 3.1 | Create ResultsIndex page | `pages/ResultsIndex/index.tsx` |
| 3.2 | Create ResultsListItem component | `components/ResultsIndex/ResultsListItem.tsx` |
| 3.3 | Create FilterBar component | `components/ResultsIndex/FilterBar.tsx` |
| 3.4 | Add /results route | `App.tsx` |

### Phase 4: Main Menu Changes

| Step | Task | Files |
|------|------|-------|
| 4.1 | Move Settings to footer | `pages/MainMenu.tsx` |
| 4.2 | Add Results button (4th main button) | `pages/MainMenu.tsx` |

### Phase 5: Auto-Navigate & Data Capture

| Step | Task | Files |
|------|------|-------|
| 5.1 | Capture metrics_history during test | `hooks/useTestEngine.ts` |
| 5.2 | Capture events during test | `hooks/useTestEngine.ts` |
| 5.3 | Add auto-navigate on test completion | `hooks/useTestEngine.ts` |
| 5.4 | Ensure all test types navigate to results | Various test pages |

## Acceptance Criteria

### Results Page
- [ ] PASS banner: 150px tall, 72px font, green (#22c55e)
- [ ] FAIL banner: 150px tall, 72px font, red (#ef4444)
- [ ] Asset ID editable via tap → native keyboard
- [ ] Device Type selectable via dropdown (5 options)
- [ ] Notes editable via tap → native keyboard (max 2000 chars)
- [ ] All 8 plots render correctly with data
- [ ] Event timeline shows channel activity visually
- [ ] Port details table shows all channels
- [ ] Failure analysis shows only on FAIL results
- [ ] Event log shows timestamped events with icons
- [ ] Page works when navigated to directly with `?id=` param
- [ ] Page works when navigated from test completion with location.state
- [ ] 404 error shows friendly message with navigation options
- [ ] Network error shows retry button

### Results Index
- [ ] Lists all historical tests
- [ ] Filter by test type works
- [ ] Filter by pass/fail works
- [ ] Tapping row navigates to Results page with `?id=`
- [ ] Pagination shows 20 per page by default
- [ ] Has more indicator when more pages exist

### Main Menu
- [ ] Settings button in footer
- [ ] Results button as 4th main button
- [ ] Results button navigates to Results Index

### Backend
- [ ] GET /history/{test_id} returns metrics_history and events
- [ ] PATCH /history/{test_id} updates asset info
- [ ] PATCH validates field lengths and enum values
- [ ] Asset info persisted in test_runs table
- [ ] Metrics history persisted in test_runs table

## Test Scenarios

| Scenario | Expected Result |
|----------|-----------------|
| Complete Load Test | Auto-navigate to results, PASS banner shown |
| Complete failing test | Auto-navigate to results, FAIL banner shown, failure analysis visible |
| Edit Asset ID | Tap field, keyboard appears, save on blur |
| Edit Asset ID > 64 chars | Truncated or rejected |
| Navigate from Results Index | Fetch data from API, display correctly |
| Navigate with invalid test_id | 404 error with navigation options |
| View Lidar test results | Lidar-specific plot shown |
| View Video test results | Video-specific plot shown |
| View RS485 test results | RS485-specific plot shown |
| View old test without metrics_history | Graceful degradation, plots hidden |

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| Large page may be slow to render | Medium | Lazy load plots, virtualize if needed |
| Metrics history may be large | Medium | Downsample to 1 sample/second, limit to 3600 samples max |
| Touch keyboard may obscure fields | Low | Scroll field into view on focus |
| Old tests missing new fields | Low | Graceful degradation - hide missing sections |

## Dependencies

| Item | Relationship |
|------|--------------|
| results_storage.py | Existing - needs schema update |
| history.py | Existing - needs PATCH endpoint |
| recharts library | Existing - used for plots |
| SOW-063 | PDF Export - builds on this SOW |

## Estimated Effort

| Phase | Complexity | Estimate |
|-------|------------|----------|
| Phase 1: Backend | Low-Medium | 3-4 hours |
| Phase 2: Results Page | High | 8-10 hours |
| Phase 3: Results Index | Medium | 3-4 hours |
| Phase 4: Main Menu | Low | 1 hour |
| Phase 5: Auto-Navigate & Data | Medium | 2-3 hours |
| **Total** | | **17-22 hours** |

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-14 | Claude | Initial SOW from brainstorm |
| 1.1 | 2026-01-14 | Claude | Fixed: test_id vs session_id, table name, added metrics_history schema, PATCH validation, error handling, event log schema, measurable banner specs, pagination default, scope clarification |
