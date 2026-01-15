/**
 * SOW-069: Animated Progress Bar Component
 */

import type { ProgressBarProps } from './types';

export function ProgressBar({ progress, animated = true }: ProgressBarProps) {
  const clampedProgress = Math.min(100, Math.max(0, progress));

  return (
    <div
      className="w-full max-w-md"
      role="progressbar"
      aria-valuenow={clampedProgress}
      aria-valuemin={0}
      aria-valuemax={100}
      data-testid="boot-progress-bar"
    >
      <div className="flex justify-between mb-1">
        <span className="text-sm text-gray-400">Initializing...</span>
        <span className="text-sm text-gray-400">{clampedProgress}%</span>
      </div>
      <div className="w-full bg-gray-700 rounded-full h-3 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ease-out ${
            animated ? 'bg-gradient-to-r from-blue-500 via-blue-400 to-blue-500 bg-[length:200%_100%] animate-shimmer' : 'bg-blue-500'
          }`}
          style={{ width: `${clampedProgress}%` }}
        />
      </div>
    </div>
  );
}
