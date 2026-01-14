// SOW-062: Port Details Table Component
// Displays per-port results with status, throughput, loss, etc.

interface PortResult {
  port_name: string;
  link_status?: string;
  speed_gbps?: number;
  throughput_mbps?: number;
  result?: string;
  latency_ms?: number;
  jitter_ms?: number;
  packet_loss_percent?: number;
  traffic_type?: string;
}

interface PortDetailsTableProps {
  ports: PortResult[];
}

export function PortDetailsTable({ ports }: PortDetailsTableProps) {
  // Calculate totals
  const totalThroughput = ports.reduce((sum, p) => sum + (p.throughput_mbps || 0), 0);
  const avgLoss = ports.length > 0
    ? ports.reduce((sum, p) => sum + (p.packet_loss_percent || 0), 0) / ports.length
    : 0;
  const passCount = ports.filter((p) => p.result === 'pass').length;
  const failCount = ports.filter((p) => p.result === 'fail').length;

  const formatSpeed = (gbps?: number) => {
    if (!gbps) return '—';
    if (gbps >= 1) return `${gbps.toFixed(0)} Gbps`;
    return `${(gbps * 1000).toFixed(0)} Mbps`;
  };

  const formatThroughput = (mbps?: number) => {
    if (mbps === undefined || mbps === null) return '—';
    if (mbps >= 1000) return `${(mbps / 1000).toFixed(2)} Gbps`;
    return `${mbps.toFixed(1)} Mbps`;
  };

  const formatLoss = (percent?: number) => {
    if (percent === undefined || percent === null) return '—';
    return `${percent.toFixed(3)}%`;
  };

  return (
    <div className="bg-card border border-card-border rounded-lg overflow-hidden" data-testid="port-details-table">
      <div className="px-4 py-3 border-b border-card-border">
        <h3 className="font-bold text-lg">PORT DETAILS</h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-800/50">
              <th className="px-4 py-3 text-left font-bold">PORT</th>
              <th className="px-4 py-3 text-left font-bold">STATUS</th>
              <th className="px-4 py-3 text-left font-bold">LINK</th>
              <th className="px-4 py-3 text-right font-bold">THROUGHPUT</th>
              <th className="px-4 py-3 text-right font-bold">LOSS</th>
              <th className="px-4 py-3 text-left font-bold">TRAFFIC</th>
            </tr>
          </thead>
          <tbody>
            {ports.map((port, index) => {
              const isPass = port.result === 'pass';
              const isFail = port.result === 'fail';
              return (
                <tr
                  key={port.port_name || index}
                  className={`border-t border-card-border ${index % 2 === 0 ? 'bg-gray-900/20' : ''}`}
                  data-testid={`port-row-${index}`}
                >
                  <td className="px-4 py-3 font-medium">{port.port_name}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`
                        inline-flex items-center gap-1 px-2 py-1 rounded text-xs font-bold
                        ${isPass ? 'bg-green-500/20 text-green-400' : ''}
                        ${isFail ? 'bg-red-500/20 text-red-400' : ''}
                        ${!isPass && !isFail ? 'bg-gray-500/20 text-gray-400' : ''}
                      `}
                    >
                      {isPass && '✓'}
                      {isFail && '✗'}
                      {port.result?.toUpperCase() || 'UNKNOWN'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-gray-300">{formatSpeed(port.speed_gbps)}</td>
                  <td className="px-4 py-3 text-right font-mono">{formatThroughput(port.throughput_mbps)}</td>
                  <td
                    className={`px-4 py-3 text-right font-mono ${
                      (port.packet_loss_percent || 0) > 0.1 ? 'text-red-400' : 'text-gray-300'
                    }`}
                  >
                    {formatLoss(port.packet_loss_percent)}
                  </td>
                  <td className="px-4 py-3 text-gray-300">{port.traffic_type || '—'}</td>
                </tr>
              );
            })}
            {/* Total Row */}
            <tr className="border-t-2 border-card-border bg-gray-800/50 font-bold">
              <td className="px-4 py-3">TOTAL</td>
              <td className="px-4 py-3">
                <span className="text-green-400">{passCount} pass</span>
                {failCount > 0 && <span className="text-red-400 ml-2">{failCount} fail</span>}
              </td>
              <td className="px-4 py-3">—</td>
              <td className="px-4 py-3 text-right font-mono">{formatThroughput(totalThroughput)}</td>
              <td className="px-4 py-3 text-right font-mono">{formatLoss(avgLoss)}</td>
              <td className="px-4 py-3">—</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}

export type { PortDetailsTableProps, PortResult };
