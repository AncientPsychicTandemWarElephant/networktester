// SOW-027: Master Slider - Restored from SOW-009
// Controls all channels simultaneously with +/- increment buttons

import { useCallback, useMemo } from 'react';
import type { ChannelState } from './types';

export interface MasterSliderProps {
  channels: ChannelState[];
  onLevelChange: (level: number) => void;
  disabled?: boolean;
  linkSpeedMbps?: number;  // SOW-027: For bandwidth calculation display
}

const SNAP_POINTS = [0, 25, 50, 75, 100];
const SNAP_THRESHOLD = 5;
const INCREMENT_STEP = 10;

function snapToPoint(value: number): number {
  for (const point of SNAP_POINTS) {
    if (Math.abs(value - point) < SNAP_THRESHOLD) {
      return point;
    }
  }
  return value;
}

export function MasterSlider({ channels, onLevelChange, disabled = false, linkSpeedMbps = 1000 }: MasterSliderProps) {
  // Calculate average level across active channels
  const currentLevel = useMemo(() => {
    const activeChannels = channels.filter((c) => c.mode !== 'idle');
    if (activeChannels.length === 0) return 0;
    return Math.round(
      activeChannels.reduce((sum, ch) => sum + ch.level, 0) / activeChannels.length
    );
  }, [channels]);

  // SOW-027: Calculate bandwidth in Mbps based on level and link speed
  const injectedMbps = useMemo(() => {
    return Math.round((currentLevel * linkSpeedMbps) / 100);
  }, [currentLevel, linkSpeedMbps]);

  const handleSliderChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const value = parseInt(e.target.value, 10);
      const snapped = snapToPoint(value);
      onLevelChange(snapped);
    },
    [onLevelChange]
  );

  const handleIncrement = useCallback(
    (delta: number) => {
      const newValue = Math.max(0, Math.min(100, currentLevel + delta));
      onLevelChange(newValue);
    },
    [currentLevel, onLevelChange]
  );

  // Get level color based on value
  const getLevelColor = () => {
    if (currentLevel >= 75) return 'text-red-500';
    if (currentLevel >= 50) return 'text-yellow-500';
    if (currentLevel >= 25) return 'text-orange-500';
    return 'text-green-500';
  };

  // Get slider track gradient
  const getSliderBackground = () => {
    const percent = currentLevel;
    return `linear-gradient(to right,
      #22c55e 0%,
      #f97316 25%,
      #eab308 50%,
      #ef4444 75%,
      #ef4444 ${percent}%,
      #374151 ${percent}%)`;
  };

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="master-slider-panel"
    >
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-bold text-sm text-gray-400">MASTER LEVEL</h3>
        <div className="text-right">
          <span className={`text-2xl font-mono font-bold ${getLevelColor()}`}>
            {currentLevel}%
          </span>
          {/* SOW-027: Bandwidth calculation display */}
          <span className="text-sm text-gray-400 ml-2">
            = {injectedMbps} Mbps
          </span>
        </div>
      </div>

      <div className="flex items-center gap-4">
        {/* Decrement button */}
        <button
          type="button"
          onClick={() => handleIncrement(-INCREMENT_STEP)}
          disabled={disabled || currentLevel <= 0}
          className={`
            w-[60px] h-[60px] rounded-xl font-bold text-xl
            bg-gray-700 hover:bg-gray-600 border-2 border-gray-600
            transition-all focus-ring btn-press
            flex items-center justify-center
            ${disabled || currentLevel <= 0 ? 'opacity-50 cursor-not-allowed' : ''}
          `}
          aria-label="Decrease level by 10 percent"
          data-testid="master-decrement"
        >
          -10
        </button>

        {/* Slider */}
        <div className="flex-1 relative">
          <input
            type="range"
            min="0"
            max="100"
            value={currentLevel}
            onChange={handleSliderChange}
            disabled={disabled}
            className="w-full h-4 rounded-full appearance-none cursor-pointer disabled:cursor-not-allowed"
            style={{
              background: getSliderBackground(),
            }}
            aria-label="Master interference level"
            data-testid="master-slider"
          />
          {/* Snap point markers */}
          <div className="absolute top-6 left-0 right-0 flex justify-between px-1">
            {SNAP_POINTS.map((point) => (
              <span key={point} className="text-xs text-gray-500">
                {point}
              </span>
            ))}
          </div>
        </div>

        {/* Increment button */}
        <button
          type="button"
          onClick={() => handleIncrement(INCREMENT_STEP)}
          disabled={disabled || currentLevel >= 100}
          className={`
            w-[60px] h-[60px] rounded-xl font-bold text-xl
            bg-gray-700 hover:bg-gray-600 border-2 border-gray-600
            transition-all focus-ring btn-press
            flex items-center justify-center
            ${disabled || currentLevel >= 100 ? 'opacity-50 cursor-not-allowed' : ''}
          `}
          aria-label="Increase level by 10 percent"
          data-testid="master-increment"
        >
          +10
        </button>
      </div>
    </div>
  );
}
