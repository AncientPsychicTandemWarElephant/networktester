// SOW-018: Load Test Redesign - Main Page
// SOW-026: Using shared DiagramPanel

import { useState, useCallback, useRef, useMemo, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { PageLayout } from '../../components/layout/PageLayout';
import { DiagramPanel } from '../../components/shared/DiagramPanel';
import {
  ChannelStatusTable,
  ChannelConfigPopup,
  TimelinePanel,
  TimelineEditorPopup,
  type ChannelConfig,
  type ChannelMetrics,
  type TimelineEvent,
  type StressTestPlan,
  type LogEntry,
  CHANNELS,
  createDefaultChannelConfigs,
  createDefaultPlan,
} from '../../components/LoadTest';
import { LiveLog } from '../../components/shared';
import { api } from '../../api/kiosk-backend';
import type { ChannelDisplayState, TetherStatus } from '../../types/shared';

// SOW-018: State types
type TestState = 'idle' | 'running' | 'paused' | 'completed';

interface LoadTestPageState {
  testState: TestState;
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
  plan: StressTestPlan;
  elapsed: number;
  logEntries: LogEntry[];
  isChannelPopupOpen: boolean;
  isTimelineEditorOpen: boolean;
}

// Helper to format timestamp as HH:MM:SS
function formatTimestamp(): string {
  return new Date().toLocaleTimeString('en-US', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

// Create initial metrics (all idle)
function createInitialMetrics(): ChannelMetrics[] {
  return CHANNELS.map(ch => ({
    channel: ch,
    throughputMbps: 0,
    status: 'idle',
  }));
}

// Initial state
const INITIAL_STATE: LoadTestPageState = {
  testState: 'idle',
  channelConfigs: createDefaultChannelConfigs(),
  channelMetrics: createInitialMetrics(),
  plan: createDefaultPlan(),
  elapsed: 0,
  logEntries: [],
  isChannelPopupOpen: false,
  isTimelineEditorOpen: false,
};

export default function LoadTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();

  const [state, setState] = useState<LoadTestPageState>(INITIAL_STATE);
  const stopRequestedRef = useRef(false);
  const timerRef = useRef<number | null>(null);
  const pollRef = useRef<number | null>(null);
  const sessionIdRef = useRef<string | null>(null);

  const isAgentConnected = agentStatus?.status === 'connected';

  // Derived state - SOW-026: Using shared TetherStatus type
  const tetherStatus: TetherStatus = useMemo(() => {
    if (state.testState === 'running') return 'active';
    return isAgentConnected ? 'connected' : 'disconnected';
  }, [state.testState, isAgentConnected]);

  // SOW-026: Convert channelConfigs to ChannelDisplayState for shared DiagramPanel
  const channelDisplayStates: ChannelDisplayState[] = useMemo(
    () =>
      state.channelConfigs.map((config) => ({
        channel: config.channel,
        isActive: config.trafficType !== 'off',
      })),
    [state.channelConfigs]
  );

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  // Add log entry helper
  const addLogEntry = useCallback(
    (message: string, level: LogEntry['level'] = 'info') => {
      setState((prev) => ({
        ...prev,
        logEntries: [
          ...prev.logEntries,
          { timestamp: formatTimestamp(), message, level },
        ].slice(-100),
      }));
    },
    []
  );

  // Update channel config
  const handleUpdateChannel = useCallback((channel: string, config: ChannelConfig) => {
    setState((prev) => ({
      ...prev,
      channelConfigs: prev.channelConfigs.map((c) =>
        c.channel === channel ? config : c
      ),
    }));
  }, []);

  // Popup handlers (channel popup no longer opened from BRIX - controlled via test plan)
  const closeChannelPopup = useCallback(() => {
    setState((prev) => ({ ...prev, isChannelPopupOpen: false }));
    addLogEntry('Channel configuration updated', 'info');
  }, [addLogEntry]);

  const openTimelineEditor = useCallback(() => {
    setState((prev) => ({ ...prev, isTimelineEditorOpen: true }));
  }, []);

  const closeTimelineEditor = useCallback(() => {
    setState((prev) => ({ ...prev, isTimelineEditorOpen: false }));
    addLogEntry('Test plan updated', 'info');
  }, [addLogEntry]);

  // Plan management
  const handleUpdateDuration = useCallback((duration: number) => {
    setState((prev) => ({
      ...prev,
      plan: { ...prev.plan, duration },
    }));
  }, []);

  const handleAddEvent = useCallback((event: TimelineEvent) => {
    setState((prev) => ({
      ...prev,
      plan: {
        ...prev.plan,
        events: [...prev.plan.events, event].sort((a, b) => a.time - b.time),
      },
    }));
  }, []);

  const handleUpdateEvent = useCallback((index: number, event: TimelineEvent) => {
    setState((prev) => ({
      ...prev,
      plan: {
        ...prev.plan,
        events: prev.plan.events.map((e, i) => (i === index ? event : e)),
      },
    }));
  }, []);

  const handleDeleteEvent = useCallback((index: number) => {
    setState((prev) => ({
      ...prev,
      plan: {
        ...prev.plan,
        events: prev.plan.events.filter((_, i) => i !== index),
      },
    }));
  }, []);

  // Apply event configs (called during test execution)
  const applyEventConfigs = useCallback(
    async (event: TimelineEvent) => {
      addLogEntry(`Event: ${event.name} triggered`, 'info');
      setState((prev) => ({
        ...prev,
        channelConfigs: event.channelConfigs,
      }));

      // Update traffic to API for each channel
      for (const config of event.channelConfigs) {
        try {
          await api.post('/traffic/update', {
            channel: config.channel.toLowerCase().replace(' ', ''),
            trafficType: config.trafficType,
          });
        } catch (err) {
          console.error('Failed to update channel:', err);
        }
      }
    },
    [addLogEntry]
  );

  // Poll metrics
  const pollMetrics = useCallback(async () => {
    if (!sessionIdRef.current) return;

    try {
      const response = await api.get(`/load-test/${sessionIdRef.current}/metrics`);
      const data = response.data;

      if (data.channels) {
        setState((prev) => ({
          ...prev,
          channelMetrics: CHANNELS.map((ch) => {
            const apiChannel = data.channels.find(
              (c: { channel: string }) => c.channel === ch.toLowerCase().replace(' ', '')
            );
            return {
              channel: ch,
              throughputMbps: apiChannel?.throughputMbps || apiChannel?.throughput_mbps || 0,
              status: apiChannel?.status || 'idle',
            };
          }),
        }));

        // Log throughput updates
        for (const apiChannel of data.channels || []) {
          if (apiChannel.throughputMbps > 0 || apiChannel.throughput_mbps > 0) {
            const throughput = apiChannel.throughputMbps || apiChannel.throughput_mbps;
            const ch = CHANNELS.find(
              (c) => c.toLowerCase().replace(' ', '') === apiChannel.channel
            );
            if (ch) {
              addLogEntry(`${ch}: ${throughput} Mbps`, 'info');
            }
          }
        }
      }
    } catch (err) {
      console.error('Failed to poll metrics:', err);
    }
  }, [addLogEntry]);

  // Run test plan
  const runPlan = useCallback(async () => {
    setState((prev) => ({
      ...prev,
      testState: 'running',
      elapsed: 0,
      channelMetrics: createInitialMetrics(),
    }));
    stopRequestedRef.current = false;
    addLogEntry('Load test started', 'info');

    // Start the test session
    try {
      const response = await api.post('/load-test/start', {
        duration: state.plan.duration,
        channelConfigs: state.channelConfigs.map((c) => ({
          channel: c.channel.toLowerCase().replace(' ', ''),
          trafficType: c.trafficType,
        })),
      });
      sessionIdRef.current = response.data.sessionId || response.data.session_id;
    } catch (err) {
      console.error('Failed to start test:', err);
      addLogEntry('Failed to start test', 'error');
      setState((prev) => ({ ...prev, testState: 'idle' }));
      return;
    }

    // Sort events by time
    const sortedEvents = [...state.plan.events].sort((a, b) => a.time - b.time);
    let eventIndex = 0;

    // Start elapsed timer (1 second intervals)
    timerRef.current = window.setInterval(() => {
      if (stopRequestedRef.current) return;

      setState((prev) => {
        const newElapsed = prev.elapsed + 1;

        // Check if test completed
        if (newElapsed >= prev.plan.duration) {
          if (timerRef.current) clearInterval(timerRef.current);
          if (pollRef.current) clearInterval(pollRef.current);
          addLogEntry('Load test completed', 'success');
          return { ...prev, elapsed: newElapsed, testState: 'completed' };
        }

        return { ...prev, elapsed: newElapsed };
      });

      // Check for events to trigger
      while (
        eventIndex < sortedEvents.length &&
        sortedEvents[eventIndex].time <= (state.elapsed + 1)
      ) {
        applyEventConfigs(sortedEvents[eventIndex]);
        eventIndex++;
      }
    }, 1000);

    // Start metrics polling (500ms intervals)
    pollRef.current = window.setInterval(() => {
      if (stopRequestedRef.current) return;
      pollMetrics();
    }, 500);
  }, [state.plan, state.channelConfigs, state.elapsed, addLogEntry, applyEventConfigs, pollMetrics]);

  // Stop test
  const stopTest = useCallback(async () => {
    stopRequestedRef.current = true;
    if (timerRef.current) clearInterval(timerRef.current);
    if (pollRef.current) clearInterval(pollRef.current);

    addLogEntry('Test stopped by user', 'warning');

    try {
      await api.post('/emergency-stop');
    } catch {
      // Best effort
    }

    setState((prev) => ({ ...prev, testState: 'completed' }));
  }, [addLogEntry]);

  // New test (reset)
  const newTest = useCallback(() => {
    setState((prev) => ({
      ...INITIAL_STATE,
      plan: prev.plan, // Keep the plan
      channelConfigs: prev.channelConfigs, // Keep channel configs
    }));
  }, []);

  // View results
  const viewResults = useCallback(() => {
    navigate('/results', {
      state: {
        testType: 'load',
        channelConfigs: state.channelConfigs,
        plan: state.plan,
        elapsed: state.elapsed,
      },
    });
  }, [navigate, state.channelConfigs, state.plan, state.elapsed]);

  // Save plan
  const savePlan = useCallback(async () => {
    const planData = {
      name: 'Load Test Plan',
      duration: state.plan.duration,
      events: state.plan.events,
    };

    const blob = new Blob([JSON.stringify(planData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `load-test-plan-${Date.now()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

    addLogEntry('Plan saved to file', 'success');
  }, [state.plan, addLogEntry]);

  // Load plan
  const loadPlan = useCallback(() => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    input.onchange = async (e) => {
      const file = (e.target as HTMLInputElement).files?.[0];
      if (!file) return;

      try {
        const text = await file.text();
        const data = JSON.parse(text);

        if (data.duration && data.events) {
          setState((prev) => ({
            ...prev,
            plan: {
              duration: data.duration,
              events: data.events,
            },
          }));
          addLogEntry('Plan loaded from file', 'success');
        } else {
          addLogEntry('Invalid plan file', 'error');
        }
      } catch (err) {
        addLogEntry('Failed to load plan', 'error');
      }
    };
    input.click();
  }, [addLogEntry]);

  // Handle back
  const handleBack = () => {
    if (state.testState === 'running') {
      stopTest();
    }
    navigate('/');
  };

  return (
    <PageLayout title="Load Test - Network Tester">
      {/* Header */}
      <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
        <button
          type="button"
          onClick={handleBack}
          className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg focus-ring"
          aria-label="Back to main menu"
          data-testid="back-button"
        >
          <span>◄</span>
          <span>BACK</span>
        </button>

        <h1 className="text-xl font-bold">LOAD TEST</h1>

        <div
          className="flex items-center gap-2 min-w-[250px] justify-end"
          data-testid="agent-status"
        >
          <span className="text-gray-400">Agent:</span>
          <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
            ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
        </div>
      </header>

      {/* Main Content - 2-column layout */}
      <main className="flex-1 min-h-0 p-4 flex flex-col gap-4">
        <div className="flex gap-4 flex-1 min-h-0">
          {/* Left Column - Diagram */}
          <div className="w-1/2">
            <DiagramPanel
              channels={channelDisplayStates}
              tetherStatus={tetherStatus}
              brixClickable={false}
              statusLabelOverride={state.testState === 'running' ? 'TESTING' : undefined}
            />
          </div>

          {/* Right Column - Channel Status Table */}
          <div className="w-1/2">
            <ChannelStatusTable
              channelConfigs={state.channelConfigs}
              channelMetrics={state.channelMetrics}
            />
          </div>
        </div>

        {/* Bottom Row - Timeline and Live Log */}
        <div className="flex gap-4">
          {/* Timeline Panel - ~45% */}
          <div className="w-[45%]">
            <TimelinePanel
              duration={state.plan.duration}
              elapsed={state.elapsed}
              events={state.plan.events}
              isRunning={state.testState === 'running'}
              onEditPlan={openTimelineEditor}
            />
          </div>

          {/* Live Log - ~55% */}
          <div className="w-[55%]">
            <LiveLog entries={state.logEntries} maxEntries={100} />
          </div>
        </div>
      </main>

      {/* Footer - 80px with buttons */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-between">
        {/* Left Buttons */}
        <div className="flex gap-3">
          <button
            type="button"
            onClick={loadPlan}
            disabled={state.testState === 'running'}
            className={`w-[120px] h-[60px] rounded-xl font-bold text-lg transition-all focus-ring btn-press
              ${state.testState === 'running'
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : 'bg-gray-700 hover:bg-gray-600 text-white'
              }
            `}
            aria-label="Load test plan"
            data-testid="load-button"
          >
            LOAD
          </button>
          <button
            type="button"
            onClick={savePlan}
            disabled={state.testState === 'running'}
            className={`w-[120px] h-[60px] rounded-xl font-bold text-lg transition-all focus-ring btn-press
              ${state.testState === 'running'
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : 'bg-gray-700 hover:bg-gray-600 text-white'
              }
            `}
            aria-label="Save test plan"
            data-testid="save-button"
          >
            SAVE
          </button>
        </div>

        {/* Right Buttons */}
        <div className="flex gap-3">
          {state.testState === 'idle' && (
            <button
              type="button"
              onClick={runPlan}
              disabled={!isAgentConnected}
              className={`w-[200px] h-[60px] rounded-xl font-bold text-lg transition-all focus-ring btn-press
                ${!isAgentConnected
                  ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                  : 'bg-green-600 hover:bg-green-700 text-white'
                }
              `}
              aria-label="Run test plan"
              data-testid="run-plan-button"
            >
              RUN PLAN
            </button>
          )}

          {state.testState === 'running' && (
            <button
              type="button"
              onClick={stopTest}
              className="w-[200px] h-[60px] rounded-xl font-bold text-lg
                bg-red-600 hover:bg-red-700 text-white
                transition-all focus-ring btn-press"
              aria-label="Stop test"
              data-testid="stop-button"
            >
              STOP
            </button>
          )}

          {state.testState === 'paused' && (
            <>
              <button
                type="button"
                onClick={runPlan}
                className="w-[160px] h-[60px] rounded-xl font-bold text-lg
                  bg-green-600 hover:bg-green-700 text-white
                  transition-all focus-ring btn-press"
                aria-label="Resume test"
                data-testid="resume-button"
              >
                RESUME
              </button>
              <button
                type="button"
                onClick={stopTest}
                className="w-[160px] h-[60px] rounded-xl font-bold text-lg
                  bg-red-600 hover:bg-red-700 text-white
                  transition-all focus-ring btn-press"
                aria-label="Stop test"
                data-testid="stop-button"
              >
                STOP
              </button>
            </>
          )}

          {state.testState === 'completed' && (
            <>
              <button
                type="button"
                onClick={newTest}
                className="w-[160px] h-[60px] rounded-xl font-bold text-lg
                  bg-gray-700 hover:bg-gray-600 text-white
                  transition-all focus-ring btn-press"
                aria-label="Start new test"
                data-testid="new-test-button"
              >
                NEW TEST
              </button>
              <button
                type="button"
                onClick={viewResults}
                className="w-[200px] h-[60px] rounded-xl font-bold text-lg
                  bg-blue-600 hover:bg-blue-700 text-white
                  transition-all focus-ring btn-press"
                aria-label="View test results"
                data-testid="view-results-button"
              >
                VIEW RESULTS
              </button>
            </>
          )}
        </div>
      </footer>

      {/* Channel Config Popup */}
      <ChannelConfigPopup
        isOpen={state.isChannelPopupOpen}
        channelConfigs={state.channelConfigs}
        onUpdateChannel={handleUpdateChannel}
        onClose={closeChannelPopup}
      />

      {/* Timeline Editor Popup */}
      <TimelineEditorPopup
        isOpen={state.isTimelineEditorOpen}
        duration={state.plan.duration}
        events={state.plan.events}
        onUpdateDuration={handleUpdateDuration}
        onAddEvent={handleAddEvent}
        onUpdateEvent={handleUpdateEvent}
        onDeleteEvent={handleDeleteEvent}
        onClose={closeTimelineEditor}
      />
    </PageLayout>
  );
}
