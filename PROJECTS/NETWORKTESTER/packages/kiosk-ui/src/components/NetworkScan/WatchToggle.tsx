// SOW-022: Watch Toggle Button

import { memo } from 'react';

export interface WatchToggleProps {
  isWatching: boolean;
  onToggle: () => void;
  disabled?: boolean;
  ip: string;
}

export const WatchToggle = memo(function WatchToggle({
  isWatching,
  onToggle,
  disabled = false,
  ip,
}: WatchToggleProps) {
  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation();
        onToggle();
      }}
      disabled={disabled}
      className={`
        w-[60px] h-[60px] flex items-center justify-center
        rounded-lg text-2xl transition-colors focus-ring
        ${disabled
          ? 'opacity-50 cursor-not-allowed'
          : 'hover:bg-white/10 cursor-pointer'}
        ${isWatching ? 'text-green-500' : 'text-gray-500'}
      `}
      aria-label={isWatching ? 'Stop watching device' : 'Start watching device'}
      aria-pressed={isWatching}
      data-testid={`watch-toggle-${ip}`}
    >
      {isWatching ? '◉' : '○'}
    </button>
  );
});
