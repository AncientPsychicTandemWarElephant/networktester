# SOW-090: Touchscreen Input Accessibility

## Overview
Make all user input elements touchscreen-friendly by adding increment/decrement buttons to number inputs and ensuring text inputs trigger the on-screen keyboard.

## Problem Statement
The kiosk UI runs on a touchscreen device but many input elements are not optimized for touch:
1. 25 number inputs lack +/- buttons for easy value adjustment
2. 2 text inputs don't trigger the on-screen keyboard
3. 2 range sliders have small thumb targets

## Requirements

### REQ-1: Create TouchNumberInput Component
**File:** `packages/kiosk-ui/src/components/common/TouchNumberInput.tsx`

Create a reusable number input component with large touch-friendly +/- buttons.

**Props Interface:**
```typescript
interface TouchNumberInputProps {
  value: number;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
  step?: number;
  unit?: string;           // e.g., "Mbps", "%", "ms"
  label?: string;          // Optional label above input
  disabled?: boolean;
  className?: string;
  size?: 'sm' | 'md' | 'lg';  // sm=44px, md=52px, lg=60px height
}
```

**Visual Requirements:**
- [ ] Buttons minimum 44x44px touch target (WCAG 2.1 AA)
- [ ] `-` button on left, `+` button on right
- [ ] Number display in center with unit suffix
- [ ] Visual feedback on button press (scale/color change)
- [ ] Disabled state styling
- [ ] Support for decimal values (step=0.1)

**Behavior Requirements:**
- [ ] Long-press on +/- for continuous increment (200ms interval)
- [ ] Respect min/max bounds
- [ ] Step value controls increment amount

### REQ-2: Apply TouchNumberInput to ProfileEditor/SettingsTab
**File:** `packages/kiosk-ui/src/components/ProfileEditor/SettingsTab.tsx`

Replace 10 number inputs with TouchNumberInput:

| Line | Input | Min | Max | Step | Unit |
|------|-------|-----|-----|------|------|
| 89-98 | Test Duration | 10 | 3600 | 10 | s |
| 123-131 | Bulk TCP Min Throughput | 0 | 10000 | 50 | Mbps |
| 135-145 | Bulk TCP Max Retransmit | 0 | 100 | 0.1 | % |
| 153-161 | Video Max Jitter | 0 | 100 | 1 | ms |
| 165-175 | Video Max Loss | 0 | 100 | 0.1 | % |
| 178-187 | Video Burst Loss | 0 | 100 | 1 | pkts |
| 195-204 | Lidar Max Packet Loss | 0 | 100 | 0.1 | % |
| 208-218 | Lidar Max Out-of-Order | 0 | 100 | 0.1 | % |
| 226-235 | RS485 Max RTT | 0 | 1000 | 1 | ms |
| 238-247 | RS485 Max Jitter | 0 | 100 | 1 | % |

**Acceptance Criteria:**
- [ ] All 10 inputs replaced with TouchNumberInput
- [ ] Each input has appropriate min/max/step/unit
- [ ] Values persist correctly to profile settings

### REQ-3: Apply TouchNumberInput to InterferenceTest/ConfigScreen
**File:** `packages/kiosk-ui/src/pages/InterferenceTest/ConfigScreen.tsx`

Replace 5 number inputs:

| Line | Input | Min | Max | Step | Unit |
|------|-------|-----|-----|------|------|
| 56-65 | Link Speed | 1 | 10000 | 100 | Mbps |
| 100-109 | Auto Ramp Start | 0 | 100 | 5 | % |
| 114-123 | Auto Ramp End | 0 | 100 | 5 | % |
| 128-137 | Auto Ramp Step | 1 | 50 | 1 | % |
| 142-151 | Auto Ramp Interval | 1 | 60 | 1 | s |

**Acceptance Criteria:**
- [ ] All 5 inputs replaced with TouchNumberInput
- [ ] Values update config state correctly

### REQ-4: Apply TouchNumberInput to LoadTest/ChannelConfigPopup
**File:** `packages/kiosk-ui/src/components/LoadTest/ChannelConfigPopup.tsx`

Replace 3 number inputs:

| Line | Input | Min | Max | Step | Unit |
|------|-------|-----|-----|------|------|
| 258-268 | Burst Interval | 0.1 | 60 | 0.1 | s |
| 328-337 | Fixed Bandwidth | 1 | 10000 | 50 | Mbps |
| 342-351 | Bandwidth Percentage | 1 | 100 | 5 | % |

**Acceptance Criteria:**
- [ ] All 3 inputs replaced with TouchNumberInput
- [ ] Burst interval supports decimal (0.1 step)

### REQ-5: Apply TouchNumberInput to ProfileEditor/ChannelCard
**File:** `packages/kiosk-ui/src/components/ProfileEditor/ChannelCard.tsx`

Replace 5 number inputs:

| Line | Input | Min | Max | Step | Unit |
|------|-------|-----|-----|------|------|
| 142-150 | Bulk TCP Threshold | 0 | 10000 | 50 | Mbps |
| 198-207 | Custom Bandwidth | 1 | 10000 | 50 | Mbps |
| 213-223 | Custom Packet Size | 64 | 65535 | 100 | bytes |
| 246-262 | Burst-On Duration | 1 | 10000 | 10 | ms |
| 255-264 | Burst-Off Duration | 1 | 10000 | 10 | ms |
| 270-278 | Rotation Rate | 1 | 100 | 1 | Hz |

**Acceptance Criteria:**
- [ ] All 6 inputs replaced with TouchNumberInput
- [ ] Custom config values update correctly

### REQ-6: Apply TouchNumberInput to ProfileEditor/TimelineTab
**File:** `packages/kiosk-ui/src/components/ProfileEditor/TimelineTab.tsx`

Replace 1 number input:

| Line | Input | Min | Max | Step | Unit |
|------|-------|-----|-----|------|------|
| 96-102 | Event Time | 0 | 86400 | 5 | s |

**Acceptance Criteria:**
- [ ] Event time input replaced with TouchNumberInput
- [ ] Timeline events update with new time values

### REQ-7: Export TouchNumberInput from Common Index
**File:** `packages/kiosk-ui/src/components/common/index.ts`

**Acceptance Criteria:**
- [ ] `TouchNumberInput` exported from index
- [ ] Component available for import: `import { TouchNumberInput } from '../common'`

## Files to Create

| File | Purpose |
|------|---------|
| `src/components/common/TouchNumberInput.tsx` | New touch-friendly number input component |

## Files to Modify

| File | Changes |
|------|---------|
| `src/components/common/index.ts` | Export TouchNumberInput |
| `src/components/ProfileEditor/SettingsTab.tsx` | Replace 10 inputs |
| `src/pages/InterferenceTest/ConfigScreen.tsx` | Replace 5 inputs |
| `src/components/LoadTest/ChannelConfigPopup.tsx` | Replace 3 inputs |
| `src/components/ProfileEditor/ChannelCard.tsx` | Replace 6 inputs |
| `src/components/ProfileEditor/TimelineTab.tsx` | Replace 1 input |

## Testing

### Visual Testing
- [ ] All +/- buttons are at least 44x44px
- [ ] Buttons have visible hover/active states
- [ ] Unit labels display correctly
- [ ] Disabled state is visually distinct

### Functional Testing
- [ ] Single tap increments/decrements by step amount
- [ ] Long-press continuously changes value
- [ ] Min/max bounds are respected
- [ ] Decimal values work correctly (step=0.1)
- [ ] Values persist to parent state

### Accessibility Testing
- [ ] Touch targets meet WCAG 2.1 AA (44x44px minimum)
- [ ] Keyboard navigation works (arrow keys)
- [ ] Screen reader announces value changes

## Out of Scope
- On-screen keyboard for text inputs (existing implementation sufficient)
- Range slider thumb enlargement (low priority)
- Touch keyboard consolidation (deferred)

## Success Criteria
- [ ] TouchNumberInput component created with all specified props
- [ ] All 25 number inputs replaced across 6 files
- [ ] TypeScript compilation passes
- [ ] All inputs functional on touchscreen
- [ ] No regression in existing functionality
