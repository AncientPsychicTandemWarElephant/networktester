/**
 * SOW-099: Extracted system health monitoring hook.
 *
 * Monitors backend health during tests and triggers recovery when needed.
 */

import { useCallback, useRef } from 'react';
import { api } from '../../../api/kiosk-backend';
import { addJitter } from '../../../utils/polling';
import { HEALTH_CHECK_POLL_CONFIG } from '../../../constants/polling';

export interface UseSystemHealthOptions {
  /** Callback when backend is detected as dead */
  onBackendDied: () => void;
  /** Callback for log entries */
  addLogEntry: (message: string, level: 'info' | 'warning' | 'error' | 'success') => void;
}

export interface UseSystemHealthReturn {
  /** Check backend health once */
  checkBackendHealth: () => Promise<boolean>;
  /** Start continuous health monitoring */
  startHealthMonitoring: () => void;
  /** Stop health monitoring */
  stopHealthMonitoring: () => void;
  /** Reference to check if backend died */
  backendDiedRef: React.MutableRefObject<boolean>;
  /** Reference to check if stop was requested */
  stopRequestedRef: React.MutableRefObject<boolean>;
  /** Reset failure counter */
  resetFailCounter: () => void;
}

/**
 * Hook for monitoring system/backend health during tests.
 *
 * Features:
 * - Periodic health checks with jittered intervals (SOW-097)
 * - Consecutive failure detection (2 failures = dead)
 * - Automatic cleanup on stop
 */
export function useSystemHealth({
  onBackendDied,
  addLogEntry,
}: UseSystemHealthOptions): UseSystemHealthReturn {
  const healthCheckRef = useRef<number | null>(null);
  const healthFailCountRef = useRef(0);
  const backendDiedRef = useRef(false);
  const stopRequestedRef = useRef(false);

  // Check backend health once
  const checkBackendHealth = useCallback(async (): Promise<boolean> => {
    try {
      const response = await api.get('/health', { timeout: 3000 });
      if (response.data?.status === 'healthy') {
        // Backend is alive - reset fail counter
        healthFailCountRef.current = 0;
        return true;
      }
    } catch {
      // Health check failed
      healthFailCountRef.current += 1;
      addLogEntry(
        `⚠ Backend health check failed (${healthFailCountRef.current}/2)`,
        'warning'
      );

      // Two consecutive failures = backend is dead
      if (healthFailCountRef.current >= 2) {
        onBackendDied();
        return false;
      }
    }
    return true;
  }, [addLogEntry, onBackendDied]);

  // Start continuous health monitoring
  const startHealthMonitoring = useCallback(() => {
    healthFailCountRef.current = 0;
    backendDiedRef.current = false;

    // SOW-097: Check health with jittered interval to prevent thundering herd
    const interval = addJitter(
      HEALTH_CHECK_POLL_CONFIG.baseInterval,
      HEALTH_CHECK_POLL_CONFIG.jitterPercent
    );

    healthCheckRef.current = window.setInterval(() => {
      if (stopRequestedRef.current || backendDiedRef.current) {
        if (healthCheckRef.current) {
          clearInterval(healthCheckRef.current);
          healthCheckRef.current = null;
        }
        return;
      }
      checkBackendHealth();
    }, interval);
  }, [checkBackendHealth]);

  // Stop health monitoring
  const stopHealthMonitoring = useCallback(() => {
    if (healthCheckRef.current) {
      clearInterval(healthCheckRef.current);
      healthCheckRef.current = null;
    }
    healthFailCountRef.current = 0;
  }, []);

  // Reset failure counter
  const resetFailCounter = useCallback(() => {
    healthFailCountRef.current = 0;
    backendDiedRef.current = false;
  }, []);

  return {
    checkBackendHealth,
    startHealthMonitoring,
    stopHealthMonitoring,
    backendDiedRef,
    stopRequestedRef,
    resetFailCounter,
  };
}
