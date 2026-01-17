// SOW-075: Feedback Panel - Combines feedback buttons with recent log

import { useState, useCallback } from 'react';
import { FEEDBACK_BUTTONS, type FeedbackType, type InterferenceFeedbackEntry } from './types';
import { FeedbackLog } from './FeedbackLog';

export interface FeedbackPanelProps {
  onFeedback: (type: FeedbackType) => void;
  entries: InterferenceFeedbackEntry[];
  disabled?: boolean;
}

const COLOR_CLASSES: Record<string, string> = {
  green: 'bg-green-600 hover:bg-green-700 border-green-500',
  yellow: 'bg-yellow-600 hover:bg-yellow-700 border-yellow-500',
  red: 'bg-red-600 hover:bg-red-700 border-red-500',
};

export function FeedbackPanel({ onFeedback, entries, disabled = false }: FeedbackPanelProps) {
  const [flashingButton, setFlashingButton] = useState<FeedbackType | null>(null);

  // SOW-075 REQ-13: Button flash animation
  const handleClick = useCallback((type: FeedbackType) => {
    setFlashingButton(type);
    setTimeout(() => setFlashingButton(null), 200);
    onFeedback(type);
  }, [onFeedback]);

  // Layout: 2x2 grid for VIDEO/CONTROL rows, then RECOVERED full width
  // Row 1: VIDEO - DEGRADED (choppy) | LOST (frozen)
  // Row 2: CTRL - DEGRADED (lag) | LOST (ctrl_lost)
  // Row 3: RECOVERED (all_good) - spans full width

  const videoButtons = [
    FEEDBACK_BUTTONS.find(b => b.type === 'video_choppy'),
    FEEDBACK_BUTTONS.find(b => b.type === 'video_frozen'),
  ].filter(Boolean) as typeof FEEDBACK_BUTTONS;

  const ctrlButtons = [
    FEEDBACK_BUTTONS.find(b => b.type === 'ctrl_lag'),
    FEEDBACK_BUTTONS.find(b => b.type === 'ctrl_lost'),
  ].filter(Boolean) as typeof FEEDBACK_BUTTONS;

  const recoveredButton = FEEDBACK_BUTTONS.find(b => b.type === 'all_good');

  const renderButton = (btn: (typeof FEEDBACK_BUTTONS)[number], isFlashing: boolean) => (
    <button
      key={btn.type}
      type="button"
      onClick={() => handleClick(btn.type)}
      disabled={disabled}
      className={`
        h-[70px] px-3 rounded-xl font-bold text-sm border-2
        transition-all focus-ring btn-press
        flex flex-col items-center justify-center gap-1
        ${COLOR_CLASSES[btn.color]}
        ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
        ${isFlashing ? 'scale-110 brightness-125' : ''}
      `}
      aria-label={`Report ${btn.label.toLowerCase()}`}
      data-testid={`feedback-btn-${btn.type.replace(/_/g, '-')}`}
    >
      <span className="text-2xl">{btn.icon}</span>
      <span className="text-center leading-tight text-xs">{btn.label}</span>
    </button>
  );

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-3 flex flex-col h-full"
      data-testid="feedback-panel"
    >
      <h3 className="font-bold mb-2 text-sm text-gray-400">OPERATOR FEEDBACK</h3>

      {/* Button grid */}
      <div className="space-y-2" aria-live="polite">
        {/* Labels row */}
        <div className="grid grid-cols-3 gap-2 text-xs text-gray-500 font-semibold">
          <div />
          <div className="text-center">DEGRADED</div>
          <div className="text-center">LOST</div>
        </div>

        {/* VIDEO row */}
        <div className="grid grid-cols-3 gap-2 items-center">
          <div className="text-xs text-gray-400 font-semibold">VID</div>
          {videoButtons.map(btn => renderButton(btn, flashingButton === btn.type))}
        </div>

        {/* CTRL row */}
        <div className="grid grid-cols-3 gap-2 items-center">
          <div className="text-xs text-gray-400 font-semibold">CTRL</div>
          {ctrlButtons.map(btn => renderButton(btn, flashingButton === btn.type))}
        </div>

        {/* RECOVERED button - full width */}
        {recoveredButton && (
          <button
            type="button"
            onClick={() => handleClick(recoveredButton.type)}
            disabled={disabled}
            className={`
              w-full h-[50px] px-4 rounded-xl font-bold text-sm border-2
              transition-all focus-ring btn-press
              flex items-center justify-center gap-2
              ${COLOR_CLASSES[recoveredButton.color]}
              ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
              ${flashingButton === recoveredButton.type ? 'scale-105 brightness-125' : ''}
            `}
            aria-label="Report recovered"
            data-testid="feedback-btn-all-good"
          >
            <span className="text-xl">{recoveredButton.icon}</span>
            <span>RECOVERED</span>
          </button>
        )}
      </div>

      {/* Divider */}
      <hr className="border-gray-700 my-3" />

      {/* Recent feedback log */}
      <div className="flex-1 overflow-auto">
        <FeedbackLog entries={entries} maxEntries={5} />
      </div>
    </div>
  );
}
