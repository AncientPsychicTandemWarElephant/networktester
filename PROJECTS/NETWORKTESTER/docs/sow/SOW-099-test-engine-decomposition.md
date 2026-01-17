# SOW-099: useTestEngine Hook Decomposition

## Overview
Decompose the monolithic 1,389-line useTestEngine hook into focused, single-responsibility hooks for improved maintainability, testability, and performance.

## Problem Statement
The `useTestEngine` hook at `packages/kiosk-ui/src/components/TestPage/hooks/useTestEngine.ts` is a mega-hook that violates single responsibility principle:

- **1,389 lines** of code
- **55 state management calls** (useState, useCallback, useEffect, useRef)
- **14 state variables** + **13 refs** for timer management
- **6 distinct logical concerns** mixed together

## Current Structure Analysis

| Section | Lines | Concern | Dependencies |
|---------|-------|---------|--------------|
| System Health | 425-472 | Backend health, auto-recovery | Session state |
| Preflight Checks | 216-330 | System readiness validation | Config |
| Load Test Execution | 965-1131 | Event orchestration | Session, Metrics |
| Production Test | 1139-1171 | Channel testing | Session, Metrics |
| Metrics Polling | 494-884 | State tracking, polling | Session |
| System Reset | 1295-1354 | Recovery mechanism | Config |

## Proposed Decomposition

### Hook 1: useSystemHealth
```typescript
// src/components/TestPage/hooks/useSystemHealth.ts (~100 lines)
interface UseSystemHealthOptions {
  sessionId: string | null;
  onBackendDied: () => void;
}

interface UseSystemHealthReturn {
  isHealthy: boolean;
  healthCheckFailed: boolean;
  lastHealthCheck: Date | null;
  checkHealth: () => Promise<boolean>;
}

export function useSystemHealth(options: UseSystemHealthOptions): UseSystemHealthReturn {
  // Health polling logic (lines 425-472)
  // Auto-recovery detection (lines 439-440)
  // Backend died state management
}
```

### Hook 2: usePreflightChecks
```typescript
// src/components/TestPage/hooks/usePreflightChecks.ts (~150 lines)
interface UsePreflightChecksOptions {
  config: TestConfig;
  onReady: () => void;
  onFailed: (reason: string) => void;
}

interface SystemChecks {
  backend: 'pending' | 'checking' | 'ready' | 'failed';
  adapters: 'pending' | 'checking' | 'ready' | 'failed';
  interfaces: 'pending' | 'checking' | 'ready' | 'failed';
  agent: 'pending' | 'checking' | 'ready' | 'failed';
}

interface UsePreflightChecksReturn {
  systemChecks: SystemChecks;
  isCheckingSystem: boolean;
  systemReady: boolean;
  runChecks: () => Promise<boolean>;
  abort: () => void;
}

export function usePreflightChecks(options: UsePreflightChecksOptions): UsePreflightChecksReturn {
  // Preflight logic (lines 216-330)
  // Parallel check execution (SOW-096)
}
```

### Hook 3: useMetricsPoller
```typescript
// src/components/TestPage/hooks/useMetricsPoller.ts (~200 lines)
interface UseMetricsPollerOptions {
  sessionId: string | null;
  enabled: boolean;
  interval: number;
  onMetrics: (metrics: ChannelMetrics) => void;
  onError: (error: Error) => void;
}

interface UseMetricsPollerReturn {
  isPolling: boolean;
  pollCount: number;
  lastPollTime: Date | null;
  startPolling: () => void;
  stopPolling: () => void;
}

export function useMetricsPoller(options: UseMetricsPollerOptions): UseMetricsPollerReturn {
  // Metrics polling logic (lines 494-884)
  // Adaptive timing (SOW-097)
}
```

### Hook 4: useLoadTestController
```typescript
// src/components/TestPage/hooks/useLoadTestController.ts (~200 lines)
interface UseLoadTestControllerOptions {
  sessionId: string | null;
  events: TimelineEvent[];
  channels: ChannelConfig[];
  onEventStart: (event: TimelineEvent) => void;
  onEventComplete: (event: TimelineEvent) => void;
  onTestComplete: (results: TestResults) => void;
}

interface UseLoadTestControllerReturn {
  currentEventIndex: number;
  currentEventConfigs: EventConfig[];
  elapsed: number;
  isRunning: boolean;
  startTest: () => Promise<void>;
  stopTest: () => Promise<void>;
}

export function useLoadTestController(options: UseLoadTestControllerOptions): UseLoadTestControllerReturn {
  // Load test orchestration (lines 965-1131)
  // Event sequencing
  // Segment management
}
```

### Hook 5: useProductionTestRunner
```typescript
// src/components/TestPage/hooks/useProductionTestRunner.ts (~80 lines)
interface UseProductionTestRunnerOptions {
  sessionId: string | null;
  channels: ChannelConfig[];
  onChannelStart: (channel: string) => void;
  onChannelComplete: (channel: string, result: ChannelResult) => void;
  onTestComplete: (results: TestResults) => void;
}

interface UseProductionTestRunnerReturn {
  currentChannel: string | null;
  channelResults: Record<string, ChannelResult>;
  isRunning: boolean;
  startTest: () => Promise<void>;
  stopTest: () => Promise<void>;
}

export function useProductionTestRunner(options: UseProductionTestRunnerOptions): UseProductionTestRunnerReturn {
  // Production test logic (lines 1139-1171)
  // Sequential channel testing
}
```

### Hook 6: useTestRecovery
```typescript
// src/components/TestPage/hooks/useTestRecovery.ts (~80 lines)
interface UseTestRecoveryOptions {
  onReset: () => void;
  onAutoRestart: () => void;
}

interface UseTestRecoveryReturn {
  isResetting: boolean;
  resetResult: ResetResult | null;
  autoRestartCountdown: number | null;
  triggerReset: () => Promise<void>;
  cancelAutoRestart: () => void;
}

export function useTestRecovery(options: UseTestRecoveryOptions): UseTestRecoveryReturn {
  // Reset logic (lines 1295-1354)
  // Auto-restart countdown
}
```

## Composition Pattern

Create a facade hook that composes all sub-hooks:

```typescript
// src/components/TestPage/hooks/useTestEngine.ts (~150 lines - composition only)
export function useTestEngine(config: TestEngineConfig): TestEngineReturn {
  // Session state (shared across hooks)
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [testState, setTestState] = useState<TestState>('idle');

  // Compose sub-hooks
  const health = useSystemHealth({ sessionId, onBackendDied: handleBackendDied });
  const preflight = usePreflightChecks({ config, onReady: handleReady });
  const metrics = useMetricsPoller({ sessionId, enabled: testState === 'running', ... });
  const loadTest = useLoadTestController({ sessionId, ... });
  const productionTest = useProductionTestRunner({ sessionId, ... });
  const recovery = useTestRecovery({ onReset: handleReset });

  // Orchestration logic
  const startTest = useCallback(async () => {
    if (config.testType === 'load') {
      await loadTest.startTest();
    } else {
      await productionTest.startTest();
    }
  }, [config.testType, loadTest, productionTest]);

  // Return unified interface (backwards compatible)
  return {
    testState,
    elapsed: config.testType === 'load' ? loadTest.elapsed : productionTest.elapsed,
    channelMetrics: metrics.currentMetrics,
    systemChecks: preflight.systemChecks,
    isCheckingSystem: preflight.isCheckingSystem,
    // ... rest of public API
  };
}
```

## Migration Strategy

### Phase 1: Extract with Facades (Non-Breaking)
1. Create new hook files
2. Move logic to new hooks
3. useTestEngine imports and composes sub-hooks
4. Public API unchanged

### Phase 2: Optimize Composition
1. Add memoization to prevent unnecessary rerenders
2. Implement proper hook dependency management
3. Add unit tests for each sub-hook

### Phase 3: Direct Usage (Optional)
1. Update components to use specific hooks directly where beneficial
2. Keep useTestEngine for backwards compatibility

## Files to Create
| File | Lines (Est.) | Purpose |
|------|-------------|---------|
| `hooks/useSystemHealth.ts` | ~100 | Health monitoring |
| `hooks/usePreflightChecks.ts` | ~150 | System validation |
| `hooks/useMetricsPoller.ts` | ~200 | Metrics polling |
| `hooks/useLoadTestController.ts` | ~200 | Load test orchestration |
| `hooks/useProductionTestRunner.ts` | ~80 | Production test |
| `hooks/useTestRecovery.ts` | ~80 | Reset/recovery |
| `hooks/useTestEngine.ts` | ~150 | Composition facade |

**Total: ~960 lines** (down from 1,389 - 31% reduction)

## Acceptance Criteria
- [ ] 6 sub-hooks created with single responsibilities
- [ ] useTestEngine refactored as composition facade
- [ ] Public API unchanged (backwards compatible)
- [ ] Each sub-hook independently testable
- [ ] No circular dependencies between hooks
- [ ] Type safety maintained throughout
- [ ] Performance unchanged or improved

## Severity
**HIGH** - Maintainability and testability
