# SOW-017: Production Test Redesign - Simplified Load Test with Fixed Profile

## Overview

**Purpose:** Redesign Production Test as a simplified Load Test that uses a fixed "Production Profile" (TCP MAX on all selected ports) with pass/fail results.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS

**Display:** 1920x1080 touchscreen, landscape orientation

**Replaces:** Current Production Test layout from SOW-006

**Related SOWs:**
- SOW-018: Load Test (shares traffic engine)
- SOW-021: Production Test Results (pass/fail results page)

## Architecture

Production Test is a **simplified interface** to the Load Test traffic engine:

| Aspect | Production Test | Load Test |
|--------|-----------------|-----------|
| Profile | Fixed: TCP MAX | Custom timeline |
| Port Config | ON/OFF only | TCP/UDP/OFF + bandwidth |
| Duration | Until complete | Configurable timeline |
| Results | Pass/fail per port | Time-based activity chart |
| Use Case | Quick validation | Stress testing |

```
┌─────────────────────────────────────────────────────────────────┐
│                    SHARED TRAFFIC ENGINE                        │
│                  (from Load Test - SOW-018)                     │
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
   - Right: Port status table with real-time results

2. **Clickable BRIX Module**
   - Opens Port Selection popup
   - Visual indicator showing which ports are enabled

3. **Port Selection Popup**
   - Shows 5 channel buttons (CH 1-5) in a row
   - Each channel is a large toggle button (ON/OFF)
   - ON state: green background, "●" indicator
   - OFF state: dim/gray background, "○" indicator
   - OK button closes popup and applies selection

4. **Fixed Production Profile**
   - All enabled ports: TCP traffic at MAX bandwidth
   - No user-configurable traffic settings
   - Test runs until all ports complete or user stops

5. **Pass/Fail Threshold**
   - Configurable threshold (default: 900 Mbps)
   - Port PASSES if throughput >= threshold
   - Port FAILS if throughput < threshold

6. **Live Activity Log**
   - Scrolling log panel at bottom of screen
   - Shows timestamped events: test start, port testing, results, errors
   - Auto-scrolls to latest entry
   - Maximum 100 entries retained

7. **Port Status Table**
   - Columns: PORT, STATUS, SPEED
   - Real-time updates during test
   - Status icons: ● PASS (green), ✗ FAIL (red), ▶ TEST (blue), ○ PEND (gray)

8. **Results Navigation**
   - On completion, shows VIEW RESULTS button
   - Navigates to Production Test Results page (SOW-021)

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Popup Open Time | < 100ms | From tap to visible |
| Touch Target Size | >= 80px | Channel toggle buttons |
| Log Update Rate | 500ms | Maximum refresh interval |
| Animation Duration | 200ms | Popup open/close |

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Touch Targets | Minimum 60px for all interactive elements |
| ARIA Labels | `aria-label` on all interactive elements |
| Role | `role="dialog"` on popup, `aria-modal="true"` |
| Live Region | `aria-live="polite"` on Live Log panel |

## Screen Layout

### Main View
```
┌────────────────────────────────────────────────────────────────────────────┐
│ ◄ BACK                   PRODUCTION TEST                 Agent: ● CONNECTED│
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌───────────────────────────────────┐  ┌────────────────────────────────┐ │
│  │                                   │  │ PORT STATUS                    │ │
│  │   ┌─────────┐      ┌───────────┐  │  │ ┌──────┬──────────┬─────────┐  │ │
│  │   │ NETWORK │      │   BRIX    │  │  │ │ PORT │ STATUS   │ SPEED   │  │ │
│  │   │ TESTER  │ ━━━━ │  MODULE   │  │  │ ├──────┼──────────┼─────────┤  │ │
│  │   │   🖥️    │TETHER│  (tap)    │  │  │ │ CH 1 │ ● PASS   │ 940Mbps │  │ │
│  │   └─────────┘      │  ┌─┬─┬─┐  │  │  │ │ CH 2 │ ● PASS   │ 938Mbps │  │ │
│  │                    │  │●│●│●│  │  │  │ │ CH 3 │ ▶ TEST   │ 847Mbps │  │ │
│  │                    │  ├─┼─┼─┤  │  │  │ │ CH 4 │ ○ PEND   │ -       │  │ │
│  │                    │  │○│○│ │  │  │  │ │ CH 5 │ ○ PEND   │ -       │  │ │
│  │                    │  └─┴─┴─┘  │  │  │ └──────┴──────────┴─────────┘  │ │
│  │                    └───────────┘  │  │                                │ │
│  └───────────────────────────────────┘  │ Threshold: 900 Mbps            │ │
│                                         └────────────────────────────────┘ │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │ LIVE LOG                                                             │  │
│  │ 10:32:15  CH3: Testing throughput...                                 │  │
│  │ 10:32:10  CH3: Link UP at 1Gbps                                      │  │
│  │ 10:32:05  CH2: PASS - 938 Mbps (threshold: 900)                      │  │
│  │ 10:31:55  CH2: Testing throughput...                                 │  │
│  │ 10:31:50  CH1: PASS - 940 Mbps (threshold: 900)                      │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│                                                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                         [ CONFIGURE ]  [ START TEST ]      │
└────────────────────────────────────────────────────────────────────────────┘
```

### Port Selection Popup
```
┌──────────────────────────────────────────────────────────────────┐
│                       PORT SELECTION                             │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────┐  │
│  │          │ │          │ │          │ │          │ │        │  │
│  │   CH 1   │ │   CH 2   │ │   CH 3   │ │   CH 4   │ │  CH 5  │  │
│  │          │ │          │ │          │ │          │ │        │  │
│  │    ●     │ │    ●     │ │    ●     │ │    ○     │ │   ○    │  │
│  │    ON    │ │    ON    │ │    ON    │ │   OFF    │ │  OFF   │  │
│  │          │ │          │ │          │ │          │ │        │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └────────┘  │
│    (green)     (green)      (green)       (dim)        (dim)     │
│                                                                  │
│  Tap a port to toggle ON/OFF                                     │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│                                          [ CANCEL ]    [ OK ]    │
└──────────────────────────────────────────────────────────────────┘
```

## Layout Specifications

### Header Bar (60px height)
| Element | Position | Size | Content |
|---------|----------|------|---------|
| Back Button | Left | 100px × 60px | "◄ BACK" |
| Title | Center | auto | "PRODUCTION TEST" |
| Agent Status | Right | 250px | "Agent: ● STATUS" |

### Diagram Panel (left column, 50% width)
| Element | Size | Description |
|---------|------|-------------|
| TESTER box | 100px × 80px | Network tester device |
| TETHER line | flexible | Animated connection line |
| BRIX MODULE | 150px × 120px | Clickable, shows port indicators |
| Port indicators | 24px × 24px each | 5 ports in 3+2 grid |

### Port Status Table (right column, 50% width)
| Column | Width | Content |
|--------|-------|---------|
| PORT | 80px | CH 1, CH 2, etc. |
| STATUS | 100px | Icon + text |
| SPEED | 100px | Mbps value or "-" |

### Live Log Panel (full width, 150px height)
| Property | Value |
|----------|-------|
| Font | Monospace, 14px |
| Line height | 24px |
| Max lines visible | 5-6 |
| Scroll | Auto-scroll to bottom |
| Timestamp format | HH:MM:SS |

### Footer (80px height)
| Button | Size | Position |
|--------|------|----------|
| CONFIGURE | 160px × 56px | Right side |
| START TEST | 200px × 56px | Rightmost |
| STOP TEST | 200px × 56px | Replaces START when running |
| VIEW RESULTS | 200px × 56px | Shown when completed |

## Port Selection Popup Specifications

### Popup Container
| Property | Value |
|----------|-------|
| Width | 600px |
| Background | Card background with border |
| Border radius | 12px |
| Backdrop | Black 70% opacity |

### Channel Toggle Buttons
| Property | Value |
|----------|-------|
| Size | 100px × 120px |
| Border radius | 12px |
| Gap between | 12px |
| ON state | bg-green-600, border-green-500 |
| OFF state | bg-gray-700, border-gray-600 |
| Icon | ● (ON) or ○ (OFF) |
| Font size | 18px bold |

### OK/Cancel Buttons
| Property | Value |
|----------|-------|
| Size | 120px × 56px |
| OK Background | bg-blue-600 |
| Cancel Background | bg-gray-700 |

## Component Structure

### Props Interfaces

```typescript
// Shared types
interface PortState {
  port: string;                   // "CH 1", "CH 2", etc.
  isSelected: boolean;            // Whether port is enabled for testing
}

interface LogEntry {
  timestamp: string;              // HH:MM:SS format for display
  message: string;
  level?: 'info' | 'success' | 'warning' | 'error';
}

// DiagramPanel.tsx
interface DiagramPanelProps {
  portStates: PortState[];        // Current state of each port
  onBrixClick: () => void;        // Opens port selection popup
  tetherStatus: 'connected' | 'disconnected' | 'testing';
}

// PortStatusTable.tsx
interface PortStatusTableProps {
  ports: PortResult[];            // Port test results
  threshold: number;              // Pass/fail threshold in Mbps
}

interface PortResult {
  port: string;                   // "CH 1", "CH 2", etc.
  status: 'pending' | 'testing' | 'pass' | 'fail' | 'skipped';
  speedMbps?: number;
}

// LiveLog.tsx (shared component)
interface LiveLogProps {
  entries: LogEntry[];            // Log entries to display
  maxEntries?: number;            // Default 100
}

// PortSelectionPopup.tsx
interface PortSelectionPopupProps {
  isOpen: boolean;
  selectedPorts: string[];        // ["CH 1", "CH 2", ...]
  onTogglePort: (port: string) => void;
  onClose: () => void;
  onConfirm: () => void;
}
```

### Test IDs

| Element | Test ID |
|---------|---------|
| Back button | `back-button` |
| Agent status | `agent-status` |
| Diagram panel | `diagram-panel` |
| BRIX module (clickable) | `brix-module` |
| TETHER connection | `tether-connection` |
| Port status table | `port-status-table` |
| Port status row (per port) | `port-status-row-{1-5}` |
| Threshold display | `threshold-display` |
| Live log panel | `live-log` |
| Configure button | `configure-button` |
| Start test button | `start-button` |
| Stop test button | `stop-button` |
| New test button | `new-test-button` |
| View results button | `view-results-button` |
| Port selection popup | `port-selection-popup` |
| Channel toggle (per port) | `channel-toggle-{1-5}` |
| Popup Cancel button | `popup-cancel-button` |
| Popup OK button | `popup-ok-button` |

## State Management

### Page State
```typescript
interface ProductionTestState {
  testState: 'idle' | 'running' | 'completed';
  selectedPorts: string[];        // Ports to test
  portResults: PortResult[];      // Test results per port
  logEntries: LogEntry[];         // Activity log
  isPopupOpen: boolean;           // Port selection popup
  currentPort: string | null;     // Port being tested
  threshold: number;              // Pass/fail threshold (default 900)
}
```

### Initial State
```typescript
const INITIAL_STATE: ProductionTestState = {
  testState: 'idle',
  selectedPorts: ['CH 1', 'CH 2', 'CH 3', 'CH 4', 'CH 5'],
  portResults: [],
  logEntries: [],
  isPopupOpen: false,
  currentPort: null,
  threshold: 900,
};
```

### Production Profile (Fixed)
```typescript
// ChannelConfig type from SOW-018 (useTrafficEngine.ts)
// TrafficType from SOW-023 - 'bulk-tcp' is the preset for TCP MAX throughput
const PRODUCTION_PROFILE: ChannelConfig[] = [
  { channel: 'CH 1', trafficType: 'bulk-tcp' },
  { channel: 'CH 2', trafficType: 'bulk-tcp' },
  { channel: 'CH 3', trafficType: 'bulk-tcp' },
  { channel: 'CH 4', trafficType: 'bulk-tcp' },
  { channel: 'CH 5', trafficType: 'bulk-tcp' },
];
// Channels not in selectedPorts are set to trafficType: 'off'
```

## File Structure

```
packages/kiosk-ui/src/
├── pages/
│   └── ProductionTest/
│       └── index.tsx                 # Main page
├── components/
│   └── ProductionTest/
│       ├── index.ts                  # Exports
│       ├── DiagramPanel.tsx          # Device diagram
│       ├── PortStatusTable.tsx       # Results table
│       └── PortSelectionPopup.tsx    # Port selection popup
├── components/
│   └── shared/
│       └── LiveLog.tsx               # Shared with Load/Interference
├── hooks/
│   └── useTrafficEngine.ts           # Shared traffic engine hook
```

## Footer Button States

| State | Buttons |
|-------|---------|
| Idle | CONFIGURE, START TEST |
| Running | STOP TEST |
| Completed | NEW TEST, VIEW RESULTS |

## Acceptance Criteria

### Must Have
- [ ] Two-column layout: diagram left, status table right
- [ ] Clickable BRIX module opens port selection popup
- [ ] Port selection popup with 5 toggle buttons
- [ ] Toggle buttons show ON/OFF state clearly
- [ ] Fixed TCP MAX profile applied to all enabled ports
- [ ] Pass/fail based on configurable threshold
- [ ] Live log panel shows timestamped events
- [ ] Log auto-scrolls to latest entry
- [ ] Port status table updates in real-time
- [ ] START/STOP buttons function correctly
- [ ] VIEW RESULTS navigates to SOW-021 results page

### Should Have
- [ ] Smooth popup open/close animation
- [ ] Port indicators on BRIX graphic match selection
- [ ] Visual feedback on touch (press states)
- [ ] Threshold displayed in status panel

### Could Have
- [ ] Adjust threshold in CONFIGURE
- [ ] Quick presets (Test All, Test First 3)

## Test Plan

1. **Unit Tests**
   - PortSelectionPopup toggle behavior
   - Pass/fail threshold logic
   - Port state management

2. **Integration Tests**
   - Full test flow with traffic engine
   - Results navigation to SOW-021
   - Log updates during test

3. **Manual Tests**
   - Touch responsiveness on Pi
   - Popup positioning on 1920x1080
   - Visual verification of all states
