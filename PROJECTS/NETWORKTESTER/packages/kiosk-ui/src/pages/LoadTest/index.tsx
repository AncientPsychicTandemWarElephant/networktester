import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  ConfigPanel,
  RunningPanel,
  type LoadTestConfig,
  type PortMetrics,
  type TestMetrics,
} from '../../components/LoadTest';
import { api } from '../../api/kiosk-backend';

type TestState = 'config' | 'running' | 'completed';

const DEFAULT_CONFIG: LoadTestConfig = {
  trafficType: 'tcp',
  durationSeconds: 120,
  bandwidthMode: 'maximum',
  bandwidthValue: 500,
  parallelStreams: 4,
  ports: ['Tether', 'Port 1', 'Port 2', 'Port 3', 'Port 4', 'Port 5'],
  trafficPattern: 'constant',
};

const INITIAL_METRICS: TestMetrics = {
  aggregateThroughputMbps: 0,
  theoreticalMaxMbps: 6000,
  avgLatencyMs: 0,
  packetLossPercent: 0,
  retransmits: 0,
  jitterMs: 0,
};

function createInitialPortMetrics(ports: string[]): PortMetrics[] {
  return ports.map((port) => ({
    port,
    throughputMbps: 0,
    maxMbps: 1000,
    status: 'healthy' as const,
  }));
}

export default function LoadTest() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();

  const [testState, setTestState] = useState<TestState>('config');
  const [config, setConfig] = useState<LoadTestConfig>(DEFAULT_CONFIG);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [portMetrics, setPortMetrics] = useState<PortMetrics[]>([]);
  const [testMetrics, setTestMetrics] = useState<TestMetrics>(INITIAL_METRICS);

  const stopRequestedRef = useRef(false);
  const intervalRef = useRef<number | null>(null);

  const isAgentConnected = agentStatus?.status === 'connected';

  useEffect(() => {
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, []);

  const simulateMetrics = useCallback(() => {
    setPortMetrics((prev) =>
      prev.map((port) => {
        const base = 850 + Math.random() * 100;
        const variance = Math.random() * 50 - 25;
        const throughput = Math.max(0, base + variance);
        const status =
          throughput > 900 ? 'healthy' : throughput > 700 ? 'degraded' : 'failed';
        return { ...port, throughputMbps: Math.round(throughput), status };
      })
    );

    setTestMetrics((prev) => ({
      ...prev,
      aggregateThroughputMbps:
        portMetrics.reduce((sum, p) => sum + p.throughputMbps, 0) || 2800 + Math.random() * 200,
      avgLatencyMs: 1.5 + Math.random() * 0.5,
      packetLossPercent: Math.random() * 0.05,
      retransmits: Math.floor(Math.random() * 10),
      jitterMs: 0.1 + Math.random() * 0.05,
    }));
  }, [portMetrics]);

  const startTest = useCallback(async () => {
    setTestState('running');
    setElapsedSeconds(0);
    stopRequestedRef.current = false;
    setPortMetrics(createInitialPortMetrics(config.ports));
    setTestMetrics({ ...INITIAL_METRICS, theoreticalMaxMbps: config.ports.length * 1000 });

    try {
      await api.post('/load-test/start', config);
    } catch {
      // Continue with simulation
    }

    const startTime = Date.now();

    intervalRef.current = window.setInterval(() => {
      const elapsed = (Date.now() - startTime) / 1000;
      setElapsedSeconds(elapsed);

      if (stopRequestedRef.current || elapsed >= config.durationSeconds) {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
        }
        setTestState('completed');
        return;
      }

      simulateMetrics();
    }, 500);
  }, [config, simulateMetrics]);

  const stopTest = useCallback(async () => {
    stopRequestedRef.current = true;
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
    }
    try {
      await api.post('/emergency-stop');
    } catch {
      // Best effort
    }
    setTestState('completed');
  }, []);

  const resetTest = useCallback(() => {
    setTestState('config');
    setElapsedSeconds(0);
    setPortMetrics([]);
    setTestMetrics(INITIAL_METRICS);
  }, []);

  const handleBack = () => {
    if (testState === 'running') {
      stopTest();
    }
    navigate('/');
  };

  const configSummary = `${config.trafficType.toUpperCase()} / ${
    config.bandwidthMode === 'maximum' ? 'Max' : config.bandwidthValue + 'Mbps'
  } / ${config.parallelStreams} streams`;

  return (
    <PageLayout title="Load Test - Network Tester">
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

        <h1 className="text-xl font-bold">
          LOAD TEST {testState === 'config' ? '- CONFIGURATION' : ''}
        </h1>

        <div className="flex items-center gap-2 min-w-[250px] justify-end">
          <span className="text-gray-400">Agent:</span>
          <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
            ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
        </div>
      </header>

      <main className="flex-1 p-4 overflow-auto">
        {testState === 'config' ? (
          <ConfigPanel config={config} onChange={setConfig} />
        ) : (
          <RunningPanel
            elapsedSeconds={elapsedSeconds}
            totalSeconds={config.durationSeconds}
            portMetrics={portMetrics}
            testMetrics={testMetrics}
            configSummary={configSummary}
          />
        )}
      </main>

      <footer className="h-[100px] border-t border-card-border px-6 flex items-center justify-center gap-4">
        {testState === 'config' && (
          <button
            type="button"
            onClick={startTest}
            disabled={!isAgentConnected || config.ports.length === 0}
            className={`
              w-[300px] h-[70px] rounded-xl font-bold text-xl
              transition-all focus-ring btn-press
              ${!isAgentConnected || config.ports.length === 0 ? 'bg-gray-700 text-gray-500 cursor-not-allowed' : 'bg-green-600 hover:bg-green-700'}
            `}
            aria-label="Start load test"
            data-testid="start-button"
          >
            START LOAD TEST
          </button>
        )}

        {testState === 'running' && (
          <button
            type="button"
            onClick={stopTest}
            className="w-[250px] h-[70px] rounded-xl font-bold text-xl bg-red-600 hover:bg-red-700 focus-ring btn-press"
            aria-label="Stop test"
            data-testid="stop-button"
          >
            STOP TEST
          </button>
        )}

        {testState === 'completed' && (
          <>
            <button
              type="button"
              onClick={resetTest}
              className="w-[200px] h-[70px] rounded-xl font-bold bg-blue-600 hover:bg-blue-700 focus-ring btn-press"
              aria-label="Configure new test"
              data-testid="configure-button"
            >
              CONFIGURE
            </button>
            <button
              type="button"
              onClick={startTest}
              className="w-[200px] h-[70px] rounded-xl font-bold bg-green-600 hover:bg-green-700 focus-ring btn-press"
              aria-label="Run again"
              data-testid="run-again-button"
            >
              RUN AGAIN
            </button>
          </>
        )}
      </footer>
    </PageLayout>
  );
}
