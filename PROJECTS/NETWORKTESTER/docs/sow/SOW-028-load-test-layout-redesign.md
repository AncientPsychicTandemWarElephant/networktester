# SOW-028: Load Test Page Layout Redesign

## Overview
Redesign the Load Test page layout to improve visualization, usability, and information density. This is a **merge** with existing functionality - all current features must be preserved.

## Current State Analysis

### Existing Features to Preserve
- **ChannelCountPopup** - BRIX click opens simple channel count selector (1-5)
- **Profile Management** - Load profiles, create new, ProfileMenu dropdown
- **TimelineEditorPopup** - Edit plan with profile name, production toggle, per-channel config
- **ChannelStatusTable** - Shows channel configs and live metrics
- **AggregateDisplay** - Shows total throughput during/after test
- **LiveLog** - Real-time test activity log
- **Test State Machine** - idle → running → paused → completed
- **Action Buttons** - RUN PLAN, STOP, NEW TEST, VIEW RESULTS (state-dependent)
- **Agent Status** - Connection indicator in header
- **Back Navigation** - Return to main menu

### Current Layout Issues
1. DiagramPanel too cramped horizontally, text overflow
2. No Agent visualization - only shows Network Tester → Tether → BRIX
3. Timeline panel has insufficient vertical space
4. LiveLog shows only ~1-2 lines at a time
5. Profile dropdown clips long profile names
6. Separate ProfileSettingsPanel no longer needed (merged into TimelineEditorPopup)

---

## Specification

### 1. DiagramPanel Redesign

#### 1.1 New Vertical Layout
```
┌─────────────────────────────────────┐
│  ┌────────┐  ═TETHER═  ┌─────────┐  │
│  │NETWORK │  ●CONNECTED│  BRIX   │  │
│  │ TESTER │◀══════════▶│ MODULE  │  │
│  │  🖥️    │            │ [1][2][3]│  │
│  └────────┘            │  [4][5]  │  │
│                        │ [config] │  │
│                        └────┼────┘  │
│                             │       │
│                          ┌──┴──┐    │
│                          │lines│    │
│                          └──┬──┘    │
│                        ┌────┼────┐  │
│                        │  AGENT  │  │
│                        │ [1][2][3]│  │
│                        │  [4][5]  │  │
│                        └─────────┘  │
└─────────────────────────────────────┘
```

#### 1.2 Component Specifications

| Element | Width | Height | Notes |
|---------|-------|--------|-------|
| Container | 100% | ~280px | Increased from ~180px |
| Network Tester box | 100px | 80px | Blue border, icon + label |
| Tether section | flex | 40px | Line + status label |
| BRIX Module box | 140px | 100px | Green/orange border, channel grid, "tap to configure" inside |
| Channel connection lines | - | 40px | Vertical lines from BRIX channels to Agent channels |
| Agent box | 140px | 90px | Gray border, channel grid, "AGENT" label |

#### 1.3 Channel Connection Lines
- Draw vertical lines from each BRIX channel indicator down to corresponding Agent channel
- Lines colored based on channel active state:
  - Active: `border-green-500` or `border-orange-500` (during test)
  - Inactive: `border-gray-600`
- Visual guide showing physical cabling relationship

#### 1.4 Props Interface (UPDATED)
```typescript
interface DiagramPanelProps {
  channels: ChannelDisplayState[];
  tetherStatus: TetherStatus;
  onBrixClick?: () => void;
  brixClickable?: boolean;
  activeColor?: 'green' | 'orange';
  statusLabelOverride?: string;
  // NEW - Agent visualization
  showAgent?: boolean;              // Default: true
  agentConnected?: boolean;         // From useAgentStatus
}
```

#### 1.5 Agent Box Behavior
- Agent channels mirror BRIX channel states (1:1 mapping, same `channels` prop)
- Agent box is NOT clickable (display only)
- Agent label: "AGENT" when `agentConnected=true`, "AGENT (OFFLINE)" when false
- Agent channel colors follow same `activeColor` prop as BRIX
- Agent box has gray border (`border-gray-500`) regardless of active state

#### 1.6 Connection Line Specifications
- Lines drawn as div elements with absolute positioning
- Each BRIX channel indicator connects to corresponding Agent channel below
- Lines only drawn for channels where index < `channelCount` (from parent state)
- Line styling:
  - Active channel: `bg-green-500` (or `bg-orange-500` during test)
  - Inactive channel: `bg-gray-600`
  - Width: 2px
  - Straight vertical paths
- Lines contained within the diagram container (no overflow)

---

### 2. Page Layout Restructure

#### 2.1 Overall Layout
```
┌──────────────────────────────────────────────────────────┐
│ HEADER (60px)                                            │
├────────────────────────────┬─────────────────────────────┤
│ DiagramPanel (50%)         │ ChannelStatusTable (50%)    │
│ Height: ~280px             │ Height: auto (matches)      │
├────────────────────────────┴─────────────────────────────┤
│ TimelinePanel - FULL WIDTH                               │
│ Height: ~120px (increased)                               │
├──────────────────────────────────────────────────────────┤
│ LiveLog - FULL WIDTH                                     │
│ Height: flex-1 (fills remaining, min ~150px)             │
├──────────────────────────────────────────────────────────┤
│ FOOTER (80px)                                            │
└──────────────────────────────────────────────────────────┘
```

#### 2.2 Layout Changes Summary
| Section | Before | After |
|---------|--------|-------|
| Diagram + ChannelStatus | Side by side, cramped | Side by side, taller diagram |
| Timeline + LiveLog | Side by side (45%/55%) | **Stacked vertically, full width** |
| Timeline height | ~80px | ~120px |
| LiveLog height | ~80px (1-2 lines) | flex-1 (~150px+, 6-8 lines) |

---

### 3. Footer Redesign

#### 3.1 New Footer Layout
```
┌──────────────────────────────────────────────────────────────────────────┐
│ [▼ Profile Name Here...    ] [Recent1] [Recent2] [Recent3]   [RUN PLAN] │
│     (280px wide dropdown)      (quick-load buttons)          (200px)    │
└──────────────────────────────────────────────────────────────────────────┘
```

#### 3.2 Component Specifications

| Element | Width | Notes |
|---------|-------|-------|
| Profile Dropdown | 280px | Increased from ~180px, shows full profile name |
| Recent Profile Buttons | 100px each | Max 3 buttons, shows truncated name |
| Gap | flex | Pushes action button right |
| Action Button | 200px | RUN PLAN / STOP / NEW TEST + VIEW RESULTS |

#### 3.3 Removed Elements
- **ProfileSettings button (⚙)** - Functionality merged into TimelineEditorPopup
- **ProfileSettingsPanel modal** - No longer needed

#### 3.4 Recent Profiles Feature
```typescript
interface RecentProfile {
  id: string;
  name: string;  // Truncated to ~12 chars for button display
}

// ProfileStorage addition:
interface ProfileStorage {
  // ... existing fields
  recentProfileIds: string[];  // NEW - max 5 entries, most recent first
}
```

**Behavior:**
- Track `recentProfileIds` in ProfileStorage (max 5 entries)
- Add to recentProfileIds when profile is loaded (dedupe, most recent first)
- Display up to 3 recent profiles (excluding currently loaded profile)
- If fewer than 3 exist after excluding current, show only available
- If 0 recent profiles available, hide quick-load buttons entirely
- Storage migration: existing storage gets empty `recentProfileIds: []`
- Button truncation: Show first 10 chars + "..." if name exceeds 12 chars

#### 3.5 ProfileSettingsPanel Migration
**Current functionality in ProfileSettingsPanel:**
- Profile renaming → Already in TimelineEditorPopup
- Production profile toggle → Already in TimelineEditorPopup
- "Use as Template" (duplicate) → **Add to TimelineEditorPopup footer**
- "Delete Profile" → **Add to TimelineEditorPopup footer with confirmation**

**TimelineEditorPopup footer update:**
```
[Use as Template]  [Delete Profile]           [DONE]
     (gray)           (red, confirms)         (green)
```

---

### 4. Preserved Features Checklist

| Feature | Status | Notes |
|---------|--------|-------|
| ChannelCountPopup | ✅ Preserve | Opens on BRIX click |
| ProfileMenu dropdown | ✅ Preserve | Wider, in footer |
| TimelineEditorPopup | ✅ Preserve | Already redesigned in previous work |
| ChannelStatusTable | ✅ Preserve | Same position, right side |
| AggregateDisplay | ✅ Preserve | Shows during/after test above ChannelStatusTable |
| LiveLog | ✅ Preserve | More vertical space |
| TimelinePanel | ✅ Preserve | Full width, more vertical space |
| Test state buttons | ✅ Preserve | RUN/STOP/NEW/RESULTS based on state |
| Agent status header | ✅ Preserve | Top right |
| Back button | ✅ Preserve | Top left |
| Profile auto-save | ✅ Preserve | Existing useEffect logic |
| Keyboard shortcuts | ✅ Preserve | Escape handling, etc. |

---

### 5. Implementation Steps

1. **DiagramPanel.tsx** - Complete rewrite with vertical layout
   - Add Agent box below BRIX
   - Add channel connection lines
   - Fix text overflow issues
   - Increase container height

2. **LoadTest/index.tsx** - Layout restructure
   - Change Timeline + LiveLog from side-by-side to stacked
   - Remove ProfileSettings button and modal
   - Update footer with wider dropdown + recent profiles
   - Adjust flex layout for new heights

3. **ProfileMenu.tsx** - Increase width
   - Change button/dropdown width to 280px
   - Ensure full profile name displays

4. **Add Recent Profiles** - New feature
   - Track recently loaded profiles
   - Render quick-load buttons in footer
   - Handle click to load profile

---

### 6. File Changes

| File | Change Type |
|------|-------------|
| `components/shared/DiagramPanel.tsx` | Major rewrite |
| `pages/LoadTest/index.tsx` | Layout restructure |
| `components/LoadTest/ProfileMenu.tsx` | Width increase |
| `hooks/useProfiles.ts` | Add recent profiles tracking (optional) |

---

### 7. Acceptance Criteria

**DiagramPanel:**
- [ ] Shows Network Tester → Tether → BRIX vertically stacked with Agent below
- [ ] Agent box shows "AGENT" label with 5 channel indicators
- [ ] Channel connection lines visible between BRIX and Agent channels
- [ ] Lines colored based on channel active state (green/orange active, gray inactive)
- [ ] All text fits within component boundaries (no overflow/clipping)
- [ ] "tap to configure" text inside BRIX box, not outside
- [ ] Agent shows "(OFFLINE)" suffix when agentConnected=false

**Page Layout:**
- [ ] Timeline panel full width with ~120px height
- [ ] LiveLog full width, shows 6-8 lines minimum (~150px+)
- [ ] Timeline and LiveLog stacked vertically (not side-by-side)

**Footer:**
- [ ] Profile dropdown width is 280px
- [ ] Profile dropdown shows full profile name without clipping
- [ ] Recent profile buttons appear (up to 3) when profiles exist
- [ ] Recent profile buttons excluded current profile
- [ ] Clicking recent profile loads it immediately
- [ ] ProfileSettings button (⚙) removed from footer

**TimelineEditorPopup:**
- [ ] "Use as Template" button added to footer
- [ ] "Delete Profile" button added with confirmation dialog
- [ ] Profile name and production toggle still functional

**General:**
- [ ] All existing features preserved and functional
- [ ] Responsive to test state changes (idle/running/completed)
- [ ] No console errors during normal operation

---

### 8. Implementation Notes

**Dependency on SOW-029:** This SOW describes layout changes. If SOW-029 (Page Unification) is implemented, these layout specifications should be applied to the shared `TestPageLayout` component rather than directly to `LoadTest/index.tsx`.

**Recommended Implementation Order:**
1. Implement SOW-029 shared architecture first
2. Apply SOW-028 layout specifications to TestPageLayout
3. Both pages automatically receive the new layout
