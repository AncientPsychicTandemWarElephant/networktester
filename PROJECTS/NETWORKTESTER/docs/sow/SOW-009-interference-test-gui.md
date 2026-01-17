# SOW-009: Kiosk GUI - Interference Test

## Overview

**Purpose:** GUI for stress testing a live running robot system by injecting interference traffic and recording operator feedback to find the breaking point.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS (in Chromium kiosk mode)

**Display:** 1920x1080 touchscreen, landscape orientation

## Requirements

### Functional Requirements

1. **Interference Control**
   - Slider to set interference level (0-100%)
   - Increment/decrement buttons for fine control
   - Display of actual bandwidth being injected
   - Start/stop injection controls

2. **Operator Feedback**
   - Feedback buttons for common observations
   - Timestamped logging of all feedback
   - Custom feedback input option

3. **Auto Ramp Mode**
   - Automatically increase interference over time
   - Configurable step size and interval
   - Auto-stop on critical feedback

4. **Test Log**
   - Timestamped record of level changes
   - Timestamped record of operator feedback
   - Exportable for analysis

5. **Results Summary**
   - Interference level when issues first appeared
   - Timeline of events
   - Headroom calculation

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Touch Target Size | >= 60px | All interactive elements |
| Feedback Registration | < 50ms | Button press to log |
| Slider Response | < 100ms | Drag to level update |
| Log Update | Instant | New entries visible immediately |
| Memory Usage | < 100MB | During test |

1. **Live System Safety:** Clear warnings that this affects live operations
2. **Quick Response:** Feedback buttons must register instantly (<50ms)
3. **Visibility:** Large, clear controls (min 60px) for use while operating robot

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Keyboard Navigation | Tab through controls, Arrow keys for slider |
| Focus Indicators | Visible focus ring (3px outline) on all controls |
| ARIA Labels | Slider and buttons have descriptive aria-labels |
| Live Regions | Level changes and feedback announced via aria-live |
| Color Contrast | Minimum 4.5:1 ratio (critical for warning states) |
| Emergency Stop | Escape key stops injection immediately |

## Screen Layout

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                         INTERFERENCE TEST                        Agent: ● CONNECTED   │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  ⚠ LIVE SYSTEM MODE - Robot should be operational and under operator control            │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │                              INTERFERENCE LEVEL                                           │ │
│   │                                                                                          │ │
│   │      0%      10%      25%      50%      75%      100%                                    │ │
│   │      ├────────┼────────┼────────┼────────┼────────┤                                      │ │
│   │      ○────────○────────●────────○────────○────────○      ◄ drag or tap                  │ │
│   │                        ▲                                                                 │ │
│   │                     25% = 250 Mbps injected                                              │ │
│   │                                                                                          │ │
│   │      [ - DECREASE ]                           [ + INCREASE ]                             │ │
│   │                                                                                          │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌───────────────────────────────────────┐    ┌───────────────────────────────────────────┐  │
│   │  OPERATOR FEEDBACK                    │    │  TEST LOG                                 │  │
│   │  ─────────────────────────────────    │    │  ─────────────────────────────────────    │  │
│   │                                       │    │                                           │  │
│   │  ┌─────────────────────────────────┐  │    │  10:32:05  Started at 0%                  │  │
│   │  │        ✓  ALL GOOD              │  │    │  10:32:15  Increased to 10%               │  │
│   │  └─────────────────────────────────┘  │    │  10:32:20  Operator: ALL GOOD             │  │
│   │                                       │    │  10:32:35  Increased to 25%               │  │
│   │  ┌─────────────────────────────────┐  │    │  10:32:42  Operator: VIDEO CHOPPY         │  │
│   │  │        ⚠  VIDEO CHOPPY          │  │    │                                           │  │
│   │  └─────────────────────────────────┘  │    │                                           │  │
│   │                                       │    │                                           │  │
│   │  ┌─────────────────────────────────┐  │    │                                           │  │
│   │  │        ⚠  CONTROL LAG           │  │    │                                           │  │
│   │  └─────────────────────────────────┘  │    │                                           │  │
│   │                                       │    │                                           │  │
│   │  ┌─────────────────────────────────┐  │    │                                           │  │
│   │  │        ✗  LOST CONNECTION       │  │    │                                           │  │
│   │  └─────────────────────────────────┘  │    │                                           │  │
│   │                                       │    │                                           │  │
│   └───────────────────────────────────────┘    └───────────────────────────────────────────┘  │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│                                                                                                │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐          │
│   │                 │  │                 │  │                 │  │                 │          │
│   │  START INJECT   │  │  STOP INJECT    │  │  AUTO RAMP      │  │   CONFIGURE     │          │
│   │                 │  │                 │  │                 │  │                 │          │
│   └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────────┘          │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Header Bar (60px height)
| Element | Position | Size | Content |
|---------|----------|------|---------|
| Back Button | Left | 100px | "◄ BACK" |
| Title | Center | 300px | "INTERFERENCE TEST" |
| Agent Status | Right | 250px | "Agent: ● STATUS" |

### Warning Banner (50px height)
- Yellow/orange background
- Warning icon + text
- Always visible during test

### Interference Level Panel (200px height)
- Large slider with labeled tick marks
- Current level indicator
- Bandwidth calculation display
- Increment/decrement buttons

### Operator Feedback Panel
| Button | Icon | Color | Severity |
|--------|------|-------|----------|
| ALL GOOD | ✓ | Green | Info |
| VIDEO CHOPPY | ⚠ | Yellow | Warning |
| CONTROL LAG | ⚠ | Yellow | Warning |
| LOST CONNECTION | ✗ | Red | Critical |

### Test Log Panel
- Scrollable timestamped list
- Color-coded by event type
- Auto-scroll to latest

### Control Buttons
| Button | Size | Function |
|--------|------|----------|
| START INJECT | 180px × 70px | Begin injecting traffic |
| STOP INJECT | 180px × 70px | Stop all injection |
| AUTO RAMP | 180px × 70px | Toggle auto-increment mode |
| CONFIGURE | 180px × 70px | Open settings |

## Interference Levels

### Preset Levels
| Level | Percentage | Bandwidth (of 1Gbps) |
|-------|------------|----------------------|
| None | 0% | 0 Mbps |
| Low | 10% | 100 Mbps |
| Medium-Low | 25% | 250 Mbps |
| Medium | 50% | 500 Mbps |
| Medium-High | 75% | 750 Mbps |
| Maximum | 100% | 1000 Mbps |

### Fine Control
- Increment/decrement buttons adjust by 5%
- Slider allows any value 0-100%
- Bandwidth calculated based on configured link speed

## Operator Feedback Options

### Built-in Feedback Types
```typescript
type FeedbackType =
  | 'all_good'        // System operating normally
  | 'video_choppy'    // Video feed degraded
  | 'video_frozen'    // Video feed stopped
  | 'control_lag'     // Control response delayed
  | 'control_lost'    // Control unresponsive
  | 'connection_lost' // Complete connection failure
  | 'audio_issues'    // Audio feed problems
  | 'custom';         // Free-form text input
```

### Feedback Severity
| Severity | Action |
|----------|--------|
| Info | Log only |
| Warning | Log + highlight in timeline |
| Critical | Log + auto-stop injection (optional) |

## Auto Ramp Mode

### Configuration
```typescript
interface AutoRampConfig {
  startPercent: number;      // Starting level (default: 0)
  endPercent: number;        // Maximum level (default: 100)
  stepPercent: number;       // Increment size (default: 10)
  intervalSeconds: number;   // Time between steps (default: 30)
  stopOnCritical: boolean;   // Auto-stop on critical feedback (default: true)
  pauseForFeedback: boolean; // Wait for operator input at each step (default: false)
}
```

### Auto Ramp Flow
```
1. Start at startPercent (e.g., 0%)
2. Wait intervalSeconds (e.g., 30s)
3. Prompt operator for feedback (if pauseForFeedback)
4. If critical feedback and stopOnCritical, stop
5. Increase by stepPercent (e.g., +10%)
6. Repeat until endPercent reached or stopped
```

## Configuration Screen

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  ◄ BACK                    INTERFERENCE TEST - CONFIGURE                 Agent: ● CONNECTED   │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│   ┌─────────────────────────────────────┐    ┌─────────────────────────────────────┐          │
│   │  LINK SPEED                         │    │  TRAFFIC TYPE                       │          │
│   │  ─────────────────────────────────  │    │  ─────────────────────────────────  │          │
│   │                                     │    │                                     │          │
│   │  Baseline link speed for            │    │  ● UDP (recommended)                │          │
│   │  percentage calculations:           │    │  ○ TCP                              │          │
│   │                                     │    │                                     │          │
│   │  ┌─────────────────────────────┐   │    │                                     │          │
│   │  │         1000 Mbps           │   │    │                                     │          │
│   │  └─────────────────────────────┘   │    │                                     │          │
│   │                                     │    │                                     │          │
│   └─────────────────────────────────────┘    └─────────────────────────────────────┘          │
│                                                                                                │
│   ┌─────────────────────────────────────┐    ┌─────────────────────────────────────┐          │
│   │  AUTO RAMP SETTINGS                 │    │  SAFETY SETTINGS                    │          │
│   │  ─────────────────────────────────  │    │  ─────────────────────────────────  │          │
│   │                                     │    │                                     │          │
│   │  Start at:     [  0 ] %             │    │  ☑ Stop on critical feedback        │          │
│   │  End at:       [100 ] %             │    │  ☑ Confirm before starting          │          │
│   │  Step size:    [ 10 ] %             │    │  ☐ Pause for feedback at each step  │          │
│   │  Interval:     [ 30 ] seconds       │    │                                     │          │
│   │                                     │    │                                     │          │
│   └─────────────────────────────────────┘    └─────────────────────────────────────┘          │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  CUSTOM FEEDBACK BUTTONS (optional)                                                      │ │
│   │  ──────────────────────────────────────────────────────────────────────────────────────  │ │
│   │                                                                                          │ │
│   │  Add custom feedback options:  [ Audio Glitchy     ] [+ ADD]                            │ │
│   │                                                                                          │ │
│   │  Current: ALL GOOD, VIDEO CHOPPY, CONTROL LAG, LOST CONNECTION                          │ │
│   │                                                                                          │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│                                                                                                │
│      ┌───────────────────────────────────────────┐        ┌─────────────────────────┐         │
│      │                                           │        │                         │         │
│      │                  SAVE                     │        │        CANCEL           │         │
│      │                                           │        │                         │         │
│      └───────────────────────────────────────────┘        └─────────────────────────┘         │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Data Model

### InterferenceTestConfig
```typescript
interface InterferenceTestConfig {
  linkSpeedMbps: number;
  trafficType: 'tcp' | 'udp';
  autoRamp: AutoRampConfig;
  stopOnCritical: boolean;
  confirmBeforeStart: boolean;
  customFeedbackOptions: string[];
}
```

### InterferenceTestResult
```typescript
interface InterferenceTestResult {
  config: InterferenceTestConfig;
  startTime: string;
  endTime: string;
  events: TestEvent[];
  summary: {
    maxLevelReached: number;
    firstWarningLevel: number | null;
    firstCriticalLevel: number | null;
    headroomPercent: number | null;  // Level before first warning
  };
}

interface TestEvent {
  timestamp: string;
  type: 'level_change' | 'feedback' | 'start' | 'stop';
  level?: number;
  feedback?: FeedbackEntry;
}

interface FeedbackEntry {
  type: FeedbackType;
  severity: 'info' | 'warning' | 'critical';
  customText?: string;
  levelAtTime: number;
}
```

## Test Log Format

### Event Types
| Event | Format | Color |
|-------|--------|-------|
| Start | "Started at X%" | White |
| Level Change | "Increased/Decreased to X%" | White |
| Feedback (Info) | "Operator: ALL GOOD" | Green |
| Feedback (Warning) | "Operator: VIDEO CHOPPY" | Yellow |
| Feedback (Critical) | "Operator: LOST CONNECTION" | Red |
| Stop | "Test stopped at X%" | White |

### Export Format
```json
{
  "testId": "int_20240107_103200",
  "startTime": "2024-01-07T10:32:00Z",
  "endTime": "2024-01-07T10:45:30Z",
  "config": { ... },
  "events": [
    {"time": "10:32:05", "type": "start", "level": 0},
    {"time": "10:32:15", "type": "level_change", "level": 10},
    {"time": "10:32:20", "type": "feedback", "feedback": "all_good", "level": 10},
    {"time": "10:32:35", "type": "level_change", "level": 25},
    {"time": "10:32:42", "type": "feedback", "feedback": "video_choppy", "level": 25}
  ],
  "summary": {
    "maxLevelReached": 50,
    "firstWarningLevel": 25,
    "headroomPercent": 10
  }
}
```

## Results Summary Screen

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              INTERFERENCE TEST RESULTS                                         │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │                                                                                          │ │
│   │      HEADROOM: 10%                                                                       │ │
│   │      ──────────────────────────────────────────────────────                              │ │
│   │      System showed first issues at 25% interference                                      │ │
│   │      Network can handle 10% additional load before degradation                           │ │
│   │                                                                                          │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│   ┌──────────────────────────────────────────────────────────────────────────────────────────┐ │
│   │  TIMELINE                                                                                │ │
│   │                                                                                          │ │
│   │  0%──────10%──────25%──────50%                                                          │ │
│   │  │        │    ⚠   │                                                                    │ │
│   │  ▲        ▲    ▲   ▲                                                                    │ │
│   │  Start    OK   Choppy  Stopped                                                          │ │
│   │                                                                                          │ │
│   └──────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                │
│         ┌─────────────────────────┐              ┌─────────────────────────┐                  │
│         │         OK              │              │     EXPORT LOG          │                  │
│         └─────────────────────────┘              └─────────────────────────┘                  │
│                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Component Structure

```
packages/kiosk-ui/
└── src/
    ├── pages/
    │   └── InterferenceTest/
    │       ├── index.tsx              # Main page router
    │       ├── TestScreen.tsx         # Main test UI
    │       ├── ConfigScreen.tsx       # Configuration
    │       └── ResultsScreen.tsx      # Summary
    ├── components/
    │   ├── InterferenceTest/
    │   │   ├── WarningBanner.tsx
    │   │   ├── InterferenceSlider.tsx
    │   │   ├── FeedbackButtons.tsx
    │   │   ├── TestLog.tsx
    │   │   ├── AutoRampControls.tsx
    │   │   └── ResultsTimeline.tsx
    │   └── common/
    │       └── Slider.tsx
    ├── hooks/
    │   └── useInterferenceTest.ts     # Test state management
    └── api/
        └── interferenceTest.ts        # API client
```

## Safety Integration

**See SOW-016: Safety & Emergency Stop for:**
- Emergency stop button (always visible during injection)
- Confirmation dialog before starting injection
- Graceful test interruption handling
- Glove mode for industrial environments

### Safety Requirements Specific to Interference Test

1. **Pre-start confirmation** - Required before injection begins
2. **Live warning banner** - Always visible during active injection
3. **Emergency stop** - Immediately kills all iperf3 processes
4. **Auto-stop on critical** - Configurable automatic stop when operator reports critical feedback
5. **Escape key binding** - Keyboard shortcut for immediate stop

## Visualization Specifications

### Timeline Chart (Results Screen)

**Library:** Recharts (consistent with SOW-008)

```typescript
interface TimelineChartProps {
  events: TestEvent[];
  startTime: number;
  endTime: number;
  height?: number;  // Default 150px
}

// Timeline shows level changes as a step chart with event markers
const TimelineChart: React.FC<TimelineChartProps> = ({ events }) => (
  <ResponsiveContainer width="100%" height={150}>
    <ComposedChart data={events}>
      <XAxis dataKey="timestamp" tickFormatter={formatTime} />
      <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} />
      <Line
        type="stepAfter"
        dataKey="level"
        stroke="#3b82f6"
        strokeWidth={2}
      />
      <ReferenceLine y={firstWarningLevel} stroke="#eab308" strokeDasharray="5 5" />
      {events
        .filter(e => e.type === 'feedback')
        .map((e, i) => (
          <ReferenceDot
            key={i}
            x={e.timestamp}
            y={e.level}
            r={8}
            fill={severityColors[e.feedback?.severity]}
          />
        ))}
    </ComposedChart>
  </ResponsiveContainer>
);
```

### Log Panel Auto-scroll

```typescript
// components/TestLog.tsx

function TestLog({ events }: { events: TestEvent[] }) {
  const logEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Auto-scroll to bottom when new events added
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [events.length]);

  return (
    <div className="overflow-y-auto max-h-[300px] scroll-smooth">
      {events.map((event, i) => (
        <LogEntry key={i} event={event} />
      ))}
      <div ref={logEndRef} />
    </div>
  );
}
```

### Slider Touch Optimization

```typescript
// components/InterferenceSlider.tsx

const SLIDER_CONFIG = {
  // Large hit area for touch
  trackHeight: 16,      // px
  thumbSize: 48,        // px (min 60px with padding)
  hitAreaPadding: 20,   // px around thumb

  // Touch debouncing
  debounceMs: 100,

  // Visual feedback
  activeThumbScale: 1.2,
  hapticFeedback: true,  // if available
};

// Snap points for preset levels
const SNAP_POINTS = [0, 10, 25, 50, 75, 100];
const SNAP_THRESHOLD = 3;  // Snap if within 3% of preset

function snapToPreset(value: number): number {
  for (const snap of SNAP_POINTS) {
    if (Math.abs(value - snap) <= SNAP_THRESHOLD) {
      return snap;
    }
  }
  return value;
}
```

### Memory-Efficient Event Log

```typescript
// For long-running tests, limit stored events

const MAX_DISPLAYED_EVENTS = 100;
const MAX_STORED_EVENTS = 1000;

function useEventLog() {
  const [events, setEvents] = useState<TestEvent[]>([]);

  const addEvent = useCallback((event: TestEvent) => {
    setEvents(prev => {
      const updated = [...prev, event];
      // Trim if exceeds storage limit
      if (updated.length > MAX_STORED_EVENTS) {
        // Keep first 10% and last 90%
        const trimPoint = Math.floor(MAX_STORED_EVENTS * 0.1);
        return [
          ...updated.slice(0, trimPoint),
          { type: 'trimmed', message: `${updated.length - MAX_STORED_EVENTS} events trimmed` },
          ...updated.slice(-(MAX_STORED_EVENTS - trimPoint))
        ];
      }
      return updated;
    });
  }, []);

  // For display, only show most recent
  const displayedEvents = events.slice(-MAX_DISPLAYED_EVENTS);

  return { events, displayedEvents, addEvent };
}
```

## API Integration

### Start Injection
```typescript
// POST /api/interference/start
await fetch('/api/interference/start', {
  method: 'POST',
  body: JSON.stringify({ levelPercent: 25, trafficType: 'udp' })
});
```

### Set Level
```typescript
// PUT /api/interference/level
await fetch('/api/interference/level', {
  method: 'PUT',
  body: JSON.stringify({ levelPercent: 50 })
});
```

### Stop Injection
```typescript
// POST /api/interference/stop
await fetch('/api/interference/stop', { method: 'POST' });
```

### Log Feedback
```typescript
// POST /api/interference/feedback
await fetch('/api/interference/feedback', {
  method: 'POST',
  body: JSON.stringify({
    type: 'video_choppy',
    levelAtTime: 25
  })
});
```

## Acceptance Criteria

### Must Have
- [ ] Warning banner for live system mode
- [ ] Interference level slider (0-100%)
- [ ] Increment/decrement buttons
- [ ] Bandwidth calculation display
- [ ] Start/Stop injection controls
- [ ] Operator feedback buttons (4 built-in)
- [ ] Timestamped test log
- [ ] Results summary with headroom calculation

### Should Have
- [ ] Auto ramp mode with configurable steps
- [ ] Configuration screen
- [ ] Custom feedback button option
- [ ] Export test log
- [ ] Visual timeline in results

### Could Have
- [ ] Audio alert on critical feedback
- [ ] Remote feedback input (operator at different station)
- [ ] Historical comparison
- [ ] Preset test profiles

## Test Plan

1. **Unit Tests**
   - Test level calculations
   - Test auto ramp logic
   - Test feedback logging

2. **Integration Tests**
   - Test API calls
   - Test event sequencing
   - Test export format

3. **Manual Tests**
   - Run on actual system
   - Verify slider responsiveness
   - Test all feedback buttons
   - Verify auto-stop on critical

## Estimated Effort

- Test screen layout: 2 hours
- Interference slider: 1 hour
- Feedback buttons: 1 hour
- Test log: 1 hour
- Auto ramp mode: 1.5 hours
- Configuration screen: 1 hour
- Results summary: 1 hour
- API integration: 1.5 hours
- Testing: 2 hours

**Total: ~12 hours**
