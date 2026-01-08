// SOW-017: Production Test Redesign - Main Page

import { useState, useCallback, useRef, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  DiagramPanel,
  PortStatusTable,
  PortSelectionPopup,
  type PortState,
  type PortResult,
  type LogEntry,
} from '../../components/ProductionTest';
import { LiveLog } from '../../components/shared';
import { api } from '../../api/kiosk-backend';

// SOW-017: State types
type TestState = 'idle' | 'running' | 'completed';

interface ProductionTestState {
  testState: TestState;
  selectedPorts: string[];        // Ports to test
  portResults: PortResult[];      // Test results per port
  logEntries: LogEntry[];         // Activity log
  isPopupOpen: boolean;           // Port selection popup
  currentPort: string | null;     // Port being tested
  threshold: number;              // Pass/fail threshold (default 900)
}

// SOW-017: Constants
const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4', 'CH 5'];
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
function createInitialResults(selectedPorts: string[]): PortResult[] {
  return CHANNELS.map((channel) => ({
    port: channel,
    status: selectedPorts.includes(channel) ? 'pending' : 'skipped',
    speedMbps: undefined,
  }));
}

// SOW-017: Initial state
const INITIAL_STATE: ProductionTestState = {
  testState: 'idle',
  selectedPorts: CHANNELS, // All ports selected by default
  portResults: createInitialResults(CHANNELS),
  logEntries: [],
  isPopupOpen: false,
  currentPort: null,
  threshold: DEFAULT_THRESHOLD,
};

export default function ProductionTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();

  const [state, setState] = useState<ProductionTestState>(INITIAL_STATE);
  const stopRequestedRef = useRef(false);

  const isAgentConnected = agentStatus?.status === 'connected';

  // Derived state
  const tetherStatus: 'connected' | 'disconnected' | 'testing' = useMemo(() => {
    if (state.testState === 'running') return 'testing';
    return isAgentConnected ? 'connected' : 'disconnected';
  }, [state.testState, isAgentConnected]);

  const portStates: PortState[] = useMemo(
    () =>
      CHANNELS.map((channel) => ({
        port: channel,
        isSelected: state.selectedPorts.includes(channel),
      })),
    [state.selectedPorts]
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

  // Update port result helper
  const updatePortResult = useCallback(
    (port: string, updates: Partial<PortResult>) => {
      setState((prev) => ({
        ...prev,
        portResults: prev.portResults.map((r) =>
          r.port === port ? { ...r, ...updates } : r
        ),
      }));
    },
    []
  );

  // Toggle port selection
  const handleTogglePort = useCallback((port: string) => {
    setState((prev) => ({
      ...prev,
      selectedPorts: prev.selectedPorts.includes(port)
        ? prev.selectedPorts.filter((p) => p !== port)
        : [...prev.selectedPorts, port],
    }));
  }, []);

  // Open/close port selection popup
  const openPortSelection = useCallback(() => {
    setState((prev) => ({ ...prev, isPopupOpen: true }));
  }, []);

  const closePortSelection = useCallback(() => {
    setState((prev) => ({ ...prev, isPopupOpen: false }));
  }, []);

  const confirmPortSelection = useCallback(() => {
    setState((prev) => ({
      ...prev,
      isPopupOpen: false,
      portResults: createInitialResults(prev.selectedPorts),
    }));
    addLogEntry('Port selection updated', 'info');
  }, [addLogEntry]);

  // Run test for single port
  const runPortTest = useCallback(
    async (port: string): Promise<boolean> => {
      updatePortResult(port, { status: 'testing', speedMbps: undefined });
      setState((prev) => ({ ...prev, currentPort: port }));
      addLogEntry(`${port}: Testing throughput...`, 'info');

      try {
        // Start the test via API
        const response = await api.post('/production-test/start', {
          port: port.toLowerCase().replace(' ', ''),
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

              updatePortResult(port, {
                status: passed ? 'pass' : 'fail',
                speedMbps: throughputMbps,
              });

              addLogEntry(
                `${port}: ${passed ? 'PASS' : 'FAIL'} - ${throughputMbps} Mbps (threshold: ${state.threshold})`,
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
          updatePortResult(port, { status: 'skipped' });
          addLogEntry(`${port}: Skipped (test stopped)`, 'warning');
          return false;
        }

        // Timeout - mark as fail
        updatePortResult(port, { status: 'fail', speedMbps: 0 });
        addLogEntry(`${port}: FAIL - Timeout`, 'error');
        return false;
      } catch (err) {
        console.error('Production test API error:', err);
        updatePortResult(port, { status: 'fail', speedMbps: 0 });
        addLogEntry(`${port}: FAIL - API error`, 'error');
        return false;
      }
    },
    [state.threshold, updatePortResult, addLogEntry]
  );

  // Start test
  const startTest = useCallback(async () => {
    setState((prev) => ({
      ...prev,
      testState: 'running',
      portResults: createInitialResults(prev.selectedPorts),
      currentPort: null,
    }));
    stopRequestedRef.current = false;
    addLogEntry('Production test started', 'info');

    // Test each selected port sequentially
    for (const port of state.selectedPorts) {
      if (stopRequestedRef.current) break;
      await runPortTest(port);
    }

    setState((prev) => ({
      ...prev,
      testState: 'completed',
      currentPort: null,
    }));

    if (stopRequestedRef.current) {
      addLogEntry('Test stopped by user', 'warning');
    } else {
      addLogEntry('Production test completed', 'success');
    }
  }, [state.selectedPorts, runPortTest, addLogEntry]);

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
      selectedPorts: prev.selectedPorts,
      portResults: createInitialResults(prev.selectedPorts),
      threshold: prev.threshold,
    }));
  }, []);

  // Navigate to results
  const viewResults = useCallback(() => {
    navigate('/production-results', {
      state: {
        results: state.portResults,
        threshold: state.threshold,
      },
    });
  }, [navigate, state.portResults, state.threshold]);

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
              portStates={portStates}
              onBrixClick={openPortSelection}
              tetherStatus={tetherStatus}
            />
          </div>

          {/* Right Column - Port Status Table */}
          <div className="w-1/2">
            <PortStatusTable
              ports={state.portResults}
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
              onClick={openPortSelection}
              className="w-[160px] h-[56px] rounded-xl font-bold text-lg
                bg-gray-700 hover:bg-gray-600 text-white
                transition-all focus-ring btn-press"
              data-testid="configure-button"
            >
              CONFIGURE
            </button>
            <button
              type="button"
              onClick={startTest}
              disabled={!isAgentConnected || state.selectedPorts.length === 0}
              className={`
                w-[200px] h-[56px] rounded-xl font-bold text-lg
                transition-all focus-ring btn-press
                ${
                  !isAgentConnected || state.selectedPorts.length === 0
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
            className="w-[200px] h-[56px] rounded-xl font-bold text-lg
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
              className="w-[160px] h-[56px] rounded-xl font-bold text-lg
                bg-gray-700 hover:bg-gray-600 text-white
                transition-all focus-ring btn-press"
              data-testid="new-test-button"
            >
              NEW TEST
            </button>
            <button
              type="button"
              onClick={viewResults}
              className="w-[200px] h-[56px] rounded-xl font-bold text-lg
                bg-blue-600 hover:bg-blue-700 text-white
                transition-all focus-ring btn-press"
              data-testid="view-results-button"
            >
              VIEW RESULTS
            </button>
          </>
        )}
      </footer>

      {/* Port Selection Popup */}
      <PortSelectionPopup
        isOpen={state.isPopupOpen}
        selectedPorts={state.selectedPorts}
        onTogglePort={handleTogglePort}
        onClose={closePortSelection}
        onConfirm={confirmPortSelection}
      />
    </PageLayout>
  );
}
