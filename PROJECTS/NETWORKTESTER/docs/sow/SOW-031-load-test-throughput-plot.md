# SOW-031: Load Test Throughput Plot & UI Refinements

## Status: IMPLEMENTED

## Overview
Enhance the Load Test page with a real-time throughput plot showing per-channel bandwidth, and split the bottom section into Live Log (50%) and Throughput Plot (50%).

## Design Decisions

### No Legend Required
Channel colors are displayed in the ChannelStatusTable component adjacent to the plot. A separate legend on the plot would be redundant.

### Fixed Y-Axis with Time Window Control
Instead of adjustable Y-axis controls (+, -, AUTO), the plot uses:
- **Fixed Y-axis** at 1000 Mbps (sufficient for gigabit testing)
- **Adjustable time window** via dropdown (5s, 10s, 30s, 60s, 120s, 300s)

This provides more useful control - users typically want to zoom in/out on the time axis rather than adjust the throughput scale.

### Touch-Friendly Button Sizes
All controls use 64px height for touch-friendly interaction on kiosk/tablet displays.

## Requirements

### 1. TimelinePanel Controls Row

#### 1.1 Layout Order (left to right)
```
[Profile Dropdown 300px] | [✏️ Edit 64px] | [⚡ 5m] [🎬 10m] [🔁 60m] | <spacer> | ⏸ 0:00/5:00 | [Action Button]
```

Note: Action buttons (RUN PLAN, STOP, VIEW RESULTS) are integrated per SOW-032.

#### 1.2 Profile Dropdown
- **Width:** 300px fixed
- **Height:** 64px
- **Opens upward** (dropup) to avoid clipping
- **Test ID:** `profile-dropdown-button`, `profile-dropdown-menu`

#### 1.3 Edit Button
- **Position:** After profile dropdown, before preset buttons
- **Icon:** Pencil icon (✏️)
- **Size:** 64x64px, rounded-lg
- **Styling:** `bg-gray-700 hover:bg-gray-600 text-white text-2xl`
- **Behavior:** Calls `onEditPlan()` when clicked
- **Test ID:** `edit-plan-icon-button`
- **Disabled state:** `bg-gray-700 text-gray-500 cursor-not-allowed` when `isRunning === true`
- **Aria:** `aria-label="Edit test plan"`

#### 1.4 Preset Buttons
- **Size:** min-width 90px, height 64px, rounded-lg
- **Content:** Icon + short label (e.g., "⚡ 5m", "🎬 10m", "🔁 60m")
- **Styling:** `bg-gray-700 hover:bg-gray-600 text-white text-base font-medium`
- **Selected:** `bg-blue-600 text-white`
- **Disabled:** `bg-gray-700 text-gray-500 cursor-not-allowed`
- **Test IDs:** `preset-btn-quick`, `preset-btn-video`, `preset-btn-long`
- **Gap:** 8px between buttons (gap-2)
- **Container Test ID:** `wide-preset-buttons`

### 2. Bottom Section Layout

#### 2.1 Split Layout
```jsx
{/* Middle Section - Log/Plot (flex to fill space) */}
<div className="flex gap-2 flex-1 min-h-0">
  {/* Live Log - 50% width */}
  <div className="w-1/2 min-h-0">
    <LiveLog entries={logEntries} maxEntries={100} />
  </div>
  {/* Throughput Plot - 50% width, load test only */}
  {config.mode === 'load' && (
    <div className="w-1/2 min-h-0">
      <ThroughputPlot ... />
    </div>
  )}
</div>
```

- **Live Log:** 50% width (`w-1/2`), left side
- **Throughput Plot:** 50% width (`w-1/2`), right side
- **Gap:** 8px (gap-2)
- **Production test:** Full-width LiveLog (no plot)

### 3. Throughput Plot Component

#### 3.1 Component: `ThroughputPlot.tsx`
**Location:** `packages/kiosk-ui/src/components/LoadTest/ThroughputPlot.tsx`

**Props Interface:**
```typescript
import type { ChannelMetrics } from './types';

export interface ThroughputDataPoint {
  timestamp: number;
  values: Record<string, number>; // channel name -> Mbps
}

// Kept for backwards compatibility (not actively used)
export interface ThroughputYAxisState {
  mode: 'auto' | 'fixed';
  fixedMax: number;
}

export interface ThroughputPlotProps {
  channelMetrics: ChannelMetrics[];      // Current metrics
  history: ThroughputDataPoint[];         // Historical data for plotting
  windowSize?: number;                    // seconds, default 60
  channelCount?: number;                  // How many channels to display (filters plot)
  yAxisState?: ThroughputYAxisState;      // Optional, not used (fixed at 1000)
  onYAxisChange?: (state: ThroughputYAxisState) => void; // Optional, not used
}
```

#### 3.2 Plot Features
- **Canvas-based rendering**
- **Dimensions:** Full width of container, fills parent height
- **Padding:** `{ top: 15, right: 45, bottom: 25, left: 45 }`
- **Background:** `#1f2937` (gray-800)
- **Y-axis:** Fixed at 1000 Mbps

#### 3.3 Visual Elements

**Channel Colors (5 channels supported):**
```typescript
export const CHANNEL_COLORS: Record<string, string> = {
  'CH 1': '#3B82F6', // blue-500
  'CH 2': '#10B981', // emerald-500
  'CH 3': '#F59E0B', // amber-500
  'CH 4': '#EF4444', // red-500
  'CH 5': '#8B5CF6', // violet-500
};
```

**Y-Axis:**
- Fixed at 1000 Mbps
- Label: "Mbps" at top-left
- Grid lines: 5 horizontal lines (gray-700: `#374151`)
- Label color: `#9ca3af` (gray-400)
- Font: `12px monospace`

**X-Axis:**
- Range: -windowSize seconds to "now"
- Grid lines: 6 vertical lines
- Labels: "-60s", "-50s", etc. to "now" (based on selected window)
- Label color: `#9ca3af` (gray-400)

**Data Lines:**
- Line width: 2px
- Connect consecutive points with lines
- Values clamped to plot area

**Data Points:**
- Circle radius: 3px
- Filled with channel color

**Time Window Dropdown (top-right of plot):**
- Small overlay button showing current window (e.g., "60s", "5m")
- Dropdown with options: 5s, 10s, 30s, 60s, 120s (2m), 300s (5m)
- **localStorage key:** `networktester:throughput-window`
- **Default:** 60 seconds
- **Test IDs:** `throughput-window-button`, `throughput-window-dropdown`, `throughput-window-option-{seconds}`

**Empty State:**
- When `history.length === 0`: Show centered text "No throughput data"
- Style: `text-gray-500`

#### 3.4 Data History Management
- History is managed by parent via `useThroughputHistory` hook
- Plot only renders what it receives
- Prune old data: handled by hook, not by plot component

### 4. State Management

#### 4.1 ThroughputHistory Hook
**File:** `packages/kiosk-ui/src/hooks/useThroughputHistory.ts`

```typescript
export interface UseThroughputHistoryOptions {
  windowSize?: number;  // default 60 seconds
  maxPoints?: number;   // default 120 (2 per second buffer)
}

export interface UseThroughputHistoryReturn {
  history: ThroughputDataPoint[];
  addDataPoint: (metrics: ChannelMetrics[]) => void;
  clearHistory: () => void;
}

export function useThroughputHistory(
  options: UseThroughputHistoryOptions = {}
): UseThroughputHistoryReturn {
  const { windowSize = 60, maxPoints = 120 } = options;
  // ... implementation
}
```

#### 4.2 Time Window State Persistence
- **localStorage key:** `networktester:throughput-window`
- **Default value:** `60` (seconds)
- **Valid options:** `[5, 10, 30, 60, 120, 300]`

### 5. Constants File
**File:** `packages/kiosk-ui/src/components/LoadTest/constants.ts`

```typescript
export const CHANNEL_COLORS: Record<string, string> = {
  'CH 1': '#3B82F6',
  'CH 2': '#10B981',
  'CH 3': '#F59E0B',
  'CH 4': '#EF4444',
  'CH 5': '#8B5CF6',
};

export const THROUGHPUT_Y_STEPS = [100, 250, 500, 750, 1000, 1500, 2000] as const;
export const DEFAULT_THROUGHPUT_Y_MAX = 1000;
export const THROUGHPUT_WINDOW_SIZE = 60;
export const THROUGHPUT_PLOT_HEIGHT = 280;
export const THROUGHPUT_PLOT_PADDING = { top: 15, right: 45, bottom: 25, left: 45 };
```

### 6. Test IDs Summary

| Element | Test ID |
|---------|---------|
| Profile dropdown button | `profile-dropdown-button` |
| Profile dropdown menu | `profile-dropdown-menu` |
| Edit plan icon button | `edit-plan-icon-button` |
| Wide preset buttons container | `wide-preset-buttons` |
| Quick preset button | `preset-btn-quick` |
| Video preset button | `preset-btn-video` |
| Long preset button | `preset-btn-long` |
| Throughput plot container | `throughput-plot` |
| Time window button | `throughput-window-button` |
| Time window dropdown | `throughput-window-dropdown` |
| Time window option | `throughput-window-option-{seconds}` |
| Start button | `start-button` |
| Stop button | `stop-button` |
| New test button | `new-test-button` |
| View results button | `view-results-button` |

### 7. Files Created/Modified

**Created:**
- `packages/kiosk-ui/src/components/LoadTest/ThroughputPlot.tsx`
- `packages/kiosk-ui/src/components/LoadTest/constants.ts`
- `packages/kiosk-ui/src/hooks/useThroughputHistory.ts`

**Modified:**
- `packages/kiosk-ui/src/components/LoadTest/TimelinePanel.tsx` - Controls row, WidePresetButtons, action buttons
- `packages/kiosk-ui/src/components/LoadTest/index.ts` - Export ThroughputPlot, constants
- `packages/kiosk-ui/src/components/TestPage/TestPageLayout.tsx` - 50/50 layout

### 8. Accessibility

- All buttons have `aria-label` attributes
- Plot container has `aria-label="Channel throughput time-series chart"`
- Time window dropdown has `aria-expanded` state
- Keyboard navigation: All controls tabbable
- Disabled states properly conveyed via native disabled attribute

### 9. Error Handling

**Empty State:**
- When `history.length === 0`: Display "No throughput data" centered in plot area

**localStorage Errors:**
- Wrap in try/catch, fall back to defaults
- Invalid data: Reset to defaults silently

### 10. Performance Considerations

- Canvas rendering for smooth performance
- Limit history to 120 data points
- Use `ResizeObserver` for responsive canvas sizing
- Cleanup observers on unmount

## Acceptance Criteria

1. [x] Controls row shows: Dropdown → Edit icon → Preset buttons → Time → Action buttons
2. [x] Edit icon button (✏️) calls `onEditPlan` when clicked
3. [x] Edit icon button disabled (grayed) when test is running
4. [x] Preset buttons show icon + duration text (e.g., "⚡ 5m")
5. [x] Preset buttons are min 90px wide, 64px tall
6. [x] Selected preset button has blue background
7. [x] Bottom section splits 50/50: Live Log left, Throughput Plot right
8. [x] Throughput plot shows channel lines with distinct colors (matching ChannelStatusTable)
9. [x] Time window dropdown allows selecting viewing window (5s to 5m)
10. [x] Time window persists in localStorage
11. [x] Plot updates when channelMetrics changes during test
12. [x] Plot shows "No throughput data" when history is empty
13. [x] Plot clears when new test starts (via clearHistory)
14. [x] All specified test IDs present and correct
15. [x] Dropdown opens upward (z-index working)
16. [x] Production test mode shows full-width Live Log (no plot)
17. [x] All controls are 64px height (touch-friendly)

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-01 | Claude | Initial SOW |
| 2.0 | 2026-01-10 | Claude | Updated to reflect implemented UI: removed Y-axis controls, added time window dropdown, updated button sizes to 64px, removed legend requirement, added action buttons per SOW-032 |
