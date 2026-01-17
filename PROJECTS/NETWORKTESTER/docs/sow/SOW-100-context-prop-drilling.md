# SOW-100: TestPage Context for Prop Drilling Elimination

## Overview
Replace prop drilling in TestPageLayout (37 props passed through multiple levels) with React Context for shared state.

## Problem Statement
The `TestPageLayout` component at `packages/kiosk-ui/src/components/TestPage/TestPageLayout.tsx` receives 37 props, with ~91% forwarded to child components unchanged:

```
LoadTest (page)
  ├─ 35 props → TestPageLayout
  │   ├─ 7 props → DiagramPanel
  │   ├─ 4 props → ChannelStatusTable
  │   ├─ 15 props → TimelinePanel
  │   ├─ 10 props → ThroughputPlot
  │   └─ 2 props → LiveLog
```

This creates:
- Verbose component signatures
- Difficult refactoring
- Unnecessary re-renders when unrelated props change
- Poor code readability

## Current Props (37 Total)

### Config & Profile (8 props)
```typescript
config, profile, onProfileChange, profiles,
onCreateProfile, onSelectPreset, onAutoDetect, isAutoDetecting
```

### Test State (12 props)
```typescript
testState, elapsed, channelMetrics, channelResults,
currentChannel, logEntries, currentEventConfigs,
videoSegmentResults, currentSegmentIndex, threshold
```

### Actions (7 props)
```typescript
onStartTest, onStopTest, onNewTest, onViewResults,
onEditPlan, onSystemReset, isResetting
```

### Channel Config (4 props)
```typescript
channelConfigs, channelCount, onChannelCountChange, plan
```

### System Status (6 props)
```typescript
isAgentConnected, systemReady, isCheckingSystem,
resetResult, systemChecks
```

## Proposed Context Structure

### Context 1: TestConfigContext
Static configuration that rarely changes:

```typescript
// src/contexts/TestConfigContext.tsx
interface TestConfigContextValue {
  config: TestConfig;
  profile: Profile | null;
  profiles: Profile[];
  channelCount: number;
  plan: TestPlan;
  channelConfigs: ChannelConfig[];
  threshold: number;

  // Actions
  onProfileChange: (profile: Profile) => void;
  onChannelCountChange: (count: number) => void;
  onSelectPreset: (preset: string) => void;
  onCreateProfile: () => void;
  onEditPlan: () => void;
}

export const TestConfigContext = createContext<TestConfigContextValue | null>(null);

export function useTestConfig() {
  const ctx = useContext(TestConfigContext);
  if (!ctx) throw new Error('useTestConfig must be within TestConfigProvider');
  return ctx;
}
```

### Context 2: TestStateContext
Dynamic test execution state:

```typescript
// src/contexts/TestStateContext.tsx
interface TestStateContextValue {
  testState: TestState;
  elapsed: number;
  channelMetrics: ChannelMetrics;
  channelResults: ChannelResults;
  currentChannel: string | null;
  currentEventConfigs: EventConfig[];
  currentSegmentIndex: number;
  videoSegmentResults: VideoResults[];
  logEntries: LogEntry[];
}

export const TestStateContext = createContext<TestStateContextValue | null>(null);

export function useTestState() {
  const ctx = useContext(TestStateContext);
  if (!ctx) throw new Error('useTestState must be within TestStateProvider');
  return ctx;
}
```

### Context 3: TestActionsContext
Action callbacks (stable references):

```typescript
// src/contexts/TestActionsContext.tsx
interface TestActionsContextValue {
  onStartTest: () => void;
  onStopTest: () => void;
  onNewTest: () => void;
  onViewResults: () => void;
  onAutoDetect: () => void;
  onSystemReset: () => void;
}

export const TestActionsContext = createContext<TestActionsContextValue | null>(null);

export function useTestActions() {
  const ctx = useContext(TestActionsContext);
  if (!ctx) throw new Error('useTestActions must be within TestActionsProvider');
  return ctx;
}
```

### Context 4: SystemStatusContext
System health status:

```typescript
// src/contexts/SystemStatusContext.tsx
interface SystemStatusContextValue {
  systemReady: boolean;
  isCheckingSystem: boolean;
  isAgentConnected: boolean;
  isAutoDetecting: boolean;
  isResetting: boolean;
  resetResult: ResetResult | null;
  systemChecks: SystemChecks;
}

export const SystemStatusContext = createContext<SystemStatusContextValue | null>(null);

export function useSystemStatus() {
  const ctx = useContext(SystemStatusContext);
  if (!ctx) throw new Error('useSystemStatus must be within SystemStatusProvider');
  return ctx;
}
```

## Refactored Component Tree

```tsx
// LoadTest/index.tsx
function LoadTest() {
  // ... hook setup ...

  return (
    <TestConfigProvider value={configValue}>
      <TestStateProvider value={stateValue}>
        <TestActionsProvider value={actionsValue}>
          <SystemStatusProvider value={statusValue}>
            <TestPageLayout />  {/* No props! */}
          </SystemStatusProvider>
        </TestActionsProvider>
      </TestStateProvider>
    </TestConfigProvider>
  );
}

// TestPageLayout.tsx - Before: 37 props, After: 0 props
function TestPageLayout() {
  return (
    <div className="...">
      <DiagramPanel />      {/* Uses useTestConfig, useTestState */}
      <ChannelStatusTable /> {/* Uses useTestState */}
      <TimelinePanel />      {/* Uses useTestConfig, useTestState */}
      <ThroughputPlot />     {/* Uses useTestState */}
      <LiveLog />            {/* Uses useTestState */}
    </div>
  );
}

// DiagramPanel.tsx - Before: 7 props, After: 0 props
function DiagramPanel() {
  const { channelConfigs, channelCount } = useTestConfig();
  const { channelMetrics, testState } = useTestState();
  // ... render
}
```

## Memoization Strategy

Use useMemo for context values to prevent unnecessary re-renders:

```typescript
function TestConfigProvider({ children, ...props }: TestConfigProviderProps) {
  const value = useMemo(() => ({
    config: props.config,
    profile: props.profile,
    profiles: props.profiles,
    // ... stable references
  }), [props.config, props.profile, props.profiles, ...]);

  return (
    <TestConfigContext.Provider value={value}>
      {children}
    </TestConfigContext.Provider>
  );
}
```

## Selective Subscription Pattern

For fine-grained updates, use selector pattern:

```typescript
function useTestStateSelector<T>(selector: (state: TestStateContextValue) => T): T {
  const state = useTestState();
  const selectedRef = useRef<T>();
  const selected = selector(state);

  if (!Object.is(selectedRef.current, selected)) {
    selectedRef.current = selected;
  }

  return selectedRef.current!;
}

// Usage - only re-renders when elapsed changes
function ElapsedDisplay() {
  const elapsed = useTestStateSelector(s => s.elapsed);
  return <span>{elapsed}s</span>;
}
```

## Files to Create/Modify

### Create
| File | Purpose |
|------|---------|
| `src/contexts/TestConfigContext.tsx` | Config context |
| `src/contexts/TestStateContext.tsx` | State context |
| `src/contexts/TestActionsContext.tsx` | Actions context |
| `src/contexts/SystemStatusContext.tsx` | Status context |
| `src/contexts/index.ts` | Exports |

### Modify
| File | Changes |
|------|---------|
| `src/pages/LoadTest/index.tsx` | Add providers |
| `src/pages/ProductionTest/index.tsx` | Add providers |
| `src/components/TestPage/TestPageLayout.tsx` | Remove props, use hooks |
| `src/components/TestPage/DiagramPanel.tsx` | Use context hooks |
| `src/components/TestPage/TimelinePanel.tsx` | Use context hooks |
| `src/components/LoadTest/ThroughputPlot.tsx` | Use context hooks |

## Acceptance Criteria
- [ ] 4 context files created with proper typing
- [ ] Provider components with memoized values
- [ ] Custom hooks for each context
- [ ] TestPageLayout receives 0 props (uses contexts)
- [ ] Child components use context hooks
- [ ] No unnecessary re-renders (verify with React DevTools)
- [ ] Type safety maintained
- [ ] Backwards compatible migration path

## Severity
**HIGH** - Code quality and maintainability
