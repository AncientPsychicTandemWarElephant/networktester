// SOW-026: Renamed Port -> Channel
export type ChannelLoadStatus = 'idle' | 'active' | 'healthy' | 'degraded' | 'failed';

// Legacy alias for backward compatibility
export type PortLoadStatus = ChannelLoadStatus;

export interface LoadTestDiagramPanelProps {
  tetherActive: boolean;
  channelStatuses: ChannelLoadStatus[];
  aggregateThroughputMbps: number;
  theoreticalMaxMbps: number;
}

const STATUS_CONFIG: Record<ChannelLoadStatus, { color: string; bg: string }> = {
  idle: { color: 'text-gray-400', bg: '' },
  active: { color: 'text-blue-500', bg: 'bg-blue-500/20' },
  healthy: { color: 'text-green-500', bg: 'bg-green-500/20' },
  degraded: { color: 'text-yellow-500', bg: 'bg-yellow-500/20' },
  failed: { color: 'text-red-500', bg: 'bg-red-500/20' },
};

export function LoadTestDiagramPanel({
  tetherActive,
  channelStatuses,
  aggregateThroughputMbps,
  theoreticalMaxMbps,
}: LoadTestDiagramPanelProps) {
  const efficiencyPercent = theoreticalMaxMbps > 0
    ? (aggregateThroughputMbps / theoreticalMaxMbps) * 100
    : 0;

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4 flex-1"
      aria-label="Load test setup diagram"
      role="img"
    >
      <h2 className="text-center font-bold mb-4">LOAD TEST DIAGRAM</h2>

      <div className="flex items-center justify-center gap-3">
        {/* Tester Box */}
        <div className="w-20 h-16 border-2 border-blue-500 rounded-lg flex items-center justify-center bg-blue-500/10">
          <span className="font-bold text-xs">TESTER</span>
        </div>

        {/* Fiber Tether Connection */}
        <div className="flex flex-col items-center">
          <div className="flex items-center gap-1">
            <div className={`w-10 h-1 ${tetherActive ? 'bg-yellow-500' : 'bg-gray-600'}`} />
            <span className={`text-xs px-2 py-0.5 rounded ${tetherActive ? 'bg-yellow-500/20 text-yellow-400' : 'bg-gray-700 text-gray-400'}`}>
              TETHER
            </span>
            <div className={`w-10 h-1 ${tetherActive ? 'bg-yellow-500' : 'bg-gray-600'}`} />
          </div>
        </div>

        {/* Brix Module Box */}
        <div className="border-2 border-green-500 rounded-lg p-3 bg-green-500/10">
          <span className="font-bold text-xs block text-center mb-2">BRIX MODULE</span>
          <div className="flex gap-1">
            {channelStatuses.map((status, idx) => {
              const config = STATUS_CONFIG[status];
              return (
                <div
                  key={idx}
                  className={`w-10 h-10 border border-gray-600 rounded flex flex-col items-center justify-center ${config.bg}`}
                  aria-label={`Channel ${idx + 1}: ${status}`}
                >
                  <span className="text-xs text-gray-400">CH{idx + 1}</span>
                  <span className={`text-sm ${config.color}`}>●</span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Aggregate Throughput Gauge */}
      <div className="mt-4">
        <div className="flex justify-between items-center mb-1">
          <span className="text-xs text-gray-400">AGGREGATE</span>
          <span className="font-mono font-bold text-blue-400">
            {(aggregateThroughputMbps / 1000).toFixed(2)} Gbps
          </span>
        </div>
        <div className="h-4 bg-gray-700 rounded-full overflow-hidden">
          <div
            className="h-full bg-blue-500 transition-all duration-300"
            style={{ width: `${Math.min(efficiencyPercent, 100)}%` }}
          />
        </div>
        <p className="text-xs text-gray-400 text-center mt-1">
          {efficiencyPercent.toFixed(0)}% of {(theoreticalMaxMbps / 1000).toFixed(1)} Gbps max
        </p>
      </div>
    </div>
  );
}
