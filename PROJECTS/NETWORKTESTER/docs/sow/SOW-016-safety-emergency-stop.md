# SOW-016: Safety & Emergency Stop

## Overview

**Purpose:** Define safety mechanisms including emergency stop functionality, confirmation dialogs for destructive actions, graceful test interruption, and glove mode for industrial use.

**Location:** Both Kiosk UI and Backend API

**Rationale:** Interference tests can disrupt live robot operations. Load tests generate significant network traffic. Operators need a clear, accessible way to immediately halt all test activity.

## Requirements

### Functional Requirements

1. **Emergency Stop Button**
   - Always visible during active tests
   - Single-tap to immediately halt all activity
   - Kill all iperf3 processes on both Kiosk and Agent
   - Visual confirmation of stop
   - No confirmation dialog (must be instant)

2. **Confirmation Dialogs**
   - Required before starting Interference Test
   - Required before starting Load Test with high bandwidth
   - Required before data purge operations
   - Clear warning text explaining consequences
   - Large touch-friendly buttons

3. **Graceful Test Interruption**
   - Stop signal propagates to Agent API
   - iperf3 processes terminated cleanly
   - Partial results saved to database
   - UI updated to show interrupted state
   - Recovery possible without restart

4. **Glove Mode**
   - Enlarged touch targets (100px minimum)
   - Touch debouncing to prevent accidental taps
   - High contrast mode
   - Optional audio feedback
   - Persistent setting

### Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| E-Stop Response Time | < 200ms | From tap to process kill |
| E-Stop Visibility | Always visible | During any active test |
| E-Stop Size | >= 80px | Touch target size |
| Confirmation Dialog Response | < 100ms | Dialog appearance |
| Glove Mode Touch Target | >= 100px | Minimum interactive element |
| Touch Debounce | 300ms | Minimum between taps |

## Emergency Stop

### UI Component

```tsx
// components/EmergencyStop.tsx

import React from 'react';
import { AlertOctagon, Square } from 'lucide-react';

interface EmergencyStopProps {
  visible: boolean;
  onStop: () => void;
  isActive: boolean;  // Is a test currently running?
}

export function EmergencyStop({ visible, onStop, isActive }: EmergencyStopProps) {
  if (!visible) return null;

  return (
    <button
      data-testid="emergency-stop-button"
      onClick={onStop}
      disabled={!isActive}
      className={`
        fixed bottom-8 right-8
        w-24 h-24
        rounded-full
        flex flex-col items-center justify-center
        text-white font-bold text-sm
        shadow-2xl
        transition-all duration-150
        ${isActive
          ? 'bg-red-600 hover:bg-red-700 active:scale-95 animate-pulse'
          : 'bg-gray-400 cursor-not-allowed'
        }
      `}
      aria-label="Emergency Stop - Immediately halt all tests"
      role="button"
    >
      <Square className="w-8 h-8 mb-1" fill="currentColor" />
      <span>E-STOP</span>
    </button>
  );
}
```

### CSS Animation

```css
/* styles/emergency-stop.css */

@keyframes estop-pulse {
  0%, 100% {
    box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.7);
  }
  50% {
    box-shadow: 0 0 0 15px rgba(220, 38, 38, 0);
  }
}

.emergency-stop-active {
  animation: estop-pulse 1.5s infinite;
}

/* High contrast E-Stop for visibility */
.emergency-stop-button {
  border: 4px solid #fff;
  background: linear-gradient(145deg, #dc2626, #b91c1c);
}

.emergency-stop-button:active {
  background: linear-gradient(145deg, #b91c1c, #991b1b);
  transform: scale(0.95);
}
```

### Backend Stop Handler

```python
# api/emergency_stop.py

import asyncio
import subprocess
from fastapi import APIRouter
import aiohttp

router = APIRouter()

@router.post("/api/v1/emergency-stop")
async def emergency_stop():
    """
    Immediately halt all test activity.
    - Kills all local iperf3 processes
    - Sends stop signal to Agent
    - Updates database with interrupted status
    """
    results = {
        "local_killed": 0,
        "agent_stopped": False,
        "error": None
    }

    # 1. Kill local iperf3 processes immediately
    try:
        proc = await asyncio.create_subprocess_exec(
            "pkill", "-9", "iperf3",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await proc.wait()
        results["local_killed"] = True
    except Exception as e:
        results["error"] = f"Local kill failed: {e}"

    # 2. Send stop to Agent (with very short timeout)
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{AGENT_URL}/api/v1/iperf3/stop-all",
                timeout=aiohttp.ClientTimeout(total=1)
            ) as resp:
                results["agent_stopped"] = resp.status == 200
    except Exception as e:
        # Don't fail if Agent unreachable - local stop already done
        results["agent_stopped"] = False

    # 3. Update any running tests in database
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            UPDATE test_runs
            SET status = 'cancelled',
                completed_at = datetime('now')
            WHERE status = 'running'
        """)
        conn.execute("""
            UPDATE port_results
            SET result = 'skipped',
                failure_reason = 'Emergency stop'
            WHERE result = 'pending'
        """)

    return {
        "success": True,
        "message": "Emergency stop executed",
        "details": results
    }
```

## Confirmation Dialogs

### Dialog Component

```tsx
// components/ConfirmDialog.tsx

import React from 'react';
import { AlertTriangle, X } from 'lucide-react';

interface ConfirmDialogProps {
  isOpen: boolean;
  title: string;
  message: string;
  warningLevel: 'info' | 'warning' | 'danger';
  confirmText: string;
  cancelText?: string;
  onConfirm: () => void;
  onCancel: () => void;
}

const levelStyles = {
  info: {
    icon: 'text-blue-500',
    button: 'bg-blue-600 hover:bg-blue-700',
    border: 'border-blue-500'
  },
  warning: {
    icon: 'text-yellow-500',
    button: 'bg-yellow-600 hover:bg-yellow-700',
    border: 'border-yellow-500'
  },
  danger: {
    icon: 'text-red-500',
    button: 'bg-red-600 hover:bg-red-700',
    border: 'border-red-500'
  }
};

export function ConfirmDialog({
  isOpen,
  title,
  message,
  warningLevel,
  confirmText,
  cancelText = 'Cancel',
  onConfirm,
  onCancel
}: ConfirmDialogProps) {
  if (!isOpen) return null;

  const styles = levelStyles[warningLevel];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
      data-testid="confirm-dialog"
    >
      <div
        className={`
          bg-gray-900 rounded-lg shadow-xl
          w-[500px] max-w-[90vw]
          border-2 ${styles.border}
        `}
      >
        {/* Header */}
        <div className="flex items-center gap-3 p-6 border-b border-gray-700">
          <AlertTriangle className={`w-8 h-8 ${styles.icon}`} />
          <h2
            id="confirm-dialog-title"
            className="text-xl font-bold text-white"
          >
            {title}
          </h2>
          <button
            onClick={onCancel}
            className="ml-auto text-gray-400 hover:text-white"
            aria-label="Close dialog"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6">
          <p className="text-gray-300 text-lg">{message}</p>
        </div>

        {/* Actions */}
        <div className="flex gap-4 p-6 border-t border-gray-700">
          <button
            onClick={onCancel}
            className="
              flex-1 py-4 px-6
              bg-gray-700 hover:bg-gray-600
              text-white font-semibold rounded-lg
              text-lg
              min-h-[60px]
            "
            data-testid="confirm-dialog-cancel"
          >
            {cancelText}
          </button>
          <button
            onClick={onConfirm}
            className={`
              flex-1 py-4 px-6
              ${styles.button}
              text-white font-semibold rounded-lg
              text-lg
              min-h-[60px]
            `}
            data-testid="confirm-dialog-confirm"
          >
            {confirmText}
          </button>
        </div>
      </div>
    </div>
  );
}
```

### Confirmation Requirements

| Action | Warning Level | Message |
|--------|---------------|---------|
| Start Interference Test | danger | "This will inject traffic into the live robot network. Robot operations may be affected. Continue?" |
| Start Load Test (>50%) | warning | "High bandwidth test will generate significant network traffic. Continue?" |
| Purge Test History | danger | "This will permanently delete all test history. This cannot be undone. Continue?" |
| Stop Running Test | warning | "Stop the current test? Partial results will be saved." |

### Usage in Components

```tsx
// pages/InterferenceTest/index.tsx

function InterferenceTestPage() {
  const [showStartConfirm, setShowStartConfirm] = useState(false);

  const handleStartClick = () => {
    setShowStartConfirm(true);
  };

  const handleConfirmStart = () => {
    setShowStartConfirm(false);
    startTest();
  };

  return (
    <>
      {/* ... test UI ... */}

      <button
        onClick={handleStartClick}
        className="btn-primary"
        data-testid="start-interference-test"
      >
        START INTERFERENCE TEST
      </button>

      <ConfirmDialog
        isOpen={showStartConfirm}
        title="Start Interference Test?"
        message="This will inject traffic into the live robot network. Robot operations may be affected. Only proceed if the operator is aware."
        warningLevel="danger"
        confirmText="Start Test"
        cancelText="Cancel"
        onConfirm={handleConfirmStart}
        onCancel={() => setShowStartConfirm(false)}
      />
    </>
  );
}
```

## Glove Mode

### Settings

```typescript
// types/settings.ts

interface GloveModeSettings {
  enabled: boolean;
  touchTargetSize: 'normal' | 'large' | 'xlarge';  // 60px, 80px, 100px
  debounceMs: number;  // 0, 150, 300
  highContrast: boolean;
  audioFeedback: boolean;
}

const GLOVE_MODE_DEFAULTS: GloveModeSettings = {
  enabled: false,
  touchTargetSize: 'large',
  debounceMs: 300,
  highContrast: true,
  audioFeedback: true
};
```

### Glove Mode Provider

```tsx
// contexts/GloveModeContext.tsx

import React, { createContext, useContext, useEffect, useState } from 'react';

interface GloveModeContextType {
  settings: GloveModeSettings;
  updateSettings: (updates: Partial<GloveModeSettings>) => void;
  touchTargetClass: string;
}

const GloveModeContext = createContext<GloveModeContextType | null>(null);

export function GloveModeProvider({ children }: { children: React.ReactNode }) {
  const [settings, setSettings] = useState<GloveModeSettings>(() => {
    const saved = localStorage.getItem('gloveMode');
    return saved ? JSON.parse(saved) : GLOVE_MODE_DEFAULTS;
  });

  useEffect(() => {
    localStorage.setItem('gloveMode', JSON.stringify(settings));

    // Apply high contrast mode
    if (settings.highContrast && settings.enabled) {
      document.body.classList.add('high-contrast');
    } else {
      document.body.classList.remove('high-contrast');
    }
  }, [settings]);

  const touchTargetClass = settings.enabled
    ? `touch-target-${settings.touchTargetSize}`
    : 'touch-target-normal';

  return (
    <GloveModeContext.Provider value={{
      settings,
      updateSettings: (updates) => setSettings(s => ({ ...s, ...updates })),
      touchTargetClass
    }}>
      {children}
    </GloveModeContext.Provider>
  );
}

export const useGloveMode = () => {
  const context = useContext(GloveModeContext);
  if (!context) throw new Error('useGloveMode must be used within GloveModeProvider');
  return context;
};
```

### Glove Mode CSS

```css
/* styles/glove-mode.css */

/* Touch target sizes */
.touch-target-normal {
  --touch-min-size: 60px;
}

.touch-target-large {
  --touch-min-size: 80px;
}

.touch-target-xlarge {
  --touch-min-size: 100px;
}

/* Apply to interactive elements */
button, [role="button"], input, select {
  min-height: var(--touch-min-size, 60px);
  min-width: var(--touch-min-size, 60px);
}

/* High contrast mode */
.high-contrast {
  --bg-primary: #000;
  --bg-secondary: #1a1a1a;
  --text-primary: #fff;
  --text-secondary: #ccc;
  --border-color: #fff;
  --accent-color: #00ff00;
  --error-color: #ff0000;
  --warning-color: #ffff00;
}

.high-contrast button {
  border: 2px solid var(--border-color);
}

.high-contrast .status-online {
  color: var(--accent-color);
}

.high-contrast .status-offline {
  color: var(--error-color);
}

.high-contrast .status-warning {
  color: var(--warning-color);
}

/* Larger text in high contrast */
.high-contrast {
  font-size: 1.1em;
}

.high-contrast h1, .high-contrast h2 {
  font-weight: bold;
}
```

### Touch Debounce Hook

```tsx
// hooks/useDebouncedTouch.ts

import { useCallback, useRef } from 'react';
import { useGloveMode } from '../contexts/GloveModeContext';

export function useDebouncedTouch<T extends (...args: any[]) => void>(
  callback: T,
  overrideDebounce?: number
): T {
  const { settings } = useGloveMode();
  const lastTouchRef = useRef<number>(0);

  const debounceMs = overrideDebounce ?? settings.debounceMs;

  return useCallback((...args: Parameters<T>) => {
    const now = Date.now();
    if (now - lastTouchRef.current < debounceMs) {
      return;  // Ignore rapid taps
    }
    lastTouchRef.current = now;

    // Optional audio feedback
    if (settings.enabled && settings.audioFeedback) {
      playTouchSound();
    }

    callback(...args);
  }, [callback, debounceMs, settings]) as T;
}

function playTouchSound() {
  // Simple click sound using Web Audio API
  const audioContext = new (window.AudioContext || (window as any).webkitAudioContext)();
  const oscillator = audioContext.createOscillator();
  const gainNode = audioContext.createGain();

  oscillator.connect(gainNode);
  gainNode.connect(audioContext.destination);

  oscillator.frequency.value = 800;
  oscillator.type = 'sine';
  gainNode.gain.setValueAtTime(0.1, audioContext.currentTime);
  gainNode.gain.exponentialRampToValueAtTime(0.001, audioContext.currentTime + 0.1);

  oscillator.start(audioContext.currentTime);
  oscillator.stop(audioContext.currentTime + 0.1);
}
```

### Glove Mode Settings UI

```tsx
// components/settings/GloveModeSettings.tsx

import React from 'react';
import { useGloveMode } from '../../contexts/GloveModeContext';
import { Hand } from 'lucide-react';

export function GloveModeSettings() {
  const { settings, updateSettings } = useGloveMode();

  return (
    <div className="space-y-6 p-6 bg-gray-800 rounded-lg">
      <div className="flex items-center gap-3">
        <Hand className="w-6 h-6 text-blue-400" />
        <h3 className="text-lg font-semibold">Glove Mode</h3>
      </div>

      {/* Enable Toggle */}
      <label className="flex items-center gap-4">
        <input
          type="checkbox"
          checked={settings.enabled}
          onChange={(e) => updateSettings({ enabled: e.target.checked })}
          className="w-6 h-6"
        />
        <span>Enable Glove Mode</span>
      </label>

      {settings.enabled && (
        <>
          {/* Touch Target Size */}
          <div>
            <label className="block mb-2">Touch Target Size</label>
            <select
              value={settings.touchTargetSize}
              onChange={(e) => updateSettings({
                touchTargetSize: e.target.value as 'normal' | 'large' | 'xlarge'
              })}
              className="w-full p-3 bg-gray-700 rounded"
            >
              <option value="normal">Normal (60px)</option>
              <option value="large">Large (80px)</option>
              <option value="xlarge">Extra Large (100px)</option>
            </select>
          </div>

          {/* Debounce */}
          <div>
            <label className="block mb-2">Touch Debounce</label>
            <select
              value={settings.debounceMs}
              onChange={(e) => updateSettings({ debounceMs: Number(e.target.value) })}
              className="w-full p-3 bg-gray-700 rounded"
            >
              <option value={0}>Off (0ms)</option>
              <option value={150}>Light (150ms)</option>
              <option value={300}>Heavy (300ms)</option>
            </select>
          </div>

          {/* High Contrast */}
          <label className="flex items-center gap-4">
            <input
              type="checkbox"
              checked={settings.highContrast}
              onChange={(e) => updateSettings({ highContrast: e.target.checked })}
              className="w-6 h-6"
            />
            <span>High Contrast Mode</span>
          </label>

          {/* Audio Feedback */}
          <label className="flex items-center gap-4">
            <input
              type="checkbox"
              checked={settings.audioFeedback}
              onChange={(e) => updateSettings({ audioFeedback: e.target.checked })}
              className="w-6 h-6"
            />
            <span>Audio Feedback on Touch</span>
          </label>
        </>
      )}
    </div>
  );
}
```

## Graceful Test Interruption

### Test State Machine

```typescript
// types/test-state.ts

type TestState =
  | 'idle'
  | 'starting'
  | 'running'
  | 'stopping'
  | 'completed'
  | 'failed'
  | 'cancelled';

interface TestStateTransitions {
  idle: ['starting'];
  starting: ['running', 'failed'];
  running: ['stopping', 'completed', 'failed'];
  stopping: ['cancelled', 'failed'];
  completed: ['idle'];
  failed: ['idle'];
  cancelled: ['idle'];
}

// Valid state transitions
function canTransition(from: TestState, to: TestState): boolean {
  const valid: Record<TestState, TestState[]> = {
    idle: ['starting'],
    starting: ['running', 'failed'],
    running: ['stopping', 'completed', 'failed'],
    stopping: ['cancelled', 'failed'],
    completed: ['idle'],
    failed: ['idle'],
    cancelled: ['idle']
  };
  return valid[from]?.includes(to) ?? false;
}
```

### Graceful Stop Handler

```python
# services/test_manager.py

class TestManager:
    """Manages test lifecycle with graceful interruption."""

    async def stop_test(self, test_id: int, reason: str = "User requested"):
        """Gracefully stop a running test."""

        # 1. Update state to 'stopping'
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "UPDATE test_runs SET status = 'stopping' WHERE id = ?",
                (test_id,)
            )

        # 2. Stop iperf3 processes gracefully (SIGTERM first)
        try:
            subprocess.run(["pkill", "-15", "iperf3"], timeout=2)
            await asyncio.sleep(1)
        except:
            pass

        # 3. Force kill if still running
        subprocess.run(["pkill", "-9", "iperf3"], timeout=1)

        # 4. Collect partial results
        partial_results = await self._collect_partial_results(test_id)

        # 5. Update database
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                UPDATE test_runs
                SET status = 'cancelled',
                    completed_at = datetime('now'),
                    overall_result = 'fail'
                WHERE id = ?
            """, (test_id,))

            # Update pending ports
            conn.execute("""
                UPDATE port_results
                SET result = 'skipped',
                    failure_reason = ?
                WHERE test_run_id = ? AND result = 'pending'
            """, (reason, test_id))

        # 6. Notify Agent to stop
        try:
            async with aiohttp.ClientSession() as session:
                await session.post(
                    f"{AGENT_URL}/api/v1/iperf3/stop-all",
                    timeout=aiohttp.ClientTimeout(total=2)
                )
        except:
            pass  # Best effort

        return {
            "test_id": test_id,
            "status": "cancelled",
            "partial_results": partial_results,
            "reason": reason
        }
```

## File Structure

```
packages/kiosk-ui/
└── src/
    ├── components/
    │   ├── EmergencyStop.tsx
    │   ├── ConfirmDialog.tsx
    │   └── settings/
    │       └── GloveModeSettings.tsx
    ├── contexts/
    │   └── GloveModeContext.tsx
    ├── hooks/
    │   └── useDebouncedTouch.ts
    └── styles/
        ├── emergency-stop.css
        └── glove-mode.css

packages/kiosk-backend/
└── src/
    ├── api/
    │   └── emergency_stop.py
    └── services/
        └── test_manager.py
```

## Acceptance Criteria

### Must Have
- [ ] Emergency stop button visible during all tests
- [ ] E-stop kills all iperf3 within 200ms
- [ ] Confirmation dialog for Interference Test start
- [ ] Partial results saved on interruption
- [ ] Glove mode with 100px touch targets

### Should Have
- [ ] Confirmation for high-bandwidth Load Test
- [ ] Touch debouncing in glove mode
- [ ] High contrast mode
- [ ] Audio feedback option

### Could Have
- [ ] Physical E-stop button integration (GPIO)
- [ ] Vibration feedback
- [ ] Voice confirmation

## Estimated Effort

- Emergency stop component: 2 hours
- Backend stop handler: 1.5 hours
- Confirmation dialogs: 2 hours
- Glove mode context/CSS: 2 hours
- Settings UI: 1 hour
- Testing: 1.5 hours

**Total: ~10 hours**
