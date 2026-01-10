// SOW-029: Test Page Unification - Shared Test Engine Hook

import { useState, useCallback, useRef, useEffect } from 'react';
import { api } from '../../../api/kiosk-backend';
import type {
  TestMode,
  TestState,
  LogEntry,
  ChannelMetrics,
  ChannelResult,
  StressTestPlan,
  ChannelConfig,
} from '../types';
import { formatTimestamp, toApiChannelName, toBackendPort } from '../types';

// Constants
const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4', 'CH 5'] as const;
const PRODUCTION_TEST_DURATION = 10; // seconds per channel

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
  // Actions
  startTest: () => Promise<void>;
  stopTest: () => Promise<void>;
  resetTest: () => void;
  // Helpers
  addLogEntry: (message: string, level?: LogEntry['level']) => void;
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

  // Refs
  const stopRequestedRef = useRef(false);
  const timerRef = useRef<number | null>(null);
  const pollRef = useRef<number | null>(null);
  const sessionIdRef = useRef<string | null>(null);
  const pollCountRef = useRef(0); // Track poll count for periodic aggregate logging

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  // Add log entry
  const addLogEntry = useCallback(
    (message: string, level: LogEntry['level'] = 'info') => {
      setLogEntries((prev) =>
        [...prev, { timestamp: formatTimestamp(), message, level }].slice(-100)
      );
    },
    []
  );

  // Update channel result
  const updateChannelResult = useCallback(
    (channel: string, updates: Partial<ChannelResult>) => {
      setChannelResults((prev) =>
        prev.map((r) => (r.channel === channel ? { ...r, ...updates } : r))
      );
    },
    []
  );

  // Poll metrics (load test)
  const pollMetrics = useCallback(async () => {
    if (!sessionIdRef.current) return;

    try {
      const response = await api.get(`/load-test/${sessionIdRef.current}/metrics`);
      const data = response.data;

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

        // Log aggregate throughput every 10 seconds (20 polls at 500ms interval)
        pollCountRef.current += 1;
        if (pollCountRef.current % 20 === 0) {
          const totalMbps = updatedMetrics.reduce((sum, m) => sum + m.throughputMbps, 0);
          if (totalMbps > 0) {
            const formatted = totalMbps >= 1000
              ? `${(totalMbps / 1000).toFixed(2)} Gbps`
              : `${totalMbps.toFixed(0)} Mbps`;
            addLogEntry(`Aggregate throughput: ${formatted}`, 'info');
          }
        }
      }
    } catch (err) {
      console.error('Failed to poll metrics:', err);
    }
  }, [addLogEntry]);

  // Run single channel test (production)
  const runChannelTest = useCallback(
    async (channel: string): Promise<boolean> => {
      updateChannelResult(channel, { status: 'testing', speedMbps: undefined });
      setCurrentChannel(channel);
      addLogEntry(`${channel}: Testing throughput...`, 'info');

      try {
        const response = await api.post('/production-test/start', {
          port: toApiChannelName(channel),
          duration: PRODUCTION_TEST_DURATION,
          trafficType: 'bulk-tcp',
        });

        const testId = response.data.testId;
        let completed = false;
        const startTime = Date.now();

        while (!completed && !stopRequestedRef.current) {
          await new Promise((resolve) => setTimeout(resolve, 500));

          const elapsedTime = (Date.now() - startTime) / 1000;
          if (elapsedTime > PRODUCTION_TEST_DURATION + 5) {
            break;
          }

          try {
            const statusRes = await api.get(`/production-test/status/${testId}`);
            const status = statusRes.data;

            if (status.completed) {
              completed = true;
              const throughputMbps = status.throughputMbps || 0;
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
    addLogEntry('Load test started', 'info');

    try {
      // Filter to active channels only (exclude 'off')
      const activeChannels = channelConfigs
        .slice(0, channelCount)
        .filter((c) => c.trafficType !== 'off');

      // Convert to backend port names (eth1, eth2, etc.)
      const ports = activeChannels.map((c) => toBackendPort(c.channel));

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
        test_method: 'continuous',  // SOW-034: Default to continuous for now
        events: plan.events.map(e => ({
          time: e.time,
          name: e.name,
        })),
        channel_configs: channelConfigs.slice(0, channelCount).map(c => ({
          channel: toBackendPort(c.channel),
          trafficType: c.trafficType,
        })),
      });
      sessionIdRef.current = response.data.sessionId || response.data.session_id;
    } catch (err) {
      console.error('Failed to start test:', err);
      addLogEntry('Failed to start test', 'error');
      setTestState('idle');
      return;
    }

    const sortedEvents = [...plan.events].sort((a, b) => a.time - b.time);
    let eventIndex = 0;

    // Track elapsed in a local variable for event checking (state updates are async)
    let currentElapsed = 0;

    timerRef.current = window.setInterval(() => {
      if (stopRequestedRef.current) return;

      currentElapsed += 1;

      setElapsed((prev) => {
        const newElapsed = prev + 1;

        if (newElapsed >= plan.duration) {
          if (timerRef.current) clearInterval(timerRef.current);
          if (pollRef.current) clearInterval(pollRef.current);
          addLogEntry('Load test completed', 'success');
          setTestState('completed');
          return newElapsed;
        }

        return newElapsed;
      });

      // Check for events to trigger using local elapsed tracker
      // Note: /traffic/update endpoint not yet implemented - events are visual only for now
      while (eventIndex < sortedEvents.length && sortedEvents[eventIndex].time <= currentElapsed) {
        addLogEntry(`Event: ${sortedEvents[eventIndex].name}`, 'info');
        eventIndex++;
      }
    }, 1000);

    pollRef.current = window.setInterval(() => {
      if (stopRequestedRef.current) return;
      pollMetrics();
    }, 500);
  }, [plan, channelConfigs, channelCount, addLogEntry, pollMetrics]);

  // Start production test
  const startProductionTest = useCallback(async () => {
    const selectedChannels = CHANNELS.slice(0, channelCount);
    setTestState('running');
    setChannelResults(createInitialResults(selectedChannels));
    setCurrentChannel(null);
    stopRequestedRef.current = false;
    addLogEntry('Production test started', 'info');

    for (const channel of selectedChannels) {
      if (stopRequestedRef.current) break;
      await runChannelTest(channel);
    }

    setTestState('completed');
    setCurrentChannel(null);

    if (stopRequestedRef.current) {
      addLogEntry('Test stopped by user', 'warning');
    } else {
      addLogEntry('Production test completed', 'success');
    }
  }, [channelCount, runChannelTest, addLogEntry]);

  // Start test (dispatch to correct mode)
  const startTest = useCallback(async () => {
    if (mode === 'load') {
      await startLoadTest();
    } else {
      await startProductionTest();
    }
  }, [mode, startLoadTest, startProductionTest]);

  // Stop test
  const stopTest = useCallback(async () => {
    stopRequestedRef.current = true;
    if (timerRef.current) clearInterval(timerRef.current);
    if (pollRef.current) clearInterval(pollRef.current);

    addLogEntry('Stopping test...', 'warning');

    try {
      await api.post('/emergency-stop');
    } catch {
      // Best effort
    }

    setTestState('completed');
  }, [addLogEntry]);

  // Reset test
  const resetTest = useCallback(() => {
    setTestState('idle');
    setElapsed(0);
    setChannelMetrics(createInitialMetrics());
    setChannelResults(createInitialResults(CHANNELS.slice(0, channelCount)));
    setCurrentChannel(null);
    setLogEntries([]);
    sessionIdRef.current = null;
  }, [channelCount]);

  return {
    testState,
    elapsed,
    channelMetrics,
    channelResults,
    currentChannel,
    logEntries,
    startTest,
    stopTest,
    resetTest,
    addLogEntry,
  };
}
