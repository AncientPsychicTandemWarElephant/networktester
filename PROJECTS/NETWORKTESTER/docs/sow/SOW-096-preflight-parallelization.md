# SOW-096: Preflight Check Parallelization

## Overview
Optimize the preflight check sequence in useTestEngine to run independent checks in parallel, reducing startup time from 90 seconds to under 30 seconds.

## Problem Statement
The preflight checks in `packages/kiosk-ui/src/components/TestPage/hooks/useTestEngine.ts:216-330` execute sequentially:

1. Backend check: await (2000ms per attempt × retries)
2. Interface configuration: await (up to 15000ms)
3. Adapter check: await (3000ms per attempt)
4. Agent check: await (2000ms per attempt)

Total timeout is 90 seconds, but 70+ seconds are wasted due to sequential execution.

## Current Implementation
```typescript
// Sequential execution - lines 211-285
while (!abortRef.current) {
  const backendOk = await checkBackend();  // WAIT
  if (backendOk) break;
  await new Promise(r => setTimeout(r, CHECK_INTERVALS.backend));
}

const configured = await configureInterfaces();  // WAIT

while (!abortRef.current && attempts < maxAttempts) {
  const adapterResult = await checkAdapters();  // WAIT
  const agentReady = await checkAgent();  // WAIT
}
```

## Requirements

### R1: Identify Independent Checks
Categorize checks by dependencies:

| Check | Depends On | Can Parallel With |
|-------|------------|-------------------|
| Backend health | Nothing | Adapter detection |
| Interface config | Backend | - |
| Adapter detection | Nothing | Backend health |
| Agent health | Backend | Adapter detection |

### R2: Parallel Phase 1 - Initial Checks
Run backend and adapter checks in parallel:

```typescript
const runPhase1 = async (): Promise<Phase1Result> => {
  const [backendResult, adapterResult] = await Promise.all([
    checkBackendWithRetry(),
    checkAdaptersWithRetry(),
  ]);

  return {
    backendReady: backendResult.ready,
    adaptersReady: adapterResult.ready,
    adapters: adapterResult.adapters,
  };
};
```

### R3: Parallel Phase 2 - Dependent Checks
After backend is ready, run interface config and agent check in parallel:

```typescript
const runPhase2 = async (): Promise<Phase2Result> => {
  // Interface config and agent check can run in parallel
  // Both depend on backend but not on each other
  const [configResult, agentResult] = await Promise.all([
    configureInterfaces(),
    checkAgentWithRetry(),
  ]);

  return {
    interfacesConfigured: configResult.success,
    agentReady: agentResult.ready,
  };
};
```

### R4: Implement Race-Based Early Exit
Use Promise.race for faster failure detection:

```typescript
const checkWithTimeout = async <T>(
  check: () => Promise<T>,
  timeoutMs: number,
  errorMsg: string
): Promise<T> => {
  return Promise.race([
    check(),
    new Promise<never>((_, reject) =>
      setTimeout(() => reject(new Error(errorMsg)), timeoutMs)
    ),
  ]);
};
```

### R5: Add Progress Reporting
Report granular progress during parallel checks:

```typescript
interface PreflightProgress {
  phase: 'initial' | 'configuration' | 'validation';
  checks: {
    backend: 'pending' | 'checking' | 'ready' | 'failed';
    adapters: 'pending' | 'checking' | 'ready' | 'failed';
    interfaces: 'pending' | 'checking' | 'ready' | 'failed';
    agent: 'pending' | 'checking' | 'ready' | 'failed';
  };
  message: string;
}

const updateProgress = (progress: PreflightProgress) => {
  setSystemChecks(progress.checks);
  // Optional: Emit to UI for detailed status display
};
```

### R6: Refactored Preflight Flow
```typescript
const runPreflightChecks = async (): Promise<boolean> => {
  // Phase 1: Backend + Adapters (parallel)
  updateProgress({ phase: 'initial', ... });
  const phase1 = await runPhase1();

  if (!phase1.backendReady) {
    return false; // Can't continue without backend
  }

  // Phase 2: Interfaces + Agent (parallel, requires backend)
  updateProgress({ phase: 'configuration', ... });
  const phase2 = await runPhase2();

  // Phase 3: Final validation
  updateProgress({ phase: 'validation', ... });
  const allReady = phase1.adaptersReady &&
                   phase2.interfacesConfigured &&
                   phase2.agentReady;

  return allReady;
};
```

## Time Savings Analysis

| Check | Current (Sequential) | Optimized (Parallel) |
|-------|---------------------|----------------------|
| Phase 1 | 2000 + 3000 = 5000ms | max(2000, 3000) = 3000ms |
| Phase 2 | 15000 + 2000 = 17000ms | max(15000, 2000) = 15000ms |
| **Total** | **22000ms** | **18000ms** |

With retries (worst case):
| Scenario | Current | Optimized |
|----------|---------|-----------|
| All pass first try | 22s | 18s |
| 2 retries each | 66s | 36s |
| Max retries | 90s | 54s |

## Files to Modify
| File | Changes |
|------|---------|
| `src/components/TestPage/hooks/useTestEngine.ts` | Refactor preflight checks |
| `src/components/TestPage/hooks/usePreflightChecks.ts` | Extract to dedicated hook (optional) |

## Acceptance Criteria
- [ ] Phase 1 checks run in parallel (backend + adapters)
- [ ] Phase 2 checks run in parallel (interfaces + agent)
- [ ] Early exit on critical failures
- [ ] Progress reporting updated for parallel execution
- [ ] Total preflight time reduced by 30%+
- [ ] No functional regressions

## Severity
**HIGH** - Startup time optimization
