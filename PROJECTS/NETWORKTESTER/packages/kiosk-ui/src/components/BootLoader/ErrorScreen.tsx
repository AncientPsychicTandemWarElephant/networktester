/**
 * SOW-069: Error Screen Component for Boot Failures
 */

import type { ErrorScreenProps } from './types';

export function ErrorScreen({
  title,
  message,
  details,
  onRetry,
  onContinue,
  showContinue = false,
}: ErrorScreenProps) {
  return (
    <div
      className="flex flex-col items-center justify-center gap-6 p-8 text-center"
      role="alert"
      data-testid="boot-error-screen"
    >
      <div className="text-red-500 text-6xl mb-4">&#9888;</div>
      <h2 className="text-2xl font-bold text-white">{title}</h2>
      <p className="text-gray-400 max-w-md">{message}</p>

      {details && details.length > 0 && (
        <div className="bg-gray-800 rounded-lg p-4 max-w-md w-full text-left">
          <ul className="space-y-1">
            {details.map((detail, index) => (
              <li key={index} className="text-gray-400 text-sm flex items-start gap-2">
                <span className="text-yellow-500">&bull;</span>
                <span>{detail}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex gap-4 mt-4">
        <button
          onClick={onRetry}
          className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors"
          data-testid="boot-retry-btn"
        >
          Retry
        </button>
        {showContinue && onContinue && (
          <button
            onClick={onContinue}
            className="px-6 py-3 bg-gray-700 hover:bg-gray-600 text-white rounded-lg font-medium transition-colors"
            data-testid="boot-continue-btn"
          >
            Continue Anyway
          </button>
        )}
      </div>
    </div>
  );
}
