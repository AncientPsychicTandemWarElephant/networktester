# SOW-079: On-Screen Keyboard for Text Input

## Overview

Add an on-screen keyboard that appears when users tap text input fields on the Test Results page. The kiosk runs on a Raspberry Pi with a touchscreen and no physical keyboard, so users currently cannot enter text into the Asset ID, Device Type, or Notes fields.

## Problem Statement

The Test Results page has editable text fields for:
- Asset ID (e.g., "ROBOT-001")
- Device Type (e.g., "Argus Gen3")
- Notes (free-form text)

On the touchscreen kiosk, tapping these fields focuses them but provides no way to enter text. Users need an on-screen keyboard to input data.

## Solution

Implement a touch-friendly on-screen keyboard component that:
1. Appears when a text input is focused
2. Supports alphanumeric input, common symbols, and backspace
3. Has large touch targets suitable for finger input
4. Can be dismissed by tapping outside or pressing a done button
5. Positions itself to not obscure the active input field

## Design Specification

### Keyboard Layout

**Standard Layout (QWERTY):**
```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                     │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │  Currently editing: Asset ID                                            ✕   │   │
│  │  ┌─────────────────────────────────────────────────────────────────────┐    │   │
│  │  │ ROBOT-001█                                                          │    │   │
│  │  └─────────────────────────────────────────────────────────────────────┘    │   │
│  ├─────────────────────────────────────────────────────────────────────────────┤   │
│  │                                                                             │   │
│  │   [ 1 ][ 2 ][ 3 ][ 4 ][ 5 ][ 6 ][ 7 ][ 8 ][ 9 ][ 0 ][ - ][ ⌫ Backspace ]   │   │
│  │                                                                             │   │
│  │   [ Q ][ W ][ E ][ R ][ T ][ Y ][ U ][ I ][ O ][ P ][  Clear  ]            │   │
│  │                                                                             │   │
│  │    [ A ][ S ][ D ][ F ][ G ][ H ][ J ][ K ][ L ][ . ][ @ ]                 │   │
│  │                                                                             │   │
│  │   [ ⇧ ][ Z ][ X ][ C ][ V ][ B ][ N ][ M ][ _ ][ / ][   Done   ]          │   │
│  │                                                                             │   │
│  │                    [         Space Bar          ]                           │   │
│  │                                                                             │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                     │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

**Compact Layout (for short fields like Asset ID):**
```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                     │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │  Asset ID: [ ROBOT-001█                              ]  [ Clear ][ Done ]   │   │
│  ├─────────────────────────────────────────────────────────────────────────────┤   │
│  │  [ 1 ][ 2 ][ 3 ][ 4 ][ 5 ][ 6 ][ 7 ][ 8 ][ 9 ][ 0 ][ - ][ _ ][ ⌫ ]        │   │
│  │  [ Q ][ W ][ E ][ R ][ T ][ Y ][ U ][ I ][ O ][ P ][ . ][ @ ][ / ]        │   │
│  │  [ A ][ S ][ D ][ F ][ G ][ H ][ J ][ K ][ L ][ Z ][ X ][ C ][ V ]        │   │
│  │  [ ⇧ ][ B ][ N ][ M ][          Space          ][ ⇧ ]                      │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                     │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### Key Sizes

| Key Type | Width | Height |
|----------|-------|--------|
| Letter/Number | 50px | 50px |
| Backspace | 100px | 50px |
| Space | 200px | 50px |
| Shift | 70px | 50px |
| Done | 90px | 50px |
| Clear | 70px | 50px |

### Colors

| Element | Color |
|---------|-------|
| Key background | `bg-gray-700` |
| Key hover | `bg-gray-600` |
| Key active/press | `bg-gray-500` |
| Special key (Shift, Done) | `bg-blue-600` |
| Backspace | `bg-red-600/50` |
| Clear | `bg-yellow-600/50` |
| Keyboard background | `bg-gray-900` |
| Border | `border-gray-600` |

## Requirements

### REQ-1: OnScreenKeyboard Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/common/OnScreenKeyboard.tsx`

```typescript
export interface OnScreenKeyboardProps {
  value: string;
  onChange: (value: string) => void;
  onClose: () => void;
  label?: string;           // "Asset ID", "Device Type", etc.
  placeholder?: string;
  maxLength?: number;
  variant?: 'full' | 'compact';  // Full QWERTY or compact grid
}

export function OnScreenKeyboard({
  value,
  onChange,
  onClose,
  label,
  placeholder,
  maxLength = 100,
  variant = 'full',
}: OnScreenKeyboardProps) {
  // ...
}
```

### REQ-2: Keyboard State Management

```typescript
const [isShift, setIsShift] = useState(false);
const [currentValue, setCurrentValue] = useState(value);

// Key press handler
const handleKeyPress = (key: string) => {
  if (key === 'BACKSPACE') {
    setCurrentValue(prev => prev.slice(0, -1));
  } else if (key === 'SPACE') {
    setCurrentValue(prev => prev + ' ');
  } else if (key === 'SHIFT') {
    setIsShift(prev => !prev);
  } else if (key === 'CLEAR') {
    setCurrentValue('');
  } else if (key === 'DONE') {
    onChange(currentValue);
    onClose();
  } else {
    const char = isShift ? key.toUpperCase() : key.toLowerCase();
    if (currentValue.length < maxLength) {
      setCurrentValue(prev => prev + char);
    }
    // Auto-disable shift after one character (like mobile keyboards)
    if (isShift) setIsShift(false);
  }
};
```

### REQ-3: Keyboard Layout Definition

```typescript
const KEYBOARD_ROWS = [
  ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', 'BACKSPACE'],
  ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', 'CLEAR'],
  ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', '.', '@'],
  ['SHIFT', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', '_', '/', 'DONE'],
  ['SPACE'],
];

const KEY_WIDTHS: Record<string, string> = {
  'BACKSPACE': 'w-[100px]',
  'SPACE': 'w-[200px]',
  'SHIFT': 'w-[70px]',
  'DONE': 'w-[90px]',
  'CLEAR': 'w-[70px]',
  'DEFAULT': 'w-[50px]',
};
```

### REQ-4: Modal Overlay

The keyboard appears as a modal overlay:
- Dark semi-transparent backdrop (`bg-black/70`)
- Keyboard centered or bottom-anchored
- Click outside (on backdrop) dismisses keyboard
- ESC key dismisses keyboard (for development/testing)

```typescript
return (
  <div
    className="fixed inset-0 z-50 flex items-end justify-center bg-black/70"
    onClick={onClose}  // Close on backdrop click
  >
    <div
      className="bg-gray-900 border-t border-gray-600 p-4 w-full max-w-3xl"
      onClick={e => e.stopPropagation()}  // Prevent close when clicking keyboard
    >
      {/* Keyboard content */}
    </div>
  </div>
);
```

### REQ-5: Input Preview

Show the current input value at the top of the keyboard:

```typescript
<div className="mb-4">
  <label className="text-sm text-gray-400 mb-1 block">
    {label || 'Enter text'}
  </label>
  <div className="bg-gray-800 border border-gray-600 rounded-lg px-4 py-3 text-lg font-mono">
    {currentValue || <span className="text-gray-500">{placeholder}</span>}
    <span className="animate-pulse">█</span>  {/* Cursor */}
  </div>
</div>
```

### REQ-6: Integration with HeaderInfo Component

**File:** `/home/nicktrevean/PROJECTS/NETWORKTESTER/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx`

Add keyboard trigger to editable fields:

```typescript
const [keyboardField, setKeyboardField] = useState<'asset_id' | 'device_type' | 'notes' | null>(null);

// For each editable field, open keyboard on focus
<input
  type="text"
  value={assetId || ''}
  onFocus={() => setKeyboardField('asset_id')}
  readOnly  // Prevent native keyboard on mobile
  placeholder="Tap to enter..."
  className="..."
/>

{/* Render keyboard when field is active */}
{keyboardField === 'asset_id' && (
  <OnScreenKeyboard
    value={assetId || ''}
    onChange={(val) => {
      onAssetUpdate?.('asset_id', val);
    }}
    onClose={() => setKeyboardField(null)}
    label="Asset ID"
    placeholder="e.g., ROBOT-001"
    maxLength={50}
  />
)}
```

### REQ-7: Touch Feedback

Keys should provide immediate visual feedback:

```typescript
const [pressedKey, setPressedKey] = useState<string | null>(null);

<button
  onTouchStart={() => setPressedKey(key)}
  onTouchEnd={() => setPressedKey(null)}
  onMouseDown={() => setPressedKey(key)}
  onMouseUp={() => setPressedKey(null)}
  className={`
    ${KEY_WIDTHS[key] || KEY_WIDTHS.DEFAULT}
    h-[50px] rounded-lg font-bold transition-all
    ${pressedKey === key ? 'scale-95 brightness-75' : ''}
    ${getKeyColor(key)}
  `}
>
  {getKeyLabel(key)}
</button>
```

### REQ-8: Special Key Styling

```typescript
const getKeyColor = (key: string): string => {
  switch (key) {
    case 'DONE':
      return 'bg-blue-600 hover:bg-blue-500 text-white';
    case 'BACKSPACE':
      return 'bg-red-600/50 hover:bg-red-600 text-white';
    case 'CLEAR':
      return 'bg-yellow-600/50 hover:bg-yellow-600 text-white';
    case 'SHIFT':
      return isShift
        ? 'bg-blue-500 text-white'  // Active state
        : 'bg-gray-600 hover:bg-gray-500 text-white';
    case 'SPACE':
      return 'bg-gray-700 hover:bg-gray-600 text-gray-400';
    default:
      return 'bg-gray-700 hover:bg-gray-600 text-white';
  }
};

const getKeyLabel = (key: string): string => {
  switch (key) {
    case 'BACKSPACE': return '⌫';
    case 'SPACE': return 'Space';
    case 'SHIFT': return '⇧';
    case 'DONE': return 'Done';
    case 'CLEAR': return 'Clear';
    default: return isShift ? key.toUpperCase() : key.toLowerCase();
  }
};
```

### REQ-9: Notes Field - Multiline Support

For the Notes field, support multiline input:
- Add ENTER key to keyboard layout
- Display textarea instead of single-line input in preview
- Allow scrolling in preview area

```typescript
// Additional key for notes keyboard
const NOTES_KEYBOARD_ROWS = [
  ...KEYBOARD_ROWS.slice(0, -1),
  ['SHIFT', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', 'ENTER', 'DONE'],
  ['SPACE'],
];
```

### REQ-10: Auto-Save on Done

When user presses "Done":
1. Call `onChange` with final value
2. Close keyboard
3. Trigger save to backend (existing `onAssetUpdate` handler)

### REQ-11: Test IDs

| Element | Test ID |
|---------|---------|
| Keyboard overlay | `onscreen-keyboard` |
| Input preview | `keyboard-input-preview` |
| Done button | `keyboard-done-btn` |
| Clear button | `keyboard-clear-btn` |
| Backspace button | `keyboard-backspace-btn` |
| Shift button | `keyboard-shift-btn` |
| Individual keys | `keyboard-key-{key}` |

### REQ-12: Accessibility

- Keyboard traps focus while open
- ESC key closes keyboard
- `aria-label` on all keys
- `role="dialog"` on keyboard container
- `aria-modal="true"`

## Files to Create

| File | Description |
|------|-------------|
| `/packages/kiosk-ui/src/components/common/OnScreenKeyboard.tsx` | Main keyboard component |
| `/packages/kiosk-ui/src/components/common/KeyboardKey.tsx` | Individual key component (optional, can be inline) |

## Files to Modify

| File | Changes |
|------|---------|
| `/packages/kiosk-ui/src/components/TestResults/HeaderInfo.tsx` | Add keyboard state and trigger |
| `/packages/kiosk-ui/src/components/common/index.ts` | Export OnScreenKeyboard |

## UI Mockups

### Keyboard Open (Asset ID)
```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                     │
│                           (dimmed background)                                       │
│                                                                                     │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │  Asset ID                                                               ✕   │   │
│  │  ┌─────────────────────────────────────────────────────────────────────┐    │   │
│  │  │ ROBOT-001█                                                          │    │   │
│  │  └─────────────────────────────────────────────────────────────────────┘    │   │
│  │                                                                             │   │
│  │   [1] [2] [3] [4] [5] [6] [7] [8] [9] [0] [-]  [  ⌫  ]                     │   │
│  │   [Q] [W] [E] [R] [T] [Y] [U] [I] [O] [P]      [Clear]                     │   │
│  │    [A] [S] [D] [F] [G] [H] [J] [K] [L] [.] [@]                             │   │
│  │   [⇧] [Z] [X] [C] [V] [B] [N] [M] [_] [/]     [ Done ]                    │   │
│  │                  [        Space        ]                                    │   │
│  │                                                                             │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                     │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### Shift Active
```
Keys display uppercase: [A] [B] [C] ...
Shift button highlighted in blue
```

### Notes Field (Multiline)
```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│  Notes                                                                         ✕   │
│  ┌─────────────────────────────────────────────────────────────────────────────┐   │
│  │ Cable replaced on CH2.                                                      │   │
│  │ Retested - now passing.█                                                    │   │
│  │                                                                             │   │
│  └─────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                     │
│   [1] [2] [3] ... [⏎] [⌫]                                                         │
│   ...                                                                              │
└─────────────────────────────────────────────────────────────────────────────────────┘
  ⏎ = Enter/newline for notes
```

## Acceptance Criteria

1. [ ] Keyboard appears when tapping Asset ID field
2. [ ] Keyboard appears when tapping Device Type field
3. [ ] Keyboard appears when tapping Notes field
4. [ ] Typing updates preview in real-time
5. [ ] Backspace removes last character
6. [ ] Clear removes all text
7. [ ] Shift toggles uppercase (auto-disables after one char)
8. [ ] Space adds space character
9. [ ] Done saves value and closes keyboard
10. [ ] Tapping backdrop closes keyboard (discards changes)
11. [ ] X button closes keyboard (discards changes)
12. [ ] Keys have visible press feedback
13. [ ] Notes field supports Enter for newlines
14. [ ] Keyboard is centered/bottom-anchored appropriately
15. [ ] All keys are large enough for finger touch (50px minimum)

## Dependencies

- None

## Priority

High - Users cannot enter asset information without this feature.

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-15 | Claude | Initial SOW |
