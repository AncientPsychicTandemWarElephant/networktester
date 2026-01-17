// SOW-019: Feedback Buttons - Tripled height (150px)
// SOW-027: Restored all 7 feedback types from SOW-009

import { FEEDBACK_BUTTONS, type FeedbackType } from './types';

export interface FeedbackButtonsProps {
  onFeedback: (type: FeedbackType) => void;
  disabled?: boolean;
}

const COLOR_CLASSES: Record<string, string> = {
  green: 'bg-green-600 hover:bg-green-700 border-green-500',
  yellow: 'bg-yellow-600 hover:bg-yellow-700 border-yellow-500',
  red: 'bg-red-600 hover:bg-red-700 border-red-500',
};

export function FeedbackButtons({ onFeedback, disabled = false }: FeedbackButtonsProps) {
  // SOW-027: Split buttons into two rows - 4 on top, 3 on bottom
  const topRow = FEEDBACK_BUTTONS.slice(0, 4);
  const bottomRow = FEEDBACK_BUTTONS.slice(4);

  const renderButton = (btn: (typeof FEEDBACK_BUTTONS)[number]) => (
    <button
      key={btn.type}
      type="button"
      onClick={() => onFeedback(btn.type)}
      disabled={disabled}
      className={`
        h-[100px] px-3 rounded-xl font-bold text-base border-2
        transition-all focus-ring btn-press
        flex flex-col items-center justify-center gap-2
        ${COLOR_CLASSES[btn.color]}
        ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
      `}
      aria-label={`Report ${btn.label.toLowerCase()}`}
      data-testid={`feedback-${btn.type}`}
    >
      <span className="text-3xl">{btn.icon}</span>
      <span className="text-center leading-tight text-sm">{btn.label}</span>
    </button>
  );

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="feedback-panel"
    >
      <h3 className="font-bold mb-3 text-sm text-gray-400">OPERATOR FEEDBACK</h3>
      <div className="space-y-3" aria-live="polite">
        {/* Top row: 4 buttons */}
        <div className="grid grid-cols-4 gap-3">
          {topRow.map(renderButton)}
        </div>
        {/* Bottom row: 3 buttons centered */}
        <div className="grid grid-cols-4 gap-3">
          <div /> {/* Empty cell for centering */}
          {bottomRow.map(renderButton)}
        </div>
      </div>
    </div>
  );
}
