// SOW-026: Updated to use ChannelResult
import type { ChannelResult } from './types';

export interface ResultOverlayProps {
  visible: boolean;
  passed: boolean;
  results: ChannelResult[];
  totalTimeSeconds: number;
  onClose: () => void;
}

export function ResultOverlay({
  visible,
  passed,
  results,
  totalTimeSeconds,
  onClose,
}: ResultOverlayProps) {
  if (!visible) return null;

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}m ${secs.toString().padStart(2, '0')}s`;
  };

  return (
    <div
      className="fixed inset-0 bg-black/80 flex items-center justify-center z-50"
      role="dialog"
      aria-modal="true"
      aria-labelledby="result-title"
    >
      <div className="bg-card border border-card-border rounded-xl p-8 max-w-md w-full mx-4">
        <h2
          id="result-title"
          className={`text-center text-2xl font-bold mb-6 ${passed ? 'text-green-500' : 'text-red-500'}`}
        >
          PRODUCTION TEST
        </h2>

        <div
          className={`text-center text-4xl font-bold py-4 rounded-lg mb-6 ${
            passed ? 'bg-green-500/20 text-green-500' : 'bg-red-500/20 text-red-500'
          }`}
          aria-live="assertive"
        >
          {passed ? (
            <>
              <span className="mr-2">✓</span>
              ALL CHANNELS PASSED
            </>
          ) : (
            <>
              <span className="mr-2">✗</span>
              TEST FAILED
            </>
          )}
        </div>

        <div className="space-y-2 mb-6">
          {results.map((result) => (
            <div key={result.channel} className="flex justify-between items-center">
              <span>{result.channel}:</span>
              <span className="flex items-center gap-2">
                <span className="font-mono">{result.speedMbps != null ? `${result.speedMbps} Mbps` : '-'}</span>
                <span className={result.status === 'pass' ? 'text-green-500' : 'text-red-500'}>
                  {result.status === 'pass' ? '✓' : '✗'}
                </span>
              </span>
            </div>
          ))}
        </div>

        <p className="text-center text-gray-400 mb-6">
          Total Time: {formatTime(totalTimeSeconds)}
        </p>

        <button
          type="button"
          onClick={onClose}
          aria-label="Close results dialog"
          className="
            w-full min-h-[60px] bg-blue-600 hover:bg-blue-700
            rounded-lg font-bold text-lg
            focus-ring btn-press transition-colors
          "
          data-testid="result-ok-button"
        >
          OK
        </button>
      </div>
    </div>
  );
}
