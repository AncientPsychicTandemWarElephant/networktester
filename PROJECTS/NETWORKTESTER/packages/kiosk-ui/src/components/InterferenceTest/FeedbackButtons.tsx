import { FEEDBACK_OPTIONS, type FeedbackType, type FeedbackSeverity } from './types';

export interface FeedbackButtonsProps {
  onFeedback: (type: FeedbackType, severity: FeedbackSeverity) => void;
  disabled?: boolean;
  customOptions?: string[];
}

const COLOR_CLASSES: Record<string, string> = {
  green: 'bg-green-600 hover:bg-green-700 border-green-500',
  yellow: 'bg-yellow-600 hover:bg-yellow-700 border-yellow-500',
  red: 'bg-red-600 hover:bg-red-700 border-red-500',
};

export function FeedbackButtons({ onFeedback, disabled = false, customOptions = [] }: FeedbackButtonsProps) {
  return (
    <div className="bg-card border border-card-border rounded-lg p-4" data-testid="feedback-buttons-panel">
      <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">OPERATOR FEEDBACK</h3>
      <div className="space-y-2" aria-live="polite">
        {FEEDBACK_OPTIONS.map((opt) => (
          <button
            key={opt.type}
            type="button"
            onClick={() => onFeedback(opt.type, opt.severity)}
            disabled={disabled}
            className={`w-full min-h-[60px] px-4 py-3 rounded-lg font-bold text-lg border-2 transition-all focus-ring btn-press ${
              COLOR_CLASSES[opt.color]
            } ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
            aria-label={`Report ${opt.label.toLowerCase()}`}
            data-testid={`feedback-${opt.type}`}
          >
            <span className="mr-2">{opt.icon}</span>
            {opt.label}
          </button>
        ))}
        {customOptions.map((label) => (
          <button
            key={label}
            type="button"
            onClick={() => onFeedback('custom', 'warning')}
            disabled={disabled}
            className={`w-full min-h-[60px] px-4 py-3 rounded-lg font-bold text-lg border-2 transition-all focus-ring btn-press bg-purple-600 hover:bg-purple-700 border-purple-500 ${
              disabled ? 'opacity-50 cursor-not-allowed' : ''
            }`}
            aria-label={`Report ${label}`}
            data-testid={`feedback-custom-${label.toLowerCase().replace(/\s+/g, '-')}`}
          >
            <span className="mr-2">●</span>
            {label.toUpperCase()}
          </button>
        ))}
      </div>
    </div>
  );
}
