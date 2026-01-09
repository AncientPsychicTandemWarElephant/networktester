// SOW-017: Production Test Redesign - Main Page
// SOW-026: Renamed Port → Channel, using shared components

import { useState, useCallback, useRef, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { PageLayout } from '../../components/layout/PageLayout';
import { CHANNELS } from '../../constants/channels';
import {
  DiagramPanel,
  ChannelStatusTable,
  ChannelSelectionPopup,
  type ChannelResult,
  type LogEntry,
} from '../../components/ProductionTest';
import { LiveLog } from '../../components/shared';
import { api } from '../../api/kiosk-backend';
import type { TetherStatus, ChannelDisplayState } from '../../types/shared';

// SOW-017: State types
type TestState = 'idle' | 'running' | 'completed';

interface ProductionTestState {
  testState: TestState;
  selectedChannels: string[];       // Channels to test
  channelResults: ChannelResult[];  // Test results per channel
  logEntries: LogEntry[];           // Activity log
  isPopupOpen: boolean;             // Channel selection popup
  currentChannel: string | null;    // Channel being tested
  threshold: number;                // Pass/fail threshold (default 900)
}

// SOW-017: Constants
const DEFAULT_THRESHOLD = 900;
const TEST_DURATION_SECONDS = 10;

// Helper to format timestamp as HH:MM:SS
function formatTimestamp(): string {
  return new Date().toLocaleTimeString('en-US', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  });
}

// Helper to create initial results
function createInitialResults(selectedChannels: string[]): ChannelResult[] {
  return CHANNELS.map((channel) => ({
    channel,
    status: selectedChannels.includes(channel) ? 'pending' : 'skipped',
    speedMbps: undefined,
  }));
}

// SOW-017: Initial state
const INITIAL_STATE: ProductionTestState = {
  testState: 'idle',
  selectedChannels: [...CHANNELS], // All channels selected by default
  channelResults: createInitialResults([...CHANNELS]),
  logEntries: [],
  isPopupOpen: false,
  currentChannel: null,
  threshold: DEFAULT_THRESHOLD,
};

export default function ProductionTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();

  const [state, setState] = useState<ProductionTestState>(INITIAL_STATE);
  const stopRequestedRef = useRef(false);

  const isAgentConnected = agentStatus?.status === 'connected';

  // Derived state - TetherStatus for shared DiagramPanel
  const tetherStatus: TetherStatus = useMemo(() => {
    if (state.testState === 'running') return 'active';
    return isAgentConnected ? 'connected' : 'disconnected';
  }, [state.testState, isAgentConnected]);

  // Convert to ChannelDisplayState for shared DiagramPanel
  const channelDisplayStates: ChannelDisplayState[] = useMemo(
    () =>
      CHANNELS.map((channel) => ({
        channel,
        isActive: state.selectedChannels.includes(channel),
      })),
    [state.selectedChannels]
  );

  // Add log entry helper
  const addLogEntry = useCallback(
    (message: string, level: LogEntry['level'] = 'info') => {
      setState((prev) => ({
        ...prev,
        logEntries: [
          ...prev.logEntries,
          { timestamp: formatTimestamp(), message, level },
        ].slice(-100), // Keep max 100 entries
      }));
    },
    []
  );

  // Update channel result helper
  const updateChannelResult = useCallback(
    (channel: string, updates: Partial<ChannelResult>) => {
      setState((prev) => ({
        ...prev,
        channelResults: prev.channelResults.map((r) =>
          r.channel === channel ? { ...r, ...updates } : r
        ),
      }));
    },
    []
  );

  // Toggle channel selection
  const handleToggleChannel = useCallback((channel: string) => {
    setState((prev) => ({
      ...prev,
      selectedChannels: prev.selectedChannels.includes(channel)
        ? prev.selectedChannels.filter((c) => c !== channel)
        : [...prev.selectedChannels, channel],
    }));
  }, []);

  // Open/close channel selection popup
  const openChannelSelection = useCallback(() => {
    setState((prev) => ({ ...prev, isPopupOpen: true }));
  }, []);

  const closeChannelSelection = useCallback(() => {
    setState((prev) => ({ ...prev, isPopupOpen: false }));
  }, []);

  const confirmChannelSelection = useCallback(() => {
    setState((prev) => ({
      ...prev,
      isPopupOpen: false,
      channelResults: createInitialResults(prev.selectedChannels),
    }));
    addLogEntry('Channel selection updated', 'info');
  }, [addLogEntry]);

  // Run test for single channel
  const runChannelTest = useCallback(
    async (channel: string): Promise<boolean> => {
      updateChannelResult(channel, { status: 'testing', speedMbps: undefined });
      setState((prev) => ({ ...prev, currentChannel: channel }));
      addLogEntry(`${channel}: Testing throughput...`, 'info');

      try {
        // Start the test via API
        const response = await api.post('/production-test/start', {
          port: channel.toLowerCase().replace(' ', ''),
          duration: TEST_DURATION_SECONDS,
          trafficType: 'bulk-tcp', // SOW-017: Fixed TCP MAX profile
        });

        const testId = response.data.testId;

        // Poll for progress
        let completed = false;
        const startTime = Date.now();

        while (!completed && !stopRequestedRef.current) {
          await new Promise((resolve) => setTimeout(resolve, 500));

          const elapsed = (Date.now() - startTime) / 1000;
          if (elapsed > TEST_DURATION_SECONDS + 5) {
            // Timeout safety
            break;
          }

          try {
            const statusRes = await api.get(`/production-test/status/${testId}`);
            const status = statusRes.data;

            if (status.completed) {
              completed = true;
              const throughputMbps = status.throughputMbps || 0;
              const passed = throughputMbps >= state.threshold;

              updateChannelResult(channel, {
                status: passed ? 'pass' : 'fail',
                speedMbps: throughputMbps,
              });

              addLogEntry(
                `${channel}: ${passed ? 'PASS' : 'FAIL'} - ${throughputMbps} Mbps (threshold: ${state.threshold})`,
                passed ? 'success' : 'error'
              );

              return passed;
            }
          } catch {
            // Continue polling on error
          }
        }

        // If stopped, mark as skipped
        if (stopRequestedRef.current) {
          updateChannelResult(channel, { status: 'skipped' });
          addLogEntry(`${channel}: Skipped (test stopped)`, 'warning');
          return false;
        }

        // Timeout - mark as fail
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
    [state.threshold, updateChannelResult, addLogEntry]
  );

  // Start test
  const startTest = useCallback(async () => {
    setState((prev) => ({
      ...prev,
      testState: 'running',
      channelResults: createInitialResults(prev.selectedChannels),
      currentChannel: null,
    }));
    stopRequestedRef.current = false;
    addLogEntry('Production test started', 'info');

    // Test each selected channel sequentially
    for (const channel of state.selectedChannels) {
      if (stopRequestedRef.current) break;
      await runChannelTest(channel);
    }

    setState((prev) => ({
      ...prev,
      testState: 'completed',
      currentChannel: null,
    }));

    if (stopRequestedRef.current) {
      addLogEntry('Test stopped by user', 'warning');
    } else {
      addLogEntry('Production test completed', 'success');
    }
  }, [state.selectedChannels, runChannelTest, addLogEntry]);

  // Stop test
  const stopTest = useCallback(async () => {
    stopRequestedRef.current = true;
    addLogEntry('Stopping test...', 'warning');
    try {
      await api.post('/emergency-stop');
    } catch {
      // Best effort
    }
  }, [addLogEntry]);

  // New test (reset)
  const newTest = useCallback(() => {
    setState((prev) => ({
      ...INITIAL_STATE,
      selectedChannels: prev.selectedChannels,
      channelResults: createInitialResults(prev.selectedChannels),
      threshold: prev.threshold,
    }));
  }, []);

  // Navigate to results
  const viewResults = useCallback(() => {
    navigate('/production-results', {
      state: {
        results: state.channelResults,
        threshold: state.threshold,
      },
    });
  }, [navigate, state.channelResults, state.threshold]);

  // Handle back
  const handleBack = () => {
    if (state.testState === 'running') {
      stopTest();
    }
    navigate('/');
  };

  return (
    <PageLayout title="Production Test - Network Tester">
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

        <h1 className="text-xl font-bold">PRODUCTION TEST</h1>

        <div
          className="flex items-center gap-2 min-w-[250px] justify-end"
          data-testid="agent-status"
        >
          <span className="text-gray-400">Agent:</span>
          <span
            className={`${isAgentConnected ? 'text-green-500' : 'text-red-500'}`}
          >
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
              onBrixClick={openChannelSelection}
              tetherStatus={tetherStatus}
              statusLabelOverride={state.testState === 'running' ? 'TESTING' : undefined}
            />
          </div>

          {/* Right Column - Channel Status Table */}
          <div className="w-1/2">
            <ChannelStatusTable
              channels={state.channelResults}
              threshold={state.threshold}
            />
          </div>
        </div>

        {/* Live Log - Full Width */}
        <LiveLog entries={state.logEntries} maxEntries={100} />
      </main>

      {/* Footer - 80px with buttons right-aligned */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
        {state.testState === 'idle' && (
          <>
            <button
              type="button"
              onClick={openChannelSelection}
              className="w-[160px] h-[60px] rounded-xl font-bold text-lg
                bg-gray-700 hover:bg-gray-600 text-white
                transition-all focus-ring btn-press"
              aria-label="Configure channel selection"
              data-testid="configure-button"
            >
              CONFIGURE
            </button>
            <button
              type="button"
              onClick={startTest}
              disabled={!isAgentConnected || state.selectedChannels.length === 0}
              className={`
                w-[200px] h-[60px] rounded-xl font-bold text-lg
                transition-all focus-ring btn-press
                ${
                  !isAgentConnected || state.selectedChannels.length === 0
                    ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                    : 'bg-green-600 hover:bg-green-700 text-white'
                }
              `}
              aria-label="Start production test"
              data-testid="start-button"
            >
              START TEST
            </button>
          </>
        )}

        {state.testState === 'running' && (
          <button
            type="button"
            onClick={stopTest}
            className="w-[200px] h-[60px] rounded-xl font-bold text-lg
              bg-red-600 hover:bg-red-700 text-white
              transition-all focus-ring btn-press"
            aria-label="Stop production test"
            data-testid="stop-button"
          >
            STOP TEST
          </button>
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
      </footer>

      {/* Channel Selection Popup */}
      <ChannelSelectionPopup
        isOpen={state.isPopupOpen}
        selectedChannels={state.selectedChannels}
        onToggleChannel={handleToggleChannel}
        onClose={closeChannelSelection}
        onConfirm={confirmChannelSelection}
      />
    </PageLayout>
  );
}
