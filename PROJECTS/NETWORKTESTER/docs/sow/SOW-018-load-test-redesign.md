# SOW-018: Load Test Redesign - Channel Config & Stress Test Timeline

## Overview

**Purpose:** Redesign Load Test page with per-channel traffic configuration via popup, stress test timeline planner, and live activity log. Provides the shared traffic engine used by Production Test.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS

**Display:** 1920x1080 touchscreen, landscape orientation

**Replaces:** Current Load Test layout from SOW-008

**Related SOWs:**
- SOW-017: Production Test (uses shared traffic engine with fixed profile)
- SOW-020: Shared Results Page (time-based activity chart)
- SOW-023: Advanced Traffic Profiles (extends channel config with presets)

## Architecture

Load Test provides the **shared traffic engine** that both Load Test and Production Test use:

```
┌─────────────────────────────────────────────────────────────────┐
│                    SHARED TRAFFIC ENGINE                        │
│                      (useTrafficEngine.ts)                      │
│  - Start/stop traffic generation per channel                    │
│  - Configure TCP/UDP and bandwidth                              │
│  - Collect throughput metrics                                   │
└─────────────────────────────────────────────────────────────────┘
                    ▲                           ▲
                    │                           │
        ┌───────────┴───────────┐   ┌──────────┴──────────┐
        │   Production Test     │   │     Load Test       │
        │   Fixed Profile       │   │   Custom Timeline   │
        │   (SOW-017)           │   │   (SOW-018)         │
        └───────────┬───────────┘   └──────────┬──────────┘
                    │                           │
                    ▼                           ▼
        ┌───────────────────────┐   ┌─────────────────────┐
        │ Production Results    │   │ Shared Results Page │
        │ Pass/Fail Table       │   │ Time-based Chart    │
        │ (SOW-021)             │   │ (SOW-020)           │
        └───────────────────────┘   └─────────────────────┘
```

## Requirements

### Functional Requirements

1. **Two-Column Layout**
   - Left: Device diagram (TESTER → TETHER → BRIX MODULE)
   - Right: Channel status table with real-time throughput

2. **Clickable BRIX Module**
   - Opens Channel Config popup for per-channel settings
   - Visual indicator showing active channels

3. **Channel Config Popup**
   - Shows 5 channel buttons (CH 1-5)
   - Click channel(s) to select, then apply settings
   - Traffic type buttons: TCP, UDP, OFF
   - Bandwidth buttons: MAX, 500Mbps, 250Mbps, 100Mbps
   - Each channel displays its current config (e.g., "TCP MAX")

4. **Stress Test Timeline**
   - Visual timeline bar showing test duration
   - Event markers at scheduled times
   - EDIT PLAN button opens timeline editor popup
   - Playhead shows current position during test

5. **Timeline Editor Popup**
   - Table view of all events with columns: TIME, NAME, CH1-CH5
   - Click row to edit event
   - Delete button per row
   - Add event section with time input, name, and channel config
   - Duration dropdown for total test length

6. **Live Activity Log**
   - Timestamped events: config changes, throughput readings, event triggers
   - Auto-scrolls to latest entry
   - Maximum 100 entries

7. **Save/Load Test Plans**
   - SAVE button exports current plan to JSON file
   - LOAD button imports plan from file
   - Plans include: duration, events, channel configs

8. **Results Navigation**
   - On completion, shows VIEW RESULTS button
   - Navigates to Shared Results Page (SOW-020)
   - Passes channel activity data and plan events

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Popup Open Time | < 100ms | From click to visible |
| Touch Target Size | >= 60px | All buttons |
| Timeline Update Rate | 1000ms | Playhead position |
| Throughput Update Rate | 500ms | Channel status table |

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Touch Targets | Minimum 60px for all interactive elements |
| ARIA Labels | All interactive elements labeled |
| Screen Reader | Event announcements via aria-live |
| Live Region | `aria-live="polite"` on Live Log panel |

## Screen Layout

### Main View
```
┌────────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK                       LOAD TEST                   Agent: ● CONNECTED│
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌───────────────────────────────────┐  ┌────────────────────────────────┐ │
│  │                                   │  │ CHANNEL STATUS                 │ │
│  │   ┌─────────┐      ┌───────────┐  │  │ ┌──────┬────────┬───────────┐  │ │
│  │   │ NETWORK │      │   BRIX    │  │  │ │ CH   │ MODE   │ RATE      │  │ │
│  │   │ TESTER  │ ━━━━ │  MODULE   │  │  │ ├──────┼────────┼───────────┤  │ │
│  │   │   🖥️    │TETHER│  (click)  │  │  │ │ CH 1 │ TCP    │ MAX ████  │  │ │
│  │   └─────────┘      │  ┌─┬─┬─┐  │  │  │ │ CH 2 │ TCP    │ 500 ███░  │  │ │
│  │                    │  │●│●│●│  │  │  │ │ CH 3 │ UDP    │ MAX ████  │  │ │
│  │                    │  ├─┼─┼─┤  │  │  │ │ CH 4 │ off    │ -         │  │ │
│  │                    │  │○│○│ │  │  │  │ │ CH 5 │ off    │ -         │  │ │
│  │                    │  └─┴─┴─┘  │  │  │ └──────┴────────┴───────────┘  │ │
│  │                    └───────────┘  │  │                                │ │
│  └───────────────────────────────────┘  └────────────────────────────────┘ │
│                                                                            │
│  ┌────────────────────────────────┐  ┌───────────────────────────────────┐ │
│  │ TIMELINE          ▶ 1:23/5:00 │  │ LIVE LOG                          │ │
│  │ ●────●────●────●────●─────────┤  │ 10:32:15  CH1: 943 Mbps           │ │
│  │ START RAMP PEAK EASE COOL     │  │ 10:32:15  CH2: 498 Mbps           │ │
│  │          ▲                    │  │ 10:32:14  Event: RAMP started     │ │
│  │                [ EDIT PLAN ]  │  │ 10:32:10  CH3: 941 Mbps           │ │
│  └────────────────────────────────┘  └───────────────────────────────────┘ │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│ [ LOAD ]  [ SAVE ]                                  [ STOP ]  [ RUN PLAN ] │
└────────────────────────────────────────────────────────────────────────────┘
```

### Channel Config Popup

Uses traffic type dropdown from SOW-023 with all presets as first-class options.

```
┌──────────────────────────────────────────────────────────────────┐
│                     CHANNEL CONFIG                               │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐  │
│  │          │ │          │ │          │ │          │ │        │  │
│  │   CH 1   │ │   CH 2   │ │   CH 3   │ │   CH 4   │ │  CH 5  │  │
│  │ Bulk TCP │ │ Video    │ │ Lidar    │ │   off    │ │  off   │  │
│  │          │ │ 1080p30  │ │ VLP-16   │ │          │ │        │  │
│  │          │ │          │ │          │ │          │ │        │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └────────┘  │
│    active       active       active                              │
│                                                                  │
│  ─────────────────────────────────────────────────────────────── │
│  APPLY TO SELECTED:                                              │
│                                                                  │
│  Traffic Type: [▼ Video - 1080p @ 30fps                       ]  │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ UDP  •  8 Mbps  •  1316 byte packets  •  Continuous      │    │
│  │ Metrics: Jitter, Packet Loss, Burst Loss, Frame Loss     │    │
│  └──────────────────────────────────────────────────────────┘    │
│                                                                  │
│  See SOW-023 for full traffic type dropdown with:                │
│  OFF, Bulk TCP, Video (5), Lidar (3), RS485 (3), Custom          │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│                                          [ CANCEL ]    [ OK ]    │
└──────────────────────────────────────────────────────────────────┘
```

### Timeline Editor Popup (EDIT PLAN)
```
┌──────────────────────────────────────────────────────────────────────────────┐
│                           STRESS TEST PLAN                                   │
│                                                      Duration: [ 5:00 ▼ ]    │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  │ TIME  │ NAME     │ CH1      │ CH2      │ CH3      │ CH4      │ CH5    │✗│ │
│  ├───────┼──────────┼──────────┼──────────┼──────────┼──────────┼────────┼─┤ │
│  │ 0:00  │ START    │ TCP 100  │ off      │ off      │ off      │ off    │✗│ │
│  │ 1:00  │ RAMP     │ TCP 500  │ TCP 500  │ off      │ off      │ off    │✗│ │
│  │ 2:00  │ PEAK     │ TCP MAX  │ TCP MAX  │ TCP MAX  │ TCP MAX  │ TCP MAX│✗│ │
│  │ 3:00  │ EASE     │ TCP 500  │ TCP 500  │ TCP 500  │ off      │ off    │✗│ │
│  │ 4:00  │ COOLDOWN │ TCP 100  │ off      │ off      │ off      │ off    │✗│ │
│  └───────┴──────────┴──────────┴──────────┴──────────┴──────────┴────────┴─┘ │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │ + ADD EVENT                                                             │ │
│  │                                                                         │ │
│  │ Time: [ 1:30 ]  Name: [ BURST_______ ]                                  │ │
│  │                                                                         │ │
│  │ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐                  │ │
│  │ │  CH 1  │ │  CH 2  │ │  CH 3  │ │  CH 4  │ │  CH 5  │                  │ │
│  │ │TCP MAX │ │TCP MAX │ │  off   │ │  off   │ │  off   │                  │ │
│  │ └────────┘ └────────┘ └────────┘ └────────┘ └────────┘                  │ │
│  │                                                                         │ │
│  │ Traffic:   [ TCP ] [ UDP ] [ OFF ]                                      │ │
│  │ Bandwidth: [ MAX ] [ 500 ] [ 250 ] [ 100 ]                              │ │
│  │                                                       [ INSERT EVENT ]  │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
├──────────────────────────────────────────────────────────────────────────────┤
│                                              [ CANCEL ]        [ DONE ]      │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Timeline Panel (bottom left, ~45% width)
| Element | Description |
|---------|-------------|
| Progress bar | Full width, shows elapsed/total |
| Event markers | Dots at scheduled times |
| Event labels | Names below timeline |
| Playhead | Arrow indicator at current time |
| EDIT PLAN button | Opens timeline editor |

### Live Log Panel (bottom right, ~55% width)
| Property | Value |
|----------|-------|
| Height | 150px |
| Font | Monospace, 14px |
| Max visible lines | 5-6 |
| Auto-scroll | Yes |

### Channel Status Table
| Column | Width | Content |
|--------|-------|---------|
| CH | 60px | Channel number |
| MODE | 80px | TCP / UDP / off |
| RATE | 150px | Bandwidth + progress bar |

## Component Structure

### Props Interfaces

```typescript
// Shared types
interface LogEntry {
  timestamp: string;              // HH:MM:SS format for display
  message: string;
  level?: 'info' | 'success' | 'warning' | 'error';
}

// DiagramPanel.tsx
interface DiagramPanelProps {
  channelConfigs: ChannelConfig[];  // Current channel configurations
  onBrixClick: () => void;          // Opens channel config popup
  tetherStatus: 'connected' | 'disconnected' | 'testing';
}

// ChannelConfigPopup.tsx
interface ChannelConfigPopupProps {
  isOpen: boolean;
  channelConfigs: ChannelConfig[];
  onUpdateChannel: (channel: string, config: ChannelConfig) => void;
  onClose: () => void;
}

// Uses TrafficType from SOW-023 for full preset support
// See SOW-023 for complete TrafficType definition including:
// - off, bulk-tcp
// - video-4k30, video-4k60, video-1080p30, video-1080p60, video-720p30
// - lidar-vlp16, lidar-vlp32, lidar-os1-64
// - rs485-slow, rs485-standard, rs485-fast
// - custom
interface ChannelConfig {
  channel: string;                // "CH 1", "CH 2", etc.
  trafficType: TrafficType;       // From SOW-023
  isSelected?: boolean;           // For multi-select in popup

  // Only for bulk-tcp
  bulkTcpConfig?: {
    threshold: number;            // Pass/fail threshold in Mbps
  };

  // Only for custom - see SOW-023 for full customConfig definition
  customConfig?: CustomTrafficConfig;
}

// TimelinePanel.tsx
interface TimelinePanelProps {
  duration: number;               // Total duration in seconds
  elapsed: number;                // Current elapsed time
  events: TimelineEvent[];        // Scheduled events
  isRunning: boolean;
  onEditPlan: () => void;
}

interface TimelineEvent {
  time: number;                   // Seconds from start
  name: string;                   // Event label
  channelConfigs: ChannelConfig[];
}

// TimelineEditorPopup.tsx
interface TimelineEditorPopupProps {
  isOpen: boolean;
  duration: number;
  events: TimelineEvent[];
  onUpdateDuration: (duration: number) => void;
  onAddEvent: (event: TimelineEvent) => void;
  onUpdateEvent: (index: number, event: TimelineEvent) => void;
  onDeleteEvent: (index: number) => void;
  onClose: () => void;
}

// LiveLog.tsx (shared with Production Test)
interface LiveLogProps {
  entries: LogEntry[];
  maxEntries?: number;
}
```

### Test IDs

| Element | Test ID |
|---------|---------|
| Back button | `back-button` |
| Diagram panel | `diagram-panel` |
| BRIX module | `brix-module` |
| TETHER connection | `tether-connection` |
| Channel status table | `channel-status-table` |
| Timeline panel | `timeline-panel` |
| Timeline playhead | `timeline-playhead` |
| Edit plan button | `edit-plan-button` |
| Live log | `live-log` |
| Load button | `load-button` |
| Save button | `save-button` |
| Run plan button | `run-plan-button` |
| Stop button | `stop-button` |
| Channel config popup | `channel-config-popup` |
| Channel button (per ch) | `channel-btn-{1-5}` |
| Traffic type dropdown | `traffic-type-dropdown` |
| Preset summary | `preset-summary` |
| Timeline editor popup | `timeline-editor-popup` |
| Event row (per event) | `event-row-{index}` |
| Delete event button | `delete-event-{index}` |
| Add event section | `add-event-section` |
| Insert event button | `insert-event-button` |
| Duration dropdown | `duration-dropdown` |
| Channel popup cancel | `channel-popup-cancel` |
| Channel popup OK | `channel-popup-ok` |
| Timeline editor cancel | `timeline-editor-cancel` |
| Timeline editor done | `timeline-editor-done` |
| New test button | `new-test-button` |
| View results button | `view-results-button` |

## State Management

### Page State
```typescript
interface LoadTestState {
  testState: 'idle' | 'running' | 'paused' | 'completed';
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];    // Real-time throughput
  plan: StressTestPlan;
  elapsed: number;                      // Seconds elapsed
  logEntries: LogEntry[];
  isChannelPopupOpen: boolean;
  isTimelineEditorOpen: boolean;
}

interface StressTestPlan {
  duration: number;                     // Total seconds
  events: TimelineEvent[];
}

interface ChannelMetrics {
  channel: string;
  throughputMbps: number;
  status: 'active' | 'idle' | 'error';
}
```

### Test Plan JSON Format
```json
{
  "name": "Peak Load Test",
  "duration": 300,
  "events": [
    {
      "time": 0,
      "name": "START",
      "channelConfigs": [
        { "channel": "CH 1", "trafficType": "tcp", "bandwidth": "100" },
        { "channel": "CH 2", "trafficType": "off", "bandwidth": "max" }
      ]
    },
    {
      "time": 60,
      "name": "RAMP",
      "channelConfigs": [
        { "channel": "CH 1", "trafficType": "tcp", "bandwidth": "500" },
        { "channel": "CH 2", "trafficType": "tcp", "bandwidth": "500" }
      ]
    }
  ]
}
```

## File Structure

```
packages/kiosk-ui/src/
├── pages/
│   └── LoadTest/
│       └── index.tsx                   # Main page (rewrite)
├── components/
│   └── LoadTest/
│       ├── index.ts                    # Exports
│       ├── DiagramPanel.tsx            # Device diagram (update)
│       ├── ChannelStatusTable.tsx      # Throughput table (update)
│       ├── ChannelConfigPopup.tsx      # Per-channel config (new)
│       ├── TimelinePanel.tsx           # Timeline with events (new)
│       ├── TimelineEditorPopup.tsx     # Plan editor table (new)
│       └── LiveLog.tsx                 # Activity log (shared)
├── hooks/
│   └── useTrafficEngine.ts             # Shared traffic engine (used by Production Test)
```

## Footer Button States

| State | Left Buttons | Right Buttons |
|-------|--------------|---------------|
| Idle | LOAD, SAVE | RUN PLAN |
| Running | LOAD (disabled), SAVE (disabled) | STOP |
| Paused | LOAD, SAVE | RESUME, STOP |
| Completed | LOAD, SAVE | NEW TEST, VIEW RESULTS |

## Acceptance Criteria

### Must Have
- [ ] Two-column layout matching Production Test
- [ ] Clickable BRIX opens channel config popup
- [ ] Per-channel traffic type and bandwidth selection
- [ ] Timeline bar with event markers
- [ ] EDIT PLAN popup with event table
- [ ] Add/edit/delete events in table
- [ ] Live log with timestamped entries
- [ ] Channel status shows real-time throughput
- [ ] RUN PLAN executes events at scheduled times
- [ ] STOP halts test execution
- [ ] VIEW RESULTS navigates to SOW-020 results page
- [ ] Shared traffic engine (useTrafficEngine) works with Production Test

### Should Have
- [ ] SAVE exports plan to JSON file
- [ ] LOAD imports plan from JSON file
- [ ] Playhead shows current position
- [ ] Event names displayed on timeline
- [ ] Duration dropdown in editor
- [ ] Auto-sort events by time

### Could Have
- [ ] Drag events on timeline
- [ ] Copy/duplicate event
- [ ] Preset plans (Quick, Standard, Stress)
- [ ] Chart of throughput over time

## Test Plan

1. **Unit Tests**
   - Channel config state management
   - Event table CRUD operations
   - Plan validation

2. **Integration Tests**
   - Full plan execution
   - Event timing accuracy
   - File import/export

3. **Manual Tests**
   - Touch interaction on Pi
   - Timeline visual accuracy
   - Multiple channel configs
