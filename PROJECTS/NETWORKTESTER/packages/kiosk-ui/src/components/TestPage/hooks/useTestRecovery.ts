/**
 * SOW-099: Extracted test recovery hook.
 *
 * Handles system reset and auto-restart functionality.
 */

import { useState, useCallback, useRef } from 'react';
import { resetSystem } from '../../../api/kiosk-backend';

export interface UseTestRecoveryOptions {
  /** Callback for log entries */
  addLogEntry: (message: string, level: 'info' | 'warning' | 'error' | 'success') => void;
  /** Callback when reset is complete (success or failure) */
  onResetComplete?: (success: boolean) => void;
  /** Callback for auto-restart trigger */
  onAutoRestart?: () => void;
}

export interface UseTestRecoveryReturn {
  /** Whether system is currently resetting */
  isResetting: boolean;
  /** Result of last reset attempt */
  resetResult: 'success' | 'error' | null;
  /** Countdown timer for auto-restart (null if not active) */
  autoRestartCountdown: number | null;
  /** Trigger system reset */
  handleSystemReset: () => Promise<void>;
  /** Cancel auto-restart countdown */
  cancelAutoRestart: () => void;
  /** Start auto-restart countdown */
  startAutoRestart: (onComplete: () => void) => void;
  /** Reference for auto-restart request tracking */
  autoRestartRequestedRef: React.MutableRefObject<boolean>;
}

/**
 * Hook for handling test recovery and system reset.
 *
 * Features:
 * - Async system reset with result tracking
 * - Auto-restart countdown with cancellation
 * - Logging integration
 */
export function useTestRecovery({
  addLogEntry,
  onResetComplete,
  onAutoRestart,
}: UseTestRecoveryOptions): UseTestRecoveryReturn {
  const [isResetting, setIsResetting] = useState(false);
  const [resetResult, setResetResult] = useState<'success' | 'error' | null>(null);
  const [autoRestartCountdown, setAutoRestartCountdown] = useState<number | null>(null);

  const autoRestartCountdownRef = useRef<number | null>(null);
  const autoRestartTimerRef = useRef<number | null>(null);
  const autoRestartRequestedRef = useRef(false);

  // Cancel auto-restart countdown
  const cancelAutoRestart = useCallback(() => {
    if (autoRestartCountdownRef.current) {
      clearInterval(autoRestartCountdownRef.current);
      autoRestartCountdownRef.current = null;
    }
    if (autoRestartTimerRef.current) {
      clearTimeout(autoRestartTimerRef.current);
      autoRestartTimerRef.current = null;
    }
    setAutoRestartCountdown(null);
    autoRestartRequestedRef.current = false;
    addLogEntry('Auto-restart cancelled', 'info');
  }, [addLogEntry]);

  // Start auto-restart countdown
  const startAutoRestart = useCallback(
    (onComplete: () => void) => {
      addLogEntry('Auto-recovery in 5 seconds...', 'info');
      setAutoRestartCountdown(5);

      // Countdown timer
      autoRestartCountdownRef.current = window.setInterval(() => {
        setAutoRestartCountdown((prev) => {
          if (prev === null || prev <= 1) {
            if (autoRestartCountdownRef.current) {
              clearInterval(autoRestartCountdownRef.current);
              autoRestartCountdownRef.current = null;
            }
            return null;
          }
          return prev - 1;
        });
      }, 1000);

      // Auto-trigger after 5 seconds
      autoRestartTimerRef.current = window.setTimeout(() => {
        setAutoRestartCountdown(null);
        addLogEntry('─── AUTO-RECOVERY ───', 'info');
        addLogEntry('Attempting system reset...', 'info');
        autoRestartRequestedRef.current = true;
        onComplete();
        onAutoRestart?.();
      }, 5000);
    },
    [addLogEntry, onAutoRestart]
  );

  // Handle system reset
  const handleSystemReset = useCallback(async () => {
    addLogEntry('─── SYSTEM RESET ───', 'info');
    addLogEntry('Stopping all running processes...', 'info');
    setIsResetting(true);
    setResetResult(null);

    try {
      const result = await resetSystem();

      if (result.success) {
        addLogEntry('✓ System reset complete', 'success');
        addLogEntry('Ready for next test', 'info');
        setResetResult('success');
        onResetComplete?.(true);
      } else {
        const errorMessage = result.message || result.details?.errors?.[0] || 'Unknown error';
        addLogEntry(`✗ Reset failed: ${errorMessage}`, 'error');
        setResetResult('error');
        onResetComplete?.(false);
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Unknown error';
      addLogEntry(`✗ Reset failed: ${errorMessage}`, 'error');
      setResetResult('error');
      onResetComplete?.(false);
    }

    setIsResetting(false);
  }, [addLogEntry, onResetComplete]);

  return {
    isResetting,
    resetResult,
    autoRestartCountdown,
    handleSystemReset,
    cancelAutoRestart,
    startAutoRestart,
    autoRestartRequestedRef,
  };
}
