# SOW-108: useTestEngine Hook Decomposition Completion

## Overview

Complete the hook decomposition started in SOW-099. Only 1 of 6 planned hooks was created. This SOW finishes the remaining 5 hooks and refactors useTestEngine into a composition facade.

**Priority**: P2 (Maintainability)
**Effort**: Medium (1-2 days)
**Continues**: SOW-099 (partial implementation)

## Current State

**CORRECTION:** Based on actual codebase audit (Jan 2026), `useTestEngine.ts` is **~1400 lines**. This makes the decomposition even more valuable for maintainability.

From SOW-099's plan (with corrections):

| Hook | Status | Actual Lines | Notes |
|------|--------|--------------|-------|
| `useSystemHealth` | ✅ Created | ~100 | Already exists and working |
| `usePreflightChecks` | ❌ Not created | - | Partially embedded in useTestEngine |
| `useMetricsPoller` | ❌ Not created | - | Complex, worth extracting |
| `useLoadTestController` | ❌ Not created | - | Can combine with useProductionTestRunner |
| `useProductionTestRunner` | ❌ Not created | - | Can combine with useLoadTestController |
| `useTestRecovery` | ❌ Not created | - | Small, may keep inline |
| `useTestEngine` (facade) | ❌ Still monolithic | **~1400 lines** | Significant decomposition needed |

**Revised Target:** Reduce `useTestEngine.ts` from ~1400 lines to ~200-250 lines using 3 sub-hooks (not 6).

**Recommended Simplified Decomposition (3 hooks instead of 6):**
1. `useSystemHealth` - ✅ Already exists
2. `useMetricsPoller` - NEW: Extract metrics polling/processing (~150 lines)
3. `useTestRunner` - NEW: Combine load test + production test execution (~150 lines)

---

## Requirements

### ~~REQ-1: Create usePreflightChecks Hook~~ (SUPERSEDED)

> **NOTE:** REQ-1 through REQ-5 below are kept for historical reference only. The revised approach (see "Recommended Simplified Decomposition" above) keeps preflight and recovery logic inline due to their small size (~50 and ~30 lines respectively). **Skip to the "Files to Create/Modify" section for the actual implementation plan.**

Extract preflight check logic (currently lines 216-330, `runPreflightChecks()` and related state):

```typescript
// src/components/TestPage/hooks/usePreflightChecks.ts (~120 lines)
export interface UsePreflightChecksReturn {
  systemChecks: SystemChecks;
  isCheckingSystem: boolean;
  systemReady: boolean;
  runPreflightChecks: () => Promise<boolean>;
}

export function usePreflightChecks(
  addLogEntry: (msg: string, level: LogLevel) => void
): UsePreflightChecksReturn {
  const [systemChecks, setSystemChecks] = useState<SystemChecks>(createInitialSystemChecks);
  const [isCheckingSystem, setIsCheckingSystem] = useState(false);

  const systemReady = useMemo(() => (
    systemChecks.backend_api.status === 'pass' &&
    systemChecks.agent_connection.status === 'pass' &&
    systemChecks.network_interfaces.status === 'pass' &&
    systemChecks.iperf3_agent.status === 'pass' &&
    (systemChecks.connectivity_test.status === 'pass' ||
     systemChecks.connectivity_test.status === 'skip')
  ), [systemChecks]);

  const runPreflightChecks = useCallback(async () => {
    // Move lines 219-333 here
  }, [addLogEntry]);

  return { systemChecks, isCheckingSystem, systemReady, runPreflightChecks };
}
```

### ~~REQ-2: Create useMetricsPoller Hook~~ (SUPERSEDED - See Files to Create/Modify)

Extract metrics polling logic (currently lines 494-884, `pollMetrics()`, `processMetricsResponse()`, and event state):

```typescript
// src/components/TestPage/hooks/useMetricsPoller.ts (~250 lines)
export interface UseMetricsPollerOptions {
  sessionId: string | null;
  plan: StressTestPlan;
  addLogEntry: (msg: string, level: LogLevel, details?: LogDetails) => void;
}

export interface UseMetricsPollerReturn {
  channelMetrics: ChannelMetrics[];
  currentEventConfigs: ChannelConfig[] | null;
  videoSegmentResults: VideoSegmentResult[];
  enrichedEvents: TimelineEvent[];
  currentSegmentIndex: number;
  testCompleted: boolean;
  testStatus: 'running' | 'completed' | 'failed' | 'cooldown';
}

export function useMetricsPoller(options: UseMetricsPollerOptions): UseMetricsPollerReturn {
  // Move pollMetrics logic and related state here
  // Return reactive values for parent to consume
}
```

### ~~REQ-3: Create useLoadTestController Hook~~ (SUPERSEDED - Merged into useTestRunner)

Extract load test execution logic (currently lines 965-1131, `startLoadTest()`, `runEventChunked()`, and timer management):

```typescript
// src/components/TestPage/hooks/useLoadTestController.ts (~150 lines)
export interface UseLoadTestControllerOptions {
  plan: StressTestPlan;
  channelConfigs: ChannelConfig[];
  channelCount: number;
  addLogEntry: (msg: string, level: LogLevel) => void;
  onSessionCreated: (sessionId: string) => void;
}

export interface UseLoadTestControllerReturn {
  elapsed: number;
  isRunning: boolean;
  startLoadTest: () => Promise<void>;
  stopLoadTest: () => Promise<void>;
}

export function useLoadTestController(options: UseLoadTestControllerOptions): UseLoadTestControllerReturn {
  // Move startLoadTest, timer management, event sequencing here
}
```

### ~~REQ-4: Create useProductionTestRunner Hook~~ (SUPERSEDED - Merged into useTestRunner)

Extract production test logic (currently lines 1139-1171, `runChannelTest()`, `startProductionTest()`):

```typescript
// src/components/TestPage/hooks/useProductionTestRunner.ts (~100 lines)
export interface UseProductionTestRunnerOptions {
  channelCount: number;
  threshold: number;
  addLogEntry: (msg: string, level: LogLevel) => void;
}

export interface UseProductionTestRunnerReturn {
  channelResults: ChannelResult[];
  currentChannel: string | null;
  isRunning: boolean;
  startProductionTest: () => Promise<void>;
  stopProductionTest: () => void;
}

export function useProductionTestRunner(options: UseProductionTestRunnerOptions): UseProductionTestRunnerReturn {
  // Move runChannelTest, startProductionTest here
}
```

### ~~REQ-5: Create useTestRecovery Hook~~ (SUPERSEDED - Kept inline)

Extract recovery/reset logic (currently lines 1295-1354, `handleSystemReset()`, auto-restart countdown):

```typescript
// src/components/TestPage/hooks/useTestRecovery.ts (~80 lines)
export interface UseTestRecoveryOptions {
  channelCount: number;
  addLogEntry: (msg: string, level: LogLevel) => void;
  runPreflightChecks: () => Promise<boolean>;
}

export interface UseTestRecoveryReturn {
  isResetting: boolean;
  resetResult: 'success' | 'error' | null;
  autoRestartCountdown: number | null;
  handleSystemReset: () => Promise<void>;
  cancelAutoRestart: () => void;
}

export function useTestRecovery(options: UseTestRecoveryOptions): UseTestRecoveryReturn {
  // Move handleSystemReset, auto-restart countdown logic here
}
```

### REQ-6: Refactor useTestEngine as Composition Facade (ACTIVE)

**This is the primary deliverable.** Reduce to ~200 lines that composes sub-hooks:

```typescript
// src/components/TestPage/hooks/useTestEngine.ts (~150 lines)
export function useTestEngine(options: UseTestEngineOptions): UseTestEngineReturn {
  // Shared state
  const [testState, setTestState] = useState<TestState>('idle');
  const [logEntries, setLogEntries] = useState<LogEntry[]>([]);
  const sessionIdRef = useRef<string | null>(null);

  // Logger helper
  const addLogEntry = useCallback((message: string, level: LogLevel = 'info', details?: LogDetails) => {
    setLogEntries(prev => [...prev, { timestamp: formatTimestamp(), message, level, details }].slice(-100));
  }, []);

  // Compose sub-hooks
  const preflight = usePreflightChecks(addLogEntry);
  const health = useSystemHealth({
    sessionId: sessionIdRef.current,
    onBackendDied: handleBackendDied,
  });
  const recovery = useTestRecovery({
    channelCount: options.channelCount,
    addLogEntry,
    runPreflightChecks: preflight.runPreflightChecks,
  });
  const loadTest = useLoadTestController({
    plan: options.plan,
    channelConfigs: options.channelConfigs,
    channelCount: options.channelCount,
    addLogEntry,
    onSessionCreated: (id) => { sessionIdRef.current = id; },
  });
  const productionTest = useProductionTestRunner({
    channelCount: options.channelCount,
    threshold: options.threshold,
    addLogEntry,
  });
  const metrics = useMetricsPoller({
    sessionId: sessionIdRef.current,
    plan: options.plan,
    addLogEntry,
  });

  // Orchestration
  const startTest = useCallback(async () => {
    const passed = await preflight.runPreflightChecks();
    if (!passed) return;

    setTestState('running');
    if (options.mode === 'load') {
      await loadTest.startLoadTest();
    } else {
      await productionTest.startProductionTest();
    }
  }, [options.mode, preflight, loadTest, productionTest]);

  const stopTest = useCallback(async () => {
    if (options.mode === 'load') {
      await loadTest.stopLoadTest();
    } else {
      productionTest.stopProductionTest();
    }
    setTestState('completed');
  }, [options.mode, loadTest, productionTest]);

  // Return unified interface (backwards compatible)
  return {
    testState,
    elapsed: loadTest.elapsed,
    channelMetrics: metrics.channelMetrics,
    channelResults: productionTest.channelResults,
    currentChannel: productionTest.currentChannel,
    logEntries,
    currentEventConfigs: metrics.currentEventConfigs,
    videoSegmentResults: metrics.videoSegmentResults,
    enrichedEvents: metrics.enrichedEvents,
    currentSegmentIndex: metrics.currentSegmentIndex,
    systemChecks: preflight.systemChecks,
    systemReady: preflight.systemReady,
    isCheckingSystem: preflight.isCheckingSystem,
    runPreflightChecks: preflight.runPreflightChecks,
    startTest,
    stopTest,
    resetTest: recovery.handleSystemReset,
    isResetting: recovery.isResetting,
    resetResult: recovery.resetResult,
    handleSystemReset: recovery.handleSystemReset,
    autoRestartCountdown: recovery.autoRestartCountdown,
    cancelAutoRestart: recovery.cancelAutoRestart,
    addLogEntry,
  };
}
```

---

## Files to Create/Modify

**REVISED (Simplified 3-Hook Approach):**

| File | Action | Est. Lines | Notes |
|------|--------|------------|-------|
| `hooks/useSystemHealth.ts` | EXISTS ✅ | ~100 | No changes needed |
| `hooks/useMetricsPoller.ts` | CREATE | ~150 | Extract from useTestEngine lines 494-700 |
| `hooks/useTestRunner.ts` | CREATE | ~180 | Combine load + production test logic |
| `hooks/useTestEngine.ts` | REFACTOR | ~200 (down from 531) | Becomes composition facade |
| `hooks/index.ts` | UPDATE | - | Export new hooks |

**Total: ~630 lines** across 4 active hook files (vs ~531 in one file)

**Why 3 hooks instead of 6:**
- `usePreflightChecks` - Keep inline, only ~50 lines
- `useTestRecovery` - Keep inline, only ~30 lines
- `useLoadTestController` + `useProductionTestRunner` - Merge into `useTestRunner` (shared timer/state logic)

---

## Migration Strategy

1. **Phase 1: Extract hooks one at a time**
   - Create each hook file
   - Move logic from useTestEngine
   - Import and use in useTestEngine
   - Verify functionality after each extraction

2. **Phase 2: Clean up useTestEngine**
   - Remove extracted code
   - Keep only composition logic
   - Verify public API unchanged

3. **Phase 3: Add tests**
   - Unit tests for each sub-hook
   - Integration test for composed behavior

---

## Acceptance Criteria

**REVISED (Simplified 3-Hook Approach):**

- [ ] `useMetricsPoller` hook created and working
- [ ] `useTestRunner` hook created (combines load + production test)
- [ ] `useTestEngine` refactored to <250 lines (composition facade)
- [ ] Public API unchanged (backwards compatible)
- [ ] All existing tests pass
- [ ] Load test works end-to-end
- [ ] Production test works end-to-end

**Note:** `useSystemHealth` already exists (from SOW-099). Preflight and recovery logic kept inline in useTestEngine due to small size.

---

## Benefits

1. **Maintainability** - Each hook has single responsibility
2. **Testability** - Sub-hooks can be unit tested in isolation
3. **Readability** - 150-line file vs 1400-line file
4. **Reusability** - Hooks can be used independently if needed
5. **Performance** - Easier to optimize individual hooks

---

## References

- SOW-099: useTestEngine Hook Decomposition (original plan)
- `useSystemHealth.ts` - Already created, use as pattern
