// SOW-029: Test Page Unification - Shared Header Component

import { memo } from 'react';
import type { TestPageHeaderProps } from './types';

export const TestPageHeader = memo(function TestPageHeader({
  title,
  isAgentConnected,
  onBack,
}: TestPageHeaderProps) {
  return (
    <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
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
        className="flex items-center gap-2 min-w-[250px] justify-end"
        data-testid="agent-status"
      >
        <span className="text-gray-400">Agent:</span>
        <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
          ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
        </span>
      </div>
    </header>
  );
});
