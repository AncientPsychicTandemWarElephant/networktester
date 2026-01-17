# SOW-021: Production Test Results - Pass/Fail Summary Page

## Overview

**Purpose:** Simple results page for Production Test showing pass/fail status per port with throughput measurements and threshold comparison.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS

**Display:** 1920x1080 touchscreen, landscape orientation

**Related SOWs:**
- SOW-017: Production Test (navigates here on completion)
- SOW-020: Shared Results Page (used by Load Test and Interference Test)

## Design Philosophy

Production Test Results is intentionally **simple and focused**:
- Quick pass/fail summary at a glance
- Per-port results with threshold comparison
- Export capability for records
- No complex charts or timelines (that's SOW-020)

This differs from the Shared Results Page (SOW-020) which shows detailed time-based activity for Load Test and Interference Test.

## Requirements

### Functional Requirements

1. **Pass/Fail Summary Banner**
   - Large, prominent status indicator
   - "ALL PASSED" (green) or "X FAILED" (red)
   - Shows count: "3 of 3 ports" or "2 of 5 ports failed"

2. **Port Results Table**
   - Columns: PORT, STATUS, SPEED, THRESHOLD
   - Status: ● PASS (green), ✗ FAIL (red), - SKIPPED (gray)
   - Speed: Measured throughput in Mbps
   - Threshold: Visual bar showing % of threshold achieved

3. **Test Info Footer**
   - Test duration
   - Threshold value used
   - Profile name (always "Production - TCP MAX")

4. **Export Functionality**
   - EXPORT LOG button saves JSON file
   - Includes all port results, timestamps, threshold

5. **Navigation**
   - DONE button returns to Production Test page
   - Resets test state for new test

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Page Load | < 100ms | From navigation to render |
| Touch Target Size | >= 60px | All buttons |
| Export Time | < 500ms | File generation |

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
│ ◄ BACK                 PRODUCTION TEST RESULTS                             │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│                        ┌──────────────────────────┐                        │
│                        │                          │                        │
│                        │      ✓ ALL PASSED        │                        │
│                        │      3 of 3 ports        │                        │
│                        │                          │                        │
│                        └──────────────────────────┘                        │
│                              (green background)                            │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ PORT RESULTS                                                         │  │
│  │ ┌────────┬──────────────┬─────────────┬─────────────────────────────┐│  │
│  │ │ PORT   │ STATUS       │ SPEED       │ THRESHOLD                   ││  │
│  │ ├────────┼──────────────┼─────────────┼─────────────────────────────┤│  │
│  │ │ CH 1   │ ● PASS       │ 941 Mbps    │ ████████████████████ 104%   ││  │
│  │ │ CH 2   │ ● PASS       │ 938 Mbps    │ ███████████████████░ 104%   ││  │
│  │ │ CH 3   │ ● PASS       │ 912 Mbps    │ ██████████████████░░ 101%   ││  │
│  │ │ CH 4   │ - SKIPPED    │ -           │                             ││  │
│  │ │ CH 5   │ - SKIPPED    │ -           │                             ││  │
│  │ └────────┴──────────────┴─────────────┴─────────────────────────────┘│  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ Duration: 0:45   │   Threshold: 900 Mbps   │   Profile: TCP MAX      │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                            [ EXPORT LOG ]    [ DONE ]      │
└────────────────────────────────────────────────────────────────────────────┘
```

### Failed State
```
┌────────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK                 PRODUCTION TEST RESULTS                             │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│                        ┌──────────────────────────┐                        │
│                        │                          │                        │
│                        │      ✗ 2 FAILED          │                        │
│                        │      of 5 ports          │                        │
│                        │                          │                        │
│                        └──────────────────────────┘                        │
│                               (red background)                             │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ PORT RESULTS                                                         │  │
│  │ ┌────────┬──────────────┬─────────────┬─────────────────────────────┐│  │
│  │ │ PORT   │ STATUS       │ SPEED       │ THRESHOLD                   ││  │
│  │ ├────────┼──────────────┼─────────────┼─────────────────────────────┤│  │
│  │ │ CH 1   │ ● PASS       │ 941 Mbps    │ ████████████████████ 104%   ││  │
│  │ │ CH 2   │ ✗ FAIL       │ 742 Mbps    │ ████████████████░░░░  82%   ││  │
│  │ │ CH 3   │ ● PASS       │ 912 Mbps    │ ██████████████████░░ 101%   ││  │
│  │ │ CH 4   │ ✗ FAIL       │ 156 Mbps    │ ███░░░░░░░░░░░░░░░░░  17%   ││  │
│  │ │ CH 5   │ ● PASS       │ 928 Mbps    │ ███████████████████░ 103%   ││  │
│  │ └────────┴──────────────┴─────────────┴─────────────────────────────┘│  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ Duration: 1:23   │   Threshold: 900 Mbps   │   Profile: TCP MAX      │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                            [ EXPORT LOG ]    [ DONE ]      │
└────────────────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Header Bar (60px height)
| Element | Position | Size | Content |
|---------|----------|------|---------|
| Back Button | Left | 100px × 60px | "◄ BACK" |
| Title | Center | auto | "PRODUCTION TEST RESULTS" |

### Summary Banner (150px height)
| Property | Value |
|----------|-------|
| Width | 400px centered |
| Border radius | 16px |
| Pass background | bg-green-600 |
| Fail background | bg-red-600 |
| Icon size | 48px |
| Title size | 32px bold |
| Subtitle size | 18px |

### Port Results Table
| Column | Width | Content |
|--------|-------|---------|
| PORT | 100px | CH 1, CH 2, etc. |
| STATUS | 150px | Icon + text (PASS/FAIL/SKIPPED) |
| SPEED | 150px | Mbps value or "-" |
| THRESHOLD | 300px | Progress bar + percentage |

### Threshold Bar
| Property | Value |
|----------|-------|
| Height | 24px |
| Background | bg-gray-700 |
| Fill (pass) | bg-green-500 |
| Fill (fail) | bg-red-500 |
| Max display | 120% (bars can exceed 100%) |

### Test Info Bar
| Property | Value |
|----------|-------|
| Height | 48px |
| Background | bg-card |
| Layout | 3-column flex |
| Font | 16px |

### Footer (80px height)
| Button | Size | Position |
|--------|------|----------|
| EXPORT LOG | 160px × 56px | Right side |
| DONE | 160px × 56px | Rightmost |

## Component Structure

### Props Interfaces

```typescript
// ProductionTestResultsPage.tsx
interface ProductionTestResultsProps {
  results: ProductionTestResult;
  onExport: () => void;
  onDone: () => void;
}

interface ProductionTestResult {
  timestamp: string;                    // ISO timestamp
  duration: number;                     // Seconds
  threshold: number;                    // Mbps
  profile: string;                      // "TCP MAX"
  ports: PortTestResult[];
  summary: {
    totalPorts: number;
    passedPorts: number;
    failedPorts: number;
    skippedPorts: number;
    allPassed: boolean;
  };
}

interface PortTestResult {
  port: string;                         // "CH 1", "CH 2", etc.
  status: 'pass' | 'fail' | 'skipped';
  speedMbps?: number;                   // Measured speed
  thresholdPercent?: number;            // speed/threshold * 100
}

// SummaryBanner.tsx
interface SummaryBannerProps {
  allPassed: boolean;
  passedCount: number;
  failedCount: number;
  totalCount: number;
}

// PortResultsTable.tsx
interface PortResultsTableProps {
  ports: PortTestResult[];
  threshold: number;
}

// TestInfoBar.tsx
interface TestInfoBarProps {
  duration: number;
  threshold: number;
  profile: string;
}
```

### Test IDs

| Element | Test ID |
|---------|---------|
| Back button | `back-button` |
| Results page | `production-results-page` |
| Summary banner | `summary-banner` |
| Summary icon | `summary-icon` |
| Summary title | `summary-title` |
| Port results table | `port-results-table` |
| Port row (per port) | `port-row-{1-5}` |
| Port status (per port) | `port-status-{1-5}` |
| Port speed (per port) | `port-speed-{1-5}` |
| Threshold bar (per port) | `threshold-bar-{1-5}` |
| Test info bar | `test-info-bar` |
| Export button | `export-button` |
| Done button | `done-button` |

## State Management

Results are passed via navigation state from Production Test page:

```typescript
// In ProductionTest/index.tsx
const handleViewResults = () => {
  const results: ProductionTestResult = {
    timestamp: new Date().toISOString(),
    duration: testDuration,
    threshold: threshold,
    profile: 'TCP MAX',
    ports: portResults.map(p => ({
      port: p.port,
      status: p.status === 'pass' ? 'pass' : p.status === 'fail' ? 'fail' : 'skipped',
      speedMbps: p.speedMbps,
      thresholdPercent: p.speedMbps ? (p.speedMbps / threshold) * 100 : undefined,
    })),
    summary: {
      totalPorts: selectedPorts.length,
      passedPorts: portResults.filter(p => p.status === 'pass').length,
      failedPorts: portResults.filter(p => p.status === 'fail').length,
      skippedPorts: 5 - selectedPorts.length,
      allPassed: portResults.every(p => p.status === 'pass'),
    },
  };

  navigate('/production-results', { state: { results } });
};
```

## Export JSON Format

```json
{
  "testType": "production",
  "timestamp": "2026-01-08T10:30:00Z",
  "duration": 45,
  "threshold": 900,
  "profile": "TCP MAX",
  "summary": {
    "totalPorts": 3,
    "passedPorts": 3,
    "failedPorts": 0,
    "skippedPorts": 2,
    "allPassed": true
  },
  "ports": [
    {
      "port": "CH 1",
      "status": "pass",
      "speedMbps": 941,
      "thresholdPercent": 104.5
    },
    {
      "port": "CH 2",
      "status": "pass",
      "speedMbps": 938,
      "thresholdPercent": 104.2
    },
    {
      "port": "CH 3",
      "status": "pass",
      "speedMbps": 912,
      "thresholdPercent": 101.3
    },
    {
      "port": "CH 4",
      "status": "skipped"
    },
    {
      "port": "CH 5",
      "status": "skipped"
    }
  ]
}
```

## File Structure

```
packages/kiosk-ui/src/
├── pages/
│   └── ProductionTestResults/
│       └── index.tsx                   # Results page
├── components/
│   └── ProductionTestResults/
│       ├── index.ts                    # Exports
│       ├── SummaryBanner.tsx           # Pass/fail banner
│       ├── PortResultsTable.tsx        # Results table
│       └── TestInfoBar.tsx             # Duration/threshold info
```

## Acceptance Criteria

### Must Have
- [ ] Summary banner shows ALL PASSED (green) or X FAILED (red)
- [ ] Port count displayed in banner
- [ ] Port results table with STATUS, SPEED, THRESHOLD columns
- [ ] Threshold bar shows percentage of threshold achieved
- [ ] SKIPPED status for unselected ports
- [ ] Test info shows duration, threshold, profile
- [ ] EXPORT LOG saves JSON file
- [ ] DONE returns to Production Test page

### Should Have
- [ ] Threshold bars can show > 100% for high throughput
- [ ] Failed ports highlighted in table
- [ ] Smooth page transition from test page

### Could Have
- [ ] Print-friendly view
- [ ] Compare with previous results
- [ ] Share results via QR code

## Test Plan

1. **Unit Tests**
   - Summary calculation (pass/fail counts)
   - Threshold percentage calculation
   - Export JSON generation

2. **Integration Tests**
   - Navigation from Production Test
   - Results state passed correctly
   - Export file download

3. **Manual Tests**
   - Visual verification of pass/fail states
   - Touch responsiveness on Pi
   - Export file contents
