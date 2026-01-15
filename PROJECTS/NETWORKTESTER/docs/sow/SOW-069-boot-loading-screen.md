# SOW-069: Boot Loading Screen

## Overview

Add a loading/initialization screen that displays on boot while the system initializes all services and hardware. This prevents users from interacting with a partially-initialized system and provides visibility into boot progress.

## Problem Statement

Currently when the kiosk boots:
1. The UI loads immediately but services may not be ready
2. USB-ETH adapters take 30-45 seconds to fully initialize
3. Users see missing channels and may attempt tests before hardware is ready
4. No feedback on what's happening during initialization

## Requirements

### 1. Loading Screen Component

Create a full-screen loading component that displays during system initialization.

**Visual Design:**
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│                                                             │
│                    NETWORKTESTER                            │
│                                                             │
│                   System Initializing                       │
│                                                             │
│              ┌─────────────────────────┐                    │
│              │ ████████████░░░░░░░░░░░ │  65%               │
│              └─────────────────────────┘                    │
│                                                             │
│              Backend API .................. ✓               │
│              Agent Connection ............. ✓               │
│              Network Adapters ............. 3/4             │
│              Interface Configuration ...... ⏳              │
│                                                             │
│                                                             │
│              Waiting for USB devices to initialize...       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Props Interface:**
```typescript
interface LoadingScreenProps {
  // No props - component manages its own state
}

interface InitializationStatus {
  backendReady: boolean;
  agentReady: boolean;
  adaptersDetected: number;
  adaptersExpected: number;
  interfacesConfigured: boolean;
  overallProgress: number;  // 0-100
  currentStep: string;
  error?: string;
}
```

### 2. Initialization Checks

The loading screen must verify these conditions before allowing access to main menu:

| Check | Endpoint | Success Criteria | Retry |
|-------|----------|------------------|-------|
| Backend API | `GET /api/v1/health` | status 200 | Every 2s |
| Agent API | `GET /api/v1/health` (via backend) | agent.connected = true | Every 2s |
| Adapters Detected | `GET /api/v1/system/interfaces` | Count ≥ expected | Every 3s |
| Interfaces Configured | `POST /api/v1/system/interfaces/scan` | All channels configured | Every 5s |

### 3. Configuration

**Expected Adapter Count:**
- Store in localStorage: `networktester.expectedAdapters` (default: 4)
- Configurable via Settings page
- If 0, skip adapter check

**Timeouts:**
- Individual check timeout: 5 seconds
- Total initialization timeout: 90 seconds
- After timeout: Show error with "Retry" and "Continue Anyway" buttons

### 4. State Machine

```
┌─────────┐     Backend Ready      ┌─────────────┐
│ BOOTING │ ─────────────────────► │ CONNECTING  │
└─────────┘                        └─────────────┘
                                          │
                                   Agent Ready
                                          ▼
┌─────────┐     All Configured     ┌─────────────┐
│  READY  │ ◄───────────────────── │  DETECTING  │
└─────────┘                        └─────────────┘
     │                                    │
     │                             Timeout/Error
     ▼                                    ▼
┌─────────┐                        ┌─────────────┐
│  MAIN   │                        │   ERROR     │
│  MENU   │ ◄───── Continue ────── │   SCREEN    │
└─────────┘        Anyway          └─────────────┘
```

### 5. Progress Calculation

```typescript
const calculateProgress = (status: InitializationStatus): number => {
  let progress = 0;

  // Backend ready: 25%
  if (status.backendReady) progress += 25;

  // Agent ready: 25%
  if (status.agentReady) progress += 25;

  // Adapters detected: 25% (proportional)
  if (status.adaptersExpected > 0) {
    progress += 25 * (status.adaptersDetected / status.adaptersExpected);
  } else {
    progress += 25;  // Skip if no adapters expected
  }

  // Interfaces configured: 25%
  if (status.interfacesConfigured) progress += 25;

  return Math.round(progress);
};
```

### 6. Error Handling

**Timeout Error:**
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│                    Initialization Timeout                   │
│                                                             │
│     Some components did not initialize within 90 seconds:   │
│                                                             │
│     • Network Adapters: 2/4 detected                        │
│                                                             │
│     This may indicate USB adapters are not connected        │
│     or there is a hardware issue.                           │
│                                                             │
│          ┌──────────┐          ┌─────────────────┐          │
│          │  Retry   │          │ Continue Anyway │          │
│          └──────────┘          └─────────────────┘          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Backend Unreachable:**
```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│                    Connection Error                         │
│                                                             │
│     Cannot connect to backend service.                      │
│                                                             │
│     The kiosk-backend service may not be running.           │
│     Check /tmp/kiosk-backend.log for errors.                │
│                                                             │
│                    ┌──────────┐                             │
│                    │  Retry   │                             │
│                    └──────────┘                             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 7. Implementation Details

**File Structure:**
```
src/
├── components/
│   └── BootLoader/
│       ├── BootLoader.tsx        # Main loading screen component
│       ├── ProgressBar.tsx       # Animated progress bar
│       ├── ChecklistItem.tsx     # Individual status item
│       ├── ErrorScreen.tsx       # Error/timeout display
│       ├── useInitialization.ts  # Hook for initialization logic
│       ├── types.ts              # Type definitions
│       └── index.ts              # Exports
```

**App.tsx Integration:**
```typescript
function App() {
  const { isReady, status, error, retry } = useInitialization();

  if (!isReady) {
    return <BootLoader status={status} error={error} onRetry={retry} />;
  }

  return (
    <Router>
      {/* Normal app routes */}
    </Router>
  );
}
```

### 8. Test IDs

| Element | Test ID |
|---------|---------|
| Loading screen container | `boot-loader` |
| Progress bar | `boot-progress-bar` |
| Backend check | `boot-check-backend` |
| Agent check | `boot-check-agent` |
| Adapters check | `boot-check-adapters` |
| Interfaces check | `boot-check-interfaces` |
| Error screen | `boot-error-screen` |
| Retry button | `boot-retry-btn` |
| Continue button | `boot-continue-btn` |

### 9. Accessibility

- Progress bar has `role="progressbar"` with `aria-valuenow`
- Status updates announced via `aria-live="polite"` region
- Error messages have `role="alert"`
- All buttons keyboard accessible

### 10. Styling

**Colors:**
- Background: Match main app background (`bg-gray-900`)
- Progress bar track: `bg-gray-700`
- Progress bar fill: `bg-blue-500` (animated gradient)
- Success icon: `text-green-500`
- Pending icon: `text-yellow-500` (animated spinner)
- Error icon: `text-red-500`

**Animation:**
- Progress bar: Smooth transition on value change
- Spinner: CSS rotation animation
- Fade in/out on screen transitions

## Acceptance Criteria

1. [ ] Loading screen displays immediately on app load
2. [ ] Backend health check runs and shows status
3. [ ] Agent connection check runs and shows status
4. [ ] Adapter count displayed and updates as detected
5. [ ] Interface scan triggered and status shown
6. [ ] Progress bar reflects overall initialization state
7. [ ] Main menu only accessible after all checks pass (or user continues anyway)
8. [ ] Timeout after 90 seconds shows error with options
9. [ ] "Continue Anyway" allows access with partial initialization
10. [ ] "Retry" restarts the initialization sequence
11. [ ] All test IDs present for automation
12. [ ] Accessible to screen readers

## Dependencies

- Backend health endpoint (existing)
- System interfaces endpoint (existing)
- Interface scan endpoint (existing)
- **SOW-070 (Dynamic Agent Routing)** - must be implemented first for agent connectivity checks

## Implementation Order

**IMPORTANT**: SOW-070 must be completed before SOW-069. The boot loader's agent connectivity check depends on the dynamic routing fix to work reliably.

## Estimated Effort

- Component development: 4-6 hours
- Testing and refinement: 2-3 hours
- Total: 6-9 hours

## Future Enhancements

1. **Skip Loading Option**: Setting to disable loading screen for development
2. **Detailed Logs**: Expandable section showing initialization logs
3. **Hardware Diagnostics**: Button to run USB/network diagnostics if issues detected
4. **Custom Expected Adapters**: Per-deployment configuration file
