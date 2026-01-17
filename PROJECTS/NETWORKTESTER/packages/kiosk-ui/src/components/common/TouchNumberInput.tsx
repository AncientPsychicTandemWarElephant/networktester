// SOW-090: Touch-friendly number input component
// Provides +/- buttons for easy value adjustment on touchscreen devices

import { useCallback, useEffect, useRef } from 'react';

export interface TouchNumberInputProps {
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

const SIZE_CONFIG = {
  sm: { height: 'h-[44px]', button: 'w-[44px] h-[44px]', text: 'text-lg' },
  md: { height: 'h-[52px]', button: 'w-[52px] h-[52px]', text: 'text-xl' },
  lg: { height: 'h-[60px]', button: 'w-[60px] h-[60px]', text: 'text-2xl' },
};

const LONG_PRESS_DELAY = 400;  // ms before continuous increment starts
const REPEAT_INTERVAL = 200;  // ms between increments during long-press

export function TouchNumberInput({
  value,
  onChange,
  min = 0,
  max = 100,
  step = 1,
  unit,
  label,
  disabled = false,
  className = '',
  size = 'md',
}: TouchNumberInputProps) {
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const config = SIZE_CONFIG[size];

  // Format value for display (handle decimals)
  const displayValue = step < 1
    ? value.toFixed(Math.ceil(-Math.log10(step)))
    : value.toString();

  // Clear any running intervals/timeouts
  const clearTimers = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => clearTimers();
  }, [clearTimers]);

  // Handle increment/decrement
  const handleChange = useCallback(
    (delta: number) => {
      const newValue = value + delta * step;
      // Round to avoid floating point issues
      const rounded = Math.round(newValue / step) * step;
      const clamped = Math.max(min, Math.min(max, rounded));
      // Fix floating point precision
      const fixed = parseFloat(clamped.toFixed(10));
      onChange(fixed);
    },
    [value, step, min, max, onChange]
  );

  // Start long-press continuous increment
  const startContinuous = useCallback(
    (delta: number) => {
      if (disabled) return;
      // Initial change
      handleChange(delta);
      // Start continuous after delay
      timeoutRef.current = setTimeout(() => {
        intervalRef.current = setInterval(() => {
          handleChange(delta);
        }, REPEAT_INTERVAL);
      }, LONG_PRESS_DELAY);
    },
    [handleChange, disabled]
  );

  // Handle button press start (mouse/touch)
  const handlePressStart = useCallback(
    (delta: number) => (e: React.MouseEvent | React.TouchEvent) => {
      e.preventDefault();
      startContinuous(delta);
    },
    [startContinuous]
  );

  // Handle button press end
  const handlePressEnd = useCallback(() => {
    clearTimers();
  }, [clearTimers]);

  // Handle keyboard navigation
  const handleKeyDown = useCallback(
    (delta: number) => (e: React.KeyboardEvent) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        handleChange(delta);
      }
    },
    [handleChange]
  );

  const buttonBase = `
    ${config.button} rounded-lg font-bold ${config.text}
    bg-gray-700 hover:bg-gray-600 active:bg-gray-500
    border-2 border-gray-600 active:border-blue-400
    transition-all duration-100
    flex items-center justify-center select-none
    focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-1 focus:ring-offset-gray-900
  `;

  const disabledClass = 'opacity-50 cursor-not-allowed hover:bg-gray-700 active:bg-gray-700';

  return (
    <div className={`flex flex-col ${className}`}>
      {label && (
        <label className="text-sm text-gray-400 mb-1">{label}</label>
      )}
      <div className={`flex items-center gap-2 ${config.height}`}>
        {/* Decrement button */}
        <button
          type="button"
          onMouseDown={handlePressStart(-1)}
          onMouseUp={handlePressEnd}
          onMouseLeave={handlePressEnd}
          onTouchStart={handlePressStart(-1)}
          onTouchEnd={handlePressEnd}
          onKeyDown={handleKeyDown(-1)}
          disabled={disabled || value <= min}
          className={`${buttonBase} ${disabled || value <= min ? disabledClass : ''}`}
          aria-label={`Decrease ${label || 'value'} by ${step}${unit ? ' ' + unit : ''}`}
          data-testid="touch-number-decrement"
          tabIndex={0}
        >
          −
        </button>

        {/* Value display */}
        <div
          className={`
            flex-1 ${config.height} px-4 min-w-[80px]
            bg-gray-800 border-2 border-gray-600 rounded-lg
            flex items-center justify-center
            ${config.text} font-mono
            ${disabled ? 'opacity-50' : ''}
          `}
          aria-live="polite"
          role="status"
          data-testid="touch-number-value"
        >
          {displayValue}
          {unit && <span className="text-gray-400 ml-1 text-sm">{unit}</span>}
        </div>

        {/* Increment button */}
        <button
          type="button"
          onMouseDown={handlePressStart(1)}
          onMouseUp={handlePressEnd}
          onMouseLeave={handlePressEnd}
          onTouchStart={handlePressStart(1)}
          onTouchEnd={handlePressEnd}
          onKeyDown={handleKeyDown(1)}
          disabled={disabled || value >= max}
          className={`${buttonBase} ${disabled || value >= max ? disabledClass : ''}`}
          aria-label={`Increase ${label || 'value'} by ${step}${unit ? ' ' + unit : ''}`}
          data-testid="touch-number-increment"
          tabIndex={0}
        >
          +
        </button>
      </div>
    </div>
  );
}
