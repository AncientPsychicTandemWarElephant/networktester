# SOW-097: Config Debouncing and Adaptive Poll Timing

## Overview
Add debouncing for config auto-save operations and implement adaptive polling with jitter to prevent thundering herd issues.

## Problem 1: Unbounced Config Auto-Save

### Location
`packages/kiosk-ui/src/pages/LoadTest/index.tsx:131-165`

### Issue
Profile auto-save triggers on EVERY state change without debouncing:
```typescript
useEffect(() => {
  if (isLoadingProfileRef.current) return;
  if (currentProfile) {
    updateProfile(currentProfile.id, {
      channels,
      settings: { ... },
    });
  }
}, [channelConfigs, plan.duration, plan.events, currentProfile, updateProfile]);
```

**Impact:** User adjusts 4 channels + 1 event = 5 API calls instead of 1.

### Fix
Implement debounced auto-save:

```typescript
import { useDeferredValue, useRef, useEffect } from 'react';

// Option 1: useDeferredValue (React 18+)
const deferredConfigs = useDeferredValue(channelConfigs);
const deferredEvents = useDeferredValue(plan.events);

useEffect(() => {
  if (isLoadingProfileRef.current) return;
  if (currentProfile) {
    updateProfile(currentProfile.id, { ... });
  }
}, [deferredConfigs, plan.duration, deferredEvents, currentProfile, updateProfile]);

// Option 2: Custom debounce hook
const useDebouncedEffect = (effect: () => void, deps: any[], delay: number) => {
  const timeoutRef = useRef<ReturnType<typeof setTimeout>>();

  useEffect(() => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }
    timeoutRef.current = setTimeout(effect, delay);

    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, deps);
};

// Usage
useDebouncedEffect(() => {
  if (isLoadingProfileRef.current) return;
  if (currentProfile) {
    updateProfile(currentProfile.id, { ... });
  }
}, [channelConfigs, plan.duration, plan.events, currentProfile], 500);
```

## Problem 2: Fixed Poll Timing

### Location
`packages/kiosk-ui/src/components/TestPage/hooks/useTestEngine.ts`

### Issues
1. **Line 1127:** Fixed 1000ms metrics poll interval
2. **Line 453:** Fixed 2000ms health check interval
3. **Lines 10-15:** Hardcoded CHECK_INTERVALS
4. No jitter = synchronized requests from multiple clients
5. No adaptive backoff when backend is slow

### Fix: Add Jitter
```typescript
const addJitter = (baseInterval: number, jitterPercent: number = 0.1): number => {
  const jitter = baseInterval * jitterPercent * (Math.random() * 2 - 1);
  return Math.max(baseInterval * 0.5, baseInterval + jitter);
};

// Usage
const POLL_INTERVAL = 1000;
pollRef.current = window.setInterval(() => {
  pollMetrics();
}, addJitter(POLL_INTERVAL, 0.2)); // 800-1200ms range
```

### Fix: Adaptive Backoff
```typescript
interface PollConfig {
  baseInterval: number;
  currentInterval: number;
  maxInterval: number;
  backoffMultiplier: number;
  successCount: number;
}

const usePollWithBackoff = (pollFn: () => Promise<void>, config: PollConfig) => {
  const configRef = useRef(config);
  const intervalRef = useRef<ReturnType<typeof setInterval>>();

  const poll = async () => {
    try {
      await pollFn();
      // Success: gradually reduce interval back to base
      configRef.current.successCount++;
      if (configRef.current.successCount >= 3) {
        configRef.current.currentInterval = Math.max(
          configRef.current.baseInterval,
          configRef.current.currentInterval / configRef.current.backoffMultiplier
        );
        configRef.current.successCount = 0;
        reschedule();
      }
    } catch (error) {
      // Failure: increase interval with backoff
      configRef.current.successCount = 0;
      configRef.current.currentInterval = Math.min(
        configRef.current.maxInterval,
        configRef.current.currentInterval * configRef.current.backoffMultiplier
      );
      reschedule();
    }
  };

  const reschedule = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
    }
    intervalRef.current = setInterval(
      poll,
      addJitter(configRef.current.currentInterval)
    );
  };

  // ... start/stop methods
};
```

## Requirements

### R1: Create useDebouncedEffect Hook
Create reusable debounce hook in `src/hooks/useDebouncedEffect.ts`.

### R2: Apply Debouncing to Auto-Save
Update LoadTest/index.tsx to use 500ms debounce on profile saves.

### R3: Create Adaptive Polling Utilities
Create `src/utils/polling.ts` with:
- `addJitter(baseInterval, jitterPercent)`
- `createAdaptivePoller(config)`

### R4: Update Metrics Polling
Apply jitter to metrics polling in useTestEngine.

### R5: Update Health Check Polling
Apply jitter and backoff to health checks.

### R6: Update Preflight Check Intervals
Apply jitter to CHECK_INTERVALS delays.

## Configuration Constants
```typescript
// src/constants/polling.ts
export const POLL_CONFIG = {
  metrics: {
    baseInterval: 1000,
    maxInterval: 5000,
    jitterPercent: 0.2,
    backoffMultiplier: 1.5,
  },
  healthCheck: {
    baseInterval: 2000,
    maxInterval: 10000,
    jitterPercent: 0.15,
    backoffMultiplier: 2,
  },
  preflight: {
    backend: { base: 2000, jitter: 0.1 },
    agent: { base: 2000, jitter: 0.1 },
    adapters: { base: 3000, jitter: 0.1 },
    interfaces: { base: 5000, jitter: 0.1 },
  },
};

export const DEBOUNCE_CONFIG = {
  profileSave: 500,
  configChange: 300,
};
```

## Files to Modify
| File | Changes |
|------|---------|
| `src/hooks/useDebouncedEffect.ts` | Create debounce hook |
| `src/utils/polling.ts` | Create polling utilities |
| `src/constants/polling.ts` | Centralize timing config |
| `src/pages/LoadTest/index.tsx` | Apply debounced auto-save |
| `src/components/TestPage/hooks/useTestEngine.ts` | Apply adaptive polling |

## Acceptance Criteria
- [ ] useDebouncedEffect hook created and tested
- [ ] Profile auto-save debounced (500ms)
- [ ] Metrics polling has ±20% jitter
- [ ] Health check polling has adaptive backoff
- [ ] Preflight checks have jitter
- [ ] No thundering herd on multi-client setups
- [ ] API call count reduced by 60%+ during config editing

## Severity
**MEDIUM** - Performance and API load optimization
