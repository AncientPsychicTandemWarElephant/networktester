// SOW-029: Test Page Unification - Shared Header Component

import { memo } from 'react';
import type { TestPageHeaderProps } from './types';

// Get temperature color based on value
function getTempColor(temp: number): string {
  if (temp >= 80) return 'text-red-500';
  if (temp >= 70) return 'text-orange-500';
  if (temp >= 60) return 'text-yellow-500';
  return 'text-green-500';
}

// Get CPU load color based on value
function getLoadColor(percent: number): string {
  if (percent >= 90) return 'text-red-500';
  if (percent >= 70) return 'text-orange-500';
  if (percent >= 50) return 'text-yellow-500';
  return 'text-green-500';
}

export const TestPageHeader = memo(function TestPageHeader({
  title,
  isAgentConnected,
  cpuTemp,
  cpuPercent,
  onBack,
}: TestPageHeaderProps) {
  return (
    <header className="h-[60px] flex-shrink-0 bg-card border-b border-card-border px-6 flex items-center justify-between">
      <button
        type="button"
        onClick={onBack}
        className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg focus-ring"
        aria-label="Back to main menu"
        data-testid="back-button"
      >
        <span>◄</span>
        <span>BACK</span>
      </button>

      <h1 className="text-xl font-bold">{title}</h1>

      <div
        className="flex items-center gap-4 min-w-[360px] justify-end"
        data-testid="agent-status"
      >
        {/* CPU Temperature */}
        {cpuTemp != null && cpuTemp > 0 && (
          <div className="flex items-center gap-1" data-testid="cpu-temp">
            <span className="text-gray-400">CPU:</span>
            <span className={getTempColor(cpuTemp)}>{cpuTemp}°C</span>
          </div>
        )}

        {/* CPU Load */}
        {cpuPercent != null && (
          <div className="flex items-center gap-1" data-testid="cpu-load">
            <span className="text-gray-400">Load:</span>
            <span className={getLoadColor(cpuPercent)}>{cpuPercent.toFixed(0)}%</span>
          </div>
        )}

        {/* Agent Status */}
        <div className="flex items-center gap-1">
          <span className="text-gray-400">Agent:</span>
          <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
            ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
        </div>
      </div>
    </header>
  );
});
