import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  ConfigPanel,
  LoadTestDiagramPanel,
  LoadTestPortTable,
  MetricsPanel,
  type LoadTestConfig,
  type PortMetrics,
  type PortLoadStatus,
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

interface TestMetrics {
  aggregateThroughputMbps: number;
  theoreticalMaxMbps: number;
  avgLatencyMs: number;
  packetLossPercent: number;
  retransmits: number;
  jitterMs: number;
}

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
  const [sessionId, setSessionId] = useState<string | null>(null);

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

  const pollMetrics = useCallback(async (sid: string) => {
    try {
      const response = await api.get(`/load-test/${sid}/metrics`);
      const data = response.data;

      setElapsedSeconds(data.elapsed_seconds || 0);

      // Update port metrics from API
      if (data.ports && data.ports.length > 0) {
        setPortMetrics(data.ports.map((p: { port: string; throughput_mbps: number; status: string }) => ({
          port: p.port,
          throughputMbps: p.throughput_mbps || 0,
          maxMbps: 1000,
          status: p.status || 'healthy',
        })));
      }

      // Update aggregate metrics from API
      if (data.aggregate || data.metrics) {
        setTestMetrics({
          aggregateThroughputMbps: data.aggregate?.throughput_mbps || 0,
          theoreticalMaxMbps: data.aggregate?.theoretical_max_mbps || config.ports.length * 1000,
          avgLatencyMs: data.metrics?.avg_latency_ms || 0,
          packetLossPercent: data.metrics?.packet_loss_percent || 0,
          retransmits: data.metrics?.retransmits || 0,
          jitterMs: data.metrics?.jitter_ms || 0,
        });
      }

      // Check if test completed
      if (data.status === 'completed' || data.status === 'failed') {
        if (intervalRef.current) {
          clearInterval(intervalRef.current);
        }
        setTestState('completed');
      }
    } catch (err) {
      console.error('Failed to poll metrics:', err);
    }
  }, [config.ports.length]);

  const startTest = useCallback(async () => {
    setTestState('running');
    setElapsedSeconds(0);
    stopRequestedRef.current = false;
    setPortMetrics(createInitialPortMetrics(config.ports));
    setTestMetrics({ ...INITIAL_METRICS, theoreticalMaxMbps: config.ports.length * 1000 });

    try {
      const response = await api.post('/load-test/start', {
        traffic_type: config.trafficType,
        duration_seconds: config.durationSeconds,
        bandwidth_target: {
          mode: config.bandwidthMode,
          value_mbps: config.bandwidthValue,
        },
        parallel_streams: config.parallelStreams,
        ports: config.ports,
        traffic_pattern: config.trafficPattern,
      });

      const sid = response.data.session_id;
      setSessionId(sid);

      // Poll for real metrics
      intervalRef.current = window.setInterval(() => {
        if (stopRequestedRef.current) {
          if (intervalRef.current) {
            clearInterval(intervalRef.current);
          }
          return;
        }
        pollMetrics(sid);
      }, 1000);

    } catch (err) {
      console.error('Failed to start test:', err);
      setTestState('config');
    }
  }, [config, pollMetrics]);

  const stopTest = useCallback(async () => {
    stopRequestedRef.current = true;
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
    }
    try {
      if (sessionId) {
        await api.post(`/load-test/${sessionId}/stop`);
      }
    } catch {
      // Best effort
    }
    setTestState('completed');
  }, [sessionId]);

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

  const configSummary = `${config.trafficType.toUpperCase()} • ${config.trafficPattern} • ${
    config.bandwidthMode === 'maximum' ? 'Max' : config.bandwidthValue + 'Mbps'
  } • ${config.parallelStreams} streams`;

  // Convert port metrics status to diagram status
  const getPortLoadStatuses = (): PortLoadStatus[] => {
    if (testState === 'config') {
      return config.ports.slice(1).map(() => 'idle');
    }
    // Map port metrics to statuses (skip tether which is first)
    return portMetrics.slice(1).map((pm) => {
      if (pm.status === 'healthy') return 'healthy';
      if (pm.status === 'degraded') return 'degraded';
      if (pm.status === 'failed') return 'failed';
      return testState === 'running' ? 'active' : 'idle';
    });
  };

  const tetherActive = testState === 'running' || testState === 'completed';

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

        <h1 className="text-xl font-bold">LOAD TEST</h1>

        <div className="flex items-center gap-2 min-w-[250px] justify-end">
          <span className="text-gray-400">Agent:</span>
          <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
            ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
        </div>
      </header>

      {/* Main Content - 2-column layout */}
      <main className="flex-1 min-h-0 p-4 flex gap-4">
        {testState === 'config' ? (
          /* CONFIG STATE - 2-column layout handled by ConfigPanel */
          <ConfigPanel config={config} onChange={setConfig} />
        ) : (
          /* RUNNING/COMPLETED STATE - 2-column layout */
          <>
            {/* Left Column - Diagram Panel */}
            <div className="w-1/2 flex flex-col gap-3">
              <LoadTestDiagramPanel
                tetherActive={tetherActive}
                portStatuses={getPortLoadStatuses()}
                aggregateThroughputMbps={testMetrics.aggregateThroughputMbps}
                theoreticalMaxMbps={testMetrics.theoreticalMaxMbps}
              />
              <MetricsPanel
                elapsedSeconds={elapsedSeconds}
                totalSeconds={config.durationSeconds}
                metrics={{
                  avgLatencyMs: testMetrics.avgLatencyMs,
                  packetLossPercent: testMetrics.packetLossPercent,
                  retransmits: testMetrics.retransmits,
                  jitterMs: testMetrics.jitterMs,
                }}
                configSummary={configSummary}
                isCompleted={testState === 'completed'}
              />
            </div>

            {/* Right Column - Port Table */}
            <div className="w-1/2 flex flex-col">
              <LoadTestPortTable portMetrics={portMetrics} />
            </div>
          </>
        )}
      </main>

      {/* Footer - 80px with buttons right-aligned */}
      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-between">
        {/* Config summary on left */}
        <div className="text-sm text-gray-400">
          {testState === 'config' && (
            <span>{config.ports.length} ports selected</span>
          )}
          {testState !== 'config' && (
            <span className="text-gray-300">{configSummary}</span>
          )}
        </div>

        {/* Buttons on right */}
        <div className="flex gap-4">
          {testState === 'config' && (
            <button
              type="button"
              onClick={startTest}
              disabled={!isAgentConnected || config.ports.length === 0}
              className={`
                w-[200px] h-[56px] rounded-xl font-bold text-lg
                transition-all focus-ring btn-press
                ${!isAgentConnected || config.ports.length === 0
                  ? 'bg-gray-700 text-gray-400 cursor-not-allowed'
                  : 'bg-green-600 hover:bg-green-700'}
              `}
              data-testid="start-button"
            >
              START TEST
            </button>
          )}
          {testState === 'running' && (
            <button
              type="button"
              onClick={stopTest}
              className="w-[200px] h-[56px] rounded-xl font-bold text-lg bg-red-600 hover:bg-red-700 focus-ring btn-press"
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
                className="w-[160px] h-[56px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
                data-testid="configure-button"
              >
                CONFIGURE
              </button>
              <button
                type="button"
                onClick={startTest}
                className="w-[200px] h-[56px] rounded-xl font-bold text-lg bg-green-600 hover:bg-green-700 focus-ring btn-press"
                data-testid="run-again-button"
              >
                RUN AGAIN
              </button>
            </>
          )}
        </div>
      </footer>
    </PageLayout>
  );
}
