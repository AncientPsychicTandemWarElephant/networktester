import { useCallback, useRef, useState } from 'react';
import { SNAP_POINTS, SNAP_THRESHOLD } from './types';

export interface InterferenceSliderProps {
  value: number;
  onChange: (value: number) => void;
  disabled?: boolean;
  linkSpeedMbps: number;
}

const DEBOUNCE_MS = 100;

function snapToPreset(value: number): number {
  for (const snap of SNAP_POINTS) {
    if (Math.abs(value - snap) <= SNAP_THRESHOLD) {
      return snap;
    }
  }
  return Math.round(value);
}

export function InterferenceSlider({
  value,
  onChange,
  disabled = false,
  linkSpeedMbps,
}: InterferenceSliderProps) {
  const sliderRef = useRef<HTMLDivElement>(null);
  const debounceRef = useRef<number | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleSliderChange = useCallback(
    (clientX: number) => {
      if (!sliderRef.current || disabled) return;
      const rect = sliderRef.current.getBoundingClientRect();
      const percent = ((clientX - rect.left) / rect.width) * 100;
      const clamped = Math.max(0, Math.min(100, percent));
      const snapped = snapToPreset(clamped);

      // Debounce API calls but update UI immediately
      if (debounceRef.current) {
        clearTimeout(debounceRef.current);
      }
      debounceRef.current = window.setTimeout(() => {
        onChange(snapped);
      }, DEBOUNCE_MS);
    },
    [disabled, onChange]
  );

  const handleMouseDown = (e: React.MouseEvent) => {
    setIsDragging(true);
    handleSliderChange(e.clientX);
    const handleMouseMove = (moveEvent: MouseEvent) => {
      handleSliderChange(moveEvent.clientX);
    };
    const handleMouseUp = () => {
      setIsDragging(false);
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
  };

  const handleTouchStart = (e: React.TouchEvent) => {
    setIsDragging(true);
    if (e.touches.length > 0) {
      handleSliderChange(e.touches[0].clientX);
    }
  };

  const handleTouchMove = (e: React.TouchEvent) => {
    if (e.touches.length > 0) {
      handleSliderChange(e.touches[0].clientX);
    }
  };

  const handleTouchEnd = () => {
    setIsDragging(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (disabled) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowUp') {
      e.preventDefault();
      onChange(Math.min(100, value + 5));
    } else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') {
      e.preventDefault();
      onChange(Math.max(0, value - 5));
    } else if (e.key === 'Home') {
      e.preventDefault();
      onChange(0);
    } else if (e.key === 'End') {
      e.preventDefault();
      onChange(100);
    }
  };

  const bandwidthMbps = Math.round((value / 100) * linkSpeedMbps);

  return (
    <div className="bg-card border border-card-border rounded-lg p-4" data-testid="interference-slider-panel">
      {/* Header row with value and controls */}
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-bold">INTERFERENCE LEVEL</h3>
        <div className="flex items-center gap-4">
          <button
            type="button"
            onClick={() => onChange(Math.max(0, value - 5))}
            disabled={disabled || value <= 0}
            className="w-10 h-10 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold text-lg focus-ring disabled:opacity-50 disabled:cursor-not-allowed"
            aria-label="Decrease interference by 5 percent"
            data-testid="decrease-button"
          >
            ◄
          </button>
          <span className="text-3xl font-bold text-blue-400 w-20 text-center" data-testid="level-value">
            {value}%
          </span>
          <button
            type="button"
            onClick={() => onChange(Math.min(100, value + 5))}
            disabled={disabled || value >= 100}
            className="w-10 h-10 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold text-lg focus-ring disabled:opacity-50 disabled:cursor-not-allowed"
            aria-label="Increase interference by 5 percent"
            data-testid="increase-button"
          >
            ►
          </button>
          <span className="text-gray-400 text-sm">= {bandwidthMbps} Mbps</span>
        </div>
      </div>

      {/* Tick marks */}
      <div className="flex justify-between text-sm text-gray-400 mb-1 px-1">
        {SNAP_POINTS.map((p) => (
          <span key={p}>{p}%</span>
        ))}
      </div>

      {/* Slider track */}
      <div
        ref={sliderRef}
        className={`relative h-3 bg-gray-700 rounded-full cursor-pointer py-4 -my-4 ${disabled ? 'opacity-50' : ''}`}
        onMouseDown={handleMouseDown}
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        role="slider"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={value}
        aria-label="Interference level percentage"
        aria-disabled={disabled}
        tabIndex={disabled ? -1 : 0}
        onKeyDown={handleKeyDown}
        data-testid="interference-slider"
      >
        {/* Filled portion */}
        <div
          className="absolute h-3 top-4 bg-blue-500 rounded-full transition-all"
          style={{ width: `${value}%` }}
        />
        {/* Thumb */}
        <div
          className={`absolute top-1/2 -translate-y-1/2 w-10 h-10 bg-white rounded-full shadow-lg border-4 border-blue-500 transition-all ${
            disabled ? '' : isDragging ? 'scale-[1.2]' : 'hover:scale-110'
          }`}
          style={{ left: `calc(${value}% - 20px)` }}
        />
        {/* Tick dots */}
        {SNAP_POINTS.map((p) => (
          <div
            key={p}
            className={`absolute top-1/2 -translate-y-1/2 w-2 h-2 rounded-full ${
              p <= value ? 'bg-blue-300' : 'bg-gray-500'
            }`}
            style={{ left: `calc(${p}% - 4px)` }}
          />
        ))}
      </div>
    </div>
  );
}
