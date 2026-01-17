# SOW-026: UI Consolidation & Consistency

## Overview

**Purpose:** Consolidate duplicate components, standardize terminology, and ensure consistent patterns across all test pages.

**Scope:** ProductionTest, LoadTest, InterferenceTest, NetworkScan pages and their components

## Changes

### 1. Shared Constants

Create `/src/constants/channels.ts`:

```typescript
export const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4', 'CH 5'] as const;
export type ChannelName = typeof CHANNELS[number];
```

**Files to update:**
- `ProductionTest/index.tsx` - remove local CHANNELS, import from constants
- `ProductionTest/PortSelectionPopup.tsx` - remove local CHANNELS, import
- `InterferenceTest/types.ts` - remove CHANNELS, import
- `LoadTest/types.ts` - remove CHANNELS, import
- `LoadTest/ConfigPanel.tsx` - change PORTS to CHANNELS, import

---

### 2. Shared Types

Create `/src/types/shared.ts`:

```typescript
// Tether connection status
export type TetherStatus = 'connected' | 'disconnected' | 'active';

// Log entry for activity logs
export interface LogEntry {
  timestamp: string;
  message: string;
  level?: 'info' | 'success' | 'warning' | 'error';
}

// Channel state (used across all test pages)
export interface ChannelState {
  channel: string;
  isSelected: boolean;
}
```

**Files to update:**
- `ProductionTest/types.ts` - remove LogEntry, import from shared
- `InterferenceTest/types.ts` - remove LogEntry, import from shared
- All DiagramPanel components - use shared TetherStatus

---

### 3. Shared DiagramPanel Component

Create `/src/components/shared/DiagramPanel.tsx`:

```typescript
export interface DiagramPanelProps {
  channels: ChannelDisplayState[];
  onBrixClick?: () => void;          // Optional - not clickable in some contexts
  tetherStatus: TetherStatus;
  tetherLabel?: string;              // Override label (e.g., "INJECTING" vs "TESTING")
  activeColor?: 'green' | 'orange';  // Channel indicator color
  brixClickable?: boolean;           // Default true
}

interface ChannelDisplayState {
  channel: string;
  isActive: boolean;
  indicator?: string;  // Optional icon override
}
```

**Files to delete after migration:**
- `ProductionTest/DiagramPanel.tsx`
- `InterferenceTest/DiagramPanel.tsx`
- `LoadTest/DiagramPanel.tsx`

---

### 4. Terminology: Port → Channel

**Renames in ProductionTest:**
| Old | New |
|-----|-----|
| `PortState` | `ChannelState` |
| `PortResult` | `ChannelResult` |
| `PortStatus` | `ChannelStatus` |
| `selectedPorts` | `selectedChannels` |
| `PortSelectionPopup` | `ChannelSelectionPopup` |
| `PortStatusTable` | `ChannelStatusTable` |
| `portStates` | `channelStates` |
| `portResults` | `channelResults` |

**Files affected:**
- `ProductionTest/types.ts`
- `ProductionTest/index.tsx`
- `ProductionTest/PortSelectionPopup.tsx` → rename to `ChannelSelectionPopup.tsx`
- `ProductionTest/PortStatusTable.tsx` → rename to `ChannelStatusTable.tsx`
- `ProductionTest/index.ts` (exports)

---

### 5. Button Height Standardization

**Standard:** All footer buttons use `h-[60px]`

**Files to update (change h-[56px] to h-[60px]):**
- `NetworkScan/index.tsx` - 5 buttons
- `ProductionTestResults/index.tsx` - 2 buttons
- `ProductionTest/PortSelectionPopup.tsx` - 2 buttons
- `NetworkScan/WatchViewPopup.tsx` - 2 buttons

---

### 6. TetherStatus Standardization

**Standard values:**
| Value | Meaning |
|-------|---------|
| `connected` | Agent connected, idle |
| `disconnected` | Agent not reachable |
| `active` | Test running (was "testing" in some places) |

**Files to update:**
- `ProductionTest/DiagramPanel.tsx` - change "testing" to "active"
- `LoadTest/DiagramPanel.tsx` - change "testing" to "active"
- All pages using tetherStatus

---

## File Structure After Consolidation

```
src/
├── constants/
│   └── channels.ts              # CHANNELS constant
├── types/
│   └── shared.ts                # LogEntry, TetherStatus, ChannelState
├── components/
│   └── shared/
│       ├── DiagramPanel.tsx     # Unified diagram component
│       ├── LiveLog.tsx          # Already shared
│       └── index.ts
├── pages/
│   ├── ProductionTest/
│   ├── LoadTest/
│   ├── InterferenceTest/
│   └── NetworkScan/
```

---

## Migration Order

1. Create `constants/channels.ts` and `types/shared.ts`
2. Create shared `DiagramPanel.tsx`
3. Update imports in all pages
4. Rename Port → Channel in ProductionTest
5. Standardize button heights
6. Delete old duplicate files
7. Test all pages

---

## Acceptance Criteria

- [ ] Single CHANNELS constant used everywhere
- [ ] Single LogEntry type used everywhere
- [ ] Single DiagramPanel component for all 3 test pages
- [ ] "Channel" terminology used everywhere (no "Port")
- [ ] All footer buttons are h-[60px]
- [ ] TetherStatus uses 'connected' | 'disconnected' | 'active'
- [ ] No duplicate type definitions
- [ ] All test pages still function correctly
