# SOW-027: Comprehensive Regression Remediation

## Overview

This SOW addresses all requirement regressions identified in the cross-SOW audit where redesign SOWs (017, 018, 019) simplified or omitted requirements from original SOWs (006, 008, 009), plus type mismatches and consolidation gaps.

**Total Issues Addressed:** 71
**Priority:** Critical - Restores lost functionality

---

## Part 1: Production Test Regressions (SOW-006 → SOW-017)

### 1.1 Restore Tether Testing

**Original Requirement (SOW-006):** Test tether connection first before port tests.

**Implementation:**

```typescript
// Add to ProductionTest/index.tsx state
interface ProductionTestState {
  // ... existing
  tetherResult: PortResult | null;  // ADD: Separate tether tracking
}

// Add tether as first test in sequence
const TEST_SEQUENCE = ['TETHER', 'CH 1', 'CH 2', 'CH 3', 'CH 4', 'CH 5'];
```

**UI Change:**
- Add "TETHER" row at top of ChannelStatusTable
- Test tether FIRST before any channel tests
- If tether fails, abort entire test with clear message

### 1.2 Restore Link Speed Verification

**Original Requirement (SOW-006):** Verify port negotiated at 1Gbps before throughput test.

**Implementation:**

```typescript
interface PortResult {
  port: string;
  linkStatus: 'up' | 'down';           // ADD
  negotiatedSpeedMbps: number | null;  // ADD: 1000, 100, or null
  throughputMbps: number | null;
  status: 'pending' | 'testing' | 'pass' | 'fail' | 'skipped';
  failReason?: string;                 // ADD: 'link_down' | 'wrong_speed' | 'low_throughput'
}

// Pass/Fail Logic (restore from SOW-006):
// 1. Link must be UP
// 2. Speed must be 1000 Mbps (not 100)
// 3. Throughput must exceed threshold
```

**UI Change:**
- Add LINK column to ChannelStatusTable: "UP" (green) / "DOWN" (red)
- Add SPEED column showing negotiated speed: "1G" / "100M"
- Fail ports at wrong speed with clear message: "FAIL: 100Mbps link"

### 1.3 Restore Per-Port Progress Indicator

**Original Requirement (SOW-006):** Show progress bar for current port test.

**Implementation:**

```typescript
interface ProductionTestState {
  // ... existing
  currentPortElapsed: number;   // ADD: seconds elapsed on current port
  portTestDuration: number;     // ADD: configurable (default 10s)
}
```

**UI Change:**
- Add progress bar below current testing port row
- Show "4.2s / 10s" elapsed time
- Animate progress bar during test

### 1.4 Restore Overall Progress Counter

**Original Requirement (SOW-006):** Show "Passed: 3 Failed: 0 Pending: 3" counters.

**UI Change:**
- Add summary row above ChannelStatusTable:
```
┌─────────────────────────────────────────┐
│  ✓ Passed: 3   ✗ Failed: 0   ○ Pending: 3  │
│  ████████████░░░░░░░░░░  50%            │
└─────────────────────────────────────────┘
```

### 1.5 Restore Skipped Status

**Original Requirement (SOW-006):** Distinguish between "pending" and "skipped".

**Implementation:**
- Add `'skipped'` to status type (already in PortResult)
- Skip disconnected ports if `skip_disconnected: true` in config
- Show yellow circle icon for skipped ports

### 1.6 Restore Configurable Test Duration

**Original Requirement (SOW-006):** `test_duration_seconds: 10` configurable.

**Implementation:**
- Add to Settings page under "Production Test" section
- Range: 5-60 seconds
- Default: 10 seconds

---

## Part 2: Load Test Regressions (SOW-008 → SOW-018)

### 2.1 Restore Custom Duration Input

**Status:** FIXED in this session

**Verification:** TimelineEditorPopup now has preset buttons + custom input field.

### 2.2 Restore Bidirectional Traffic Mode

**Original Requirement (SOW-008):** Support simultaneous upload+download with `--bidir`.

**Implementation:**

```typescript
// Add to TrafficType (types.ts)
type TrafficType =
  | 'off'
  | 'bulk-tcp'
  | 'bulk-tcp-bidir'    // ADD: Bidirectional TCP
  | 'bulk-udp'
  | 'bulk-udp-bidir'    // ADD: Bidirectional UDP
  | ... existing video/lidar/rs485 types
```

**UI Change:**
- Add "BIDIR" toggle in ChannelConfigPopup when bulk-tcp/udp selected
- Show bidirectional icon on channel when active

### 2.3 Restore Bandwidth Target Options

**Original Requirement (SOW-008):** Maximum, Fixed rate (Mbps input), Percentage of link.

**Implementation:**

```typescript
interface BulkTcpConfig {
  mode: 'maximum' | 'fixed' | 'percentage';  // ADD
  fixedMbps?: number;      // For fixed mode
  percentage?: number;     // For percentage mode (1-100)
}
```

**UI Change:**
- Replace 4 fixed buttons (MAX, 500, 250, 100) with:
  - MAX button
  - Custom input field with Mbps/% toggle

### 2.4 Restore Parallel Streams Configuration

**Original Requirement (SOW-008):** 1-8 parallel iperf3 streams per channel.

**Implementation:**

```typescript
interface BulkTcpConfig {
  // ... existing
  parallelStreams: number;  // ADD: 1-8, default 1
}
```

**UI Change:**
- Add stepper control in ChannelConfigPopup: "Streams: < 4 >"
- Show stream count in ChannelStatusTable

### 2.5 Restore Traffic Pattern Options

**Original Requirement (SOW-008):** Constant, Ramp up (0→100% over duration), Burst (spike every 5s).

**Implementation:**

```typescript
type TrafficPattern = 'constant' | 'ramp' | 'burst';

interface ChannelConfig {
  // ... existing
  pattern?: TrafficPattern;  // ADD
  burstIntervalSeconds?: number;  // For burst mode
}
```

**UI Change:**
- Add pattern selector in ChannelConfigPopup
- For "Ramp": automatically ramp bandwidth 0→100% over test duration
- For "Burst": spike every N seconds

### 2.6 Restore Built-in Test Presets

**Original Requirement (SOW-008):** 6 built-in presets ready to use.

**Implementation:**

```typescript
const BUILT_IN_PRESETS: TestProfile[] = [
  {
    id: 'preset-quick',
    name: 'Quick Test',
    isBuiltIn: true,
    duration: 30,
    // TCP MAX on all channels, 1 stream, constant
  },
  {
    id: 'preset-standard',
    name: 'Standard Test',
    isBuiltIn: true,
    duration: 120,
    // TCP MAX, 4 streams, constant
  },
  {
    id: 'preset-stress',
    name: 'Stress Test',
    isBuiltIn: true,
    duration: 300,
    // UDP MAX, 8 streams, constant
  },
  {
    id: 'preset-burnin',
    name: 'Burn-in (1hr)',
    isBuiltIn: true,
    duration: 3600,
    // TCP MAX, 4 streams, constant
  },
  {
    id: 'preset-camera',
    name: 'Camera Simulation',
    isBuiltIn: true,
    duration: 300,
    // Video-1080p30 on all channels
  },
  {
    id: 'preset-ramp',
    name: 'Ramp Test',
    isBuiltIn: true,
    duration: 300,
    // TCP MAX, 4 streams, ramp pattern
  },
];
```

**UI Change:**
- Show built-in presets in ProfileMenu with different styling (e.g., gray background)
- Built-in presets cannot be deleted or modified

### 2.7 Restore Aggregate Throughput Display

**Original Requirement (SOW-008):** Show "AGGREGATE: 2.84 Gbps (71% of 4 Gbps)" during test.

**UI Change:**
- Add aggregate display above ChannelStatusTable during test:
```
┌─────────────────────────────────────────┐
│  AGGREGATE THROUGHPUT                    │
│  2.84 Gbps  ████████████████░░░  71%    │
│  of 4 Gbps theoretical maximum           │
└─────────────────────────────────────────┘
```

### 2.8 Restore Live Metrics Panel

**Original Requirement (SOW-008):** Show latency, packet loss, retransmits, jitter during test.

**UI Change:**
- Add collapsible metrics panel during test showing real-time:
  - Avg Latency: 0.4 ms
  - Packet Loss: 0.00%
  - Retransmits: 142
  - Jitter: 0.02 ms

---

## Part 3: Interference Test Regressions (SOW-009 → SOW-019)

### 3.1 Restore Global Interference Slider

**Original Requirement (SOW-009):** Single slider controlling all channels simultaneously.

**Implementation:**
- Add "ALL CHANNELS" master slider in ChannelControlPopup
- When adjusted, applies same level to all non-idle channels
- Keep per-channel controls as advanced option

**UI Change:**
```
┌─ CHANNEL CONTROL ──────────────────────┐
│  MASTER LEVEL                          │
│  0% ├────────●────────────────┤ 100%   │
│      [- 5%]  50%  [+ 5%]               │
│                                         │
│  ─── Per-Channel (Advanced) ───        │
│  CH 1: ████████░░ 80%  [CONST]         │
│  CH 2: ████████░░ 80%  [CONST]         │
│  ...                                    │
└─────────────────────────────────────────┘
```

### 3.2 Restore Increment/Decrement Buttons

**Original Requirement (SOW-009):** [-5%] and [+5%] buttons for fine control.

**UI Change:**
- Add [-] and [+] buttons next to master slider
- Each click adjusts by 5%
- Haptic feedback on touch

### 3.3 Restore Bandwidth Calculation Display

**Original Requirement (SOW-009):** Show "50% = 500 Mbps injected" based on link speed.

**Implementation:**

```typescript
// In state or config
const linkSpeedMbps = 1000;  // Configurable

// Display calculation
const injectedMbps = Math.round(levelPercent * linkSpeedMbps / 100);
```

**UI Change:**
- Show under level slider: "50% = 500 Mbps injected"

### 3.4 Restore Auto Ramp Mode

**Original Requirement (SOW-009):** Configurable automatic ramp with intervals and auto-stop.

**Implementation:**

```typescript
interface AutoRampConfig {
  startPercent: number;      // Default: 0
  endPercent: number;        // Default: 100
  stepPercent: number;       // Default: 10
  intervalSeconds: number;   // Default: 30
  stopOnCritical: boolean;   // Default: true
  pauseForFeedback: boolean; // Default: false
}
```

**UI Change:**
- Add "AUTO RAMP" button alongside mode buttons
- Opens AutoRampConfig popup with all settings
- During auto ramp, show current step and next step time

### 3.5 Restore Auto-Stop on Critical Feedback

**Original Requirement (SOW-009):** Automatically stop injection when operator reports critical issue.

**Implementation:**
- When `LOST CONN` feedback pressed and `stopOnCritical: true`:
  - Immediately stop all injection
  - Log "AUTO-STOPPED: Critical feedback received"
  - Stay in completed state (don't reset)

### 3.6 Restore Pre-Start Confirmation Dialog

**Original Requirement (SOW-009):** Confirm before starting injection.

**Implementation:**
- When START INJECT pressed and `confirmBeforeStart: true`:
  - Show confirmation dialog: "Start interference injection on X channels?"
  - Require explicit confirmation

### 3.7 Restore Custom Feedback Buttons

**Original Requirement (SOW-009):** User can add custom feedback types.

**Implementation:**

```typescript
interface InterferenceConfig {
  // ... existing
  customFeedbackButtons: string[];  // e.g., ['Audio Glitchy', 'Display Flicker']
}
```

**UI Change:**
- Add "+ ADD CUSTOM" button in config screen
- Custom buttons appear alongside built-in 4
- Stored in localStorage

### 3.8 Restore Additional Feedback Types

**Original Requirement (SOW-009):** 7 built-in types including video_frozen, control_lost, audio_issues.

**Implementation:**
```typescript
type FeedbackType =
  | 'all_good'
  | 'video_choppy'
  | 'video_frozen'     // RESTORE
  | 'control_lag'
  | 'control_lost'     // RESTORE
  | 'connection_lost'
  | 'audio_issues'     // RESTORE
  | 'custom';
```

**UI Change:**
- Expand feedback buttons section to show all 7 built-in types
- Can collapse to show only 4 most common

### 3.9 Restore Headroom Calculation

**Original Requirement (SOW-009):** Calculate and display safe operating margin.

**Implementation:**

```typescript
interface InterferenceTestSummary {
  // ... existing
  firstWarningLevel: number | null;   // % when first warning received
  firstCriticalLevel: number | null;  // % when first critical received
  maxLevelReached: number;            // Highest level tested
  headroomPercent: number;            // Level before first warning (or maxLevel if no warnings)
}
```

**UI Change:**
- Results summary shows:
```
┌─ HEADROOM ANALYSIS ─────────────────────┐
│  First issue at: 40% interference       │
│  SAFE HEADROOM: 30%                     │
│  (System can handle 30% additional load)│
└─────────────────────────────────────────┘
```

### 3.10 Restore Escape Key Emergency Stop

**Original Requirement (SOW-009):** Escape key stops injection immediately.

**Implementation:**

```typescript
// In InterferenceTest/index.tsx
useEffect(() => {
  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.key === 'Escape' && testState === 'active') {
      stopTest();
      addLogEntry('EMERGENCY STOP (Escape key)', 'warning');
    }
  };
  window.addEventListener('keydown', handleKeyDown);
  return () => window.removeEventListener('keydown', handleKeyDown);
}, [testState, stopTest]);
```

---

## Part 4: Profile Management Scope Expansion (SOW-025)

### 4.1 Add Interference Test Profile Support

**Gap:** SOW-025 excludes Interference Test from profile management.

**Implementation:**

```typescript
interface TestProfile {
  // ... existing
  testType: 'load' | 'production' | 'interference';  // ADD

  // For interference test profiles:
  interferenceConfig?: {
    channelModes: Record<string, ChannelMode>;
    channelLevels: Record<string, number>;
    autoRampConfig?: AutoRampConfig;
    customFeedbackButtons?: string[];
  };
}
```

**UI Change:**
- ProfileMenu appears on Interference Test page footer
- Can save/load interference configurations

### 4.2 Add Network Scan Watch List Support

**Gap:** SOW-025 excludes Network Scan from profile management.

**Implementation:**

```typescript
interface WatchListProfile {
  id: string;
  name: string;
  watchedDevices: string[];  // IP addresses
  alertThresholds: {
    latencyWarningMs: number;
    latencyCriticalMs: number;
  };
}
```

**UI Change:**
- Add SAVE/LOAD buttons to Network Scan Watch Mode
- Can save current watched device list as named profile

---

## Part 5: Type/Interface Consolidation

### 5.1 Standardize TetherStatus

**File:** `packages/kiosk-ui/src/types/shared.ts`

```typescript
// STANDARD: Use 'active' not 'testing'
export type TetherStatus = 'connected' | 'disconnected' | 'active';
```

**Migration:**
- Find/replace all `'testing'` → `'active'` in tether status contexts

### 5.2 Consolidate LogEntry with Icon

**File:** `packages/kiosk-ui/src/types/shared.ts`

```typescript
export interface LogEntry {
  timestamp: string;
  message: string;
  icon?: string;  // Optional icon for feedback entries
  level?: 'info' | 'success' | 'warning' | 'error';
}
```

### 5.3 Consolidate ChannelConfig

**File:** `packages/kiosk-ui/src/types/shared.ts`

```typescript
export type ChannelName = 'CH 1' | 'CH 2' | 'CH 3' | 'CH 4' | 'CH 5';

export interface ChannelConfig {
  channel: ChannelName;
  trafficType: TrafficType;
  isSelected?: boolean;
  bulkTcpConfig?: BulkTcpConfig;
  customConfig?: CustomTrafficConfig;
}
```

### 5.4 Consolidate TrafficType

**File:** `packages/kiosk-ui/src/types/shared.ts`

```typescript
export type TrafficType =
  | 'off'
  // Bulk
  | 'bulk-tcp'
  | 'bulk-tcp-bidir'
  | 'bulk-udp'
  | 'bulk-udp-bidir'
  // Video
  | 'video-4k30' | 'video-4k60'
  | 'video-1080p30' | 'video-1080p60'
  | 'video-720p30'
  // Lidar
  | 'lidar-vlp16' | 'lidar-vlp32' | 'lidar-os1-64'
  // RS485
  | 'rs485-slow' | 'rs485-standard' | 'rs485-fast'
  // Custom
  | 'custom';
```

### 5.5 Consolidate Profile Types

**Merge TrafficProfile (SOW-023) and TestProfile (SOW-025):**

```typescript
export interface TestProfile {
  id: string;
  name: string;
  description?: string;
  testType: 'load' | 'production' | 'interference';
  isProductionProfile: boolean;
  isBuiltIn: boolean;
  createdAt: string;
  updatedAt: string;

  // Common
  duration: number;
  channels: ChannelConfig[];

  // Load test specific
  timeline?: TimelineEvent[];
  settings?: ProfileSettings;

  // Interference specific
  interferenceConfig?: InterferenceConfig;
}
```

### 5.6 Consolidate localStorage Keys

**File:** `packages/kiosk-ui/src/constants/storage.ts`

```typescript
export const STORAGE_KEYS = {
  PROFILES: 'networktester-profiles',
  SETTINGS: 'networktester-settings',
  GLOVE_MODE: 'networktester-glove-mode',
  LAST_PROFILE: 'networktester-last-profile',
  WATCH_LIST: 'networktester-watch-list',
} as const;
```

### 5.7 Consolidate TimelineEvent

```typescript
export interface TimelineEvent {
  id: string;                    // Unique identifier
  time: number;                  // Seconds from start
  name: string;                  // Event label
  action: 'start' | 'stop' | 'modify';
  channelConfigs: ChannelConfig[];
}
```

### 5.8 Standardize Button Heights

**All footer buttons:** `h-[60px]` (per SOW-026)

**Exception:** Interference Test active footer maintains two-row layout:
- Top row (channel toggles): `h-[50px]`
- Bottom row (mode buttons): `h-[60px]`

---

## Part 6: SOW-026 Consolidation Gaps

### 6.1 Restore DiagramPanel Mode Labels for Interference

**Gap:** Shared DiagramPanel lost mode labels (10s/20s/CONST/BURST).

**Implementation:**

```typescript
export interface ChannelDisplayState {
  channel: string;
  isActive: boolean;
  indicator?: string;
  mode?: string;        // ADD: '10s' | '20s' | '30s' | 'CONST' | 'LOOP' | 'BURST'
  level?: number;       // ADD: 0-100 for interference level
}
```

**UI Change:**
- DiagramPanel port indicators show mode label when provided
- Show level bar (mini progress bar) when level provided

### 6.2 Consolidate ChannelMode Type

**File:** `packages/kiosk-ui/src/types/shared.ts`

```typescript
export type ChannelMode =
  | 'idle'
  | '10s' | '20s' | '30s'  // Ramp durations
  | 'const'
  | 'loop'
  | 'burst';
```

### 6.3 Consolidate Warning Banner

**Create:** `packages/kiosk-ui/src/components/shared/WarningBanner.tsx`

```typescript
export interface WarningBannerProps {
  visible: boolean;
  message: string;
  variant: 'warning' | 'danger' | 'info';
  onDismiss?: () => void;
}
```

**Usage:**
- Interference Test: "INTERFERENCE INJECTION ACTIVE"
- Network Scan: "LATENCY SPIKE DETECTED"

### 6.4 Consolidate Channel Status Tables

**Create:** `packages/kiosk-ui/src/components/shared/ChannelTable.tsx`

```typescript
export interface ChannelTableProps {
  channels: ChannelTableRow[];
  columns: ChannelTableColumn[];
  onRowClick?: (channel: string) => void;
}

export interface ChannelTableColumn {
  key: string;
  label: string;
  width?: string;
  render?: (row: ChannelTableRow) => React.ReactNode;
}
```

**Columns by test type:**
- Production: PORT, LINK, SPEED, THROUGHPUT, STATUS
- Load: CH, TYPE, RATE, STATUS
- Interference: CH, MODE, LEVEL, STATUS

---

## Part 7: Results Page Enhancements

### 7.1 Add Tether Results to Production Test

**UI Change:**
- Show TETHER row in results table
- Include tether in pass/fail summary

### 7.2 Add Link Speed to Results

**UI Change:**
- Show negotiated link speed column in Production Test results
- Flag ports that negotiated at wrong speed

### 7.3 Add Headroom to Interference Results

**UI Change:**
- Show headroom analysis panel in Interference Test results
- Chart showing level vs feedback over time

---

## Implementation Order

### Phase 1: Critical Functionality (Week 1)
1. [ ] Production Test: Tether testing + Link speed verification
2. [ ] Load Test: Parallel streams + Custom bandwidth
3. [ ] Interference Test: Headroom calculation + Auto-stop on critical
4. [ ] Type consolidation (shared types file)

### Phase 2: High Priority (Week 2)
5. [ ] Production Test: Progress indicators
6. [ ] Load Test: Built-in presets + Aggregate display
7. [ ] Interference Test: Auto ramp mode + Escape key stop
8. [ ] Profile scope expansion (Interference + Network Scan)

### Phase 3: UI Consolidation (Week 3)
9. [ ] DiagramPanel mode/level display
10. [ ] Shared WarningBanner
11. [ ] Shared ChannelTable
12. [ ] localStorage key consolidation

### Phase 4: Polish (Week 4)
13. [ ] Bidirectional traffic mode
14. [ ] Traffic patterns (ramp/burst)
15. [ ] Custom feedback buttons
16. [ ] Additional feedback types

---

## Test Coverage

Each restored feature requires:
1. Unit test for new logic
2. Integration test for UI interaction
3. E2E test for full workflow

---

## Acceptance Criteria

- [ ] All 10 critical regressions resolved
- [ ] All type mismatches fixed (single source of truth)
- [ ] Profiles work for all 3 test types + Network Scan watch lists
- [ ] No TypeScript errors
- [ ] All existing tests pass
- [ ] New tests for restored features

---

## Files Changed

### New Files
- `src/types/shared.ts` - Consolidated types
- `src/constants/storage.ts` - localStorage keys
- `src/components/shared/WarningBanner.tsx`
- `src/components/shared/ChannelTable.tsx`

### Modified Files
- `src/pages/ProductionTest/index.tsx` - Tether, progress, link speed
- `src/pages/LoadTest/index.tsx` - Presets, aggregate, metrics
- `src/pages/InterferenceTest/index.tsx` - Auto ramp, headroom, escape
- `src/components/LoadTest/TimelineEditorPopup.tsx` - Already fixed
- `src/components/LoadTest/ChannelConfigPopup.tsx` - Streams, bandwidth
- `src/components/InterferenceTest/ChannelControlPopup.tsx` - Master slider
- `src/components/shared/DiagramPanel.tsx` - Mode/level display
- `src/hooks/useProfiles.ts` - Scope expansion
- All component index.ts files for new exports

---

## References

- SOW-006: Original Production Test GUI
- SOW-008: Original Load Test GUI
- SOW-009: Original Interference Test GUI
- SOW-017: Production Test Redesign
- SOW-018: Load Test Redesign
- SOW-019: Interference Test Redesign
- SOW-023: Advanced Traffic Profiles
- SOW-025: Profile Management
- SOW-026: UI Consolidation
