# SOW-032: Load Test Layout Refactor - Merged Footer & Bottom Timeline

## Overview
Refactor the Load Test page layout to move the Test Profile section below the Log/Plot area and merge it with the footer, creating a more compact and intuitive layout.

## Target Environment
- **Display**: Fixed 1920x1080 kiosk touchscreen (Raspberry Pi)
- **Responsive**: Not required - fixed resolution only
- **Touch**: Primary input method

## Current State
```
┌─────────────────────────────────────────────────────────────────┐
│ Header (60px)                                                   │
├───────────────────────────────┬─────────────────────────────────┤
│ Visualization (260px)         │ Channel Status Table (260px)    │
├───────────────────────────────┴─────────────────────────────────┤
│ Test Profile Section (110px)                                    │
│ - "TEST PROFILE" header text                                    │
│ - Dropdown + Edit + Presets + Time (64px buttons)               │
│ - Timeline bar (28px)                                           │
├─────────────────────────────────────────────────────────────────┤
│ Log (flex) │ Plot (flex)                                        │
├─────────────────────────────────────────────────────────────────┤
│ Footer (80px) - RUN PLAN button (always rendered)               │
└─────────────────────────────────────────────────────────────────┘
```

**Note**: Currently `TestPageFooter` renders unconditionally for all modes (load test and production test). This SOW changes it to render conditionally.

## Target State
```
┌─────────────────────────────────────────────────────────────────┐
│ Header (60px)                                                   │
├───────────────────────────────┬─────────────────────────────────┤
│ Visualization (220px)         │ Channel Status Table (220px)    │
├───────────────────────────────┼─────────────────────────────────┤
│ Log (flex)                    │ Plot (flex)                     │
├───────────────────────────────┴─────────────────────────────────┤
│ Combined Profile/Footer Section (130px)                         │
│ - Timeline bar (full width, top) - 28px                         │
│ - Controls row: [Dropdown▲][Edit][5m][10m][60m]...[Time][RUN]   │
│   (64px buttons + padding)                                      │
└─────────────────────────────────────────────────────────────────┘
```

## Requirements

### REQ-001: Conditional Footer Rendering
- **Current**: `TestPageFooter` renders unconditionally in `TestPageLayout`
- **Target**: Footer only renders when `!config.showTimelinePanel` (Production Test)
- **Action**: Wrap `TestPageFooter` in conditional: `{!config.showTimelinePanel && <TestPageFooter />}`

### REQ-002: Move Timeline Section to Bottom
- **Current**: TimelinePanel renders between top row and log/plot in `TestPageLayout`
- **Target**: TimelinePanel renders after log/plot section, at bottom of main content
- **Action**: Reorder JSX elements in `TestPageLayout.tsx`

### REQ-003: Remove "TEST PROFILE" Header
- **Current**: `TimelinePanel` displays `<h3>TEST PROFILE</h3>` header text
- **Target**: No header text - saves vertical space
- **Action**: Remove the h3 element from `TimelinePanel`

### REQ-004: Invert Timeline Panel Internal Layout
- **Current Internal Layout**:
  1. Header row: "TEST PROFILE" | Dropdown | Edit | Presets | Spacer | Time
  2. Timeline bar (at bottom)
- **Target Internal Layout**:
  1. Timeline bar (at top, full width)
  2. Controls row: Dropdown | Edit | Presets | Spacer | Time | Action Button

**Note**: The timeline bar is already at the bottom of the component. The change inverts this so timeline is first, controls second.

### REQ-005: Integrate Action Button into Timeline Panel
- **Current**: RUN PLAN/STOP buttons in separate `TestPageFooter`
- **Target**: Action buttons integrated into TimelinePanel controls row (right side)
- **New Required Props** for TimelinePanel:
  ```typescript
  testState: 'idle' | 'running' | 'paused' | 'completed';  // Required
  canStartTest: boolean;                                     // Required
  onStartTest: () => void;                                   // Required
  onStopTest: () => void;                                    // Required
  onNewTest?: () => void;                                    // Optional
  onViewResults?: () => void;                                // Optional
  actionButtonLabel?: string;   // Default: "RUN PLAN"
  resultsButtonLabel?: string;  // Default: "VIEW RESULTS"
  ```

### REQ-006: Convert Dropdown to Dropup
- **Current**: Profile dropdown opens downward using `top-[68px]` positioning
- **Current Arrow**: Toggles `▲`/`▼` based on open state (▲ when open, ▼ when closed)
- **Target**: Dropdown opens upward using `bottom-[68px]` positioning
- **Target Arrow**: Keep toggle behavior (▲ when open, ▼ when closed)
- **Action**: Change CSS positioning from `top-[68px]` to `bottom-[68px]`
- **Clipping Prevention**: The log/plot area provides sufficient height (~400px+) for the dropup menu (~300px max). No dynamic flip needed.

### REQ-007: Reduce Top Row Height
- **Current**: Top row (Visualization + Table) is `h-[260px]`
- **Target**: Top row reduced to `h-[220px]`
- **Action**: Change class in `TestPageLayout`

### REQ-008: Timeline Panel Height
- **Current**: 110px fixed height
- **Target**: 130px fixed height
- **Calculation**: 28px (timeline) + 64px (buttons) + 24px (padding p-3) + 14px (gap) = 130px
- **Action**: Update height in `TestPageLayout`

### REQ-009: Z-Index Layering
- **Current Z-Index Scale**:
  - TimelinePanel container: `z-10`
  - Dropdown menu: `z-50`
  - Modals: `z-50`
- **Target**: No changes - existing z-50 sufficient for dropup overlay on log/plot
- **Action**: Verify dropup renders above log/plot area

### REQ-010: Button States in Timeline Panel
The action button area must render based on `testState`:

| State | Buttons | Styling |
|-------|---------|---------|
| idle | `[actionButtonLabel]` | Green bg, disabled if !canStartTest |
| running | `[STOP]` | Red bg |
| paused | `[RESUME]` `[STOP]` | Green + Red |
| completed | `[NEW TEST]` `[resultsButtonLabel]` | Gray + Blue |

**Button Dimensions**: `h-[64px] w-[160px]` (matches existing footer buttons scaled to 64px height)

### REQ-011: No Animations Required
- Layout changes occur on page load - no runtime transitions needed
- Dropdown/dropup appearance: instant (existing behavior)

### REQ-012: Accessibility for Dropup
- Keyboard navigation unchanged (arrow keys navigate list items)
- `aria-expanded` attribute already present on trigger
- Screen reader: no special announcement needed for menu direction

## File Changes

### TimelinePanel.tsx
1. Add new required props: `testState`, `canStartTest`, `onStartTest`, `onStopTest`
2. Add new optional props: `onNewTest`, `onViewResults`, `actionButtonLabel`, `resultsButtonLabel`
3. Remove `<h3>TEST PROFILE</h3>` header
4. Reorder: move timeline bar div before controls div
5. Add action buttons to controls row (right side, after time display)
6. Convert dropdown position: `top-[68px]` → `bottom-[68px]`

### TestPageLayout.tsx
1. Add conditional wrapper around `TestPageFooter`: `{!config.showTimelinePanel && ...}`
2. Move TimelinePanel JSX to after log/plot section
3. Reduce top row height: `h-[260px]` → `h-[220px]`
4. Update TimelinePanel container height: `h-[110px]` → `h-[130px]`
5. Pass new props to TimelinePanel:
   - `testState={testState}`
   - `canStartTest={canStartTest}`
   - `onStartTest={handleStartTestWithClear}`
   - `onStopTest={onStopTest}`
   - `onNewTest={onNewTest}`
   - `onViewResults={onViewResults}`
   - `actionButtonLabel={config.actionButtonLabel}`
   - `resultsButtonLabel={config.resultsButtonLabel}`

### TestPageFooter.tsx
- No changes (still used by Production Test mode)

## Visual Specifications

### Timeline Panel Internal Layout (130px total)
```
┌─────────────────────────────────────────────────────────────────────────┐
│ p-3 (12px padding)                                                      │
│ ┌─────────────────────────────────────────────────────────────────────┐ │
│ │ 🏁──────────●────────────●──────────────────────────────────────🏆 │ │
│ │                    Timeline Bar (h-[28px])                          │ │
│ └─────────────────────────────────────────────────────────────────────┘ │
│ gap-2 (8px)                                                             │
│ ┌─────────────────────────────────────────────────────────────────────┐ │
│ │ [GOOD▲] [✏️] [⚡5m] [📊10m] [📦60m]  <spacer>  ⏸0:00/5:00 [RUN]   │ │
│ │ w-200   w-64   w-70   w-70   w-70              text        w-160    │ │
│ │                    Controls Row (h-[64px])                          │ │
│ └─────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

### Dropup Menu Position
```
              ┌─────────────────────┐
              │ Quick Presets       │  ← Opens ABOVE trigger
              │ ─────────────────── │     using bottom-[68px]
              │ ⚡ Quick 5 min      │
              │ 📊 Standard 10 min  │
              │ 📦 Extended 60 min  │
              │ ─────────────────── │
              │ Saved Profiles      │
              │ ★ Production        │
              │ + Create New        │
              └──────────┬──────────┘
                         ▼ arrow points down to trigger
              [GOOD            ▲]  ← trigger shows ▲ when open
```

### Button Specifications
| Element | Height | Width | Notes |
|---------|--------|-------|-------|
| Dropdown trigger | 64px | 200px | Shows profile name |
| Edit button | 64px | 64px | Square, emoji icon |
| Preset buttons | 64px | 70px min | Icon + duration |
| Time display | - | auto | Text, vertically centered |
| Action button | 64px | 160px | RUN PLAN / STOP / etc |

## Testing Checklist
- [ ] Load Test page displays new layout (timeline at bottom)
- [ ] Timeline bar renders at top of bottom section
- [ ] Controls render below timeline bar
- [ ] Dropdown opens upward (dropup) using bottom positioning
- [ ] Dropup overlays on log/plot area without shifting content
- [ ] RUN PLAN button visible and starts test when clicked
- [ ] STOP button appears when test is running
- [ ] Time display shows elapsed/total correctly
- [ ] All preset buttons functional
- [ ] Edit button opens plan editor
- [ ] Production Test still uses separate footer (unchanged behavior)
- [ ] Top row (220px) fits visualization without clipping
- [ ] Channel status table fits without scrollbar
- [ ] No visual regressions on page load

## Dependencies
- SOW-028: Test Profile Panel (base implementation) - COMPLETE
- SOW-031: Throughput Plot - COMPLETE

## Acceptance Criteria
1. Load Test page renders with timeline section at bottom of main content
2. No separate footer visible on Load Test page
3. Action buttons (RUN PLAN/STOP/etc) integrated into timeline panel
4. Profile dropdown opens upward as dropup menu
5. Dropup menu overlays content without layout shift
6. All existing functionality preserved (profile selection, presets, edit, start/stop)
7. Production Test page continues to use separate footer (unaffected)
8. All test checklist items pass
