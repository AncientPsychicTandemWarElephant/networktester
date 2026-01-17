# SOW-029: Load Test & Production Test Page Unification

## Overview
Unify the Load Test and Production Test pages into a shared component architecture. Both pages share 90%+ of their UI and logic - they should use a common foundation with mode-specific variations.

## Rationale

### Current State
- `pages/LoadTest/index.tsx` - ~780 lines
- `pages/ProductionTest/index.tsx` - ~600 lines (estimated)
- Significant code duplication
- Layout improvements must be applied twice
- Bug fixes must be applied twice
- Inconsistent UX between the two modes

### Benefits of Unification
1. **Single source of truth** - Layout changes apply to both automatically
2. **Reduced maintenance** - Fix once, works everywhere
3. **Consistent UX** - Users get identical experience
4. **SOW-028 compliance** - New layout automatically applies to both

---

## Specification

### 0. Type Unification (Prerequisite)

Before implementation, consolidate duplicate type definitions.

#### 0.1 Current Type Conflicts
- `TimelineEvent` defined differently in `types/profiles.ts` vs `components/LoadTest/types.ts`
- `ChannelConfig` has optional fields in some places, required in others
- `TrafficType` duplicated in 3 locations

#### 0.2 Canonical Types (create in `types/test.ts`)
```typescript
// Canonical channel name type
export type ChannelName = 'CH 1' | 'CH 2' | 'CH 3' | 'CH 4' | 'CH 5';

// Canonical channel config
export interface ChannelConfig {
  channel: ChannelName;
  trafficType: TrafficType;
  isSelected?: boolean;
  bulkTcpConfig?: BulkTcpConfig;
  customConfig?: CustomConfig;
}

// Canonical timeline event (merged from both definitions)
export interface TimelineEvent {
  id?: string;                    // Optional for backward compat
  time: number;                   // Seconds from start
  name: string;                   // Event label
  channelConfigs: ChannelConfig[];
}

// Channel name transformation utility
export function toApiChannelName(channel: ChannelName): string {
  return channel.toLowerCase().replace(' ', '');  // 'CH 1' → 'ch1'
}

export function fromApiChannelName(apiChannel: string): ChannelName {
  const num = apiChannel.replace('ch', '');
  return `CH ${num}` as ChannelName;
}
```

#### 0.3 Migration
- Update `components/LoadTest/types.ts` to re-export from `types/test.ts`
- Update `components/ProductionTest/types.ts` to re-export from `types/test.ts`
- Update `types/profiles.ts` to use canonical types
- Remove duplicate definitions

---

### 1. Mode Definition

```typescript
type TestMode = 'load' | 'production';

interface TestPageConfig {
  mode: TestMode;
  title: string;
  profileSelectable: boolean;
  showRecentProfiles: boolean;
  reportType: 'load-analysis' | 'production-certification';
  actionButtonLabel: string;
}

const LOAD_TEST_CONFIG: TestPageConfig = {
  mode: 'load',
  title: 'LOAD TEST',
  profileSelectable: true,
  showRecentProfiles: true,
  reportType: 'load-analysis',
  actionButtonLabel: 'RUN PLAN',
};

const PRODUCTION_TEST_CONFIG: TestPageConfig = {
  mode: 'production',
  title: 'PRODUCTION TEST',
  profileSelectable: false,
  showRecentProfiles: false,
  reportType: 'production-certification',
  actionButtonLabel: 'RUN TEST',
};
```

---

### 2. Shared Component Architecture

```
components/TestPage/
├── TestPageLayout.tsx      # Main shared layout component
├── TestPageHeader.tsx      # Header with back, title, agent status
├── TestPageFooter.tsx      # Footer with profile/action buttons
├── TestPageContent.tsx     # Main content area orchestrator
├── hooks/
│   ├── useTestEngine.ts    # Shared test execution logic
│   ├── useTestProfile.ts   # Profile loading/management
│   └── useTestMetrics.ts   # Real-time metrics polling
├── types.ts                # Shared types
└── index.ts                # Exports
```

---

### 3. TestPageLayout Component

```typescript
interface TestPageLayoutProps {
  config: TestPageConfig;
  // Profile (loaded externally or auto-loaded for production)
  profile: TrafficProfile | null;
  onProfileChange?: (profile: TrafficProfile) => void;
  // Test state
  testState: TestState;
  onStartTest: () => void;
  onStopTest: () => void;
  onNewTest: () => void;
  onViewResults: () => void;
  // Data
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
  channelCount: number;
  onChannelCountChange: (count: number) => void;
  plan: StressTestPlan;
  elapsed: number;
  logEntries: LogEntry[];
  // Timeline editing
  onEditPlan: () => void;
}
```

#### 3.1 Layout Structure (from SOW-028)
```
┌──────────────────────────────────────────────────────────┐
│ HEADER - TestPageHeader                                  │
├────────────────────────────┬─────────────────────────────┤
│ DiagramPanel               │ ChannelStatusTable          │
│ (with Agent visualization) │ + AggregateDisplay          │
├────────────────────────────┴─────────────────────────────┤
│ TimelinePanel - full width, ~120px                       │
├──────────────────────────────────────────────────────────┤
│ LiveLog - full width, flex-1                             │
├──────────────────────────────────────────────────────────┤
│ FOOTER - TestPageFooter (mode-dependent)                 │
└──────────────────────────────────────────────────────────┘
```

---

### 4. Footer Variations by Mode

#### 4.1 Load Test Footer
```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ [▼ Profile Name...      ] [⚡] [🎬] [🔁]                          [RUN PLAN]    │
│    (280px dropdown)        (preset quick-load buttons)             (200px)      │
└─────────────────────────────────────────────────────────────────────────────────┘
```
- Profile dropdown (selectable) - **disabled during running test**
- Preset quick-load buttons (3 built-in test presets)
- RUN PLAN / STOP / NEW TEST + VIEW RESULTS

#### 4.1.1 Built-in Test Presets
Three preset configurations for common test scenarios:

| Preset | Icon | Duration | Description |
|--------|------|----------|-------------|
| **Quick Test** | ⚡ | 5 min | Mixed workload - video + bulk throughput |
| **Video Stress** | 🎬 | 10 min | All video streams at various resolutions |
| **Long Test** | 🔁 | 60 min | Comprehensive mixed traffic test |

**Preset Channel Configurations:**

```typescript
// Quick Test (5 min) - Mixed workload
const QUICK_TEST_PRESET = {
  id: 'preset-quick',
  name: 'Quick Test',
  icon: '⚡',
  duration: 300, // 5 minutes
  channels: [
    { channel: 'CH 1', trafficType: 'video-4k30' },
    { channel: 'CH 2', trafficType: 'video-1080p60' },
    { channel: 'CH 3', trafficType: 'bulk-tcp' },
    { channel: 'CH 4', trafficType: 'bulk-tcp' },
    { channel: 'CH 5', trafficType: 'bulk-tcp' },
  ],
};

// Video Stress (10 min) - All video streams
const VIDEO_STRESS_PRESET = {
  id: 'preset-video',
  name: 'Video Stress',
  icon: '🎬',
  duration: 600, // 10 minutes
  channels: [
    { channel: 'CH 1', trafficType: 'video-4k60' },
    { channel: 'CH 2', trafficType: 'video-4k30' },
    { channel: 'CH 3', trafficType: 'video-1080p60' },
    { channel: 'CH 4', trafficType: 'video-1080p30' },
    { channel: 'CH 5', trafficType: 'video-720p30' },
  ],
};

// Long Test (60 min) - Comprehensive
const LONG_TEST_PRESET = {
  id: 'preset-long',
  name: 'Long Test',
  icon: '🔁',
  duration: 3600, // 60 minutes
  channels: [
    { channel: 'CH 1', trafficType: 'bulk-tcp' },
    { channel: 'CH 2', trafficType: 'video-4k30' },
    { channel: 'CH 3', trafficType: 'video-1080p60' },
    { channel: 'CH 4', trafficType: 'lidar-vlp32' },
    { channel: 'CH 5', trafficType: 'bulk-tcp' },
  ],
};
```

**Channel Count Awareness:**
Presets define all 5 channels, but the system automatically uses only channels 1-N based on current `channelCount`. For example, if testing a 3-channel BRIX:
- Only CH 1, CH 2, CH 3 configs are used
- CH 4, CH 5 configs are ignored
- This is handled by `channelConfigs.slice(0, channelCount)` in useTestEngine

#### 4.2 Production Test Footer
```
┌──────────────────────────────────────────────────────────────────────────┐
│ [★ Production: Max Load Test v2.1        ]                  [RUN TEST]  │
│    (locked display, not dropdown)                            (200px)    │
└──────────────────────────────────────────────────────────────────────────┘
```
- Production profile display (locked, not selectable)
- Star icon indicates production designation
- RUN TEST / STOP / NEW TEST + VIEW REPORT
- No recent profiles (always uses production profile)

---

### 5. Shared Hook: useTestEngine

```typescript
interface UseTestEngineOptions {
  mode: TestMode;
  profile: TrafficProfile | null;
  channelCount: number;
}

interface UseTestEngineReturn {
  // State
  testState: TestState;
  elapsed: number;
  channelMetrics: ChannelMetrics[];
  logEntries: LogEntry[];
  // Production mode specific
  currentChannel: string | null;      // Which channel is being tested (production only)
  channelResults: ChannelResult[];    // Pass/fail results (production only)
  // Actions
  startTest: () => Promise<void>;
  stopTest: () => Promise<void>;
  resetTest: () => void;
  // Helpers
  addLogEntry: (message: string, level: LogLevel) => void;
}
```

#### 5.1 Execution Mode Differences

| Aspect | Load Test | Production Test |
|--------|-----------|-----------------|
| Execution | Parallel (all channels simultaneously) | Sequential (one channel at a time) |
| API endpoint | `/load-test/start` | `/production-test/start` |
| Metrics endpoint | `/load-test/{sessionId}/metrics` | `/production-test/status/{testId}` |
| Duration | User-defined (from profile) | Fixed 10s per channel |
| Completion | Timer-based | All channels tested |
| Result type | `ChannelMetrics[]` | `ChannelResult[]` (pass/fail) |

#### 5.2 useTestEngine Internal Implementation

```typescript
function useTestEngine({ mode, profile, channelCount }: UseTestEngineOptions) {
  // Common state
  const [testState, setTestState] = useState<TestState>('idle');
  const [logEntries, setLogEntries] = useState<LogEntry[]>([]);

  // Load mode state
  const [elapsed, setElapsed] = useState(0);
  const [channelMetrics, setChannelMetrics] = useState<ChannelMetrics[]>([]);

  // Production mode state
  const [currentChannel, setCurrentChannel] = useState<string | null>(null);
  const [channelResults, setChannelResults] = useState<ChannelResult[]>([]);

  const startTest = async () => {
    if (mode === 'load') {
      // Parallel execution
      const response = await api.post('/load-test/start', {
        duration: profile?.settings?.duration || 300,
        channelConfigs: profile?.channels?.slice(0, channelCount),
      });
      // Start metrics polling
      // Start elapsed timer
    } else {
      // Sequential execution
      const response = await api.post('/production-test/start', {
        channels: profile?.channels?.slice(0, channelCount).map(c => c.channel),
        threshold: profile?.settings?.thresholds?.bulkTcp?.minThroughputMbps || 900,
      });
      // Poll status, track currentChannel
    }
  };

  // ... rest of implementation
}
```

#### 5.3 Result Transformation

Both modes produce different result types. Transform to common display format:

```typescript
interface UnifiedChannelResult {
  channel: ChannelName;
  trafficType: TrafficType;
  throughputMbps: number;
  status: 'active' | 'idle' | 'pass' | 'fail' | 'error';
  // Production only
  threshold?: number;
  passed?: boolean;
}

function toUnifiedResult(
  mode: TestMode,
  metrics: ChannelMetrics[] | null,
  results: ChannelResult[] | null
): UnifiedChannelResult[] {
  if (mode === 'load' && metrics) {
    return metrics.map(m => ({
      channel: fromApiChannelName(m.channel),
      trafficType: 'bulk-tcp',  // or from config
      throughputMbps: m.throughputMbps,
      status: m.status,
    }));
  }
  if (mode === 'production' && results) {
    return results.map(r => ({
      channel: r.channel,
      trafficType: 'bulk-tcp',
      throughputMbps: r.throughputMbps,
      status: r.passed ? 'pass' : 'fail',
      threshold: r.threshold,
      passed: r.passed,
    }));
  }
  return [];
}
```

---

### 6. Page Implementations (Simplified)

#### 6.1 Load Test Page
```typescript
// pages/LoadTest/index.tsx - Now ~100 lines
export default function LoadTest() {
  const profileManager = useProfiles();
  const [channelCount, setChannelCount] = useState(5);
  const [isEditorOpen, setIsEditorOpen] = useState(false);

  const testEngine = useTestEngine({
    mode: 'load',
    profile: profileManager.currentProfile,
    channelCount,
  });

  return (
    <>
      <TestPageLayout
        config={LOAD_TEST_CONFIG}
        profile={profileManager.currentProfile}
        onProfileChange={(p) => profileManager.loadProfile(p.id)}
        channelCount={channelCount}
        onChannelCountChange={setChannelCount}
        onEditPlan={() => setIsEditorOpen(true)}
        {...testEngine}
      />
      <TimelineEditorPopup
        isOpen={isEditorOpen}
        onClose={() => setIsEditorOpen(false)}
        {...editorProps}
      />
    </>
  );
}
```

#### 6.2 Production Test Page
```typescript
// pages/ProductionTest/index.tsx - Now ~80 lines
export default function ProductionTest() {
  const { productionProfile } = useProfiles();
  const [channelCount, setChannelCount] = useState(5);

  const testEngine = useTestEngine({
    mode: 'production',
    profile: productionProfile,
    channelCount,
  });

  // Auto-load production profile on mount
  useEffect(() => {
    if (!productionProfile) {
      // Show error or redirect
    }
  }, [productionProfile]);

  return (
    <TestPageLayout
      config={PRODUCTION_TEST_CONFIG}
      profile={productionProfile}
      // No onProfileChange - locked to production profile
      channelCount={channelCount}
      onChannelCountChange={setChannelCount}
      onEditPlan={undefined} // No editing in production mode (or read-only view)
      {...testEngine}
    />
  );
}
```

---

### 7. Behavioral Differences by Mode

| Behavior | Load Test | Production Test |
|----------|-----------|-----------------|
| Profile selection | User selects from dropdown | Auto-loads production profile |
| Profile editing | Full edit via TimelineEditorPopup | Disabled (no edit button) |
| Recent profiles | Shows 3 recent quick-load buttons | Hidden |
| Results page | Load analysis report | Production certification report |
| Plan editing | Full access | Disabled (use designated plan) |
| Channel count | User configurable | User configurable |
| BRIX click | Opens ChannelCountPopup | Opens ChannelCountPopup |
| TimelinePanel | Shows timeline with events | **Hidden** (no timeline concept) |
| LiveLog height | Standard (~150px) | Expanded (takes TimelinePanel space) |

---

### 8. Production Profile Requirements

#### 8.1 No Production Profile Designated
When user navigates to Production Test with no production profile:

```
┌────────────────────────────────────────────────────────┐
│                                                        │
│     ⚠️  No Production Profile Configured               │
│                                                        │
│     Please designate a profile as "Production"         │
│     in the Load Test page.                             │
│                                                        │
│              [Go to Load Test]                         │
│                                                        │
└────────────────────────────────────────────────────────┘
```

- Modal overlay, cannot dismiss without action
- "Go to Load Test" navigates to `/load-test`
- Back button still works (returns to main menu)

#### 8.2 Production Profile Required Fields
Production profile MUST have:
- `name`: string (displayed in footer)
- `channels`: ChannelConfig[] (at least 1 channel)
- `settings.thresholds.bulkTcp.minThroughputMbps`: number (pass/fail threshold)

If any required field missing, show error and disable RUN TEST.

#### 8.3 Production Profile Display (Footer)
```
┌──────────────────────────────────────────────────────────────┐
│ [★ Production: Full System Test v2.1]            [RUN TEST] │
│      (locked, 280px, truncate with ...)           (200px)   │
└──────────────────────────────────────────────────────────────┘
```

---

### 9. Unified ChannelStatusTable

#### 9.1 Strategy
Create single `UnifiedChannelStatusTable` component supporting both modes.

#### 9.2 Props Interface
```typescript
interface UnifiedChannelStatusTableProps {
  mode: 'load' | 'production';
  channelConfigs: ChannelConfig[];
  channelCount: number;
  // Load mode data
  channelMetrics?: ChannelMetrics[];
  // Production mode data
  channelResults?: ChannelResult[];
  currentChannel?: string | null;
  threshold?: number;
}
```

#### 9.3 Display Differences

**Load Mode Columns:**
| CH | TYPE | STATUS | THROUGHPUT |
|----|------|--------|------------|
| 1  | TCP MAX | active | 940 Mbps |

**Production Mode Columns:**
| CH | STATUS | RESULT | THROUGHPUT |
|----|--------|--------|------------|
| 1  | ✓ Pass | 940 Mbps | (threshold: 900) |
| 2  | Testing... | - | - |
| 3  | Pending | - | - |

#### 9.4 Visual States (Production Mode)
- **Pending**: Gray text, "Pending"
- **Testing**: Orange pulsing indicator, "Testing..."
- **Pass**: Green checkmark, throughput in green
- **Fail**: Red X, throughput in red

---

### 10. Edge Cases

#### 10.1 Zero Profiles State
- **Load Test**: User can still use default config, but cannot save without creating profile
- **Production Test**: Shows "No Production Profile" modal (Section 8.1)

#### 10.2 Browser Refresh During Test
- Test state NOT persisted to localStorage
- Refresh cancels running test (API timeout will clean up)
- User returns to idle state, must restart test

#### 10.3 Agent Disconnection During Test
- Same behavior in both modes
- Log entry: "Agent disconnected" (error level)
- Test continues if possible, metrics may be stale
- Test marked as "completed with errors" if agent stays disconnected

#### 10.4 Navigation During Test
- Back button shows confirmation modal when test is running
- Profile dropdown disabled while test is running

**Confirmation Modal:**
```
┌─────────────────────────────────────────┐
│                                         │
│     Test is running. Stop and exit?     │
│                                         │
│         [Cancel]    [Stop & Exit]       │
│                                         │
└─────────────────────────────────────────┘
```
- Modal appears centered with dark overlay
- [Cancel] closes modal, returns to test
- [Stop & Exit] stops test and navigates to home

**ConfirmationModal Component:**
```typescript
interface ConfirmationModalProps {
  isOpen: boolean;
  title: string;
  message: string;
  confirmLabel: string;
  cancelLabel: string;
  onConfirm: () => void;
  onCancel: () => void;
  variant?: 'danger' | 'warning' | 'info';
}
```

#### 10.5 Invalid Profile Data
- If stored profile JSON is corrupted:
  - Log error to console
  - Remove corrupted profile from storage
  - Show toast: "Profile data corrupted, profile removed"
  - Continue with remaining profiles

---

### 11. Migration Steps (Implementation Order)

1. **Create shared components** (`components/TestPage/`)
   - TestPageLayout.tsx
   - TestPageHeader.tsx
   - TestPageFooter.tsx
   - types.ts

2. **Create shared hooks** (`components/TestPage/hooks/`)
   - useTestEngine.ts (extract from LoadTest)
   - useTestProfile.ts

3. **Apply SOW-028 layout** to TestPageLayout
   - New DiagramPanel with Agent
   - Stacked Timeline + LiveLog
   - New footer layout

4. **Refactor LoadTest page**
   - Use TestPageLayout
   - Remove duplicated code
   - Test thoroughly

5. **Refactor ProductionTest page**
   - Use TestPageLayout
   - Apply production mode config
   - Test thoroughly

6. **Remove deprecated code**
   - Delete old duplicated components
   - Clean up unused imports

---

### 12. File Changes

| File | Action |
|------|--------|
| `components/TestPage/TestPageLayout.tsx` | **New** |
| `components/TestPage/TestPageHeader.tsx` | **New** |
| `components/TestPage/TestPageFooter.tsx` | **New** |
| `components/TestPage/hooks/useTestEngine.ts` | **New** |
| `components/TestPage/types.ts` | **New** |
| `components/TestPage/index.ts` | **New** |
| `pages/LoadTest/index.tsx` | **Major refactor** (780→~100 lines) |
| `pages/ProductionTest/index.tsx` | **Major refactor** (~600→~80 lines) |
| `components/shared/DiagramPanel.tsx` | **Update** (SOW-028) |

---

### 13. Acceptance Criteria

**Type Unification:**
- [ ] Canonical types defined in `types/test.ts`
- [ ] No duplicate type definitions in LoadTest or ProductionTest
- [ ] Channel name transformation utilities working

**Shared Components:**
- [ ] TestPageLayout component created and functional
- [ ] TestPageHeader component renders correctly
- [ ] TestPageFooter adapts to mode (dropdown vs locked display)
- [ ] UnifiedChannelStatusTable shows correct columns per mode

**Load Test Mode:**
- [ ] Profile dropdown selectable (280px width)
- [ ] Recent profiles shown (up to 3, excluding current)
- [ ] TimelinePanel visible with events
- [ ] Edit Plan button opens TimelineEditorPopup
- [ ] Parallel test execution works
- [ ] Results navigate to load analysis report

**Production Test Mode:**
- [ ] Production profile auto-loads on mount
- [ ] "No Production Profile" modal shows if none designated
- [ ] Profile display locked (not editable)
- [ ] TimelinePanel hidden
- [ ] LiveLog expanded to fill space
- [ ] Sequential test execution works (one channel at a time)
- [ ] Pass/fail results displayed correctly
- [ ] Results navigate to certification report

**Common Functionality:**
- [ ] DiagramPanel with Agent (SOW-028) works in both modes
- [ ] ChannelCountPopup works in both modes
- [ ] Test state machine (idle/running/completed) works
- [ ] LiveLog receives entries in both modes
- [ ] Agent status displayed in header
- [ ] Back navigation with confirmation during test

**Edge Cases:**
- [ ] Agent disconnect handled gracefully
- [ ] Browser refresh returns to idle state
- [ ] Invalid profile data handled without crash

**Code Quality:**
- [ ] Both page files under 150 lines each
- [ ] No console errors during normal operation
- [ ] TypeScript compiles without errors

---

### 14. Dependencies

- **SOW-028** - Layout redesign (can be implemented together)
- Existing components: DiagramPanel, ChannelStatusTable, TimelinePanel, LiveLog, etc.

---

### 15. Testing Checklist

#### Load Test Mode
- [ ] Select profile from dropdown
- [ ] Quick-load recent profile
- [ ] Edit plan via TimelineEditorPopup
- [ ] Configure channel count via BRIX click
- [ ] Run test, see metrics update
- [ ] Stop test mid-execution
- [ ] View results → Load analysis report

#### Production Test Mode
- [ ] Production profile auto-loads
- [ ] Profile display locked (not editable)
- [ ] No recent profiles shown
- [ ] Configure channel count via BRIX click
- [ ] Run test, see metrics update
- [ ] Stop test mid-execution
- [ ] View results → Production certification report
