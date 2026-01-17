/**
 * SOW-029: Test Page Unification - Shared Test Engine Hook
 * SOW-108: Refactored to composition facade using sub-hooks
 *
 * This hook composes:
 * - useSystemHealth: Backend health monitoring
 * - useMetricsPoller: Metrics polling and processing
 * - useTestRunner: Test execution (load + production)
 *
 * Preflight checks and recovery logic are kept inline due to small size.
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import { api, resetSystem } from '../../../api/kiosk-backend';
import type {
  TestMode,
  TestState,
  LogEntry,
  ChannelMetrics,
  ChannelResult,
  StressTestPlan,
  ChannelConfig,
  TimelineEvent,
} from '../types';
import type { LogDetails } from '../../../types/shared';
import { formatTimestamp } from '../types';
import { useSystemHealth } from './useSystemHealth';
import { useMetricsPoller, type VideoSegmentResult } from './useMetricsPoller';
import { useTestRunner } from './useTestRunner';

// Re-export for external consumers
export type { VideoSegmentResult } from './useMetricsPoller';

// System check status
export type CheckStatus = 'pending' | 'running' | 'pass' | 'fail' | 'skip' | 'warn';

export interface SystemCheck {
  name: string;
  status: CheckStatus;
  message: string;
  details?: Record<string, unknown>;
}

export interface SystemChecks {
  backend_api: SystemCheck;
  agent_connection: SystemCheck;
  network_interfaces: SystemCheck;
  iperf3_agent: SystemCheck;
  connectivity_test: SystemCheck;
}

export interface UseTestEngineOptions {
  mode: TestMode;
  channelConfigs: ChannelConfig[];
  channelCount: number;
  plan: StressTestPlan;
  threshold?: number;
  onAutoDetect?: () => Promise<number>;
}

export interface UseTestEngineReturn {
  // State
  testState: TestState;
  elapsed: number;
  channelMetrics: ChannelMetrics[];
  channelResults: ChannelResult[];
  currentChannel: string | null;
  logEntries: LogEntry[];
  currentEventConfigs: ChannelConfig[] | null;
  videoSegmentResults: VideoSegmentResult[];
  enrichedEvents: TimelineEvent[];
  currentSegmentIndex: number;
  // System checks
  systemChecks: SystemChecks;
  systemReady: boolean;
  isCheckingSystem: boolean;
  runPreflightChecks: () => Promise<boolean>;
  // Actions
  startTest: () => Promise<void>;
  stopTest: () => Promise<void>;
  resetTest: () => void;
  // System reset (for error recovery)
  isResetting: boolean;
  resetResult: 'success' | 'error' | null;
  handleSystemReset: () => Promise<void>;
  autoRestartCountdown: number | null;
  cancelAutoRestart: () => void;
  // Helpers
  addLogEntry: (message: string, level?: LogEntry['level'], details?: LogDetails) => void;
}

// Create initial system checks state
function createInitialSystemChecks(): SystemChecks {
  return {
    backend_api: { name: 'Backend API', status: 'pending', message: 'Not checked' },
    agent_connection: { name: 'Agent Connection', status: 'pending', message: 'Not checked' },
    network_interfaces: { name: 'Network Interfaces', status: 'pending', message: 'Not checked' },
    iperf3_agent: { name: 'iperf3 on Agent', status: 'pending', message: 'Not checked' },
    connectivity_test: { name: 'Connectivity Test', status: 'pending', message: 'Not checked' },
  };
}


export function useTestEngine({
  mode,
  channelConfigs,
  channelCount,
  plan,
  threshold = 900,
  onAutoDetect,
}: UseTestEngineOptions): UseTestEngineReturn {
  // ═══════════════════════════════════════════════════════════════════════════
  // SHARED STATE
  // ═══════════════════════════════════════════════════════════════════════════

  const [testState, setTestState] = useState<TestState>('idle');
  const [logEntries, setLogEntries] = useState<LogEntry[]>([]);
  const [elapsed, setElapsed] = useState(0);

  // Preflight state (kept inline - small)
  const [systemChecks, setSystemChecks] = useState<SystemChecks>(createInitialSystemChecks);
  const [isCheckingSystem, setIsCheckingSystem] = useState(false);

  // Recovery state (kept inline - small)
  const [isResetting, setIsResetting] = useState(false);
  const [resetResult, setResetResult] = useState<'success' | 'error' | null>(null);
  const [autoRestartCountdown, setAutoRestartCountdown] = useState<number | null>(null);

  // Refs
  const autoRestartTimerRef = useRef<number | null>(null);
  const autoRestartCountdownRef = useRef<number | null>(null);
  const autoRestartRequestedRef = useRef(false);
  const sessionIdRef = useRef<string | null>(null);

  // ═══════════════════════════════════════════════════════════════════════════
  // LOGGER HELPER
  // ═══════════════════════════════════════════════════════════════════════════

  const addLogEntry = useCallback(
    (message: string, level: LogEntry['level'] = 'info', details?: LogDetails) => {
      const entry: LogEntry = { timestamp: formatTimestamp(), message, level };
      if (details) {
        entry.details = details;
      }
      setLogEntries((prev) => [...prev, entry].slice(-100));
    },
    []
  );

  // ═══════════════════════════════════════════════════════════════════════════
  // SYSTEM HEALTH (composed hook)
  // ═══════════════════════════════════════════════════════════════════════════

  const handleBackendDeath = useCallback(() => {
    // Stop all timers and polling
    setTestState('completed');
    addLogEntry('─── BACKEND DISCONNECTED ───', 'error');
    addLogEntry('✗ Lost connection to backend service', 'error');
    addLogEntry('Test stopped - waiting for backend recovery...', 'warning');

    // Start recovery countdown
    addLogEntry('Auto-recovery in 5 seconds...', 'info');
    setAutoRestartCountdown(5);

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

    autoRestartTimerRef.current = window.setTimeout(() => {
      setAutoRestartCountdown(null);
      addLogEntry('─── AUTO-RECOVERY ───', 'info');
      setTestState('idle');
      setElapsed(0);
      autoRestartRequestedRef.current = true;
    }, 5000);
  }, [addLogEntry]);

  const systemHealth = useSystemHealth({
    onBackendDied: handleBackendDeath,
    addLogEntry,
  });

  // ═══════════════════════════════════════════════════════════════════════════
  // METRICS POLLER (composed hook)
  // ═══════════════════════════════════════════════════════════════════════════

  const metricsPoller = useMetricsPoller({
    sessionId: sessionIdRef.current,
    plan,
    addLogEntry,
    onTestCompleted: () => {
      setTestState('completed');
      systemHealth.stopHealthMonitoring();
    },
    onElapsedUpdate: setElapsed,
    onTestStateChange: setTestState,
    testState,
    stopRequestedRef: systemHealth.stopRequestedRef,
  });

  // ═══════════════════════════════════════════════════════════════════════════
  // TEST RUNNER (composed hook)
  // ═══════════════════════════════════════════════════════════════════════════

  const testRunner = useTestRunner({
    mode,
    channelConfigs,
    channelCount,
    plan,
    threshold,
    addLogEntry,
    onSessionCreated: (id) => {
      sessionIdRef.current = id;
    },
    onElapsedUpdate: setElapsed,
    startHealthMonitoring: systemHealth.startHealthMonitoring,
    stopHealthMonitoring: systemHealth.stopHealthMonitoring,
    startMetricsPolling: metricsPoller.startPolling,
    stopMetricsPolling: metricsPoller.stopPolling,
    stopRequestedRef: systemHealth.stopRequestedRef,
    backendDiedRef: systemHealth.backendDiedRef,
  });

  // ═══════════════════════════════════════════════════════════════════════════
  // PREFLIGHT CHECKS (kept inline - ~80 lines)
  // ═══════════════════════════════════════════════════════════════════════════

  const systemReady =
    systemChecks.backend_api.status === 'pass' &&
    systemChecks.agent_connection.status === 'pass' &&
    systemChecks.network_interfaces.status === 'pass' &&
    systemChecks.iperf3_agent.status === 'pass' &&
    (systemChecks.connectivity_test.status === 'pass' || systemChecks.connectivity_test.status === 'skip');

  const runPreflightChecks = useCallback(async (): Promise<boolean> => {
    setIsCheckingSystem(true);

    setSystemChecks({
      backend_api: { name: 'Backend API', status: 'running', message: 'Checking...' },
      agent_connection: { name: 'Agent Connection', status: 'running', message: 'Checking...' },
      network_interfaces: { name: 'Network Interfaces', status: 'running', message: 'Checking...' },
      iperf3_agent: { name: 'iperf3 on Agent', status: 'running', message: 'Checking...' },
      connectivity_test: { name: 'Connectivity Test', status: 'running', message: 'Checking...' },
    });

    setLogEntries((prev) => [...prev, {
      timestamp: formatTimestamp(),
      message: '─── PREFLIGHT CHECKS ───',
      level: 'info'
    }]);

    try {
      const response = await api.get('/preflight');
      const data = response.data;
      const checks = data.checks || {};

      const newChecks: SystemChecks = {
        backend_api: {
          name: checks.backend_api?.name || 'Backend API',
          status: checks.backend_api?.status === 'pass' ? 'pass' : 'fail',
          message: checks.backend_api?.message || 'Unknown',
          details: checks.backend_api?.details,
        },
        agent_connection: {
          name: checks.agent_connection?.name || 'Agent Connection',
          status: checks.agent_connection?.status === 'pass' ? 'pass' : 'fail',
          message: checks.agent_connection?.message || 'Unknown',
          details: checks.agent_connection?.details,
        },
        network_interfaces: {
          name: checks.network_interfaces?.name || 'Network Interfaces',
          status: checks.network_interfaces?.status === 'pass' ? 'pass' :
                  checks.network_interfaces?.status === 'warn' ? 'warn' : 'fail',
          message: checks.network_interfaces?.message || 'Unknown',
          details: checks.network_interfaces?.details,
        },
        iperf3_agent: {
          name: checks.iperf3_agent?.name || 'iperf3 on Agent',
          status: checks.iperf3_agent?.status === 'pass' ? 'pass' : 'fail',
          message: checks.iperf3_agent?.message || 'Unknown',
          details: checks.iperf3_agent?.details,
        },
        connectivity_test: {
          name: checks.connectivity_test?.name || 'Connectivity Test',
          status: checks.connectivity_test?.status === 'pass' ? 'pass' :
                  checks.connectivity_test?.status === 'skip' ? 'skip' : 'fail',
          message: checks.connectivity_test?.message || 'Unknown',
          details: checks.connectivity_test?.details,
        },
      };

      setSystemChecks(newChecks);

      Object.values(newChecks).forEach((check) => {
        const icon = check.status === 'pass' ? '✓' :
                     check.status === 'warn' ? '⚠' :
                     check.status === 'skip' ? '○' : '✗';
        const level = check.status === 'pass' ? 'success' :
                      check.status === 'warn' ? 'warning' :
                      check.status === 'skip' ? 'warning' : 'error';
        setLogEntries((prev) => [...prev, {
          timestamp: formatTimestamp(),
          message: `${icon} ${check.name}: ${check.message}`,
          level,
        }]);
      });

      const allPassed = data.ready_to_test;
      setLogEntries((prev) => [...prev, {
        timestamp: formatTimestamp(),
        message: allPassed
          ? '─── ALL CHECKS PASSED ───'
          : '─── CHECKS FAILED - Cannot start test ───',
        level: allPassed ? 'success' : 'error',
      }]);

      setIsCheckingSystem(false);
      return allPassed;

    } catch (err) {
      const failedChecks: SystemChecks = {
        backend_api: { name: 'Backend API', status: 'fail', message: 'Cannot connect to backend' },
        agent_connection: { name: 'Agent Connection', status: 'fail', message: 'Skipped - backend unreachable' },
        network_interfaces: { name: 'Network Interfaces', status: 'fail', message: 'Skipped - backend unreachable' },
        iperf3_agent: { name: 'iperf3 on Agent', status: 'fail', message: 'Skipped - backend unreachable' },
        connectivity_test: { name: 'Connectivity Test', status: 'fail', message: 'Skipped - backend unreachable' },
      };

      setSystemChecks(failedChecks);

      setLogEntries((prev) => [...prev, {
        timestamp: formatTimestamp(),
        message: '✗ Backend API: Cannot connect to backend',
        level: 'error',
      }, {
        timestamp: formatTimestamp(),
        message: '─── CHECKS FAILED - Cannot start test ───',
        level: 'error',
      }]);

      setIsCheckingSystem(false);
      return false;
    }
  }, []);

  // Run preflight checks on mount
  useEffect(() => {
    if (mode !== 'load' && mode !== 'production') return;
    runPreflightChecks();
  }, [mode, runPreflightChecks]);

  // ═══════════════════════════════════════════════════════════════════════════
  // TEST ORCHESTRATION
  // ═══════════════════════════════════════════════════════════════════════════

  const startTest = useCallback(async () => {
    // Pre-start channel verification
    const hasActiveChannels = channelConfigs.some(c => c.trafficType !== 'off');

    if (!hasActiveChannels && onAutoDetect) {
      addLogEntry('No channels configured - running auto-detect...', 'info');

      const detectedCount = await onAutoDetect();

      if (detectedCount === 0) {
        addLogEntry('No channels detected - cannot start test', 'error');
        return;
      }

      addLogEntry(`Detected ${detectedCount} channel(s)`, 'info');
      await new Promise(resolve => setTimeout(resolve, 100));
    }

    // Run preflight checks
    addLogEntry('Running pre-test checks...', 'info');
    const preflightPassed = await runPreflightChecks();

    if (!preflightPassed) {
      addLogEntry('Pre-test checks failed - test aborted', 'error');
      return;
    }

    addLogEntry('Pre-test checks passed - starting test', 'success');

    // Reset metrics and start test
    metricsPoller.resetMetrics();
    setTestState('running');

    const success = await testRunner.startTest();
    if (!success) {
      setTestState('idle');
    }
  }, [channelConfigs, onAutoDetect, addLogEntry, runPreflightChecks, metricsPoller, testRunner]);

  const stopTest = useCallback(async () => {
    await testRunner.stopTest();
    metricsPoller.stopPolling();
    setTestState('completed');
  }, [testRunner, metricsPoller]);

  const resetTest = useCallback(() => {
    systemHealth.stopRequestedRef.current = true;
    autoRestartRequestedRef.current = false;
    systemHealth.resetFailCounter();

    if (autoRestartTimerRef.current) {
      clearTimeout(autoRestartTimerRef.current);
      autoRestartTimerRef.current = null;
    }
    if (autoRestartCountdownRef.current) {
      clearInterval(autoRestartCountdownRef.current);
      autoRestartCountdownRef.current = null;
    }

    testRunner.resetTest();
    metricsPoller.resetMetrics();
    metricsPoller.stopPolling();
    systemHealth.stopHealthMonitoring();

    setTestState('idle');
    setElapsed(0);
    setLogEntries([]);
    setAutoRestartCountdown(null);
    setIsResetting(false);
    setResetResult(null);
    sessionIdRef.current = null;

    // Emergency stop (best effort)
    api.post('/emergency-stop').catch(() => {});
  }, [systemHealth, testRunner, metricsPoller]);

  // ═══════════════════════════════════════════════════════════════════════════
  // RECOVERY (kept inline - ~60 lines)
  // ═══════════════════════════════════════════════════════════════════════════

  const cancelAutoRestart = useCallback(() => {
    if (autoRestartTimerRef.current) {
      clearTimeout(autoRestartTimerRef.current);
      autoRestartTimerRef.current = null;
    }
    if (autoRestartCountdownRef.current) {
      clearInterval(autoRestartCountdownRef.current);
      autoRestartCountdownRef.current = null;
    }
    setAutoRestartCountdown(null);
    addLogEntry('Auto-restart cancelled', 'warning');
  }, [addLogEntry]);

  const handleSystemReset = useCallback(async () => {
    setIsResetting(true);
    setResetResult(null);
    addLogEntry('─── SYSTEM RESET ───', 'warning');
    addLogEntry('Resetting system...', 'info');

    try {
      const result = await resetSystem();

      if (result.ready_to_test) {
        setResetResult('success');
        addLogEntry('✓ System reset successful', 'success');

        if (result.details) {
          if (result.details.local_processes_killed) {
            addLogEntry('  • Local iperf3 processes cleared', 'info');
          }
          if (result.details.agent_reset) {
            addLogEntry('  • Agent reset complete', 'info');
          }
          if (result.details.sessions_cleared) {
            addLogEntry('  • Stuck sessions cleared', 'info');
          }
        }

        addLogEntry('Re-checking system...', 'info');
        const checksPass = await runPreflightChecks();

        if (checksPass) {
          addLogEntry('System ready - you can start the test', 'success');
        } else {
          addLogEntry('System checks still failing - please investigate', 'warning');
        }

        setTimeout(() => setResetResult(null), 3000);

      } else {
        setResetResult('error');
        addLogEntry('✗ System reset failed', 'error');
        if (result.details?.errors) {
          result.details.errors.forEach((err: string) => {
            addLogEntry(`  • ${err}`, 'error');
          });
        }
        setTimeout(() => setResetResult(null), 3000);
      }

    } catch (err) {
      console.error('System reset failed:', err);
      setResetResult('error');
      addLogEntry('✗ System reset failed: Network error', 'error');
      setTimeout(() => setResetResult(null), 3000);
    } finally {
      setIsResetting(false);
    }
  }, [addLogEntry, runPreflightChecks]);

  // Auto-restart effect
  useEffect(() => {
    if (testState === 'idle' && autoRestartRequestedRef.current) {
      autoRestartRequestedRef.current = false;
      const timer = setTimeout(() => {
        startTest();
      }, 200);
      return () => clearTimeout(timer);
    }
  }, [testState, startTest]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (autoRestartTimerRef.current) clearTimeout(autoRestartTimerRef.current);
      if (autoRestartCountdownRef.current) clearInterval(autoRestartCountdownRef.current);
    };
  }, []);

  // ═══════════════════════════════════════════════════════════════════════════
  // RETURN (unified interface - backwards compatible)
  // ═══════════════════════════════════════════════════════════════════════════

  return {
    testState,
    elapsed: testRunner.elapsed || elapsed,
    channelMetrics: metricsPoller.channelMetrics,
    channelResults: testRunner.channelResults,
    currentChannel: testRunner.currentChannel,
    logEntries,
    currentEventConfigs: metricsPoller.currentEventConfigs,
    videoSegmentResults: metricsPoller.videoSegmentResults,
    enrichedEvents: metricsPoller.enrichedEvents,
    currentSegmentIndex: metricsPoller.currentSegmentIndex,
    systemChecks,
    systemReady,
    isCheckingSystem,
    runPreflightChecks,
    startTest,
    stopTest,
    resetTest,
    isResetting,
    resetResult,
    handleSystemReset,
    autoRestartCountdown,
    cancelAutoRestart,
    addLogEntry,
  };
}
