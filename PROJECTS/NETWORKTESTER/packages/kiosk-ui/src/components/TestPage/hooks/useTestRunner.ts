/**
 * SOW-108: Extracted test runner hook.
 *
 * Handles starting and stopping both load tests and production tests.
 * Combines load test (event-chunked timeline) and production test (sequential channel) execution.
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import { api } from '../../../api/kiosk-backend';
import type {
  TestMode,
  ChannelConfig,
  ChannelResult,
  StressTestPlan,
} from '../types';
import { toBackendPort } from '../types';

// Constants
const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4'] as const;
const PRODUCTION_TEST_DURATION = 10; // seconds per channel

// Create initial results
function createInitialResults(selectedChannels: string[]): ChannelResult[] {
  return CHANNELS.map((channel) => ({
    channel,
    status: selectedChannels.includes(channel) ? 'pending' : 'skipped',
    speedMbps: undefined,
  }));
}

export interface UseTestRunnerOptions {
  /** Test mode (load or production) */
  mode: TestMode;
  /** Channel configurations */
  channelConfigs: ChannelConfig[];
  /** Number of active channels */
  channelCount: number;
  /** Test plan with events and duration */
  plan: StressTestPlan;
  /** Production test threshold in Mbps */
  threshold: number;
  /** Callback for log entries */
  addLogEntry: (message: string, level: 'info' | 'warning' | 'error' | 'success' | 'event') => void;
  /** Callback when session is created (load test) */
  onSessionCreated: (sessionId: string) => void;
  /** Callback when elapsed time updates */
  onElapsedUpdate: (elapsed: number) => void;
  /** Callback to start health monitoring */
  startHealthMonitoring: () => void;
  /** Callback to stop health monitoring */
  stopHealthMonitoring: () => void;
  /** Callback to start metrics polling (load test) */
  startMetricsPolling: () => void;
  /** Callback to stop metrics polling */
  stopMetricsPolling: () => void;
  /** Reference to stop flag */
  stopRequestedRef: React.MutableRefObject<boolean>;
  /** Reference to backend died flag */
  backendDiedRef: React.MutableRefObject<boolean>;
}

export interface UseTestRunnerReturn {
  /** Elapsed time in seconds */
  elapsed: number;
  /** Channel results for production test */
  channelResults: ChannelResult[];
  /** Current channel being tested (production test) */
  currentChannel: string | null;
  /** Start the test (dispatches to correct mode) */
  startTest: () => Promise<boolean>;
  /** Stop the test */
  stopTest: () => Promise<void>;
  /** Reset test state */
  resetTest: () => void;
  /** Session ID ref for external access */
  sessionIdRef: React.MutableRefObject<string | null>;
}

/**
 * Hook for running load and production tests.
 */
export function useTestRunner({
  mode,
  channelConfigs,
  channelCount,
  plan,
  threshold,
  addLogEntry,
  onSessionCreated,
  onElapsedUpdate,
  startHealthMonitoring,
  stopHealthMonitoring,
  startMetricsPolling,
  stopMetricsPolling,
  stopRequestedRef,
  backendDiedRef,
}: UseTestRunnerOptions): UseTestRunnerReturn {
  // State
  const [elapsed, setElapsed] = useState(0);
  const [channelResults, setChannelResults] = useState<ChannelResult[]>(() =>
    createInitialResults(CHANNELS.slice(0, channelCount))
  );
  const [currentChannel, setCurrentChannel] = useState<string | null>(null);

  // Refs
  const timerRef = useRef<number | null>(null);
  const sessionIdRef = useRef<string | null>(null);

  // Sync elapsed with parent
  useEffect(() => {
    onElapsedUpdate(elapsed);
  }, [elapsed, onElapsedUpdate]);

  // Update channel result
  const updateChannelResult = useCallback(
    (channel: string, updates: Partial<ChannelResult>) => {
      setChannelResults((prev) =>
        prev.map((r) => (r.channel === channel ? { ...r, ...updates } : r))
      );
    },
    []
  );

  // Run single channel test (production)
  const runChannelTest = useCallback(
    async (channel: string): Promise<boolean> => {
      updateChannelResult(channel, { status: 'testing', speedMbps: undefined });
      setCurrentChannel(channel);
      addLogEntry(`${channel}: Testing throughput...`, 'info');

      try {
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
            const statusRes = await api.get(`/production-test/${sessionId}/status`);
            const status = statusRes.data;

            if (status.status === 'completed' || status.status === 'failed') {
              completed = true;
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
    [threshold, updateChannelResult, addLogEntry, stopRequestedRef]
  );

  // Start load test
  const startLoadTest = useCallback(async (): Promise<boolean> => {
    setElapsed(0);
    addLogEntry('Load test started', 'info');
    addLogEntry(`Plan: ${plan.events.length} events, ${plan.duration}s duration`, 'info');

    // Validate events
    if (plan.events.length === 0) {
      addLogEntry('No events in plan - add events or select a profile', 'error');
      return false;
    }

    startHealthMonitoring();

    try {
      // Collect ALL ports used in ANY event
      const portsUsedInEvents = new Set<string>();
      plan.events.forEach(event => {
        event.channelConfigs.forEach(cc => {
          if (cc.trafficType !== 'off') {
            portsUsedInEvents.add(toBackendPort(cc.channel));
          }
        });
      });

      // Also include currently active channels
      const activeChannels = channelConfigs
        .slice(0, channelCount)
        .filter((c) => c.trafficType !== 'off');
      activeChannels.forEach(c => portsUsedInEvents.add(toBackendPort(c.channel)));

      const ports = Array.from(portsUsedInEvents);

      // Determine primary traffic type
      const primaryTrafficType = activeChannels[0]?.trafficType || 'bulk-tcp';
      const trafficType = primaryTrafficType.includes('udp') ? 'udp' : 'tcp';

      const response = await api.post('/load-test/start', {
        duration_seconds: plan.duration,
        ports: ports.length > 0 ? ports : ['eth1'],
        traffic_type: trafficType,
        traffic_pattern: 'constant',
        parallel_streams: 4,
        test_method: 'event-chunked',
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

      if (!sessionIdRef.current) {
        addLogEntry('Test start failed: No session ID returned', 'error');
        addLogEntry(`Response: ${JSON.stringify(response.data)}`, 'error');
        return false;
      }

      onSessionCreated(sessionIdRef.current);
    } catch (err: unknown) {
      console.error('Failed to start test:', err);
      const axiosError = err as { response?: { data?: unknown }; message?: string };
      const errorDetail = axiosError.response?.data || axiosError.message || String(err);
      addLogEntry(`Failed to start test: ${JSON.stringify(errorDetail)}`, 'error');
      addLogEntry(`Request had ${plan.events.length} events, ${plan.duration}s duration`, 'error');
      return false;
    }

    const sortedEvents = [...plan.events].sort((a, b) => a.time - b.time);
    let eventIndex = 0;
    let currentConfigs = [...channelConfigs.slice(0, channelCount)];
    let currentElapsed = 0;

    timerRef.current = window.setInterval(() => {
      if (stopRequestedRef.current) return;

      currentElapsed += 1;

      setElapsed((prev) => {
        const newElapsed = prev + 1;

        if (newElapsed >= plan.duration) {
          if (timerRef.current) clearInterval(timerRef.current);
          timerRef.current = null;
        }

        return newElapsed;
      });

      // Log segment transitions
      while (eventIndex < sortedEvents.length && sortedEvents[eventIndex].time <= currentElapsed) {
        const event = sortedEvents[eventIndex];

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

        // Log SEGMENT ENDING for PREVIOUS segment (skip for first)
        if (eventIndex > 0) {
          const previousEvent = sortedEvents[eventIndex - 1];
          addLogEntry(`═ SEGMENT ENDING: "${previousEvent.name}" @ ${event.time}s`, 'info');
        }

        // Log config changes
        if (configChanges.length > 0) {
          configChanges.forEach((change) => {
            addLogEntry(`  ${change.channel}: ${change.from} → ${change.to}`, 'info');
          });
        }

        currentConfigs = eventConfigs.length > 0 ? [...eventConfigs] : currentConfigs;
        eventIndex++;
      }
    }, 1000);

    // Start metrics polling
    startMetricsPolling();

    return true;
  }, [plan, channelConfigs, channelCount, addLogEntry, startHealthMonitoring, startMetricsPolling, onSessionCreated, stopRequestedRef]);

  // Start production test
  const startProductionTest = useCallback(async (): Promise<boolean> => {
    const selectedChannels = CHANNELS.slice(0, channelCount);
    setChannelResults(createInitialResults(selectedChannels));
    setCurrentChannel(null);
    addLogEntry('Production test started', 'info');

    startHealthMonitoring();

    for (const channel of selectedChannels) {
      if (stopRequestedRef.current) break;
      await runChannelTest(channel);
    }

    setCurrentChannel(null);
    stopHealthMonitoring();

    if (stopRequestedRef.current) {
      addLogEntry('Test stopped by user', 'warning');
    } else {
      addLogEntry('Production test completed', 'success');
    }

    return true;
  }, [channelCount, runChannelTest, addLogEntry, startHealthMonitoring, stopHealthMonitoring, stopRequestedRef]);

  // Start test (dispatch to correct mode)
  const startTest = useCallback(async (): Promise<boolean> => {
    stopRequestedRef.current = false;
    backendDiedRef.current = false;

    if (mode === 'load') {
      return await startLoadTest();
    } else {
      return await startProductionTest();
    }
  }, [mode, startLoadTest, startProductionTest, stopRequestedRef, backendDiedRef]);

  // Stop test
  const stopTest = useCallback(async () => {
    stopRequestedRef.current = true;
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = null;

    stopHealthMonitoring();
    stopMetricsPolling();

    addLogEntry('Stopping test...', 'warning');

    try {
      await api.post('/emergency-stop');
    } catch {
      // Best effort
    }

    addLogEntry('Test stopped', 'info');
  }, [stopRequestedRef, stopHealthMonitoring, stopMetricsPolling, addLogEntry]);

  // Reset test state
  const resetTest = useCallback(() => {
    stopRequestedRef.current = true;

    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }

    setElapsed(0);
    setChannelResults(createInitialResults(CHANNELS.slice(0, channelCount)));
    setCurrentChannel(null);
    sessionIdRef.current = null;
  }, [channelCount, stopRequestedRef]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, []);

  return {
    elapsed,
    channelResults,
    currentChannel,
    startTest,
    stopTest,
    resetTest,
    sessionIdRef,
  };
}
