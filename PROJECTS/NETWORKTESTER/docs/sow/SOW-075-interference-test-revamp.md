# SOW-075: Interference Test Page Revamp

## Overview

Revamp the Interference Test page to align with the Load Test page architecture while adding operator feedback logging capabilities. The page allows operators to run traffic profiles while observing a system under test (camera, robot controls) and log issues as they occur for correlation analysis.

## Problem Statement

The current Interference Test page has a different architecture from the Load Test page, making maintenance difficult. Additionally, it lacks:
1. Operator feedback logging with timestamps
2. Correlation between network activity and system issues
3. Clear visual feedback on when issues occurred relative to traffic load

## Solution

Rebuild the Interference Test page by reusing Load Test components and adding a streamlined feedback system for operators to log video and control issues during testing.

## Component Reuse Strategy

### Direct Reuse (No Changes)

| Component | Source File | Usage |
|-----------|-------------|-------|
| Profile selector | `ProfileMenu.tsx` | Same profile loading |
| Channel config popup | `ChannelConfigPopup.tsx` | Same channel configuration |
| ThroughputPlot | `ThroughputPlot.tsx` | Network activity visualization |
| SplitThroughputPlot | `SplitThroughputPlot.tsx` | TX/RX visualization (SOW-072) |
| Timeline panel | `TimelinePanel.tsx` | Event timeline |
| Channel status table | `ChannelStatusTable.tsx` | Real-time throughput display |
| useTestEngine hook | `useTestEngine.ts` | Test execution logic |
| TestPageLayout | `TestPageLayout.tsx` | Page structure |
| TestPageHeader | `TestPageHeader.tsx` | Header with elapsed time |
| TestPageFooter | `TestPageFooter.tsx` | Footer with actions |

### Minor Extensions

| Component | Change |
|-----------|--------|
| Plot markers | Add feedback markers alongside event markers |
| Test results data | Include feedback array in results |
| TimelineEvent type | Ensure compatibility with feedback overlay |

### New Components

| Component | Complexity | Description |
|-----------|------------|-------------|
| `FeedbackPanel.tsx` | Low | 5 feedback buttons + recent log |
| `FeedbackMarkers` | Low | Draw feedback icons on plot |
| `SystemSelector.tsx` | Low | Dropdown for system under test |
| `InterferenceResults.tsx` | Medium | Correlation view and summary |

## Requirements

### REQ-1: Page States

The page has three states matching Load Test:

| State | Description |
|-------|-------------|
| Config | Profile selection, system selection, channel config |
| Running | Live plot, timeline, feedback buttons, feedback log |
| Results | Correlation view, summary statistics, export |

### REQ-2: Config State Layout

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  ← BACK                    INTERFERENCE TEST                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────┐  ┌──────────────────────────────────┐  │
│  │  PROFILE                        │  │  SYSTEM UNDER TEST               │  │
│  │  ┌───────────────────────────┐  │  │                                  │  │
│  │  │ ▼ Select profile...      │  │  │  ┌────────────────────────────┐  │  │
│  │  └───────────────────────────┘  │  │  │ ▼ Select system...        │  │  │
│  │                                 │  │  └────────────────────────────┘  │  │
│  │  Duration: --:--                │  │                                  │  │
│  │  Events: --                     │  │  IP: --                          │  │
│  │                                 │  │  Protocol: --                    │  │
│  │  ──────────────────────────     │  │                                  │  │
│  │                                 │  │                                  │  │
│  │  CHANNELS                       │  │                                  │  │
│  │  ┌────────────────────────────┐ │  │                                  │  │
│  │  │ CH 1  --                  │ │  │                                  │  │
│  │  │ CH 2  --                  │ │  │                                  │  │
│  │  │ CH 3  --                  │ │  │                                  │  │
│  │  │ CH 4  --                  │ │  │                                  │  │
│  │  └────────────────────────────┘ │  │                                  │  │
│  │                                 │  │                                  │  │
│  │  [⚙ EDIT CHANNELS]             │  │                                  │  │
│  └─────────────────────────────────┘  └──────────────────────────────────┘  │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                           [▶ START TEST]    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### REQ-3: System Under Test Selector

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/constants.ts` (new file)

Dropdown populated from known devices list:

```typescript
export interface SystemUnderTest {
  id: string;
  label: string;
  ip: string;
  protocol: string;
}

export const SYSTEMS_UNDER_TEST: SystemUnderTest[] = [
  { id: 'front-camera', label: 'Front Camera', ip: '10.42.0.11', protocol: 'RTSP 554' },
  { id: 'rear-camera', label: 'Rear Camera', ip: '10.42.0.13', protocol: 'RTSP 554' },
  { id: 'payload-camera', label: 'Payload Camera', ip: '10.42.0.12', protocol: 'RTSP 554' },
  { id: 'robot-control', label: 'Robot Control', ip: '10.42.0.1', protocol: 'TCP' },
  { id: 'lidar', label: 'Argus Lidar', ip: '10.42.0.201', protocol: 'UDP' },
  { id: 'custom', label: 'Custom...', ip: '', protocol: '' },
];
```

### REQ-4: Running State Layout

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  INTERFERENCE TEST                              00:05:23 / 30:00    [STOP]  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  Throughput Plot                                                [60s]│  │
│  │  (with feedback markers overlaid)                                     │  │
│  │                                                                       │  │
│  │  100┤                     📺        🎮                               │  │
│  │     │            ┌────────┼─────────┼───────                         │  │
│  │   50┤────────────┘        │         │                                │  │
│  │     │                     ▼         ▼                                │  │
│  │    0┼─────────────────────────────────────────────────────────► now  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ 🏁──[●]──[●]──[●]──[●]──[●]──────────────────────────────────────🏆  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────┐  ┌──────────────────────────────┐  │
│  │  CHANNEL STATUS                     │  │  OPERATOR FEEDBACK           │  │
│  │  ┌────┬────────┬────────┬────────┐  │  │                              │  │
│  │  │ CH │ TYPE   │ TARGET │ ACTUAL │  │  │       DEGRADED      LOST     │  │
│  │  ├────┼────────┼────────┼────────┤  │  │      ┌───────┐   ┌───────┐   │  │
│  │  │ 1  │ bulk   │ 50     │ 48.5   │  │  │ VID  │STUTTER│   │NO VID │   │  │
│  │  │ 2  │ bulk   │ 50     │ 49.2   │  │  │      └───────┘   └───────┘   │  │
│  │  ├────┴────────┼────────┼────────┤  │  │      ┌───────┐   ┌───────┐   │  │
│  │  │ TOTAL       │ 100    │ 97.7   │  │  │ CTRL │ LAGGY │   │NO CTRL│   │  │
│  │  └─────────────┴────────┴────────┘  │  │      └───────┘   └───────┘   │  │
│  │                                     │  │      ┌───────────────────┐   │  │
│  │                                     │  │      │    ✓ RECOVERED    │   │  │
│  │                                     │  │      └───────────────────┘   │  │
│  │                                     │  │                              │  │
│  │                                     │  │  RECENT                      │  │
│  │                                     │  │  05:12  📺 STUTTER           │  │
│  │                                     │  │  04:45  🎮 LAGGY             │  │
│  │                                     │  │  03:22  ✓ RECOVERED          │  │
│  │                                     │  │                              │  │
│  └─────────────────────────────────────┘  └──────────────────────────────┘  │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│  System: Front Camera (10.42.0.11)                              [■ STOP]    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### REQ-5: Feedback Buttons

**Important:** Use the EXISTING FeedbackType values from `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/types.ts` and `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/types/shared.ts`.

Seven feedback buttons matching the existing `FEEDBACK_BUTTONS` constant:

| Button | ID (FeedbackType) | Color | Icon | Severity | Meaning |
|--------|-------------------|-------|------|----------|---------|
| ALL GOOD | `all_good` | Green (#22c55e) | ✓ | info | System operating normally |
| VIDEO CHOPPY | `video_choppy` | Yellow (#eab308) | ⚠ | warning | Video degraded - lost frames, choppy |
| VIDEO FROZEN | `video_frozen` | Red (#ef4444) | ✗ | critical | Video frozen - complete freeze |
| CTRL LAG | `ctrl_lag` | Yellow (#eab308) | ⚠ | warning | Control delayed, sluggish response |
| CTRL LOST | `ctrl_lost` | Red (#ef4444) | ✗ | critical | Control lost - no response |
| LOST CONN | `lost_conn` | Red (#ef4444) | ✗ | critical | Connection lost completely |
| AUDIO ISSUES | `audio_issues` | Yellow (#eab308) | ⚠ | warning | Audio problems detected |

**Note:** These buttons already exist in `FeedbackButtons.tsx`. This SOW extends them with throughput correlation.

### REQ-6: Feedback Data Structure

**Use existing types from:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/types.ts`

The existing `FeedbackEntry` interface (line 38-43) already includes most fields needed:

```typescript
// EXISTING - DO NOT MODIFY
export interface FeedbackEntry {
  type: FeedbackType;
  severity: FeedbackSeverity;
  levelAtTime: number;
  timestamp: string;
}
```

To add throughput correlation, extend with a NEW interface in the same file:

```typescript
// NEW - Add to types.ts
export interface InterferenceFeedbackEntry extends FeedbackEntry {
  id: string;                    // UUID for keying
  elapsedSeconds: number;        // Seconds from test start
  throughputAtTime?: number;     // Total Mbps when feedback logged (optional)
}

export interface InterferenceTestState {
  feedback: InterferenceFeedbackEntry[];
  systemUnderTest: SystemUnderTest | null;
  // ... other test state from useTestEngine
}
```

**Note:** `InterferenceFeedbackEntry` extends `FeedbackEntry` to maintain backward compatibility.

### REQ-7: Feedback Button Behavior

```typescript
import { FeedbackType, FeedbackSeverity, InterferenceFeedbackEntry, FEEDBACK_BUTTONS } from './types';

const handleFeedback = useCallback((type: FeedbackType) => {
  // Get severity from FEEDBACK_BUTTONS constant
  const buttonConfig = FEEDBACK_BUTTONS.find(b => b.type === type);
  const severity: FeedbackSeverity = buttonConfig?.severity || 'info';

  const entry: InterferenceFeedbackEntry = {
    id: crypto.randomUUID(),
    type,
    severity,
    levelAtTime: interferenceLevel,  // Current interference %
    timestamp: new Date().toISOString(),
    elapsedSeconds,
    throughputAtTime: totalThroughput,
  };

  setFeedback(prev => [...prev, entry]);

  // Visual feedback - button flashes
  flashButton(type);
}, [elapsedSeconds, totalThroughput, interferenceLevel]);
```

### REQ-8: Feedback Markers on Plot

Draw feedback entries as markers on the throughput plot:

```typescript
import { InterferenceFeedbackEntry, FEEDBACK_BUTTONS } from './types';

// In plot drawing function
feedback.forEach((entry: InterferenceFeedbackEntry) => {
  const x = calculateX(entry.elapsedSeconds);

  // Get icon and color from FEEDBACK_BUTTONS constant
  const buttonConfig = FEEDBACK_BUTTONS.find(b => b.type === entry.type);
  const icon = buttonConfig?.icon || '?';

  // Color based on severity
  const colorMap: Record<string, string> = {
    info: '#22c55e',      // green
    warning: '#eab308',   // yellow
    critical: '#ef4444',  // red
  };
  const color = colorMap[entry.severity] || '#6b7280';

  // Draw marker at top of plot
  ctx.fillStyle = color;
  ctx.font = '14px sans-serif';
  ctx.fillText(icon, x, PADDING.top + 15);

  // Vertical line (subtle)
  ctx.strokeStyle = color + '60';  // 60% opacity
  ctx.setLineDash([2, 4]);
  ctx.beginPath();
  ctx.moveTo(x, PADDING.top);
  ctx.lineTo(x, PADDING.top + plotHeight);
  ctx.stroke();
  ctx.setLineDash([]);
});
```

### REQ-9: Feedback Log Display

Show recent feedback entries (most recent at top, max 5-6 visible):

```typescript
// FeedbackLog component
<div className="space-y-1 text-sm">
  {feedback.slice(-6).reverse().map(entry => (
    <div key={entry.id} className="flex items-center gap-2">
      <span className="text-gray-400 font-mono">
        {formatElapsed(entry.elapsed)}
      </span>
      <span className={getFeedbackColor(entry.type)}>
        {getFeedbackIcon(entry.type)} {getFeedbackLabel(entry.type)}
      </span>
    </div>
  ))}
</div>
```

### REQ-10: Results State Layout

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  ← BACK                    INTERFERENCE TEST RESULTS                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │  CORRELATION VIEW                                                     │  │
│  │                                                                       │  │
│  │  Throughput (Mbps)                                                   │  │
│  │  100┤        ┌─────┐              ┌─────┐                            │  │
│  │     │   ┌────┘     └────┐    ┌────┘     └────┐                       │  │
│  │   50┤───┘               └────┘               └───                    │  │
│  │     │    ✓    📺   📺    🎮    ✓    📺   ✓        ← Feedback markers │  │
│  │    0┼────────────────────────────────────────────────────────────►   │  │
│  │     0        5        10       15       20       25       30  (min)  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────┐  ┌──────────────────────────────┐  │
│  │  SUMMARY                            │  │  FEEDBACK LOG                │  │
│  │                                     │  │                              │  │
│  │  Duration:     30:00                │  │  03:22  ✓ RECOVERED          │  │
│  │  Profile:      Matrix Sweep         │  │  05:45  📺 STUTTER           │  │
│  │  System:       Front Camera         │  │  08:12  📺 NO VIDEO          │  │
│  │                                     │  │  08:45  ✓ RECOVERED          │  │
│  │  ─────────────────────────────      │  │  12:30  🎮 LAGGY             │  │
│  │                                     │  │  15:22  🎮 NO CTRL           │  │
│  │  VIDEO                              │  │  15:45  ✓ RECOVERED          │  │
│  │    Stutter:    3 (avg 72 Mbps)      │  │  ...                         │  │
│  │    No Video:   1 (at 95 Mbps)       │  │                              │  │
│  │                                     │  │                              │  │
│  │  CONTROL                            │  │                              │  │
│  │    Laggy:      2 (avg 68 Mbps)      │  │                              │  │
│  │    No Ctrl:    1 (at 92 Mbps)       │  │                              │  │
│  │                                     │  │                              │  │
│  │  RECOVERED:    4                    │  │                              │  │
│  │                                     │  │                              │  │
│  └─────────────────────────────────────┘  └──────────────────────────────┘  │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                        [📋 EXPORT CSV]  [🔄 RUN AGAIN]      │
└─────────────────────────────────────────────────────────────────────────────┘
```

### REQ-11: Results Summary Calculation

```typescript
import { FeedbackType, InterferenceFeedbackEntry, FEEDBACK_BUTTONS } from './types';

interface FeedbackSummary {
  total: number;
  byType: Record<FeedbackType, {
    count: number;
    avgThroughput: number;
    maxThroughput: number;
    minThroughput: number;
  }>;
}

function calculateFeedbackSummary(feedback: InterferenceFeedbackEntry[]): FeedbackSummary {
  const byType = {} as FeedbackSummary['byType'];

  // Use FEEDBACK_BUTTONS to get all possible types
  FEEDBACK_BUTTONS.forEach(({ type }) => {
    const entries = feedback.filter(f => f.type === type);
    if (entries.length === 0) {
      byType[type] = { count: 0, avgThroughput: 0, maxThroughput: 0, minThroughput: 0 };
    } else {
      const throughputs = entries.map(e => e.throughputAtTime ?? 0).filter(t => t > 0);
      byType[type] = {
        count: entries.length,
        avgThroughput: throughputs.length > 0 ? throughputs.reduce((a, b) => a + b, 0) / throughputs.length : 0,
        maxThroughput: throughputs.length > 0 ? Math.max(...throughputs) : 0,
        minThroughput: throughputs.length > 0 ? Math.min(...throughputs) : 0,
      };
    }
  });

  return { total: feedback.length, byType };
}
```

### REQ-12: CSV Export Format

```csv
Interference Test Results
Profile,Matrix Sweep
System,Front Camera (10.42.0.11)
Duration,30:00
Date,2026-01-15 14:32:00

Feedback Log
Time (elapsed),Timestamp,Type,Throughput (Mbps)
03:22,2026-01-15 14:35:22,recovered,45.2
05:45,2026-01-15 14:37:45,video-degraded,72.1
08:12,2026-01-15 14:40:12,video-lost,95.3
08:45,2026-01-15 14:40:45,recovered,48.7
...

Summary
Type,Count,Avg Throughput,Max Throughput
video-degraded,3,72.4,85.2
video-lost,1,95.3,95.3
control-degraded,2,68.1,75.0
control-lost,1,92.1,92.1
recovered,4,47.2,52.1
```

### REQ-13: Button Visual Feedback

When tapped, buttons should provide immediate visual feedback:

```typescript
// Button flash animation
const [flashingButton, setFlashingButton] = useState<FeedbackType | null>(null);

const flashButton = (type: FeedbackType) => {
  setFlashingButton(type);
  setTimeout(() => setFlashingButton(null), 200);
};

// Button class
className={`
  px-4 py-3 rounded-lg font-bold text-white transition-all
  ${type === flashingButton ? 'scale-110 brightness-125' : ''}
  ${getButtonColor(type)}
`}
```

### REQ-14: Test IDs

| Element | Test ID |
|---------|---------|
| Page container | `interference-test-page` |
| System selector | `system-selector` |
| Feedback panel | `feedback-panel` |
| STUTTER button | `feedback-btn-video-degraded` |
| NO VIDEO button | `feedback-btn-video-lost` |
| LAGGY button | `feedback-btn-control-degraded` |
| NO CTRL button | `feedback-btn-control-lost` |
| RECOVERED button | `feedback-btn-recovered` |
| Feedback log | `feedback-log` |
| Results summary | `interference-results-summary` |
| Export button | `interference-export-btn` |

## UI Mockup - Feedback Panel Component

```
┌──────────────────────────────────┐
│  OPERATOR FEEDBACK               │
│                                  │
│       DEGRADED       LOST        │
│      ┌────────┐   ┌────────┐     │
│ VID  │📺      │   │📺      │     │
│      │STUTTER │   │NO VIDEO│     │
│      │ amber  │   │  red   │     │
│      └────────┘   └────────┘     │
│                                  │
│      ┌────────┐   ┌────────┐     │
│ CTRL │🎮      │   │🎮      │     │
│      │ LAGGY  │   │NO CTRL │     │
│      │ amber  │   │  red   │     │
│      └────────┘   └────────┘     │
│                                  │
│      ┌──────────────────────┐    │
│      │    ✓  RECOVERED      │    │
│      │       green          │    │
│      └──────────────────────┘    │
│                                  │
│  ─────────────────────────────   │
│  RECENT                          │
│  05:12  📺 STUTTER               │
│  04:45  🎮 LAGGY                 │
│  03:22  ✓ RECOVERED              │
│  02:15  📺 NO VIDEO              │
│                                  │
└──────────────────────────────────┘
```

## Files to Create

| File | Description |
|------|-------------|
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/FeedbackPanel.tsx` | Feedback buttons + log container |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/FeedbackLog.tsx` | Recent feedback list display |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/SystemSelector.tsx` | System dropdown |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/InterferenceResults.tsx` | Results/correlation view |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/constants.ts` | SYSTEMS_UNDER_TEST constant |

## Files to Modify

| File | Changes |
|------|---------|
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/pages/InterferenceTest/index.tsx` | Rebuild using Load Test architecture |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/LoadTest/ThroughputPlot.tsx` | Add optional feedback markers prop |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/types.ts` | Add InterferenceFeedbackEntry interface, InterferenceTestState |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/InterferenceTest/FeedbackButtons.tsx` | **MODIFY** (already exists) - Add throughput correlation support |
| `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/hooks/useChannelInterference.ts` | Add feedback state with throughput correlation |

**Note on FeedbackButtons.tsx:** This file already exists and contains the button grid using `FEEDBACK_BUTTONS` constant. This SOW modifies it to include throughput at the time of feedback, NOT recreates it.

## Acceptance Criteria

### Config State
1. [ ] Profile selector loads available profiles
2. [ ] System Under Test dropdown shows known devices
3. [ ] Channel config popup works (reused from Load Test)
4. [ ] Start button enabled only when profile and system selected

### Running State
5. [ ] Throughput plot displays with feedback markers
6. [ ] Timeline panel shows event progress
7. [ ] Channel status table shows real-time throughput
8. [ ] All 5 feedback buttons visible and tappable
9. [ ] Feedback button tap logs entry with correct timestamp
10. [ ] Feedback button flashes on tap (visual confirmation)
11. [ ] Recent feedback log shows last 5-6 entries
12. [ ] Feedback markers appear on plot in real-time
13. [ ] Footer shows system under test label

### Results State
14. [ ] Correlation view shows full test with all feedback markers
15. [ ] Summary shows counts and avg throughput per feedback type
16. [ ] Full feedback log scrollable
17. [ ] Export CSV generates correct format
18. [ ] Run Again returns to config state

### Integration
19. [ ] useTestEngine hook works without modification
20. [ ] Profile loading works without modification
21. [ ] Test execution (start/stop) works without modification

## Dependencies

- SOW-072: Split Plot Integration (optional - can use either plot)
- SOW-073: Segment Transition Logging (marker positioning)

## Priority

High - Enables interference testing workflow.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW |
| 1.1 | 2026-01-15 | Claude | **CRITICAL AUDIT FIX**: Use existing FeedbackType/FeedbackEntry from types.ts (7 values, not 5). Created InterferenceFeedbackEntry that extends FeedbackEntry. Added SYSTEMS_UNDER_TEST file location. Changed FeedbackButtons.tsx from "create" to "modify". Full absolute file paths. Added useChannelInterference.ts to modify list. |
