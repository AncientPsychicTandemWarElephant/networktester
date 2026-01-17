/**
 * SOW-069: Boot Loading Screen Component
 *
 * Full-screen loading component that displays during system initialization.
 * Shows progress for backend, agent, adapters, and interface configuration.
 */

import { useInitialization } from './useInitialization';
import { ProgressBar } from './ProgressBar';
import { ChecklistItem } from './ChecklistItem';
import { ErrorScreen } from './ErrorScreen';
import type { BootLoaderProps } from './types';

export function BootLoader({ onReady }: BootLoaderProps) {
  const {
    isReady,
    bootState,
    status,
    checks,
    error,
    errorDetails,
    retry,
    continueAnyway,
  } = useInitialization();

  // Notify parent when ready
  if (isReady && onReady) {
    // Use setTimeout to avoid calling onReady during render
    setTimeout(onReady, 0);
  }

  // Show error screen if there's an error
  if (bootState === 'error' && error) {
    return (
      <div
        className="min-h-screen bg-gray-900 flex items-center justify-center"
        data-testid="boot-loader"
      >
        <ErrorScreen
          title={error}
          message={
            error === 'Initialization Timeout'
              ? 'Some components did not initialize within 90 seconds.'
              : 'System initialization did not complete successfully.'
          }
          details={errorDetails}
          onRetry={retry}
          onContinue={continueAnyway}
          showContinue={error !== 'Connection Error'}
        />
      </div>
    );
  }

  // Main loading screen
  return (
    <div
      className="min-h-screen bg-gray-900 flex flex-col items-center justify-center gap-8 p-8"
      data-testid="boot-loader"
      aria-live="polite"
    >
      {/* Logo/Title */}
      <div className="text-center mb-8">
        <h1 className="text-4xl font-bold text-white mb-2">NETWORKTESTER</h1>
        <p className="text-xl text-gray-400">System Initializing</p>
      </div>

      {/* Progress Bar */}
      <ProgressBar progress={status.overallProgress} />

      {/* Checklist */}
      <div className="w-full max-w-md bg-gray-800 rounded-lg p-6 mt-4">
        {checks.map(check => (
          <ChecklistItem key={check.id} {...check} />
        ))}
      </div>

      {/* Current Status */}
      <div className="text-gray-500 text-sm mt-4" aria-live="polite">
        {status.currentStep}
      </div>

      {/* Skip Button - always visible for quick access */}
      <button
        onClick={continueAnyway}
        className="mt-8 px-6 py-2 text-gray-500 hover:text-gray-300 text-sm underline transition-colors"
        data-testid="boot-skip-button"
      >
        Skip (some features may not work)
      </button>
    </div>
  );
}
