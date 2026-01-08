import type { PortMetrics } from './RunningPanel';

export interface LoadTestPortTableProps {
  portMetrics: PortMetrics[];
}

const STATUS_CONFIG: Record<PortMetrics['status'], { icon: string; color: string; barColor: string }> = {
  healthy: { icon: '●', color: 'text-green-500', barColor: 'bg-green-500' },
  degraded: { icon: '◐', color: 'text-yellow-500', barColor: 'bg-yellow-500' },
  failed: { icon: '✗', color: 'text-red-500', barColor: 'bg-red-500' },
};

export function LoadTestPortTable({ portMetrics }: LoadTestPortTableProps) {
  return (
    <div className="bg-card border border-card-border rounded-lg p-4 flex-1">
      <h3 className="font-bold mb-3">PORT STREAMS</h3>
      <div className="overflow-hidden rounded-lg border border-gray-700">
        <table className="w-full text-sm" role="table" aria-label="Port throughput results">
          <thead className="bg-gray-800">
            <tr>
              <th className="w-[100px] px-3 py-2 text-left">PORT</th>
              <th className="px-3 py-2 text-left">THROUGHPUT</th>
              <th className="w-[100px] px-3 py-2 text-right">RATE</th>
              <th className="w-[60px] px-3 py-2 text-center">STATUS</th>
            </tr>
          </thead>
          <tbody>
            {portMetrics.map((port) => {
              const config = STATUS_CONFIG[port.status];
              const percent = port.maxMbps > 0 ? (port.throughputMbps / port.maxMbps) * 100 : 0;
              return (
                <tr
                  key={port.port}
                  className="border-t border-gray-700"
                  aria-label={`${port.port}: ${port.throughputMbps} Mbps`}
                >
                  <td className="px-3 py-2 font-medium">{port.port}</td>
                  <td className="px-3 py-2">
                    <div className="h-4 bg-gray-700 rounded overflow-hidden">
                      <div
                        className={`h-full transition-all duration-300 ${config.barColor}`}
                        style={{ width: `${percent}%` }}
                      />
                    </div>
                  </td>
                  <td className="px-3 py-2 font-mono text-right">
                    {port.throughputMbps} Mbps
                  </td>
                  <td className={`px-3 py-2 text-center ${config.color}`}>
                    {config.icon}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
