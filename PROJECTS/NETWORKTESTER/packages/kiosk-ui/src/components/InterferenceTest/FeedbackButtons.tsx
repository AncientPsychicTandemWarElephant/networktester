// SOW-019: Feedback Buttons - Tripled height (150px)

import { FEEDBACK_BUTTONS, type FeedbackType, type FeedbackSeverity } from './types';

export interface FeedbackButtonsProps {
  onFeedback: (type: FeedbackType, severity: FeedbackSeverity) => void;
  disabled?: boolean;
}

const COLOR_CLASSES: Record<string, string> = {
  green: 'bg-green-600 hover:bg-green-700 border-green-500',
  yellow: 'bg-yellow-600 hover:bg-yellow-700 border-yellow-500',
  red: 'bg-red-600 hover:bg-red-700 border-red-500',
};

export function FeedbackButtons({ onFeedback, disabled = false }: FeedbackButtonsProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="feedback-panel"
    >
      <h3 className="font-bold mb-3 text-sm text-gray-400">OPERATOR FEEDBACK</h3>
      <div className="grid grid-cols-4 gap-3" aria-live="polite">
        {FEEDBACK_BUTTONS.map((btn) => (
          <button
            key={btn.type}
            type="button"
            onClick={() => onFeedback(btn.type, btn.severity)}
            disabled={disabled}
            className={`
              h-[150px] px-4 rounded-xl font-bold text-lg border-2
              transition-all focus-ring btn-press
              flex flex-col items-center justify-center gap-3
              ${COLOR_CLASSES[btn.color]}
              ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
            `}
            aria-label={`Report ${btn.label.toLowerCase()}`}
            data-testid={`feedback-${btn.type}`}
          >
            <span className="text-4xl">{btn.icon}</span>
            <span className="text-center leading-tight">{btn.label}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
