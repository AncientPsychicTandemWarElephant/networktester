// SOW-079 Part A: On-Screen Keyboard Component
// REQ-A1 through REQ-A11

import { useState, useEffect, useRef } from 'react';

export interface OnScreenKeyboardProps {
  initialValue?: string;           // Starting value for the input
  onDone: (value: string) => void; // Called when user taps "Done" - returns final value
  onCancel: () => void;            // Called when user taps backdrop or "Cancel"
  label?: string;                  // "Asset ID", "Device Type", etc.
  placeholder?: string;
  maxLength?: number;
  variant?: 'full' | 'notes';      // Full QWERTY or notes (with Enter key)
}

// REQ-A3: Keyboard Layout Definition
const KEYBOARD_ROWS = [
  ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', 'BACKSPACE'],
  ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', 'CLEAR'],
  ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', '.', '@'],
  ['SHIFT', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', '_', '/', 'DONE'],
  ['SPACE'],
];

// REQ-A9: Notes keyboard with Enter key
const NOTES_KEYBOARD_ROWS = [
  ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', 'BACKSPACE'],
  ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', 'CLEAR'],
  ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', '.', '@'],
  ['SHIFT', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', 'ENTER', 'DONE'],
  ['SPACE'],
];

const KEY_WIDTHS: Record<string, string> = {
  'BACKSPACE': 'w-[100px]',
  'SPACE': 'w-[300px]',
  'SHIFT': 'w-[70px]',
  'DONE': 'w-[90px]',
  'CLEAR': 'w-[70px]',
  'ENTER': 'w-[70px]',
  'DEFAULT': 'w-[50px]',
};

export function OnScreenKeyboard({
  initialValue = '',
  onDone,
  onCancel,
  label,
  placeholder,
  maxLength = 100,
  variant = 'full',
}: OnScreenKeyboardProps) {
  // REQ-A2: Keyboard State Management
  const [isShift, setIsShift] = useState(false);
  const [currentValue, setCurrentValue] = useState(initialValue);
  const [pressedKey, setPressedKey] = useState<string | null>(null);
  const keyboardRef = useRef<HTMLDivElement>(null);

  // Choose keyboard layout based on variant
  const rows = variant === 'notes' ? NOTES_KEYBOARD_ROWS : KEYBOARD_ROWS;

  // REQ-A2: Key press handler
  const handleKeyPress = (key: string) => {
    if (key === 'BACKSPACE') {
      setCurrentValue(prev => prev.slice(0, -1));
    } else if (key === 'SPACE') {
      if (currentValue.length < maxLength) {
        setCurrentValue(prev => prev + ' ');
      }
    } else if (key === 'SHIFT') {
      setIsShift(prev => !prev);
    } else if (key === 'CLEAR') {
      setCurrentValue('');
    } else if (key === 'DONE') {
      onDone(currentValue);
    } else if (key === 'ENTER') {
      if (currentValue.length < maxLength) {
        setCurrentValue(prev => prev + '\n');
      }
    } else {
      const char = isShift ? key.toUpperCase() : key.toLowerCase();
      if (currentValue.length < maxLength) {
        setCurrentValue(prev => prev + char);
      }
      // Auto-disable shift after one character (like mobile keyboards)
      if (isShift) setIsShift(false);
    }
  };

  // REQ-A8: Special Key Styling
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
      case 'ENTER':
        return 'bg-green-600/50 hover:bg-green-600 text-white';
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
      case 'ENTER': return '↵';
      default: return isShift ? key.toUpperCase() : key.toLowerCase();
    }
  };

  // Handle ESC key for development/testing
  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onCancel();
      }
    };
    window.addEventListener('keydown', handleEsc);
    return () => window.removeEventListener('keydown', handleEsc);
  }, [onCancel]);

  // REQ-A4: Modal Overlay
  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-black/70"
      onClick={onCancel}  // Cancel on backdrop click (discards changes)
      data-testid="onscreen-keyboard"
    >
      <div
        ref={keyboardRef}
        className="bg-gray-900 border-t border-gray-600 p-4 w-full max-w-3xl"
        onClick={e => e.stopPropagation()}  // Prevent close when clicking keyboard
      >
        {/* REQ-A5: Input Preview */}
        <div className="mb-4" data-testid="keyboard-input-preview">
          <label className="text-sm text-gray-400 mb-1 block">
            {label || 'Enter text'}
          </label>
          <div className="bg-gray-800 border border-gray-600 rounded-lg px-4 py-3 text-lg font-mono min-h-[50px] max-h-[100px] overflow-y-auto whitespace-pre-wrap">
            {currentValue || <span className="text-gray-500">{placeholder}</span>}
            <span className="animate-pulse text-blue-400">█</span>
          </div>
          {maxLength && (
            <div className="text-xs text-gray-500 mt-1 text-right">
              {currentValue.length} / {maxLength}
            </div>
          )}
        </div>

        {/* Keyboard rows */}
        <div className="space-y-2">
          {rows.map((row, rowIndex) => (
            <div key={rowIndex} className="flex justify-center gap-1">
              {row.map((key) => (
                // REQ-A7: Touch Feedback
                <button
                  key={key}
                  onTouchStart={() => setPressedKey(key)}
                  onTouchEnd={() => {
                    setPressedKey(null);
                    handleKeyPress(key);
                  }}
                  onMouseDown={() => setPressedKey(key)}
                  onMouseUp={() => {
                    setPressedKey(null);
                    handleKeyPress(key);
                  }}
                  className={`
                    ${KEY_WIDTHS[key] || KEY_WIDTHS.DEFAULT}
                    h-[50px] rounded-lg font-bold transition-all select-none
                    ${pressedKey === key ? 'scale-95 brightness-75' : ''}
                    ${getKeyColor(key)}
                  `}
                  data-testid={
                    key === 'DONE' ? 'keyboard-done-btn' :
                    key === 'CLEAR' ? 'keyboard-clear-btn' :
                    key === 'BACKSPACE' ? 'keyboard-backspace-btn' :
                    key === 'SHIFT' ? 'keyboard-shift-btn' :
                    `keyboard-key-${key.toLowerCase()}`
                  }
                >
                  {getKeyLabel(key)}
                </button>
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default OnScreenKeyboard;
