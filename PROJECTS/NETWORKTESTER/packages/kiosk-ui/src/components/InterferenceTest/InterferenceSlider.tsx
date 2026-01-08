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
    <div className="bg-card border border-card-border rounded-lg p-6 min-h-[200px]" data-testid="interference-slider-panel">
      <h3 className="text-center text-lg font-bold mb-4">INTERFERENCE LEVEL</h3>

      {/* Tick marks */}
      <div className="flex justify-between text-sm text-gray-400 mb-2 px-2">
        {SNAP_POINTS.map((p) => (
          <span key={p}>{p}%</span>
        ))}
      </div>

      {/* Slider track with 20px hit area padding */}
      <div
        ref={sliderRef}
        className={`relative h-4 bg-gray-700 rounded-full cursor-pointer py-5 -my-5 ${disabled ? 'opacity-50' : ''}`}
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
          className="absolute h-4 top-5 bg-blue-500 rounded-full transition-all"
          style={{ width: `${value}%` }}
        />
        {/* Thumb with activeThumbScale: 1.2 when dragging */}
        <div
          className={`absolute top-1/2 -translate-y-1/2 w-12 h-12 bg-white rounded-full shadow-lg border-4 border-blue-500 transition-all ${
            disabled ? '' : isDragging ? 'scale-[1.2]' : 'hover:scale-110'
          }`}
          style={{ left: `calc(${value}% - 24px)` }}
        />
        {/* Tick dots */}
        {SNAP_POINTS.map((p) => (
          <div
            key={p}
            className={`absolute top-1/2 -translate-y-1/2 w-3 h-3 rounded-full ${
              p <= value ? 'bg-blue-300' : 'bg-gray-500'
            }`}
            style={{ left: `calc(${p}% - 6px)` }}
          />
        ))}
      </div>

      {/* Current value display */}
      <div className="text-center mt-4">
        <span className="text-4xl font-bold text-blue-400" data-testid="level-value">
          {value}%
        </span>
        <span className="text-xl text-gray-400 ml-2">= {bandwidthMbps} Mbps injected</span>
      </div>

      {/* Fine control buttons */}
      <div className="flex justify-center gap-8 mt-4">
        <button
          type="button"
          onClick={() => onChange(Math.max(0, value - 5))}
          disabled={disabled || value <= 0}
          className="min-w-[140px] min-h-[60px] px-6 py-3 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold text-lg focus-ring disabled:opacity-50 disabled:cursor-not-allowed"
          aria-label="Decrease interference by 5 percent"
          data-testid="decrease-button"
        >
          ◄ DECREASE
        </button>
        <button
          type="button"
          onClick={() => onChange(Math.min(100, value + 5))}
          disabled={disabled || value >= 100}
          className="min-w-[140px] min-h-[60px] px-6 py-3 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold text-lg focus-ring disabled:opacity-50 disabled:cursor-not-allowed"
          aria-label="Increase interference by 5 percent"
          data-testid="increase-button"
        >
          INCREASE ►
        </button>
      </div>
    </div>
  );
}
