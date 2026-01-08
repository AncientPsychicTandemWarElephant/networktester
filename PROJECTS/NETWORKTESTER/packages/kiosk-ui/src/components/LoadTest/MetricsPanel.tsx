export interface TestMetrics {
  avgLatencyMs: number;
  packetLossPercent: number;
  retransmits: number;
  jitterMs: number;
}

export interface MetricsPanelProps {
  elapsedSeconds: number;
  totalSeconds: number;
  metrics: TestMetrics;
  configSummary: string;
  isCompleted: boolean;
}

export function MetricsPanel({
  elapsedSeconds,
  totalSeconds,
  metrics,
  configSummary,
  isCompleted,
}: MetricsPanelProps) {
  const progressPercent = totalSeconds > 0 ? (elapsedSeconds / totalSeconds) * 100 : 0;

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="bg-card border border-card-border rounded-lg p-4">
      {/* Progress Bar */}
      <div className="mb-4">
        <div className="flex justify-between items-center mb-1">
          <span className="font-bold text-sm">
            {isCompleted ? 'COMPLETE' : 'RUNNING'}
          </span>
          <span className="font-mono font-bold">
            {formatTime(elapsedSeconds)} / {formatTime(totalSeconds)}
          </span>
        </div>
        <div className="h-3 bg-gray-700 rounded-full overflow-hidden">
          <div
            className={`h-full transition-all duration-300 ${
              isCompleted ? 'bg-green-500' : 'bg-blue-500'
            }`}
            style={{ width: `${progressPercent}%` }}
          />
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
        <div className="flex justify-between">
          <span className="text-gray-400">Latency:</span>
          <span className="font-mono">{metrics.avgLatencyMs.toFixed(1)} ms</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-400">Packet Loss:</span>
          <span className="font-mono">{metrics.packetLossPercent.toFixed(2)}%</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-400">Retransmits:</span>
          <span className="font-mono">{metrics.retransmits}</span>
        </div>
        <div className="flex justify-between">
          <span className="text-gray-400">Jitter:</span>
          <span className="font-mono">{metrics.jitterMs.toFixed(2)} ms</span>
        </div>
      </div>

      {/* Config Summary */}
      <div className="mt-3 pt-3 border-t border-gray-700">
        <span className="text-xs text-gray-400">{configSummary}</span>
      </div>
    </div>
  );
}
