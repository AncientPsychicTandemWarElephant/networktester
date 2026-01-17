# SOW-019: Interference Test Redesign - Channel Control & Feedback Buttons

## Overview

**Purpose:** Redesign Interference Test page with per-channel traffic mode control via popup, tripled-size feedback buttons, and live activity log.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS

**Display:** 1920x1080 touchscreen, landscape orientation

**Replaces:** Current Interference Test layout from SOW-009

**Related SOWs:**
- SOW-020: Shared Results Page (time-based activity chart with feedback markers)

## Requirements

### Functional Requirements

1. **Two-Column Layout**
   - Left: Device diagram (TESTER → TETHER → BRIX MODULE)
   - Right: Channel status table with mode and level

2. **Clickable BRIX Module**
   - Opens Channel Control popup for per-channel traffic mode
   - Visual indicators show active channels and their modes

3. **Channel Control Popup**
   - Shows 5 channel buttons (CH 1-5) with current mode/level
   - Click channel(s) to select, then apply mode
   - Mode buttons: 10s RAMP, 20s RAMP, 30s RAMP, CONST, LOOP, BURST, STOP
   - Level slider for CONST mode (0-100%)
   - Each channel shows mini progress bar

4. **Tripled Feedback Buttons**
   - Height increased from 50px to 150px (3x)
   - Same 4 buttons: ALL GOOD, VIDEO CHOPPY, CTRL LAG, LOST CONN
   - Same colors: green, yellow, yellow, red
   - Large icons and text for easy touch

5. **Live Activity Log**
   - Timestamped events: mode changes, feedback recorded, level changes
   - Shows feedback with icon (✓, ⚠, ✗)
   - Auto-scrolls to latest
   - Maximum 100 entries

6. **Channel Status Table**
   - Columns: CH, MODE, LEVEL
   - Level column shows progress bar with percentage
   - MODE shows: 10s▲, 20s▲, 30s▲, CONST, LOOP, BURST, idle
   - Real-time updates as channels ramp

7. **Warning Banner**
   - Shows when injection is active
   - Yellow/orange background
   - "⚠️ INTERFERENCE INJECTION ACTIVE" message

8. **Results Navigation**
   - On test completion, shows VIEW RESULTS button
   - Navigates to Shared Results Page (SOW-020)
   - Passes channel activity data and feedback events

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Feedback Button Height | 150px | Exactly 3x original |
| Touch Target Size | >= 80px | All popup buttons |
| Level Update Rate | 100ms | Ramp animation smoothness |
| Popup Response Time | < 100ms | From click to visible |

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Touch Targets | Minimum 60px for all interactive elements |
| ARIA Labels | Descriptive labels for feedback buttons |
| Live Regions | Feedback announcements via aria-live |
| Live Log | `aria-live="polite"` on Live Log panel |
| High Contrast | Pass/fail colors meet WCAG AA |

## Screen Layout

### Main View
```
┌────────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK                   INTERFERENCE TEST               Agent: ● CONNECTED│
├────────────────────────────────────────────────────────────────────────────┤
│ ⚠️ INTERFERENCE INJECTION ACTIVE                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌───────────────────────────────────┐  ┌────────────────────────────────┐ │
│  │                                   │  │ CHANNEL STATUS                 │ │
│  │   ┌─────────┐      ┌───────────┐  │  │ ┌──────┬────────┬───────────┐  │ │
│  │   │ NETWORK │      │   BRIX    │  │  │ │ CH   │ MODE   │ LEVEL     │  │ │
│  │   │ TESTER  │ ━━━━ │  MODULE   │  │  │ ├──────┼────────┼───────────┤  │ │
│  │   │   🖥️    │TETHER│  (click)  │  │  │ │ CH 1 │ 10s ▲  │ ████░░ 67%│  │ │
│  │   └─────────┘      │  ┌─┬─┬─┐  │  │  │ │ CH 2 │ idle   │ ░░░░░░  0%│  │ │
│  │                    │  │▲│○│▲│  │  │  │ │ CH 3 │ CONST  │ ██████100%│  │ │
│  │                    │  ├─┼─┼─┤  │  │  │ │ CH 4 │ idle   │ ░░░░░░  0%│  │ │
│  │                    │  │○│▲│ │  │  │  │ │ CH 5 │ BURST  │ ██░░░░ 33%│  │ │
│  │                    │  └─┴─┴─┘  │  │  │ └──────┴────────┴───────────┘  │ │
│  │                    └───────────┘  │  │                                │ │
│  └───────────────────────────────────┘  └────────────────────────────────┘ │
│                                                                            │
│  ┌─────────────────────────────────────┐ ┌──────────────────────────────┐  │
│  │ OPERATOR FEEDBACK                   │ │ LIVE LOG                     │  │
│  │ ┌────────┬────────┬────────┬──────┐ │ │ 10:32:15  CH1: 67% ramping   │  │
│  │ │        │        │        │      │ │ │ 10:32:10  ⚠ VIDEO CHOPPY    │  │
│  │ │   ✓    │   ⚠    │   ⚠    │  ✗   │ │ │ 10:32:05  CH3: CONST 100%   │  │
│  │ │  ALL   │ VIDEO  │  CTRL  │ LOST │ │ │ 10:32:00  ✓ ALL GOOD        │  │
│  │ │  GOOD  │ CHOPPY │  LAG   │ CONN │ │ │ 10:31:55  CH5: BURST start  │  │
│  │ │        │        │        │      │ │ │                              │  │
│  │ └────────┴────────┴────────┴──────┘ │ └──────────────────────────────┘  │
│  └─────────────────────────────────────┘                                   │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                        [ CONFIGURE ]  [ STOP INJECT ]      │
└────────────────────────────────────────────────────────────────────────────┘
```

### Channel Control Popup
```
┌──────────────────────────────────────────────────────────────────┐
│                     CHANNEL CONTROL                              │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐  │
│  │          │ │          │ │          │ │          │ │        │  │
│  │   CH 1   │ │   CH 2   │ │   CH 3   │ │   CH 4   │ │  CH 5  │  │
│  │  10s ▲   │ │   idle   │ │  CONST   │ │   idle   │ │ BURST  │  │
│  │  ████░░  │ │          │ │  ██████  │ │          │ │  ██░░  │  │
│  │          │ │          │ │          │ │          │ │        │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └────────┘  │
│     active                    active                   active    │
│                                                                  │
│  ─────────────────────────────────────────────────────────────── │
│  APPLY TO SELECTED:                                              │
│                                                                  │
│  Mode:  ┌──────┐┌──────┐┌──────┐┌──────┐┌──────┐┌──────┐┌──────┐ │
│         │ 10s  ││ 20s  ││ 30s  ││CONST ││ LOOP ││BURST ││ STOP │ │
│         │ RAMP ││ RAMP ││ RAMP ││      ││      ││      ││      │ │
│         └──────┘└──────┘└──────┘└──────┘└──────┘└──────┘└──────┘ │
│                                                                  │
│  Level (CONST): [==========|==========] 50%                      │
│                                                                  │
│  (Tap backdrop or CANCEL button to close)                        │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│                                          [ CANCEL ]    [ OK ]    │
└──────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Warning Banner (40px height)
| Property | Value |
|----------|-------|
| Background | bg-yellow-600 or bg-orange-600 |
| Text | "⚠️ INTERFERENCE INJECTION ACTIVE" |
| Font | Bold, 16px |
| Visibility | Only when injection active |

### Feedback Buttons Panel
| Property | Value |
|----------|-------|
| Grid | 4 columns |
| Button size | ~160px × 150px (h-[150px]) |
| Gap | 12px |
| Icon size | 32px |
| Text size | 18px bold |

### Feedback Button Colors
| Button | Background | Border | Icon |
|--------|------------|--------|------|
| ALL GOOD | bg-green-600 | border-green-500 | ✓ |
| VIDEO CHOPPY | bg-yellow-600 | border-yellow-500 | ⚠ |
| CTRL LAG | bg-yellow-600 | border-yellow-500 | ⚠ |
| LOST CONN | bg-red-600 | border-red-500 | ✗ |

### Channel Status Table
| Column | Width | Content |
|--------|-------|---------|
| CH | 60px | Channel number |
| MODE | 80px | Mode label with icon |
| LEVEL | 150px | Progress bar + percentage |

### Mode Labels with Icons
| Mode | Label | Icon |
|------|-------|------|
| 10s Ramp | "10s ▲" | Triangle up |
| 20s Ramp | "20s ▲" | Triangle up |
| 30s Ramp | "30s ▲" | Triangle up |
| Constant | "CONST" | None |
| Loop | "LOOP" | ↻ or ∞ |
| Burst | "BURST" | ⚡ |
| Idle | "idle" | None (dimmed) |

## Component Structure

### Props Interfaces

```typescript
// DiagramPanel.tsx
interface DiagramPanelProps {
  channels: ChannelState[];         // Current channel states for indicators
  onBrixClick: () => void;          // Opens channel control popup
  tetherStatus: 'connected' | 'disconnected' | 'active';
}

// ChannelControlPopup.tsx
interface ChannelControlPopupProps {
  isOpen: boolean;
  channels: ChannelState[];
  onApplyMode: (channels: string[], mode: ChannelMode, level?: number) => void;
  onClose: () => void;
}

interface ChannelState {
  channel: string;                // "CH 1", "CH 2", etc.
  mode: ChannelMode;
  level: number;                  // 0-100
  isSelected?: boolean;
}

type ChannelMode = '10s' | '20s' | '30s' | 'const' | 'loop' | 'burst' | 'idle';

// FeedbackButtons.tsx (updated)
interface FeedbackButtonsProps {
  onFeedback: (type: FeedbackType) => void;
  disabled?: boolean;
}

type FeedbackType = 'all_good' | 'video_choppy' | 'ctrl_lag' | 'lost_conn';

// ChannelStatusTable.tsx
interface ChannelStatusTableProps {
  channels: ChannelState[];
}

// LiveLog.tsx (shared)
interface LiveLogProps {
  entries: LogEntry[];
  maxEntries?: number;
}

interface LogEntry {
  timestamp: string;              // HH:MM:SS format for display
  message: string;
  icon?: '✓' | '⚠' | '✗';        // Optional icon for feedback entries
  level?: 'info' | 'success' | 'warning' | 'error';
}
```

### Test IDs

| Element | Test ID |
|---------|---------|
| Back button | `back-button` |
| Diagram panel | `diagram-panel` |
| Warning banner | `warning-banner` |
| BRIX module | `brix-module` |
| TETHER connection | `tether-connection` |
| Channel status table | `channel-status-table` |
| Feedback panel | `feedback-panel` |
| Feedback button (per type) | `feedback-{all_good\|video_choppy\|ctrl_lag\|lost_conn}` |
| Live log | `live-log` |
| Configure button | `configure-button` |
| Start inject button | `start-inject-button` |
| Stop inject button | `stop-inject-button` |
| New test button | `new-test-button` |
| View results button | `view-results-button` |
| Channel control popup | `channel-control-popup` |
| Channel button (per ch) | `channel-btn-{1-5}` |
| Mode button (per mode) | `mode-{10s\|20s\|30s\|const\|loop\|burst\|stop}` |
| Level slider | `level-slider` |
| Popup Cancel button | `popup-cancel-button` |
| Popup OK button | `popup-ok-button` |

## State Management

### Page State
```typescript
interface InterferenceTestState {
  testState: 'idle' | 'active';
  channels: ChannelState[];
  logEntries: LogEntry[];
  isPopupOpen: boolean;
  selectedChannels: string[];
}
```

### Channel Modes Behavior

| Mode | Behavior |
|------|----------|
| **10s RAMP** | Ramp from 0% to 100% over 10 seconds |
| **20s RAMP** | Ramp from 0% to 100% over 20 seconds |
| **30s RAMP** | Ramp from 0% to 100% over 30 seconds |
| **CONST** | Hold at slider level (0-100%) |
| **LOOP** | Repeat ramp cycle: 0→100→0→100... using last ramp duration |
| **BURST** | Quick spike to 100% for 2 seconds, then back to 0% |
| **STOP** | Stop channel, set to 0%, mode becomes idle |

### Initial State
```typescript
const INITIAL_STATE: InterferenceTestState = {
  testState: 'idle',
  channels: [
    { channel: 'CH 1', mode: 'idle', level: 0 },
    { channel: 'CH 2', mode: 'idle', level: 0 },
    { channel: 'CH 3', mode: 'idle', level: 0 },
    { channel: 'CH 4', mode: 'idle', level: 0 },
    { channel: 'CH 5', mode: 'idle', level: 0 },
  ],
  logEntries: [],
  isPopupOpen: false,
  selectedChannels: [],
};
```

## File Structure

```
packages/kiosk-ui/src/
├── pages/
│   └── InterferenceTest/
│       ├── index.tsx                  # Main page (rewrite)
│       └── ConfigScreen.tsx           # Settings (keep)
├── components/
│   └── InterferenceTest/
│       ├── index.ts                   # Exports
│       ├── DiagramPanel.tsx           # Device diagram (new)
│       ├── ChannelStatusTable.tsx     # Mode/level table (new)
│       ├── ChannelControlPopup.tsx    # Per-channel control (new)
│       ├── FeedbackButtons.tsx        # Tripled buttons (update)
│       ├── WarningBanner.tsx          # Active warning (keep)
│       └── LiveLog.tsx                # Activity log (shared)
```

## Results Integration

When the test completes, navigate to SOW-020 Shared Results Page:

```typescript
// In InterferenceTest/index.tsx
const handleViewResults = () => {
  navigate('/results', {
    state: {
      testType: 'interference',
      duration: testDuration,
      channelActivity: buildChannelActivity(channels, history),
      events: buildResultEvents(feedbackLog),
      summary: {
        duration: testDuration,
        activeChannels: channels.filter(c => c.mode !== 'idle').length,
        feedbackCounts: {
          good: feedbackLog.filter(f => f.type === 'all_good').length,
          warning: feedbackLog.filter(f => ['video_choppy', 'ctrl_lag'].includes(f.type)).length,
          critical: feedbackLog.filter(f => f.type === 'lost_conn').length,
        },
      },
    }
  });
};
```

## Footer Button States

| State | Footer Layout |
|-------|---------------|
| Idle | Single row: CONFIGURE, START INJECT |
| Active | Two rows: Channel selectors + Mode buttons (see below) |
| Completed | Single row: NEW TEST, VIEW RESULTS |

### Active State Footer (Two-Row Live Control)

During active injection, the footer expands to provide immediate access to channel and mode controls:

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ CH1 [●]   CH2 [●]   CH3 [○]   CH4 [○]   CH5 [○]        ← tap to toggle      │
├──────────────────────────────────────────────────────────────────────────────┤
│ [10s] [20s] [30s] [CONST] [LOOP] [BURST]    [STOP SEL] [⚙]    [STOP TEST]   │
└──────────────────────────────────────────────────────────────────────────────┘
```

| Element | Description |
|---------|-------------|
| CH1-5 toggles | Tap to select/deselect channels (● = selected, ○ = not) |
| Mode buttons | Apply mode to all selected channels |
| STOP SEL | Stop selected channels (set to idle) |
| ⚙ (gear) | Open full Channel Control Popup for CONST level slider |
| STOP TEST | End injection test entirely |

**Behavior:**
- Selected channels (●) receive the mode when a mode button is tapped
- At least one channel must be selected for mode buttons to work
- CONST button opens a quick level input or uses last CONST value
- ⚙ gear opens full popup for fine-grained control (level slider, etc.)
- Channel selection state persists during test

**Sizing:**
- Top row height: 50px
- Bottom row height: 60px (touch targets)
- Total active footer height: 110px + borders

## Acceptance Criteria

### Must Have
- [ ] Two-column layout matching Production Test
- [ ] Clickable BRIX opens channel control popup
- [ ] 7 mode buttons: 10s, 20s, 30s, CONST, LOOP, BURST, STOP
- [ ] Multi-select channels then apply mode
- [ ] Level slider for CONST mode
- [ ] Feedback buttons tripled in height (h-[150px])
- [ ] Same 4 feedback buttons with same colors
- [ ] Live log with timestamped entries
- [ ] Log shows feedback with icons (✓, ⚠, ✗)
- [ ] Channel status shows mode and level progress
- [ ] Warning banner when injection active
- [ ] START/STOP INJECT buttons function correctly
- [ ] VIEW RESULTS navigates to SOW-020 results page

### Should Have
- [ ] Smooth ramp animation on level progress bars
- [ ] LOOP cycles continuously until stopped
- [ ] BURST returns to 0 after spike
- [ ] Channel indicators on BRIX graphic

### Could Have
- [ ] Custom ramp duration input
- [ ] Save/load channel presets
- [ ] Simultaneous multi-channel ramp sync
- [ ] Audio feedback on critical reports

## Test Plan

1. **Unit Tests**
   - Ramp timing accuracy (10s, 20s, 30s)
   - BURST behavior (spike and return)
   - LOOP continuous cycling
   - Feedback button state management

2. **Integration Tests**
   - Multi-channel simultaneous operation
   - Log entry generation
   - Popup state management

3. **Manual Tests**
   - Touch feedback button responsiveness
   - Visual verification of tripled button size
   - Ramp animation smoothness
   - Warning banner visibility
