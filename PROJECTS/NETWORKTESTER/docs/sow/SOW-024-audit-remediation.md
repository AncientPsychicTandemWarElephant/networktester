# SOW-024: Audit Remediation - SOW-017 to SOW-023

## Overview

This SoW addresses all issues identified in the comprehensive audit of SOW-017 through SOW-023 implementations. Total issues: 60 failures across 447 checks (86.6% baseline compliance).

## Scope

### 1. Touch Target Fixes (8 items)

All footer buttons across pages must meet 60px minimum height.

| File | Current | Fix |
|------|---------|-----|
| `pages/ProductionTest/index.tsx` | `h-[56px]` | `h-[60px]` |
| `pages/LoadTest/index.tsx` | `h-[56px]` | `h-[60px]` |
| `pages/InterferenceTest/index.tsx` | `h-[56px]` | `h-[60px]` |
| `pages/TestResults/index.tsx` | `h-[56px]` | `h-[60px]` |
| `components/InterferenceTest/ChannelControlPopup.tsx` | `h-[50px]` mode buttons | `h-[60px]` |

### 2. Missing ARIA Labels (12 items)

| File | Element | Add |
|------|---------|-----|
| `pages/ProductionTest/index.tsx` | CONFIGURE button | `aria-label="Configure port selection"` |
| `pages/ProductionTest/index.tsx` | NEW TEST button | `aria-label="Start new test"` |
| `pages/ProductionTest/index.tsx` | VIEW RESULTS button | `aria-label="View test results"` |
| `pages/LoadTest/index.tsx` | LOAD button | `aria-label="Load test plan"` |
| `pages/LoadTest/index.tsx` | SAVE button | `aria-label="Save test plan"` |
| `pages/LoadTest/index.tsx` | NEW TEST button | `aria-label="Start new test"` |
| `components/TestResults/PortResultsTable.tsx` | table | `aria-label="Port test results"` |
| `components/TestResults/SummaryPanel.tsx` | container | `role="region" aria-label="Test summary"` |
| `components/TestResults/EventMarker.tsx` | markers | `aria-label` attribute |
| `components/TestResults/ChannelActivityChart.tsx` | channel rows | `aria-label` per row |
| `components/TestResults/BidirectionalAnalysisPanel.tsx` | table | `aria-label="Bidirectional analysis"` |

### 3. SOW-019 Fixes (4 items)

| File | Issue | Fix |
|------|-------|-----|
| `components/InterferenceTest/FeedbackButtons.tsx` | Props signature | Remove `severity` parameter |
| `components/InterferenceTest/WarningBanner.tsx` | Wrong color | Change `bg-red-600` to `bg-yellow-600` |
| `components/InterferenceTest/WarningBanner.tsx` | Wrong height | Change `h-[50px]` to `h-[40px]` |
| `components/shared/LiveLog.tsx` | Missing icon | Add `icon?: string` to LogEntry |

### 4. SOW-020 Fixes (3 items)

| File | Issue | Fix |
|------|-------|-----|
| `components/TestResults/ChannelActivityChart.tsx` | Row height | Change `h-8` to `h-10` (40px) |
| `components/TestResults/SummaryPanel.tsx` | Screen reader | Add `aria-live="polite"` |
| `components/TestResults/EventMarker.tsx` | ARIA label | Add `aria-label` |

### 5. SOW-022 Fixes (2 items)

| File | Issue | Fix |
|------|-------|-----|
| `components/NetworkScan/PingLatencyPlot.tsx` | Spike highlighting | Add visual indicator for spike points |
| `components/NetworkScan/PingLatencyPlot.tsx` | Legend test ID | Move to separate legend div |

### 6. SOW-023 Fixes (8 items)

| File | Issue | Fix |
|------|-------|-----|
| `components/ProfileEditor/ProfileEditor.tsx` | Tab ARIA | Add `role="tablist"`, `role="tab"`, `aria-selected` |
| `components/ProfileEditor/ChannelCard.tsx` | Bulk TCP test ID | Add `data-testid="bulk-tcp-threshold-{n}"` |
| `components/ProfileEditor/TimelineTab.tsx` | Test IDs | Add test IDs to table and visual |
| `components/Results/VideoMetrics.tsx` | Test ID format | Fix to `video-metrics-{channel}` |
| `components/Results/LidarMetrics.tsx` | Test ID format | Fix to `lidar-metrics-{channel}` |
| `components/Results/Rs485Metrics.tsx` | Test ID format | Fix to `rs485-metrics-{channel}` |
| `components/ProfileEditor/SettingsTab.tsx` | Input ARIA | Add aria-labels to form inputs |
| `components/Results/*.tsx` | Verdict ARIA | Add `aria-live` for status announcements |

## Acceptance Criteria

1. All footer buttons have minimum 60px height
2. All interactive elements have aria-label attributes
3. All test IDs match specification format
4. Tab navigation has proper ARIA roles
5. Screen reader announcements work correctly
6. Re-audit passes with >95% compliance

## Files Modified

```
packages/kiosk-ui/src/
├── pages/
│   ├── ProductionTest/index.tsx
│   ├── LoadTest/index.tsx
│   ├── InterferenceTest/index.tsx
│   └── TestResults/index.tsx
├── components/
│   ├── ProductionTest/PortResultsTable.tsx
│   ├── LoadTest/...
│   ├── InterferenceTest/
│   │   ├── FeedbackButtons.tsx
│   │   ├── WarningBanner.tsx
│   │   └── ChannelControlPopup.tsx
│   ├── TestResults/
│   │   ├── ChannelActivityChart.tsx
│   │   ├── SummaryPanel.tsx
│   │   ├── EventMarker.tsx
│   │   └── BidirectionalAnalysisPanel.tsx
│   ├── NetworkScan/
│   │   └── PingLatencyPlot.tsx
│   ├── ProfileEditor/
│   │   ├── ProfileEditor.tsx
│   │   ├── ChannelCard.tsx
│   │   ├── TimelineTab.tsx
│   │   └── SettingsTab.tsx
│   ├── Results/
│   │   ├── VideoMetrics.tsx
│   │   ├── LidarMetrics.tsx
│   │   └── Rs485Metrics.tsx
│   └── shared/
│       └── LiveLog.tsx
```
