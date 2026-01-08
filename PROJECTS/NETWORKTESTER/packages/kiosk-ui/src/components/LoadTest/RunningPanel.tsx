export interface PortMetrics {
  port: string;
  throughputMbps: number;
  maxMbps: number;
  status: 'healthy' | 'degraded' | 'failed';
}

export interface TestMetrics {
  aggregateThroughputMbps: number;
  theoreticalMaxMbps: number;
  avgLatencyMs: number;
  packetLossPercent: number;
  retransmits: number;
  jitterMs: number;
}

export interface RunningPanelProps {
  elapsedSeconds: number;
  totalSeconds: number;
  portMetrics: PortMetrics[];
  testMetrics: TestMetrics;
  configSummary: string;
}

const STATUS_COLORS: Record<string, string> = {
  healthy: 'text-green-500',
  degraded: 'text-yellow-500',
  failed: 'text-red-500',
};

export function RunningPanel({
  elapsedSeconds,
  totalSeconds,
  portMetrics,
  testMetrics,
  configSummary,
}: RunningPanelProps) {
  const progressPercent = totalSeconds > 0 ? (elapsedSeconds / totalSeconds) * 100 : 0;
  const efficiencyPercent = testMetrics.theoreticalMaxMbps > 0
    ? (testMetrics.aggregateThroughputMbps / testMetrics.theoreticalMaxMbps) * 100
    : 0;

  const formatTime = (seconds: number) => {
    if (seconds < 60) return `${Math.floor(seconds)}s`;
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}m ${secs.toString().padStart(2, '0')}s`;
  };

  return (
    <div className="space-y-4">
      {/* Aggregate Throughput */}
      <div className="bg-card border border-card-border rounded-lg p-6" aria-live="polite">
        <h3 className="text-center text-lg font-bold mb-4">AGGREGATE THROUGHPUT</h3>
        <div className="text-center text-5xl font-bold text-blue-400 mb-4">
          {(testMetrics.aggregateThroughputMbps / 1000).toFixed(2)} Gbps
        </div>
        <div className="h-6 bg-gray-700 rounded-full overflow-hidden mb-2">
          <div
            className="h-full bg-blue-500 transition-all duration-500"
            style={{ width: `${Math.min(efficiencyPercent, 100)}%` }}
          />
        </div>
        <p className="text-center text-gray-400">
          {efficiencyPercent.toFixed(0)}% of theoretical {(testMetrics.theoreticalMaxMbps / 1000).toFixed(1)} Gbps
        </p>
      </div>

      {/* Port Streams */}
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold mb-3">PORT STREAMS</h3>
        <div className="space-y-2">
          {portMetrics.map((port) => {
            const percent = port.maxMbps > 0 ? (port.throughputMbps / port.maxMbps) * 100 : 0;
            return (
              <div key={port.port} className="flex items-center gap-3">
                <span className="w-24 font-medium">{port.port}</span>
                <div className="flex-1 h-6 bg-gray-700 rounded overflow-hidden">
                  <div
                    className={`h-full transition-all duration-300 ${
                      port.status === 'healthy' ? 'bg-green-500' :
                      port.status === 'degraded' ? 'bg-yellow-500' : 'bg-red-500'
                    }`}
                    style={{ width: `${percent}%` }}
                  />
                </div>
                <span className="w-24 font-mono text-right">{port.throughputMbps} Mbps</span>
                <span className="w-16 text-gray-400">{port.maxMbps / 1000} Gbps</span>
                <span className={`w-8 ${STATUS_COLORS[port.status]}`}>●</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Progress and Metrics */}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-card border border-card-border rounded-lg p-4">
          <h3 className="font-bold mb-3">TEST PROGRESS</h3>
          <p className="text-lg mb-2">
            Elapsed: <span className="font-mono">{formatTime(elapsedSeconds)} / {formatTime(totalSeconds)}</span>
          </p>
          <div className="h-4 bg-gray-700 rounded-full overflow-hidden mb-2">
            <div
              className="h-full bg-blue-500 transition-all duration-500"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
          <p className="text-lg font-bold">{progressPercent.toFixed(0)}%</p>
          <p className="text-sm text-gray-400 mt-2">Config: {configSummary}</p>
        </div>

        <div className="bg-card border border-card-border rounded-lg p-4">
          <h3 className="font-bold mb-3">METRICS</h3>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-400">Avg Latency:</span>
              <span className="font-mono">{testMetrics.avgLatencyMs.toFixed(1)} ms</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Packet Loss:</span>
              <span className="font-mono">{testMetrics.packetLossPercent.toFixed(2)}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Retransmits:</span>
              <span className="font-mono">{testMetrics.retransmits}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Jitter:</span>
              <span className="font-mono">{testMetrics.jitterMs.toFixed(2)} ms</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
