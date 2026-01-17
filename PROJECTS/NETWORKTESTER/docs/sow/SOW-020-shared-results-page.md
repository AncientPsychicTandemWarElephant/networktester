# SOW-020: Shared Results Page - Time-Based Channel Activity View

## Overview

**Purpose:** Create a shared results page component for both Interference Test and Load Test, featuring a time-based timeline with per-channel activity visualization and feedback/event markers.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS

**Display:** 1920x1080 touchscreen, landscape orientation

**Replaces:** Current ResultsTimeline component (percentage-based)

**Related SOWs:**
- SOW-018: Load Test (navigates here on completion)
- SOW-019: Interference Test (navigates here on completion)
- SOW-023: Advanced Traffic Profiles (provides bidirectional analysis data)

## Requirements

### Functional Requirements

1. **Time-Based Timeline**
   - X-axis shows elapsed time (0:00, 1:00, 2:00, etc.)
   - Auto-scales based on test duration
   - Tick marks at regular intervals (30s, 1min, or 5min depending on duration)

2. **Per-Channel Activity Bars**
   - 5 horizontal bars (CH 1-5), one per channel
   - Shows activity level over time as filled regions
   - Inactive periods shown as empty/dim
   - Right side shows summary (Max throughput or Max level)

3. **Event Markers on Timeline**
   - Feedback events (Interference Test): ✓ ⚠ ✗ icons at recorded time
   - Plan events (Load Test): Named markers (START, RAMP, PEAK, etc.)
   - Markers aligned below channel bars
   - Tap marker to see details

4. **Summary Panel**
   - Test type (Interference / Load)
   - Total duration
   - Channels used (count of active)
   - Feedback/event counts with icons

5. **Event Log Panel**
   - Chronological list of feedback/events
   - Timestamp + icon + description
   - Shows channel state at time of event
   - Scrollable if many entries

6. **Export Functionality**
   - EXPORT LOG button saves JSON file
   - Includes all events, channel data, timestamps
   - Filename includes test type and date

7. **Bidirectional Analysis (Optional)**
   - When agent data collection is enabled (via SOW-023)
   - Shows KIOSK SENT vs AGENT RECEIVED comparison
   - Displays diagnostic verdicts with recommendations
   - See SOW-023 for full bidirectional analysis specification

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Render Time | < 200ms | Results page load |
| Touch Target Size | >= 60px | All buttons |
| Timeline Resolution | 1 second | Event positioning accuracy |
| Max Events | 500 | Without performance degradation |

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Touch Targets | Minimum 60px for all interactive elements |
| ARIA Labels | All interactive elements labeled |
| Screen Reader | Summary announced on page load |
| Color Coding | Icons + text, not color alone |

## Screen Layout

### Results Page
```
┌────────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK                    TEST RESULTS                      Duration: 5:23 │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ CHANNEL ACTIVITY                                                     │  │
│  │                                                                      │  │
│  │      0:00    1:00    2:00    3:00    4:00    5:00                    │  │
│  │        │       │       │       │       │       │                     │  │
│  │ CH 1  ░░░░████████████████████████████░░░░░░░░░  Max: 940 Mbps       │  │
│  │ CH 2  ░░░░░░░░████████████████░░░░░░░░░░░░░░░░░  Max: 512 Mbps       │  │
│  │ CH 3  ░░░░░░░░░░░░████████████████████████████░  Max: 100%           │  │
│  │ CH 4  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  Inactive            │  │
│  │ CH 5  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  Inactive            │  │
│  │        │       │       │       │       │                             │  │
│  │        ✓       ⚠       ⚠       ✗                                     │  │
│  │     ALL GOOD  CHOPPY  LAG   LOST                                     │  │
│  │                                                                      │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
│  ┌─────────────────────────────────┐  ┌──────────────────────────────────┐ │
│  │ SUMMARY                         │  │ EVENT LOG                        │ │
│  │                                 │  │                                  │ │
│  │  Test Type:    Interference     │  │ 1:15  ✓ ALL GOOD                 │ │
│  │  Duration:     5:23             │  │ 2:30  ⚠ VIDEO CHOPPY  (CH1: 80%) │ │
│  │  Channels:     3 active         │  │ 3:45  ⚠ CTRL LAG      (CH3:100%) │ │
│  │                                 │  │ 4:12  ✗ LOST CONN     (CH1+3)    │ │
│  │  ┌─────────┬─────────┬───────┐  │  │                                  │ │
│  │  │   ✓ 1   │   ⚠ 2   │  ✗ 1  │  │  │                                  │ │
│  │  │  GOOD   │  WARN   │ CRIT  │  │  │                                  │ │
│  │  └─────────┴─────────┴───────┘  │  │                                  │ │
│  │                                 │  │                                  │ │
│  └─────────────────────────────────┘  └──────────────────────────────────┘ │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                            [ EXPORT LOG ]    [ DONE ]      │
└────────────────────────────────────────────────────────────────────────────┘
```

### Load Test Variant
```
┌────────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK                    TEST RESULTS                      Duration: 5:00 │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ CHANNEL ACTIVITY                                                     │  │
│  │                                                                      │  │
│  │      0:00    1:00    2:00    3:00    4:00    5:00                    │  │
│  │        │       │       │       │       │       │                     │  │
│  │ CH 1  ░░██████████████████████████████████████░  Avg: 892 Mbps       │  │
│  │ CH 2  ░░░░░░██████████████████████░░░░░░░░░░░░░  Avg: 501 Mbps       │  │
│  │ CH 3  ░░░░░░░░░░██████████████████████████████░  Avg: 943 Mbps       │  │
│  │ CH 4  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  Inactive            │  │
│  │ CH 5  ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░  Inactive            │  │
│  │        │       │       │       │       │                             │  │
│  │      START   RAMP    PEAK    EASE   COOL                             │  │
│  │                                                                      │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
│  ┌─────────────────────────────────┐  ┌──────────────────────────────────┐ │
│  │ SUMMARY                         │  │ EVENT LOG                        │ │
│  │                                 │  │                                  │ │
│  │  Test Type:    Load Test        │  │ 0:00  ▶ START    CH1: TCP 100    │ │
│  │  Duration:     5:00             │  │ 1:00  ▲ RAMP     CH1+2: TCP 500  │ │
│  │  Channels:     3 active         │  │ 2:00  ■ PEAK     CH1-3: TCP MAX  │ │
│  │  Plan:         Peak Load Test   │  │ 3:00  ▼ EASE     CH1+2: TCP 500  │ │
│  │                                 │  │ 4:00  ○ COOL     CH1: TCP 100    │ │
│  │  Avg Throughput: 2.3 Gbps       │  │                                  │ │
│  │  Peak Throughput: 2.8 Gbps      │  │                                  │ │
│  │                                 │  │                                  │ │
│  └─────────────────────────────────┘  └──────────────────────────────────┘ │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                            [ EXPORT LOG ]    [ DONE ]      │
└────────────────────────────────────────────────────────────────────────────┘
```

### Load Test with Bidirectional Analysis (Agent Collection Enabled)
```
┌────────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK                    TEST RESULTS                      Duration: 5:00 │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ CHANNEL ACTIVITY                                                     │  │
│  │      0:00    1:00    2:00    3:00    4:00    5:00                    │  │
│  │ CH 1  ░░██████████████████████████████████████░  Avg: 892 Mbps       │  │
│  │ CH 2  ░░░░░░██████████████████████░░░░░░░░░░░░░  Avg: 501 Mbps       │  │
│  │ CH 3  ░░░░░░░░░░██████████████████████████████░  Avg: 943 Mbps       │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ BIDIRECTIONAL ANALYSIS                   (Agent data available)      │  │
│  │ ┌────────────────────────────────────────────────────────────────┐   │  │
│  │ │              KIOSK (SENT)         AGENT (RECEIVED)             │   │  │
│  │ │ CH1 Bulk TCP   1,200,000 pkts      1,198,500 pkts              │   │  │
│  │ │ CH2 Video      1,368,000 pkts      1,366,800 pkts              │   │  │
│  │ │ CH3 Lidar      6,000,000 pkts      5,991,000 pkts              │   │  │
│  │ └────────────────────────────────────────────────────────────────┘   │  │
│  │ VERDICTS:                                                            │  │
│  │   CH1: 0.12% loss - PASS (network loss, agent OK)                   │  │
│  │   CH2: 0.09% loss, 3.1ms jitter - PASS (video suitable)             │  │
│  │   CH3: 0.15% loss - PASS (lidar acceptable)                         │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
│  ┌─────────────────────────────────┐  ┌──────────────────────────────────┐ │
│  │ SUMMARY                         │  │ EVENT LOG                        │ │
│  │  Test Type:    Load Test        │  │ 0:00  ▶ START    CH1-3: Active   │ │
│  │  Duration:     5:00             │  │ 5:00  ■ COMPLETE All channels    │ │
│  │  Channels:     3 active         │  │                                  │ │
│  │  Agent Data:   ● Collected      │  │                                  │ │
│  └─────────────────────────────────┘  └──────────────────────────────────┘ │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                            [ EXPORT LOG ]    [ DONE ]      │
└────────────────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Header Bar (60px height)
| Element | Position | Size | Content |
|---------|----------|------|---------|
| Back Button | Left | 100px x 60px | "◄ BACK" |
| Title | Center | auto | "TEST RESULTS" |
| Duration | Right | 200px | "Duration: M:SS" |

### Channel Activity Panel (top, ~400px height)
| Element | Description |
|---------|-------------|
| Title | "CHANNEL ACTIVITY" |
| Time axis | Horizontal, auto-scaled tick marks |
| Channel rows | 5 rows, 40px height each |
| Activity bars | Filled regions showing level over time |
| Summary column | Right side, shows max/avg value |
| Event markers | Below channel rows, aligned to time |

### Channel Bar Visualization
| State | Visual |
|-------|--------|
| Inactive | Empty/transparent (░) |
| Active (low) | Light fill (▒) |
| Active (high) | Solid fill (█) |
| Activity intensity | Gradient based on level/throughput |

### Summary Panel (bottom left, ~45% width)
| Property | Value |
|----------|-------|
| Background | bg-card with border |
| Padding | 24px |
| Stats | Test type, duration, channel count |
| Feedback counts | 3-column grid with icons |

### Event Log Panel (bottom right, ~55% width)
| Property | Value |
|----------|-------|
| Background | bg-card with border |
| Font | Monospace, 14px |
| Max visible | 6-8 entries |
| Scroll | Touch-scrollable |
| Entry format | "M:SS  ICON  DESCRIPTION  (context)" |

### Footer (80px height)
| Button | Size | Position |
|--------|------|----------|
| EXPORT LOG | 160px x 56px | Right side |
| DONE | 160px x 56px | Rightmost |

## Component Structure

### Props Interfaces

```typescript
// TestResultsPage.tsx (shared)
interface TestResultsPageProps {
  testType: 'interference' | 'load';
  duration: number;                    // Total seconds
  channelActivity: ChannelActivityData[];
  events: ResultEvent[];
  summary: TestSummary;
  bidirectionalData?: ChannelComparison[];  // Optional - from SOW-023 agent collection
  onExport: () => void;
  onDone: () => void;
}

interface ChannelActivityData {
  channel: string;                     // "CH 1", "CH 2", etc.
  segments: ActivitySegment[];         // Time segments with levels
  summaryValue: string;                // "Max: 940 Mbps" or "Inactive"
}

interface ActivitySegment {
  startTime: number;                   // Seconds from test start
  endTime: number;
  level: number;                       // 0-100 for interference, Mbps for load
  mode?: string;                       // "TCP", "UDP", "10s", "CONST", etc.
}

// ChannelActivityChart.tsx
interface ChannelActivityChartProps {
  duration: number;
  channels: ChannelActivityData[];
  events: ResultEvent[];
  testType: 'interference' | 'load';
}

// ResultEvent - unified for both test types
interface ResultEvent {
  time: number;                        // Seconds from test start
  type: 'feedback' | 'plan_event' | 'config_change';
  icon: '✓' | '⚠' | '✗' | '▶' | '▲' | '■' | '▼' | '○';
  label: string;                       // "ALL GOOD", "RAMP", etc.
  severity?: 'good' | 'warning' | 'critical' | 'info';
  context?: string;                    // "CH1: 80%", "CH1+2: TCP 500"
}

// SummaryPanel.tsx
interface SummaryPanelProps {
  testType: 'interference' | 'load';
  summary: TestSummary;
}

interface TestSummary {
  duration: number;
  activeChannels: number;
  // Interference-specific
  feedbackCounts?: {
    good: number;
    warning: number;
    critical: number;
  };
  // Load-specific
  planName?: string;
  avgThroughput?: number;
  peakThroughput?: number;
}

// EventLogPanel.tsx
interface EventLogPanelProps {
  events: ResultEvent[];
}

// BidirectionalAnalysisPanel.tsx (Optional - when agent data available)
interface BidirectionalAnalysisPanelProps {
  channelComparisons: ChannelComparison[];
}

interface ChannelComparison {
  channel: string;                      // "CH 1", "CH 2", etc.
  trafficType: string;                  // "Bulk TCP", "Video", "Lidar"
  kioskSent: {
    packets: number;
    bytes: number;
  };
  agentReceived: {
    packets: number;
    bytes: number;
    jitter?: number;                    // ms, for video/lidar
  };
  verdict: {
    status: 'pass' | 'warn' | 'fail';
    lossPercent: number;
    message: string;                    // "PASS (network loss, agent OK)"
  };
}
```

### Test IDs

| Element | Test ID |
|---------|---------|
| Back button | `back-button` |
| Results page | `results-page` |
| Channel activity chart | `channel-activity-chart` |
| Channel row (per ch) | `channel-row-{1-5}` |
| Time axis | `time-axis` |
| Event marker (per event) | `event-marker-{index}` |
| Summary panel | `summary-panel` |
| Event log panel | `event-log-panel` |
| Event log entry (per entry) | `event-log-entry-{index}` |
| Export button | `export-button` |
| Done button | `done-button` |
| Bidirectional panel | `bidirectional-panel` |
| Channel comparison row | `bidir-channel-{1-5}` |
| Verdict row | `verdict-{1-5}` |

## Time Axis Scaling

| Duration | Tick Interval | Labels |
|----------|---------------|--------|
| < 2 min | 15 seconds | 0:00, 0:15, 0:30... |
| 2-10 min | 1 minute | 0:00, 1:00, 2:00... |
| 10-30 min | 5 minutes | 0:00, 5:00, 10:00... |
| > 30 min | 10 minutes | 0:00, 10:00, 20:00... |

## Event Icons

### Interference Test Feedback
| Feedback | Icon | Color |
|----------|------|-------|
| ALL GOOD | ✓ | Green |
| VIDEO CHOPPY | ⚠ | Yellow |
| CTRL LAG | ⚠ | Yellow |
| LOST CONN | ✗ | Red |

### Load Test Plan Events
| Event Type | Icon | Color |
|------------|------|-------|
| START | ▶ | Blue |
| RAMP (up) | ▲ | Blue |
| PEAK | ■ | Blue |
| EASE (down) | ▼ | Blue |
| COOL | ○ | Gray |

## Export JSON Format

```json
{
  "testType": "interference",
  "timestamp": "2026-01-08T10:30:00Z",
  "duration": 323,
  "channels": [
    {
      "channel": "CH 1",
      "segments": [
        { "startTime": 0, "endTime": 60, "level": 0 },
        { "startTime": 60, "endTime": 300, "level": 80, "mode": "CONST" }
      ],
      "maxLevel": 80
    }
  ],
  "events": [
    {
      "time": 75,
      "type": "feedback",
      "label": "ALL GOOD",
      "severity": "good",
      "context": "CH1: 80%"
    }
  ],
  "summary": {
    "activeChannels": 3,
    "feedbackCounts": { "good": 1, "warning": 2, "critical": 1 }
  },
  "bidirectionalAnalysis": {
    "enabled": true,
    "channels": [
      {
        "channel": "CH 1",
        "trafficType": "Bulk TCP",
        "kioskSent": { "packets": 1200000, "bytes": 1440000000 },
        "agentReceived": { "packets": 1198500, "bytes": 1438200000 },
        "verdict": { "status": "pass", "lossPercent": 0.12, "message": "network loss, agent OK" }
      }
    ]
  }
}
```

## File Structure

```
packages/kiosk-ui/src/
├── pages/
│   └── TestResults/
│       └── index.tsx                  # Shared results page
├── components/
│   └── TestResults/
│       ├── index.ts                   # Exports
│       ├── ChannelActivityChart.tsx   # Timeline with channel bars
│       ├── SummaryPanel.tsx           # Test summary stats
│       ├── EventLogPanel.tsx          # Scrollable event list
│       ├── EventMarker.tsx            # Individual event icon
│       └── BidirectionalAnalysisPanel.tsx  # Optional agent comparison
```

## Integration

### From Interference Test
```typescript
// In InterferenceTest/index.tsx
const handleViewResults = () => {
  navigate('/results', {
    state: {
      testType: 'interference',
      duration: testDuration,
      channelActivity: buildChannelActivity(channels, events),
      events: buildResultEvents(events),
      summary: buildSummary(events),
    }
  });
};
```

### From Load Test
```typescript
// In LoadTest/index.tsx
const handleViewResults = () => {
  navigate('/results', {
    state: {
      testType: 'load',
      duration: plan.duration,
      channelActivity: buildChannelActivity(metrics),
      events: buildResultEvents(plan.events),
      summary: buildSummary(metrics, plan),
    }
  });
};
```

## Acceptance Criteria

### Must Have
- [ ] Time-based X-axis with auto-scaling tick marks
- [ ] 5 channel activity bars showing level over time
- [ ] Summary value per channel (Max/Avg or Inactive)
- [ ] Event markers positioned at correct time
- [ ] Summary panel with test stats
- [ ] Event log with timestamps and context
- [ ] EXPORT LOG saves JSON file
- [ ] DONE returns to test page
- [ ] Works for both Interference and Load tests

### Should Have
- [ ] Activity bars show intensity gradient
- [ ] Tap event marker shows tooltip
- [ ] Smooth scroll on event log
- [ ] Event markers don't overlap (stagger if close)
- [ ] Bidirectional analysis panel when agent data available
- [ ] Per-channel comparison with sent vs received counts
- [ ] Diagnostic verdicts with pass/warn/fail status

### Could Have
- [ ] Pinch-to-zoom on timeline
- [ ] Tap channel row to highlight
- [ ] Compare multiple test results
- [ ] Print-friendly view

## Test Plan

1. **Unit Tests**
   - Time axis scaling calculations
   - Event positioning accuracy
   - Summary calculations

2. **Integration Tests**
   - Navigate from Interference Test to Results
   - Navigate from Load Test to Results
   - Export JSON file generation

3. **Manual Tests**
   - Visual accuracy of timeline
   - Touch scrolling on event log
   - Various test durations (30s, 5min, 30min)
   - Export file contents
