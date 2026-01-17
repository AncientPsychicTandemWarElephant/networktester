// SOW-029: Test Page Unification - Simplified Footer Component (Action buttons only)

import { memo } from 'react';
import type { TestPageConfig, TestState } from './types';
import type { TrafficProfile } from '../../types/profiles';

export interface TestPageFooterProps {
  config: TestPageConfig;
  testState: TestState;
  profile?: TrafficProfile | null;
  isAgentConnected?: boolean;
  canStartTest: boolean;
  onStartTest: () => void;
  onStopTest: () => void;
  onNewTest?: () => void;
  onViewResults?: () => void;
}

export const TestPageFooter = memo(function TestPageFooter({
  config,
  testState,
  profile,
  canStartTest,
  onStartTest,
  onStopTest,
  onNewTest,
  onViewResults,
}: TestPageFooterProps) {
  const isIdle = testState === 'idle';
  const isRunning = testState === 'running';
  const isPaused = testState === 'paused';
  const isCompleted = testState === 'completed';
  // SOW-055: Cooldown state for RX metrics collection
  const isCooldown = testState === 'cooldown';

  return (
    <footer className="h-[80px] flex-shrink-0 border-t border-card-border px-6 flex items-center justify-between">
      {/* Left side - Profile indicator or Cooldown indicator */}
      <div className="flex gap-3 items-center">
        {/* SOW-055: Cooldown indicator */}
        {isCooldown && (
          <div
            className="px-4 py-2 rounded-xl bg-blue-900/50 border border-blue-500
              flex items-center gap-2 text-blue-300 animate-pulse"
            data-testid="cooldown-indicator"
          >
            <span className="text-blue-400">⏳</span>
            <span>Cooldown - Fetching RX Metrics...</span>
          </div>
        )}
        {config.mode === 'production' && profile && !isCooldown && (
          <div
            className="px-4 py-2 rounded-xl bg-gray-800 border border-gray-600
              flex items-center gap-2 text-gray-300"
            data-testid="production-profile-indicator"
          >
            <span className="text-yellow-500">★</span>
            <span className="truncate max-w-[200px]">
              Production: {profile.name}
            </span>
          </div>
        )}
      </div>

      {/* Right - Action Buttons */}
      <div className="flex gap-3">
        {isIdle && (
          <button
            type="button"
            onClick={onStartTest}
            disabled={!canStartTest}
            className={`w-[200px] h-[60px] rounded-xl font-bold text-lg transition-all focus-ring btn-press
              ${!canStartTest
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : 'bg-green-600 hover:bg-green-700 text-white'
              }
            `}
            aria-label={config.actionButtonLabel}
            data-testid="start-button"
          >
            {config.actionButtonLabel}
          </button>
        )}

        {/* SOW-055: Show STOP button during running OR cooldown state */}
        {(isRunning || isCooldown) && (
          <button
            type="button"
            onClick={onStopTest}
            className="w-[200px] h-[60px] rounded-xl font-bold text-lg
              bg-red-600 hover:bg-red-700 text-white
              transition-all focus-ring btn-press"
            aria-label="Stop test"
            data-testid="stop-button"
          >
            STOP
          </button>
        )}

        {isPaused && (
          <>
            <button
              type="button"
              onClick={onStartTest}
              className="w-[160px] h-[60px] rounded-xl font-bold text-lg
                bg-green-600 hover:bg-green-700 text-white
                transition-all focus-ring btn-press"
              aria-label="Resume test"
              data-testid="resume-button"
            >
              RESUME
            </button>
            <button
              type="button"
              onClick={onStopTest}
              className="w-[160px] h-[60px] rounded-xl font-bold text-lg
                bg-red-600 hover:bg-red-700 text-white
                transition-all focus-ring btn-press"
              aria-label="Stop test"
              data-testid="stop-button"
            >
              STOP
            </button>
          </>
        )}

        {isCompleted && (
          <>
            <button
              type="button"
              onClick={onNewTest}
              className="w-[160px] h-[60px] rounded-xl font-bold text-lg
                bg-gray-700 hover:bg-gray-600 text-white
                transition-all focus-ring btn-press"
              aria-label="Start new test"
              data-testid="new-test-button"
            >
              NEW TEST
            </button>
            <button
              type="button"
              onClick={onViewResults}
              className="w-[200px] h-[60px] rounded-xl font-bold text-lg
                bg-blue-600 hover:bg-blue-700 text-white
                transition-all focus-ring btn-press"
              aria-label={config.resultsButtonLabel}
              data-testid="view-results-button"
            >
              {config.resultsButtonLabel}
            </button>
          </>
        )}
      </div>
    </footer>
  );
});
