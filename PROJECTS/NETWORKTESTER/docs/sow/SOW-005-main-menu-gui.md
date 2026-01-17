# SOW-005: Kiosk GUI - Main Menu

## Overview

**Purpose:** Touch-friendly main menu for selecting test modes on the Kiosk Pi.

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + Tailwind CSS (in Chromium kiosk mode)

**Display:** 1920x1080 touchscreen, landscape orientation

## Requirements

### Functional Requirements

1. **Test Mode Selection**
   - 4 large touch buttons for test modes
   - Clear labels and descriptions
   - Visual feedback on touch

2. **Agent Status Display**
   - Show connection status to Agent Pi
   - Display Agent IP and ping latency
   - Auto-refresh status every 5 seconds

3. **Settings Access**
   - Large touch-friendly settings button
   - Access to configuration options

4. **System Information**
   - Display Kiosk IP address
   - Display version number

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| Touch Target Size | >= 60px | All interactive elements |
| Touch Feedback | < 100ms | Visual response to touch |
| Status Refresh | 5 seconds | Agent connection polling |
| Boot to UI | < 15 seconds | From Pi power-on to UI ready |
| Memory Usage | < 100MB | React app peak |
| Frame Rate | 60 FPS | During animations |

1. **Kiosk Mode:** Full-screen, no window decorations
2. **Auto-start:** Launch on boot via systemd
3. **Touch-optimized:** Minimum 60px touch targets
4. **Responsive:** Handle screen rotation gracefully

### Accessibility Requirements

| Requirement | Implementation |
|-------------|----------------|
| Keyboard Navigation | Tab through all buttons, Enter/Space to activate |
| Focus Indicators | Visible focus ring (3px outline) on all interactive elements |
| ARIA Labels | All buttons have descriptive aria-label attributes |
| Color Contrast | Minimum 4.5:1 ratio for all text |
| Screen Reader | Status changes announced with aria-live regions |

## Screen Layout

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│  NETWORK TESTER                                              Agent: ● CONNECTED  10.42.0.51   │
│══════════════════════════════════════════════════════════════════════════════════════════════════│
│                                                                                                │
│    ┌──────────────────────────────────┐          ┌──────────────────────────────────┐         │
│    │                                  │          │                                  │         │
│    │       PRODUCTION TEST            │          │        NETWORK SCAN              │         │
│    │       ━━━━━━━━━━━━━━━━━━         │          │       ━━━━━━━━━━━━━━━━━━         │         │
│    │       Verify tether & Brix       │          │       Discover devices           │         │
│    │       module ports               │          │       on 10.42.0.x               │         │
│    │                                  │          │                                  │         │
│    └──────────────────────────────────┘          └──────────────────────────────────┘         │
│                                                                                                │
│    ┌──────────────────────────────────┐          ┌──────────────────────────────────┐         │
│    │                                  │          │                                  │         │
│    │         LOAD TEST                │          │       INTERFERENCE TEST          │         │
│    │       ━━━━━━━━━━━━━━━━━━         │          │       ━━━━━━━━━━━━━━━━━━         │         │
│    │       Max capacity test          │          │       Stress test on live        │         │
│    │       All ports simultaneously   │          │       running system             │         │
│    │                                  │          │                                  │         │
│    └──────────────────────────────────┘          └──────────────────────────────────┘         │
│                                                                                                │
│────────────────────────────────────────────────────────────────────────────────────────────────│
│   Kiosk: 10.42.0.50                    ┌────────────────────────┐                    v1.0.0   │
│                                        │      ⚙  SETTINGS       │                             │
│                                        └────────────────────────┘                             │
└────────────────────────────────────────────────────────────────────────────────────────────────┘

                              1920px wide × 1080px tall
```

## Layout Specifications

### Header Bar (60px height)
| Element | Position | Size | Content |
|---------|----------|------|---------|
| Title | Left | 300px | "NETWORK TESTER" |
| Agent Status | Right | 400px | "Agent: ● STATUS IP" |

### Test Buttons (2x2 Grid)
| Property | Value |
|----------|-------|
| Button size | 400px × 220px |
| Grid gap | 40px |
| Grid margin | 80px from edges |
| Touch target | Entire button area (min 60px) |
| Border radius | 12px |
| Border width | 2px |

### Button Content
| Element | Font Size | Position |
|---------|-----------|----------|
| Title | 28px bold | Center top |
| Divider | 2px line | Below title |
| Description Line 1 | 18px | Center |
| Description Line 2 | 18px | Center |

### Footer Bar (100px height)
| Element | Position | Size |
|---------|----------|------|
| Kiosk IP | Left | 200px |
| Settings Button | Center | 200px × 60px |
| Version | Right | 100px |

## Agent Status Indicator

### Status States
| State | Icon | Color | Text | aria-live |
|-------|------|-------|------|-----------|
| Connected | ● | Green (#22c55e) | "CONNECTED 10.42.0.51 (2ms)" | polite |
| Connecting | ◐ | Yellow (#eab308) | "CONNECTING..." | polite |
| Disconnected | ● | Red (#ef4444) | "DISCONNECTED" | assertive |
| Error | ⚠ | Red (#ef4444) | "CONNECTION ERROR" | assertive |

### Status Logic (TypeScript)
```typescript
type AgentStatus = 'connected' | 'connecting' | 'disconnected' | 'error';

interface AgentStatusResult {
  status: AgentStatus;
  ip?: string;
  pingMs?: number;
  errorMessage?: string;
}

async function getAgentStatus(): Promise<AgentStatusResult> {
  try {
    const start = performance.now();
    const response = await fetch(`${KIOSK_BACKEND_URL}/api/v1/health`, {
      signal: AbortSignal.timeout(2000)
    });
    const pingMs = performance.now() - start;

    if (response.ok) {
      const data = await response.json();
      return {
        status: data.agent?.status === 'connected' ? 'connected' : 'disconnected',
        ip: data.agent?.ip,
        pingMs: Math.round(pingMs)
      };
    }
    return { status: 'error', errorMessage: `HTTP ${response.status}` };
  } catch (error) {
    if (error instanceof DOMException && error.name === 'TimeoutError') {
      return { status: 'disconnected' };
    }
    return { status: 'error', errorMessage: 'Network error' };
  }
}
```

## Color Scheme

### Dark Theme (Default)
| Element | Color |
|---------|-------|
| Background | #1a1a2e |
| Card Background | #16213e |
| Card Border | #0f3460 |
| Primary Text | #ffffff |
| Secondary Text | #a0a0a0 |
| Accent | #e94560 |
| Button Hover | #0f3460 |
| Focus Ring | #3b82f6 (blue-500) |

### Button States
| Button State | Background | Border | Transform |
|--------------|------------|--------|-----------|
| Default | #16213e | #0f3460 | none |
| Hover | #1a3a5c | #3b82f6 | none |
| Active/Pressed | #0f3460 | #3b82f6 | scale(0.98) |
| Focus | #16213e | #3b82f6 (3px) | none |
| Disabled | #16213e (50% opacity) | #0f3460 | none |

## Navigation

### Button Actions
| Button | Action | Disabled Condition |
|--------|--------|-------------------|
| Production Test | Navigate to Production Test screen | Agent disconnected |
| Network Scan | Navigate to Network Scan screen | Never disabled |
| Load Test | Navigate to Load Test screen | Agent disconnected |
| Interference Test | Navigate to Interference Test screen | Agent disconnected |
| Settings | Open Settings dialog/screen | Never disabled |

### Back Navigation
- All sub-screens have a "Back" or "Home" button (60px minimum)
- Returns to main menu
- Keyboard shortcut: Escape key

## Loading & Error States

### Initial Load
```
┌────────────────────────────────────────────────────────────────────────────────┐
│                                                                                │
│                              [Spinner Animation]                               │
│                                                                                │
│                         NETWORK TESTER                                         │
│                         Loading...                                             │
│                                                                                │
└────────────────────────────────────────────────────────────────────────────────┘
```

### Agent Disconnected Warning
- Show yellow warning banner below header when Agent disconnected
- Text: "Agent not connected. Some tests unavailable."
- Disable test buttons that require Agent (Production, Load, Interference)
- Allow Network Scan (runs locally)

## File Structure

```
packages/kiosk-ui/
├── src/
│   ├── App.tsx                    # Main app component
│   ├── main.tsx                   # Entry point
│   ├── pages/
│   │   ├── MainMenu.tsx           # Main menu screen
│   │   ├── ProductionTest/        # SOW-006
│   │   ├── NetworkScan/           # SOW-007
│   │   ├── LoadTest/              # SOW-008
│   │   └── InterferenceTest/      # SOW-009
│   ├── components/
│   │   ├── common/
│   │   │   ├── TestButton.tsx     # Large touch button component
│   │   │   ├── StatusBar.tsx      # Agent status component
│   │   │   ├── Footer.tsx         # Footer component
│   │   │   ├── LoadingSpinner.tsx # Loading indicator
│   │   │   └── WarningBanner.tsx  # Warning messages
│   │   └── layout/
│   │       └── PageLayout.tsx     # Common page wrapper
│   ├── hooks/
│   │   ├── useAgentStatus.ts      # Agent connection status
│   │   └── useConfig.ts           # Configuration management
│   ├── api/
│   │   └── kiosk-backend.ts       # API client for Kiosk Backend
│   └── styles/
│       └── index.css              # Tailwind + custom styles
├── public/
│   └── icons/                     # Icon assets
├── package.json
├── tailwind.config.js
├── tsconfig.json
└── vite.config.ts
```

## Dependencies

```json
{
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0",
    "axios": "^1.6.0",
    "@tanstack/react-query": "^5.0.0"
  },
  "devDependencies": {
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "tailwindcss": "^3.4.0",
    "@types/react": "^18.2.0"
  }
}
```

## Systemd Service

File: `/etc/systemd/system/networktester-kiosk.service`

```ini
[Unit]
Description=NetworkTester Kiosk GUI
After=graphical.target

[Service]
Type=simple
User=ntrevean
Environment=DISPLAY=:0
WorkingDirectory=/home/ntrevean/networktester
ExecStart=/usr/bin/chromium-browser --kiosk --noerrdialogs --disable-infobars --disable-session-crashed-bubble http://localhost:3000
Restart=always
RestartSec=5

[Install]
WantedBy=graphical.target
```

Note: The React app is served by Vite dev server or a static file server on port 3000.

## Kiosk Mode Setup

### Auto-login
Configure Raspberry Pi to auto-login to desktop.

### Disable Screen Blanking
```bash
# /etc/xdg/lxsession/LXDE-pi/autostart
@xset s off
@xset -dpms
@xset s noblank
```

### Hide Cursor (optional)
```bash
# Install unclutter
sudo apt install unclutter
# Add to autostart
@unclutter -idle 0.5 -root
```

## Acceptance Criteria

### Must Have
- [ ] Full-screen kiosk mode on 1920x1080 display
- [ ] 4 test mode buttons with touch feedback
- [ ] Agent connection status with auto-refresh (5s)
- [ ] Settings button accessible (60px minimum)
- [ ] Navigation to each test screen works
- [ ] Minimum 60px touch targets on all buttons
- [ ] Loading state on initial render
- [ ] Disabled state for tests when Agent offline

### Should Have
- [ ] Smooth touch animations (<100ms feedback)
- [ ] Graceful handling when Agent offline
- [ ] Version display
- [ ] Keyboard navigation (Tab, Enter, Space)
- [ ] Focus indicators (3px visible ring)

### Could Have
- [ ] Light/dark theme toggle in settings
- [ ] Touch sound feedback
- [ ] Screen brightness control
- [ ] ARIA labels for screen readers

## Test Plan

1. **Unit Tests**
   - Test agent status polling logic
   - Test navigation state management
   - Test button disabled states

2. **Integration Tests**
   - Test screen transitions
   - Test agent status with mock responses
   - Test keyboard navigation

3. **Accessibility Tests**
   - Test with screen reader
   - Test keyboard-only navigation
   - Verify color contrast ratios

4. **Manual Tests**
   - Touch responsiveness on actual Pi
   - Kiosk mode boot sequence
   - All buttons navigate correctly
   - Test with Agent online/offline

## Estimated Effort

- Window/screen framework: 1 hour
- Test button component: 1 hour
- Agent status component: 30 min
- Theme/styling: 1 hour
- Navigation logic: 30 min
- Loading/error states: 30 min
- Accessibility: 30 min
- Kiosk mode setup: 30 min
- Testing: 1.5 hours

**Total: ~7-8 hours**
