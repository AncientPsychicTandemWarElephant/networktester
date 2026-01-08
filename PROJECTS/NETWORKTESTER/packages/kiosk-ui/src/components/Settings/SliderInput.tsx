import { useCallback, useRef, useState } from 'react';

export interface SliderInputProps {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min: number;
  max: number;
  step: number;
  unit: string;
  disabled?: boolean;
}

export function SliderInput({
  label,
  value,
  onChange,
  min,
  max,
  step,
  unit,
  disabled = false,
}: SliderInputProps) {
  const sliderRef = useRef<HTMLDivElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const calculateValue = useCallback(
    (clientX: number) => {
      if (!sliderRef.current) return value;
      const rect = sliderRef.current.getBoundingClientRect();
      const percent = (clientX - rect.left) / rect.width;
      const rawValue = min + percent * (max - min);
      const stepped = Math.round(rawValue / step) * step;
      return Math.max(min, Math.min(max, stepped));
    },
    [min, max, step, value]
  );

  const handleMouseDown = (e: React.MouseEvent) => {
    if (disabled) return;
    setIsDragging(true);
    onChange(calculateValue(e.clientX));
    const handleMouseMove = (moveEvent: MouseEvent) => {
      onChange(calculateValue(moveEvent.clientX));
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
    if (disabled) return;
    setIsDragging(true);
    if (e.touches.length > 0) {
      onChange(calculateValue(e.touches[0].clientX));
    }
  };

  const handleTouchMove = (e: React.TouchEvent) => {
    if (disabled) return;
    if (e.touches.length > 0) {
      onChange(calculateValue(e.touches[0].clientX));
    }
  };

  const handleTouchEnd = () => {
    setIsDragging(false);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (disabled) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowUp') {
      e.preventDefault();
      onChange(Math.min(max, value + step));
    } else if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') {
      e.preventDefault();
      onChange(Math.max(min, value - step));
    }
  };

  const percent = ((value - min) / (max - min)) * 100;

  return (
    <div className="space-y-2">
      <label className="block font-medium">{label}</label>
      <div
        ref={sliderRef}
        className={`relative h-[80px] bg-gray-700 rounded-lg cursor-pointer ${disabled ? 'opacity-50' : ''}`}
        onMouseDown={handleMouseDown}
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        role="slider"
        aria-valuemin={min}
        aria-valuemax={max}
        aria-valuenow={value}
        aria-label={label}
        aria-disabled={disabled}
        tabIndex={disabled ? -1 : 0}
        onKeyDown={handleKeyDown}
        data-testid={`slider-${label.toLowerCase().replace(/\s+/g, '-')}`}
      >
        {/* Filled portion */}
        <div
          className="absolute inset-y-0 left-0 bg-blue-500 rounded-l-lg transition-all"
          style={{ width: `${percent}%` }}
        />
        {/* Thumb */}
        <div
          className={`absolute top-1/2 -translate-y-1/2 w-[60px] h-[60px] bg-white rounded-lg shadow-lg border-4 border-blue-500 transition-transform ${
            isDragging ? 'scale-110' : ''
          }`}
          style={{ left: `calc(${percent}% - 30px)` }}
        />
      </div>
      <div className="text-center text-xl font-mono">
        {value} {unit}
      </div>
    </div>
  );
}
