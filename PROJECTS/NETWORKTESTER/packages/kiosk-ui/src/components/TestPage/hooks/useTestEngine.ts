// SOW-029: Test Page Unification - Shared Test Engine Hook
// SOW-035: Enhanced with rich event logging
// SOW-036: System preflight checks and pre-test validation
// SOW-052: Added video per-second metrics extraction
// SOW-097: Added jitter to polling intervals

import { useState, useCallback, useRef, useEffect } from 'react';
import { api, resetSystem } from '../../../api/kiosk-backend';
import { addJitter } from '../../../utils/polling';
import { HEALTH_CHECK_POLL_CONFIG, METRICS_POLL_CONFIG } from '../../../constants/polling';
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
import type { VideoPerSecondMetric } from '../../../types/plotMetrics';
import { formatTimestamp, toApiChannelName, toBackendPort } from '../types';

// SOW-052: Video segment result with per-second metrics
export interface VideoSegmentResult {
  channel: string;
  segmentIndex: number;
  segmentName: string;
  segmentStartTime: number;  // Timestamp when segment started
  perSecondMetrics: VideoPerSecondMetric[];
}

// Constants
// SOW-087: Fixed to match backend VALID_CHANNELS (4 channels)
const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4'] as const;
const PRODUCTION_TEST_DURATION = 10; // seconds per channel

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
}

export interface UseTestEngineReturn {
  // State
  testState: TestState;
  elapsed: number;
  channelMetrics: ChannelMetrics[];
  channelResults: ChannelResult[];
  currentChannel: string | null;
  logEntries: LogEntry[];
  // SOW-050: Current event's channel configs for per-event plot mode
  currentEventConfigs: ChannelConfig[] | null;
  // SOW-052: Video segment results with per-second metrics for plotting
  videoSegmentResults: VideoSegmentResult[];
  // SOW-073: Events enriched with actualStartTime from backend
  enrichedEvents: TimelineEvent[];
  // SOW-074: Current segment index for statistics reset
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

// Create initial metrics
function createInitialMetrics(): ChannelMetrics[] {
  return CHANNELS.map((ch) => ({
    channel: ch,
    throughputMbps: 0,
    status: 'idle',
  }));
}

// Create initial results
function createInitialResults(selectedChannels: string[]): ChannelResult[] {
  return CHANNELS.map((channel) => ({
    channel,
    status: selectedChannels.includes(channel) ? 'pending' : 'skipped',
    speedMbps: undefined,
  }));
}

export function useTestEngine({
  mode,
  channelConfigs,
  channelCount,
  plan,
  threshold = 900,
}: UseTestEngineOptions): UseTestEngineReturn {
  // State
  const [testState, setTestState] = useState<TestState>('idle');
  const [elapsed, setElapsed] = useState(0);
  const [channelMetrics, setChannelMetrics] = useState<ChannelMetrics[]>(createInitialMetrics);
  const [channelResults, setChannelResults] = useState<ChannelResult[]>(() =>
    createInitialResults(CHANNELS.slice(0, channelCount))
  );
  const [currentChannel, setCurrentChannel] = useState<string | null>(null);
  const [logEntries, setLogEntries] = useState<LogEntry[]>([]);
  // SOW-050: Track current event's channel configs for per-event plot mode switching
  const [currentEventConfigs, setCurrentEventConfigs] = useState<ChannelConfig[] | null>(null);
  // SOW-052: Track completed video segments with per-second metrics
  const [videoSegmentResults, setVideoSegmentResults] = useState<VideoSegmentResult[]>([]);
  // SOW-073: Events with actualStartTime populated from backend
  const [enrichedEvents, setEnrichedEvents] = useState<TimelineEvent[]>(() => plan.events);
  // SOW-074: Track current segment index for statistics reset
  const [currentSegmentIndex, setCurrentSegmentIndex] = useState<number>(0);

  // System checks state
  const [systemChecks, setSystemChecks] = useState<SystemChecks>(createInitialSystemChecks);
  const [isCheckingSystem, setIsCheckingSystem] = useState(false);

  // System reset state
  const [isResetting, setIsResetting] = useState(false);
  const [resetResult, setResetResult] = useState<'success' | 'error' | null>(null);
  const [autoRestartCountdown, setAutoRestartCountdown] = useState<number | null>(null);

  // Refs
  const stopRequestedRef = useRef(false);
  const timerRef = useRef<number | null>(null);
  const pollRef = useRef<number | null>(null);
  const sessionIdRef = useRef<string | null>(null);
  const pollCountRef = useRef(0); // Track poll count for periodic aggregate logging
  const autoRestartTimerRef = useRef<number | null>(null);
  const autoRestartCountdownRef = useRef<number | null>(null);
  const autoRestartRequestedRef = useRef(false);
  const healthCheckRef = useRef<number | null>(null);
  const healthFailCountRef = useRef(0);
  const backendDiedRef = useRef(false);
  // SOW-052: Track segment start times for video per-second metrics timestamping
  const segmentStartTimesRef = useRef<Record<number, number>>({});

  // Compute systemReady from checks
  const systemReady =
    systemChecks.backend_api.status === 'pass' &&
    systemChecks.agent_connection.status === 'pass' &&
    systemChecks.network_interfaces.status === 'pass' &&
    systemChecks.iperf3_agent.status === 'pass' &&
    (systemChecks.connectivity_test.status === 'pass' || systemChecks.connectivity_test.status === 'skip');

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (pollRef.current) clearInterval(pollRef.current);
      if (autoRestartTimerRef.current) clearTimeout(autoRestartTimerRef.current);
      if (autoRestartCountdownRef.current) clearInterval(autoRestartCountdownRef.current);
      if (healthCheckRef.current) clearInterval(healthCheckRef.current);
    };
  }, []);

  // Auto-restart effect - triggers when testState becomes idle and autoRestartRequested is true
  useEffect(() => {
    if (testState === 'idle' && autoRestartRequestedRef.current) {
      autoRestartRequestedRef.current = false;
      // Small delay to ensure state is fully reset
      const timer = setTimeout(() => {
        // Start test will run preflight checks and then start
        if (mode === 'load') {
          startLoadTestRef.current?.();
        } else {
          startProductionTestRef.current?.();
        }
      }, 200);
      return () => clearTimeout(timer);
    }
  }, [testState, mode]);

  // Refs for start functions (to avoid circular dependencies)
  const startLoadTestRef = useRef<(() => Promise<void>) | null>(null);
  const startProductionTestRef = useRef<(() => Promise<void>) | null>(null);

  // Run preflight checks - can be called on mount or before test
  const runPreflightChecks = useCallback(async (): Promise<boolean> => {
    setIsCheckingSystem(true);

    // Reset all checks to running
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

      // Update system checks state from response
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

      // Log each check result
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

      // Log overall result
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
      // API call failed - backend is unreachable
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

  // SOW-043: Run preflight checks on mount for load and production test modes
  // Previously only 'load' mode ran checks, leaving production unvalidated
  useEffect(() => {
    if (mode !== 'load' && mode !== 'production') return;
    runPreflightChecks();
  }, [mode, runPreflightChecks]);

  // Add log entry - SOW-035: Enhanced with optional details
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

  // Handle backend death - stop test and trigger recovery
  const handleBackendDeath = useCallback(() => {
    if (backendDiedRef.current) return; // Already handling
    backendDiedRef.current = true;

    // Stop all timers
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    if (healthCheckRef.current) {
      clearInterval(healthCheckRef.current);
      healthCheckRef.current = null;
    }

    // Log the error
    addLogEntry('─── BACKEND DISCONNECTED ───', 'error');
    addLogEntry('✗ Lost connection to backend service', 'error');
    addLogEntry('Test stopped - waiting for backend recovery...', 'warning');

    // Set test state to completed (error state)
    setTestState('completed');
    // SOW-050: Reset current event configs on error
    setCurrentEventConfigs(null);
    stopRequestedRef.current = true;

    // Start recovery countdown (5 seconds)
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

    // Auto-trigger reset after 5 seconds
    autoRestartTimerRef.current = window.setTimeout(() => {
      setAutoRestartCountdown(null);
      addLogEntry('─── AUTO-RECOVERY ───', 'info');
      addLogEntry('Attempting system reset...', 'info');

      // Reset flags for next test
      backendDiedRef.current = false;
      healthFailCountRef.current = 0;

      // Trigger the reset
      // Note: handleSystemReset will be called via the auto-restart mechanism
      setTestState('idle');
      setElapsed(0);
      setChannelMetrics(createInitialMetrics());
      setChannelResults(createInitialResults(CHANNELS.slice(0, channelCount)));
      setCurrentChannel(null);
      sessionIdRef.current = null;
      stopRequestedRef.current = false;

      // Set flag to trigger system reset then restart
      autoRestartRequestedRef.current = true;
    }, 5000);
  }, [addLogEntry, channelCount]);

  // Check backend health during test
  const checkBackendHealth = useCallback(async () => {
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
      addLogEntry(`⚠ Backend health check failed (${healthFailCountRef.current}/2)`, 'warning');

      // Two consecutive failures = backend is dead
      if (healthFailCountRef.current >= 2) {
        handleBackendDeath();
        return false;
      }
    }
    return true;
  }, [addLogEntry, handleBackendDeath]);

  // Start backend health monitoring when test starts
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

  // Update channel result
  const updateChannelResult = useCallback(
    (channel: string, updates: Partial<ChannelResult>) => {
      setChannelResults((prev) =>
        prev.map((r) => (r.channel === channel ? { ...r, ...updates } : r))
      );
    },
    []
  );

  // Track logged skipped channels to avoid duplicate logs
  const loggedSkippedChannelsRef = useRef<Set<string>>(new Set());
  // Track completed segments to log results once
  const loggedCompletedSegmentsRef = useRef<Set<number>>(new Set());
  // SOW-073: Track segments we've logged "SEGMENT STARTED" for
  const loggedSegmentStartedRef = useRef<Set<number>>(new Set());
  // SOW-073: Track segments we've logged "SEGMENT ENDING" for
  const loggedSegmentEndingRef = useRef<Set<number>>(new Set());

  // Poll metrics (load test)
  const pollMetrics = useCallback(async () => {
    if (!sessionIdRef.current) return;

    try {
      const response = await api.get(`/load-test/${sessionIdRef.current}/metrics`);
      const data = response.data;

      pollCountRef.current += 1;

      // Handle event-chunked segments
      if (data.test_method === 'event-chunked' && data.segments) {
        // Check if backend reports test completed
        if (data.status === 'completed' || data.status === 'failed') {
          // Stop ALL intervals: polling, health monitoring, AND the event timer
          if (pollRef.current) {
            clearInterval(pollRef.current);
            pollRef.current = null;
          }
          if (healthCheckRef.current) {
            clearInterval(healthCheckRef.current);
            healthCheckRef.current = null;
          }
          if (timerRef.current) {
            clearInterval(timerRef.current);
            timerRef.current = null;
          }

          // Log final results for any remaining segments
          for (const segment of data.segments) {
            if (segment.state === 'populated' && !loggedCompletedSegmentsRef.current.has(segment.index)) {
              loggedCompletedSegmentsRef.current.add(segment.index);
              const aggregate = segment.aggregate;
              const hasChannels = segment.channels && segment.channels.length > 0;
              const totalThroughput = aggregate?.throughput_mbps || 0;

              if (!hasChannels || totalThroughput === 0) {
                addLogEntry(`⚠ SEGMENT "${segment.event_name}": No active traffic (channels OFF or interface DOWN)`, 'warning');
                if (segment.skipped_channels && segment.skipped_channels.length > 0) {
                  segment.skipped_channels.forEach((skip: { port: string; reason: string }) => {
                    const portNum = skip.port.replace('port', '');
                    addLogEntry(`  ⊘ CH ${portNum}: ${skip.reason}`, 'warning');
                  });
                }
              } else if (aggregate && aggregate.throughput_mbps !== undefined) {
                const formatted = aggregate.throughput_mbps >= 1000
                  ? `${(aggregate.throughput_mbps / 1000).toFixed(2)} Gbps`
                  : `${aggregate.throughput_mbps.toFixed(0)} Mbps`;
                addLogEntry(`✓ SEGMENT COMPLETE: "${segment.event_name}" - ${formatted} (${aggregate.efficiency_percent?.toFixed(0) || 0}% efficiency)`, 'success');

                segment.channels.forEach((ch: { port: string; throughputMbps: number; status: string }) => {
                  const portNum = ch.port.replace('port', '');
                  const channelName = `CH ${portNum}`;
                  const chFormatted = ch.throughputMbps >= 1000
                    ? `${(ch.throughputMbps / 1000).toFixed(2)} Gbps`
                    : `${ch.throughputMbps.toFixed(0)} Mbps`;
                  const statusIcon = ch.status === 'healthy' ? '✓' : ch.status === 'degraded' ? '⚠' : '✗';
                  addLogEntry(`  ${statusIcon} ${channelName}: ${chFormatted}`, ch.status === 'healthy' ? 'success' : ch.status === 'degraded' ? 'warning' : 'error');
                });
              }
            }
          }

          addLogEntry(`Load test ${data.status}`, data.status === 'completed' ? 'success' : 'error');
          // Set elapsed to full duration so timeline shows complete
          setElapsed(plan.duration);
          setTestState('completed');
          // Reset channel metrics to clear "testing" status
          setChannelMetrics(prev => prev.map(m => ({ ...m, status: 'idle' as const })));
          // SOW-050: Reset current event configs on completion
          setCurrentEventConfigs(null);
          return;
        }

        // Find the current testing or cooldown segment
        const currentSegment = data.segments.find(
          (s: { state: string }) => s.state === 'testing' || s.state === 'cooldown'
        ) || data.segments.find(
          (s: { state: string }) => s.state === 'populated'
        );

        // SOW-055: Handle cooldown state
        if (data.current_segment?.state === 'cooldown') {
          setTestState('cooldown');
          const remaining = data.current_segment.cooldown_remaining || 0;
          if (pollCountRef.current % 2 === 0) {
            addLogEntry(`⏳ Cooldown: ${remaining}s remaining (fetching RX metrics)`, 'info');
          }
        } else if (testState === 'cooldown') {
          // Transition back to running when cooldown ends
          setTestState('running');
        }

        // SOW-050: Update currentEventConfigs for per-event plot mode switching
        // SOW-066: Added debug logging and improved config extraction
        // SOW-074: Update currentSegmentIndex for statistics reset
        if (currentSegment) {
          // Debug logging to trace what's available in the segment
          if (process.env.NODE_ENV === 'development') {
            console.log('[TestEngine] currentSegment:', currentSegment);
            console.log('[TestEngine] channel_configs:', currentSegment.channel_configs);
          }

          if (currentSegment.channel_configs && currentSegment.channel_configs.length > 0) {
            // channel_configs format: { channel: 'CH 1', trafficType: 'video-1080p60' }
            setCurrentEventConfigs(currentSegment.channel_configs);
          }

          // SOW-074: Track segment index for statistics reset
          if (typeof currentSegment.index === 'number') {
            setCurrentSegmentIndex(currentSegment.index);
          }
        }

        // Check for skipped channels in segments
        for (const segment of data.segments) {
          if (segment.skipped_channels && segment.skipped_channels.length > 0) {
            for (const skipped of segment.skipped_channels) {
              // Create a unique key for this skip event
              const skipKey = `${segment.index}-${skipped.port}`;
              if (!loggedSkippedChannelsRef.current.has(skipKey)) {
                loggedSkippedChannelsRef.current.add(skipKey);
                // Convert port name to channel (port1 -> CH 1)
                const portNum = skipped.port.replace('port', '');
                const channelName = `CH ${portNum}`;
                addLogEntry(`⚠ ${channelName} skipped: ${skipped.reason}`, 'warning');
              }
            }
          }

          // SOW-052: Track segment start time when it begins testing
          if (segment.state === 'testing' && !segmentStartTimesRef.current[segment.index]) {
            segmentStartTimesRef.current[segment.index] = Date.now();
          }

          // SOW-073: Log SEGMENT STARTED when we first detect a segment is testing
          if (segment.state === 'testing' && !loggedSegmentStartedRef.current.has(segment.index)) {
            loggedSegmentStartedRef.current.add(segment.index);
            // Use actual_start_time from backend if available, otherwise use current elapsed
            const actualStartTime = segment.actual_start_time !== undefined
              ? segment.actual_start_time
              : data.elapsed_seconds;
            addLogEntry(`▶ SEGMENT STARTED: "${segment.event_name}" @ ${actualStartTime?.toFixed(1) || '?'}s`, 'event');

            // SOW-073: Update enrichedEvents with actualStartTime
            if (actualStartTime !== undefined) {
              setEnrichedEvents(prev => prev.map(e =>
                e.name === segment.event_name
                  ? { ...e, actualStartTime }
                  : e
              ));
            }
          }

          // Log segment completion results once
          if (segment.state === 'populated' && !loggedCompletedSegmentsRef.current.has(segment.index)) {
            loggedCompletedSegmentsRef.current.add(segment.index);
            const aggregate = segment.aggregate;

            // Check if segment had no active channels
            const hasChannels = segment.channels && segment.channels.length > 0;
            const totalThroughput = aggregate?.throughput_mbps || 0;

            if (!hasChannels || totalThroughput === 0) {
              // No active channels - warn user
              addLogEntry(`⚠ SEGMENT "${segment.event_name}": No active traffic (channels OFF or interface DOWN)`, 'warning');
              if (segment.skipped_channels && segment.skipped_channels.length > 0) {
                segment.skipped_channels.forEach((skip: { port: string; reason: string }) => {
                  const portNum = skip.port.replace('port', '');
                  addLogEntry(`  ⊘ CH ${portNum}: ${skip.reason}`, 'warning');
                });
              }
            } else if (aggregate && aggregate.throughput_mbps !== undefined) {
              const formatted = aggregate.throughput_mbps >= 1000
                ? `${(aggregate.throughput_mbps / 1000).toFixed(2)} Gbps`
                : `${aggregate.throughput_mbps.toFixed(0)} Mbps`;
              addLogEntry(`✓ SEGMENT COMPLETE: "${segment.event_name}" - ${formatted} (${aggregate.efficiency_percent?.toFixed(0) || 0}% efficiency)`, 'success');

              // Log individual channel results
              segment.channels.forEach((ch: { port: string; throughputMbps: number; status: string }) => {
                const portNum = ch.port.replace('port', '');
                const channelName = `CH ${portNum}`;
                const chFormatted = ch.throughputMbps >= 1000
                  ? `${(ch.throughputMbps / 1000).toFixed(2)} Gbps`
                  : `${ch.throughputMbps.toFixed(0)} Mbps`;
                const statusIcon = ch.status === 'healthy' ? '✓' : ch.status === 'degraded' ? '⚠' : '✗';
                addLogEntry(`  ${statusIcon} ${channelName}: ${chFormatted}`, ch.status === 'healthy' ? 'success' : ch.status === 'degraded' ? 'warning' : 'error');
              });

              // SOW-052: Extract video per-second metrics for plotting
              if (segment.channels && segment.channels.length > 0) {
                const segmentStartTime = segmentStartTimesRef.current[segment.index] || Date.now();
                segment.channels.forEach((ch: { port: string; videoMetrics?: { perSecondMetrics?: VideoPerSecondMetric[] } }) => {
                  const perSecondMetrics = ch.videoMetrics?.perSecondMetrics;
                  if (perSecondMetrics && perSecondMetrics.length > 0) {
                    const portNum = ch.port.replace('port', '');
                    const channelName = `CH ${portNum}`;
                    setVideoSegmentResults(prev => [
                      ...prev,
                      {
                        channel: channelName,
                        segmentIndex: segment.index,
                        segmentName: segment.event_name,
                        segmentStartTime,
                        perSecondMetrics,
                      },
                    ]);
                  }
                });
              }
            }
          }
        }

        // Update metrics from current segment channels
        if (currentSegment && currentSegment.channels && currentSegment.channels.length > 0) {
          const updatedMetrics = CHANNELS.map((ch) => {
            const apiChannel = currentSegment.channels.find(
              (c: { port: string }) => {
                const portNum = c.port.replace('port', '');
                return `CH ${portNum}` === ch || c.port === toApiChannelName(ch);
              }
            );
            // Use the throughput value from the API
            const throughput = apiChannel?.throughputMbps || 0;
            return {
              channel: ch,
              throughputMbps: throughput,
              status: apiChannel?.status || 'idle',
              // Pass through video/lidar metrics for logging
              jitterMs: apiChannel?.jitterMs,
              lossPercent: apiChannel?.lossPercent,
              trafficType: apiChannel?.trafficType,
            };
          });
          setChannelMetrics(updatedMetrics);

          // Log throughput every 2 seconds (every 2 polls)
          if (pollCountRef.current % 2 === 0) {
            const activeChannels = updatedMetrics.filter(m => m.throughputMbps > 0);
            if (activeChannels.length > 0) {
              // Log individual channel throughput with additional metrics
              activeChannels.forEach((m: { channel: string; throughputMbps: number; jitterMs?: number; lossPercent?: number; trafficType?: string }) => {
                const throughputFormatted = m.throughputMbps >= 1000
                  ? `${(m.throughputMbps / 1000).toFixed(2)} Gbps`
                  : `${m.throughputMbps.toFixed(1)} Mbps`;

                // Build metrics string with available data
                let metricsStr = throughputFormatted;
                if (m.jitterMs !== undefined && m.jitterMs !== null) {
                  metricsStr += ` | jitter: ${m.jitterMs.toFixed(2)}ms`;
                }
                if (m.lossPercent !== undefined && m.lossPercent !== null) {
                  metricsStr += ` | loss: ${m.lossPercent.toFixed(2)}%`;
                }

                addLogEntry(`📊 ${m.channel}: ${metricsStr}`, 'info');
              });

              // Log aggregate if multiple channels
              if (activeChannels.length > 1) {
                const totalMbps = activeChannels.reduce((sum, m) => sum + m.throughputMbps, 0);
                const formatted = totalMbps >= 1000
                  ? `${(totalMbps / 1000).toFixed(2)} Gbps`
                  : `${totalMbps.toFixed(1)} Mbps`;
                addLogEntry(`📈 Total: ${formatted}`, 'info');
              }
            }
          }
        } else if (currentSegment && currentSegment.state === 'testing') {
          // Segment is testing - check for live metrics from backend (SOW-051)
          const liveMetrics = data.live_metrics;
          const segmentIndex = currentSegment.index;
          const segmentData = data.segments?.[segmentIndex];
          const segChannelConfigs = segmentData?.channel_configs || [];

          if (liveMetrics && liveMetrics.length > 0) {
            // SOW-051: Use REAL live metrics from iperf3 streaming
            const liveMetricsMap = new Map(
              liveMetrics.map((m: { port: string; throughputMbps: number; status: string; jitterMs?: number; lossPercent?: number }) => [m.port, m])
            );

            const testingMetrics = CHANNELS.map((ch) => {
              const portName = `port${ch.replace('CH ', '')}`;
              const liveData = liveMetricsMap.get(portName) as { throughputMbps: number; status: string; jitterMs?: number; lossPercent?: number } | undefined;
              const channelConfig = segChannelConfigs.find(
                (cc: { channel: string; trafficType: string }) => cc.channel === ch
              );

              return {
                channel: ch,
                throughputMbps: liveData?.throughputMbps || 0,
                status: (liveData?.status || 'idle') as 'testing' | 'idle' | 'active' | 'error' | 'disconnected',
                trafficType: channelConfig?.trafficType,
                jitterMs: liveData?.jitterMs,
                lossPercent: liveData?.lossPercent,
              };
            });
            setChannelMetrics(testingMetrics);

            // Log live throughput every 2 polls
            if (pollCountRef.current % 2 === 0) {
              const activeChannels = testingMetrics.filter(m => m.throughputMbps > 0);
              if (activeChannels.length > 0) {
                activeChannels.forEach((m) => {
                  const throughputFormatted = m.throughputMbps >= 1000
                    ? `${(m.throughputMbps / 1000).toFixed(2)} Gbps`
                    : `${m.throughputMbps.toFixed(1)} Mbps`;
                  let metricsStr = throughputFormatted;
                  if (m.jitterMs !== undefined && m.jitterMs !== null) {
                    metricsStr += ` | jitter: ${m.jitterMs.toFixed(2)}ms`;
                  }
                  if (m.lossPercent !== undefined && m.lossPercent !== null) {
                    metricsStr += ` | loss: ${m.lossPercent.toFixed(2)}%`;
                  }
                  addLogEntry(`📊 ${m.channel}: ${metricsStr}`, 'info');
                });
              }
            }
          } else if (segChannelConfigs.length > 0) {
            // Fallback: No live metrics yet, show testing status but don't estimate throughput
            // Setting throughput to 0 ensures no fake data points appear on the plot
            // (plot filters for throughputMbps > 0)
            const testingMetrics = CHANNELS.map((ch) => {
              const channelConfig = segChannelConfigs.find(
                (cc: { channel: string; trafficType: string }) => cc.channel === ch
              );
              const isActive = channelConfig && channelConfig.trafficType !== 'off';

              // Don't estimate throughput - wait for real live_metrics to arrive
              // This prevents false 940 Mbps points from appearing on the plot
              return {
                channel: ch,
                throughputMbps: 0,  // Will be updated when live_metrics arrive
                status: (isActive ? 'testing' : 'idle') as 'testing' | 'idle',
                trafficType: channelConfig?.trafficType,
              };
            });
            setChannelMetrics(testingMetrics);

            // Log running status with traffic types
            if (pollCountRef.current % 3 === 0) {
              const activeConfigs = segChannelConfigs.filter(
                (cc: { trafficType: string }) => cc.trafficType !== 'off'
              );
              const trafficTypes = activeConfigs.map(
                (cc: { channel: string; trafficType: string }) => `${cc.channel}: ${cc.trafficType}`
              ).join(', ');
              addLogEntry(`⏳ "${currentSegment.event_name}" testing: ${trafficTypes}`, 'info');
            }
          } else {
            // No channel configs, just log segment name
            if (pollCountRef.current % 3 === 0) {
              addLogEntry(`⏳ Segment "${currentSegment.event_name}" running...`, 'info');
            }
          }
        }
        return;
      }

      // Handle continuous test method (original logic)
      if (data.channels) {
        const updatedMetrics = CHANNELS.map((ch) => {
          const apiChannel = data.channels.find(
            (c: { channel: string }) => c.channel === toApiChannelName(ch)
          );
          return {
            channel: ch,
            throughputMbps: apiChannel?.throughputMbps || apiChannel?.throughput_mbps || 0,
            status: apiChannel?.status || 'idle',
          };
        });
        setChannelMetrics(updatedMetrics);

        // Log throughput every 2 seconds (every 2 polls)
        if (pollCountRef.current % 2 === 0) {
          const activeChannels = updatedMetrics.filter(m => m.throughputMbps > 0);
          if (activeChannels.length > 0) {
            activeChannels.forEach(m => {
              const formatted = m.throughputMbps >= 1000
                ? `${(m.throughputMbps / 1000).toFixed(2)} Gbps`
                : `${m.throughputMbps.toFixed(0)} Mbps`;
              addLogEntry(`📊 ${m.channel}: ${formatted}`, 'info');
            });
          }
        }
      }
    } catch (err) {
      console.error('Failed to poll metrics:', err);
      addLogEntry('⚠ Failed to poll metrics', 'warning');
    }
  }, [addLogEntry, plan.duration]);

  // Run single channel test (production)
  const runChannelTest = useCallback(
    async (channel: string): Promise<boolean> => {
      updateChannelResult(channel, { status: 'testing', speedMbps: undefined });
      setCurrentChannel(channel);
      addLogEntry(`${channel}: Testing throughput...`, 'info');

      try {
        // SOW-049: Fixed API contract - backend expects ports array and snake_case fields
        const response = await api.post('/production-test/start', {
          ports: [toBackendPort(channel)],
          test_duration_seconds: PRODUCTION_TEST_DURATION,
          throughput_threshold_mbps: threshold,
        });

        const sessionId = response.data.session_id;
        let completed = false;
        const startTime = Date.now();

        while (!completed && !stopRequestedRef.current) {
          await new Promise((resolve) => setTimeout(resolve, 500));

          const elapsedTime = (Date.now() - startTime) / 1000;
          if (elapsedTime > PRODUCTION_TEST_DURATION + 5) {
            break;
          }

          try {
            // SOW-049: Fixed endpoint path - backend uses /{session_id}/status
            const statusRes = await api.get(`/production-test/${sessionId}/status`);
            const status = statusRes.data;

            // SOW-049: Fixed response field handling - check status field, use current_metrics
            if (status.status === 'completed' || status.status === 'failed') {
              completed = true;
              // Get throughput from ports_completed array or current_metrics
              const portResult = status.ports_completed?.find(
                (p: { port: string }) => p.port === toBackendPort(channel)
              );
              const throughputMbps = portResult?.throughput_mbps || status.current_metrics?.throughput_mbps || 0;
              const passed = throughputMbps >= threshold;

              updateChannelResult(channel, {
                status: passed ? 'pass' : 'fail',
                speedMbps: throughputMbps,
              });

              addLogEntry(
                `${channel}: ${passed ? 'PASS' : 'FAIL'} - ${throughputMbps} Mbps (threshold: ${threshold})`,
                passed ? 'success' : 'error'
              );

              return passed;
            }
          } catch {
            // Continue polling
          }
        }

        if (stopRequestedRef.current) {
          updateChannelResult(channel, { status: 'skipped' });
          addLogEntry(`${channel}: Skipped (test stopped)`, 'warning');
          return false;
        }

        updateChannelResult(channel, { status: 'fail', speedMbps: 0 });
        addLogEntry(`${channel}: FAIL - Timeout`, 'error');
        return false;
      } catch (err) {
        console.error('Production test API error:', err);
        updateChannelResult(channel, { status: 'fail', speedMbps: 0 });
        addLogEntry(`${channel}: FAIL - API error`, 'error');
        return false;
      }
    },
    [threshold, updateChannelResult, addLogEntry]
  );

  // Start load test
  const startLoadTest = useCallback(async () => {
    setTestState('running');
    setElapsed(0);
    setChannelMetrics(createInitialMetrics());
    stopRequestedRef.current = false;
    pollCountRef.current = 0; // Reset poll counter for aggregate logging
    loggedSkippedChannelsRef.current.clear(); // Reset skipped channels log
    loggedCompletedSegmentsRef.current.clear(); // Reset completed segments log
    // SOW-073: Reset segment transition tracking
    loggedSegmentStartedRef.current.clear();
    loggedSegmentEndingRef.current.clear();
    // SOW-073: Reset enriched events to original plan events (without actualStartTime)
    setEnrichedEvents(plan.events.map(e => ({ ...e, actualStartTime: undefined })));
    // SOW-052: Reset video segment tracking for new test
    setVideoSegmentResults([]);
    segmentStartTimesRef.current = {};
    backendDiedRef.current = false;
    addLogEntry('Load test started', 'info');
    // Debug: Log plan details
    addLogEntry(`Plan: ${plan.events.length} events, ${plan.duration}s duration`, 'info');

    // Start backend health monitoring
    startHealthMonitoring();

    try {
      // Collect ALL ports used in ANY event (not just currently active)
      // This ensures segments later in the test have access to channels that start as 'off'
      const portsUsedInEvents = new Set<string>();
      plan.events.forEach(event => {
        event.channelConfigs.forEach(cc => {
          if (cc.trafficType !== 'off') {
            portsUsedInEvents.add(toBackendPort(cc.channel));
          }
        });
      });

      // Also include currently active channels (for tests without events)
      const activeChannels = channelConfigs
        .slice(0, channelCount)
        .filter((c) => c.trafficType !== 'off');
      activeChannels.forEach(c => portsUsedInEvents.add(toBackendPort(c.channel)));

      // Convert to array
      const ports = Array.from(portsUsedInEvents);

      // Determine primary traffic type (use first non-off channel's type)
      const primaryTrafficType = activeChannels[0]?.trafficType || 'bulk-tcp';
      const trafficType = primaryTrafficType.includes('udp') ? 'udp' : 'tcp';

      // SOW-034: Include test_method and events in start request
      const response = await api.post('/load-test/start', {
        duration_seconds: plan.duration,
        ports: ports.length > 0 ? ports : ['eth1'], // Minimum one port
        traffic_type: trafficType,
        traffic_pattern: 'constant',
        parallel_streams: 4,
        test_method: 'event-chunked',  // Use event-chunked to process timeline events
        events: plan.events.map(e => ({
          time: e.time,
          name: e.name,
          channelConfigs: e.channelConfigs.map(cc => ({
            channel: cc.channel,
            trafficType: cc.trafficType,
            ...(cc.bandwidthMbps !== undefined && { bandwidthMbps: cc.bandwidthMbps }),
          })),
        })),
        channel_configs: channelConfigs.slice(0, channelCount).map(c => ({
          channel: toBackendPort(c.channel),
          trafficType: c.trafficType,
        })),
      });
      sessionIdRef.current = response.data.sessionId || response.data.session_id;
    } catch (err) {
      console.error('Failed to start test:', err);
      // Log more details for debugging
      const errorMsg = err instanceof Error ? err.message : String(err);
      addLogEntry(`Failed to start test: ${errorMsg}`, 'error');
      // Log what we tried to send
      console.error('Test request details:', {
        events: plan.events.length,
        duration: plan.duration,
      });
      setTestState('idle');
      return;
    }

    const sortedEvents = [...plan.events].sort((a, b) => a.time - b.time);
    let eventIndex = 0;

    // Track current channel configs for detecting changes at events
    let currentConfigs = [...channelConfigs.slice(0, channelCount)];

    // Track elapsed in a local variable for event checking (state updates are async)
    let currentElapsed = 0;

    timerRef.current = window.setInterval(() => {
      if (stopRequestedRef.current) return;

      currentElapsed += 1;

      setElapsed((prev) => {
        const newElapsed = prev + 1;

        // Only stop the elapsed timer at duration, but keep polling for results
        if (newElapsed >= plan.duration) {
          if (timerRef.current) clearInterval(timerRef.current);
          timerRef.current = null;
          // Don't stop polling yet - wait for backend to report completion
          // The pollMetrics function will handle completion when backend reports it
        }

        return newElapsed;
      });

      // SOW-073: Enhanced segment transition logging with three-phase approach
      // Phase 1: SEGMENT ENDING - when timer reaches next event time
      // Phase 2: SEGMENT COMPLETE - handled in pollMetrics when backend reports populated
      // Phase 3: SEGMENT STARTED - handled in pollMetrics when backend reports testing
      while (eventIndex < sortedEvents.length && sortedEvents[eventIndex].time <= currentElapsed) {
        const event = sortedEvents[eventIndex];

        // Build config changes array by comparing current vs event configs
        const configChanges: Array<{ channel: string; from: string; to: string }> = [];
        const eventConfigs = event.channelConfigs || [];

        eventConfigs.forEach((eventConfig) => {
          const current = currentConfigs.find((c) => c.channel === eventConfig.channel);
          const currentType = current?.trafficType || 'off';
          const newType = eventConfig.trafficType || 'off';

          if (currentType !== newType) {
            configChanges.push({
              channel: eventConfig.channel,
              from: currentType.toUpperCase(),
              to: newType.toUpperCase(),
            });
          }
        });

        // SOW-073 REQ-3 & REQ-6: Log SEGMENT ENDING for the PREVIOUS segment
        // REQ-6: Skip SEGMENT ENDING for first segment (nothing to end)
        if (eventIndex > 0) {
          const previousEvent = sortedEvents[eventIndex - 1];
          addLogEntry(`═ SEGMENT ENDING: "${previousEvent.name}" @ ${event.time}s`, 'info');
        }
        // First event (eventIndex === 0): No SEGMENT ENDING logged per REQ-6

        // SOW-073 REQ-4: Log channel config changes during transition
        if (configChanges.length > 0) {
          configChanges.forEach((change) => {
            addLogEntry(`  ${change.channel}: ${change.from} → ${change.to}`, 'info');
          });
        }

        // Update current configs to reflect the event changes
        currentConfigs = eventConfigs.length > 0 ? [...eventConfigs] : currentConfigs;

        eventIndex++;
      }
    }, 1000);

    // SOW-097: Poll metrics with jittered interval to prevent thundering herd
    const metricsInterval = addJitter(
      METRICS_POLL_CONFIG.baseInterval,
      METRICS_POLL_CONFIG.jitterPercent
    );
    pollRef.current = window.setInterval(() => {
      if (stopRequestedRef.current) return;
      pollMetrics();
    }, metricsInterval);
  }, [plan, channelConfigs, channelCount, addLogEntry, pollMetrics, startHealthMonitoring]);

  // Update ref for auto-restart
  useEffect(() => {
    startLoadTestRef.current = startLoadTest;
  }, [startLoadTest]);

  // Start production test
  const startProductionTest = useCallback(async () => {
    const selectedChannels = CHANNELS.slice(0, channelCount);
    setTestState('running');
    setChannelResults(createInitialResults(selectedChannels));
    setCurrentChannel(null);
    stopRequestedRef.current = false;
    backendDiedRef.current = false;
    addLogEntry('Production test started', 'info');

    // Start backend health monitoring
    startHealthMonitoring();

    for (const channel of selectedChannels) {
      if (stopRequestedRef.current) break;
      await runChannelTest(channel);
    }

    setTestState('completed');
    setCurrentChannel(null);
    // Reset channel metrics to clear "testing" status
    setChannelMetrics(prev => prev.map(m => ({ ...m, status: 'idle' as const })));
    // SOW-050: Reset current event configs on completion
    setCurrentEventConfigs(null);

    // Stop health monitoring
    stopHealthMonitoring();

    if (stopRequestedRef.current) {
      addLogEntry('Test stopped by user', 'warning');
    } else {
      addLogEntry('Production test completed', 'success');
    }
  }, [channelCount, runChannelTest, addLogEntry, startHealthMonitoring, stopHealthMonitoring]);

  // Update ref for auto-restart
  useEffect(() => {
    startProductionTestRef.current = startProductionTest;
  }, [startProductionTest]);

  // Start test (dispatch to correct mode)
  const startTest = useCallback(async () => {
    // Run pre-test preflight checks
    addLogEntry('Running pre-test checks...', 'info');
    const preflightPassed = await runPreflightChecks();

    if (!preflightPassed) {
      addLogEntry('Pre-test checks failed - test aborted', 'error');
      return;
    }

    addLogEntry('Pre-test checks passed - starting test', 'success');

    if (mode === 'load') {
      await startLoadTest();
    } else {
      await startProductionTest();
    }
  }, [mode, startLoadTest, startProductionTest, runPreflightChecks, addLogEntry]);

  // Stop test
  const stopTest = useCallback(async () => {
    stopRequestedRef.current = true;
    if (timerRef.current) clearInterval(timerRef.current);
    if (pollRef.current) clearInterval(pollRef.current);

    // Stop health monitoring
    stopHealthMonitoring();

    addLogEntry('Stopping test...', 'warning');

    try {
      await api.post('/emergency-stop');
    } catch {
      // Best effort
    }

    setTestState('completed');
    // Reset channel metrics to clear "testing" status
    setChannelMetrics(prev => prev.map(m => ({ ...m, status: 'idle' as const })));
    // SOW-050: Reset current event configs on stop
    setCurrentEventConfigs(null);

    addLogEntry('Test stopped', 'info');
  }, [addLogEntry, stopHealthMonitoring]);

  // Reset test - FULL STOP that breaks out of all loops
  const resetTest = useCallback(async () => {
    // First, set stop flag to halt any in-progress operations
    stopRequestedRef.current = true;

    // Clear ALL flags to prevent auto-restart loop
    autoRestartRequestedRef.current = false;
    backendDiedRef.current = false;
    healthFailCountRef.current = 0;

    // Stop ALL timers
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    if (healthCheckRef.current) {
      clearInterval(healthCheckRef.current);
      healthCheckRef.current = null;
    }
    if (autoRestartTimerRef.current) {
      clearTimeout(autoRestartTimerRef.current);
      autoRestartTimerRef.current = null;
    }
    if (autoRestartCountdownRef.current) {
      clearInterval(autoRestartCountdownRef.current);
      autoRestartCountdownRef.current = null;
    }

    // Reset all UI state
    setTestState('idle');
    setElapsed(0);
    setChannelMetrics(createInitialMetrics());
    setChannelResults(createInitialResults(CHANNELS.slice(0, channelCount)));
    setCurrentChannel(null);
    setLogEntries([]);
    // SOW-050: Reset current event configs on reset
    setCurrentEventConfigs(null);
    // SOW-052: Clear video segment results and segment start times
    setVideoSegmentResults([]);
    segmentStartTimesRef.current = {};
    sessionIdRef.current = null;
    setAutoRestartCountdown(null);
    setIsResetting(false);
    setResetResult(null);

    // Try to stop any active test on the backend (best effort)
    try {
      await api.post('/emergency-stop');
    } catch {
      // Best effort - backend might not be reachable
    }
  }, [channelCount]);

  // Cancel auto-restart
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

  // Handle system reset with auto-restart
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

        // Re-run preflight checks to update systemReady state
        addLogEntry('Re-checking system...', 'info');
        const checksPass = await runPreflightChecks();

        if (checksPass) {
          addLogEntry('System ready - you can start the test', 'success');
        } else {
          addLogEntry('System checks still failing - please investigate', 'warning');
        }

        // Clear result indicator after 3 seconds
        setTimeout(() => setResetResult(null), 3000);

      } else {
        setResetResult('error');
        addLogEntry('✗ System reset failed', 'error');
        if (result.details?.errors) {
          result.details.errors.forEach((err: string) => {
            addLogEntry(`  • ${err}`, 'error');
          });
        }
        // Clear result indicator after 3 seconds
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
  }, [addLogEntry, channelCount, mode, runPreflightChecks]);

  return {
    testState,
    elapsed,
    channelMetrics,
    channelResults,
    currentChannel,
    logEntries,
    // SOW-050: Current event's channel configs for per-event plot mode
    currentEventConfigs,
    // SOW-052: Video segment results with per-second metrics for plotting
    videoSegmentResults,
    // SOW-073: Events enriched with actualStartTime from backend
    enrichedEvents,
    // SOW-074: Current segment index for statistics reset
    currentSegmentIndex,
    // System checks
    systemChecks,
    systemReady,
    isCheckingSystem,
    runPreflightChecks,
    // Actions
    startTest,
    stopTest,
    resetTest,
    // System reset (for error recovery)
    isResetting,
    resetResult,
    handleSystemReset,
    autoRestartCountdown,
    cancelAutoRestart,
    // Helpers
    addLogEntry,
  };
}
