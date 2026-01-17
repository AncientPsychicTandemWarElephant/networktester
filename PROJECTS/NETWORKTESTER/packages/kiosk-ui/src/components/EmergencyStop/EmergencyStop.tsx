import { useCallback, useEffect, useState } from 'react';
import { api } from '../../api/kiosk-backend';

export interface EmergencyStopProps {
  /** Whether any test is currently running */
  isTestRunning: boolean;
  /** Callback when emergency stop is triggered */
  onStop?: () => void;
}

/**
 * Emergency Stop Button - Always visible during active tests
 * Per SOW-016: Fixed position, 96x96px circular, red with pulsing animation
 * INSTANT action - no confirmation dialog
 */
export function EmergencyStop({ isTestRunning, onStop }: EmergencyStopProps) {
  const [isTriggered, setIsTriggered] = useState(false);

  const handleEmergencyStop = useCallback(async () => {
    if (isTriggered) return;

    setIsTriggered(true);

    try {
      // Call emergency stop API
      await api.post('/emergency-stop');
    } catch {
      // Best effort - continue with local stop even if API fails
      console.error('Emergency stop API call failed');
    }

    // Trigger callback
    onStop?.();

    // Reset after 2 seconds
    setTimeout(() => {
      setIsTriggered(false);
    }, 2000);
  }, [isTriggered, onStop]);

  // Global Escape key handler for emergency stop
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isTestRunning && !isTriggered) {
        e.preventDefault();
        e.stopPropagation();
        handleEmergencyStop();
      }
    };

    window.addEventListener('keydown', handleKeyDown, { capture: true });
    return () => window.removeEventListener('keydown', handleKeyDown, { capture: true });
  }, [isTestRunning, isTriggered, handleEmergencyStop]);

  // Don't show if no test is running
  if (!isTestRunning) {
    return null;
  }

  return (
    <button
      type="button"
      onClick={handleEmergencyStop}
      disabled={isTriggered}
      className={`
        fixed bottom-6 right-6 z-[9999]
        w-24 h-24 rounded-full
        flex items-center justify-center
        font-bold text-white text-base
        shadow-lg shadow-red-500/50
        focus-ring btn-press
        transition-all duration-200
        ${isTriggered
          ? 'bg-gray-600 cursor-not-allowed'
          : 'bg-red-600 hover:bg-red-700 estop-pulse'
        }
      `}
      aria-label="Emergency Stop - Immediately halt all tests (Press Escape)"
      data-testid="emergency-stop-button"
    >
      <div className="text-center">
        <div className="text-2xl mb-1">&#9632;</div>
        <div>{isTriggered ? 'STOPPED' : 'E-STOP'}</div>
      </div>
    </button>
  );
}

export default EmergencyStop;
