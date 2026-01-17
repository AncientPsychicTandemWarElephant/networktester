# sow-286-001: FlowchartCanvas State Type Color Integration

## Problem Statement

When changing a system state's `stateType` (e.g., from OPERATIONAL to FAULT), the change saves to the database correctly, but the node box in the FlowchartCanvas **does not visually update** to reflect the state type's color scheme.

## Current State Analysis

### What We Have

**1. STATE_TYPE_META (shared types) - Already Defined:**
```typescript
export const STATE_TYPE_META = {
  OPERATIONAL: { label: 'Operational', color: '#059669', bgColor: '#ecfdf5', icon: '✓' },
  INITIAL:     { label: 'Initial',     color: '#2563eb', bgColor: '#eff6ff', icon: '○' },
  FAULT:       { label: 'Fault',       color: '#dc2626', bgColor: '#fef2f2', icon: '⚠' },
  EMERGENCY:   { label: 'Emergency',   color: '#7c2d12', bgColor: '#fff7ed', icon: '🛑' },
  TRANSITION:  { label: 'Transition',  color: '#7c3aed', bgColor: '#f5f3ff', icon: '↔' },
  MAINTENANCE: { label: 'Maintenance', color: '#ca8a04', bgColor: '#fefce8', icon: '🔧' },
};
```

**2. SystemStateNode Component - Current Issues:**
- Line 36: Uses hardcoded `backgroundColor: '#ffffff'` (always white)
- Line 37: Uses hardcoded border color (`#3b82f6` on hover, `#e5e7eb` default)
- Lines 87-104: Only uses `colorCode` field (user emoji/color), NOT `stateType`
- **Does NOT import or use STATE_TYPE_META**

**3. FlowchartCanvas MiniMap - Current Issues:**
- Lines 443-445: Only uses `colorCode` for node color, ignores `stateType`
```typescript
nodeColor={(node) => {
  const state = node.data?.state as SystemStateResponse;
  return state?.colorCode?.startsWith('#') ? state.colorCode : '#3b82f6';
}}
```

**4. SystemStatesPage Stats Cards - Working Correctly:**
- Uses `STATE_TYPE_META` for colored stat cards by state type
- This is the expected behavior we want to replicate in the flowchart

## Design Options

### Option A: State Type as Primary Color (Recommended) ✅ IMPLEMENTED

**Concept:** The node box background/border color is determined by `stateType`, while `colorCode` remains as an optional icon/emoji inside the node.

**Visual Design:**
```
┌─────────────────────────────────────┐
│  ┌───┐                              │  ← Border color from stateType
│  │ 🔧│  GRINDING                    │  ← Icon from colorCode (emoji)
│  └───┘  Active grinding operation   │
│                                     │  ← Background from stateType bgColor
│  ⚡ HIGH  🏃 FAST  🔧 Tool          │
│  ┌────────────────────────┐         │
│  │ OPERATIONAL          ✓ │         │  ← State type badge with icon
│  └────────────────────────┘         │
└─────────────────────────────────────┘
```

**Implementation:**
1. Import `STATE_TYPE_META` and `StateType` in SystemStateNode
2. Use `state.stateType` to determine:
   - `backgroundColor` → `STATE_TYPE_META[stateType].bgColor`
   - `borderColor` → `STATE_TYPE_META[stateType].color`
3. Add state type badge at bottom of node
4. Keep `colorCode` for the icon square (emoji or custom color)

**Pros:**
- Clear visual differentiation of state types
- Follows FMEA methodology (fault states visually distinct)
- Consistent with stats cards on SystemStatesPage
- `colorCode` still useful for user customization

**Cons:**
- Slightly more complex node design
- May need to adjust hover states

---

### Option B: State Type Badge Only

**Concept:** Keep node appearance as-is, but add a prominent state type badge/ribbon.

**Visual Design:**
```
┌─────────────────────────────────────┐
│ FAULT ⚠                             │  ← Colored ribbon at top
├─────────────────────────────────────┤
│  ┌───┐                              │
│  │ 🔧│  GRINDING                    │
│  └───┘  Active grinding operation   │
│                                     │
│  ⚡ HIGH  🏃 FAST  🔧 Tool          │
└─────────────────────────────────────┘
```

**Implementation:**
1. Add colored banner/ribbon at top of node
2. Banner color from `STATE_TYPE_META[stateType].color`
3. Banner shows label + icon

**Pros:**
- Minimal change to existing design
- Clear state type indication

**Cons:**
- Less visually impactful than full background color
- Fault states don't "pop" as much

---

### Option C: Hybrid - Background Tint + Badge

**Concept:** Subtle background tint from state type + small badge indicator.

**Visual Design:**
```
┌─────────────────────────────────────┐
│  ┌───┐                        [⚠]  │  ← Small badge in corner
│  │ 🔧│  GRINDING                    │
│  └───┘  Active grinding operation   │
│                                     │  ← Subtle background tint
│  ⚡ HIGH  🏃 FAST  🔧 Tool          │
└─────────────────────────────────────┘
     ↑ Border color from stateType
```

**Pros:**
- Subtle but clear
- Works well with various colorCode choices

**Cons:**
- May be too subtle for quick scanning

---

### Option D: Border Color Only

**Concept:** Only change the border color based on state type.

**Implementation:**
- `borderColor` → `STATE_TYPE_META[stateType].color`
- Thicker border (3-4px) for visibility
- Keep white background

**Pros:**
- Minimal visual change
- Easy to implement

**Cons:**
- May not be distinctive enough
- Doesn't leverage the nice bgColor we defined

---

## Recommendation

**Option A (State Type as Primary Color)** is recommended because:

1. **FMEA Methodology:** Fault states should be immediately visually distinct (red background stands out)
2. **Consistency:** Matches the stats cards already implemented in SystemStatesPage
3. **Existing Work:** We already defined `bgColor` and `color` in STATE_TYPE_META - let's use them!
4. **User Feedback:** The whole point of sow-286 was to make state types meaningful - visual differentiation completes that goal

## Implementation Scope

### Files Modified

1. **`SystemStateNode.tsx`**
   - Import `STATE_TYPE_META`, `StateType` from shared
   - Update background color logic to use `typeMeta.bgColor`
   - Update border color logic to use `typeMeta.color` (50% opacity default, full on hover)
   - Add state type badge at bottom showing label + icon
   - Update connection handle colors on hover

2. **`FlowchartCanvas.tsx`**
   - Import `STATE_TYPE_META`, `StateType` from shared
   - Update MiniMap `nodeColor` function to use stateType color

### Estimated Effort

- SystemStateNode updates: 30-45 mins
- FlowchartCanvas MiniMap: 10 mins
- Testing & polish: 15-20 mins
- **Total: ~1 hour**

---

## Implementation Complete ✅

**Date:** 2025-11-25

### Changes Made

#### SystemStateNode.tsx
1. Added imports: `STATE_TYPE_META`, `StateType` from `@fmeastudio/shared`
2. Get state type metadata at start of component:
   ```typescript
   const stateType = state.stateType as StateType;
   const typeMeta = STATE_TYPE_META[stateType] || STATE_TYPE_META[StateType.OPERATIONAL];
   ```
3. Updated node container styling:
   - `backgroundColor` now uses `typeMeta.bgColor` (e.g., light red for FAULT)
   - `border` now uses `typeMeta.color` with 50% opacity default, full color on hover
4. Updated connection handles to use `typeMeta.color` on hover
5. Added state type badge at bottom of node showing icon + label

#### FlowchartCanvas.tsx
1. Added imports: `STATE_TYPE_META`, `StateType` from `@fmeastudio/shared`
2. Updated MiniMap `nodeColor` to use state type color instead of colorCode

### Visual Result

Nodes now display with:
- **Background color** from state type (green tint for Operational, red tint for Fault, etc.)
- **Border color** from state type (green for Operational, red for Fault, etc.)
- **State type badge** at bottom showing the classification (e.g., "✓ OPERATIONAL", "⚠ FAULT")
- **MiniMap** shows nodes colored by state type for quick visual scanning

### TypeScript Check

✅ All type checks pass (`pnpm typecheck`)
