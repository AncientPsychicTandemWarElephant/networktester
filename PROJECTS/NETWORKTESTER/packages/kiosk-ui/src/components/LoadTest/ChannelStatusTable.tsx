// SOW-018: Channel Status Table with real-time throughput

import type { ChannelConfig, ChannelMetrics } from './types';
import { getTrafficTypeShortLabel } from './types';

export interface ChannelStatusTableProps {
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
}

export function ChannelStatusTable({ channelConfigs, channelMetrics }: ChannelStatusTableProps) {
  // Get metrics for a channel
  const getMetrics = (channel: string): ChannelMetrics | undefined => {
    return channelMetrics.find(m => m.channel === channel);
  };

  // Calculate progress bar width (0-1000 Mbps scale)
  const getProgressWidth = (throughput: number): number => {
    return Math.min((throughput / 1000) * 100, 100);
  };

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="channel-status-table"
    >
      <h3 className="font-bold mb-4">CHANNEL STATUS</h3>
      <div className="overflow-hidden rounded-lg border border-gray-700">
        <table className="w-full text-base" role="table" aria-label="Channel throughput status">
          <thead className="bg-gray-800">
            <tr>
              <th className="w-[60px] px-4 py-2 text-left">CH</th>
              <th className="w-[80px] px-4 py-2 text-left">MODE</th>
              <th className="w-[150px] px-4 py-2 text-left">RATE</th>
            </tr>
          </thead>
          <tbody>
            {channelConfigs.map((config, idx) => {
              const metrics = getMetrics(config.channel);
              const isActive = config.trafficType !== 'off';
              const modeLabel = isActive ? getTrafficTypeShortLabel(config.trafficType) : 'off';
              const throughput = metrics?.throughputMbps ?? 0;
              const statusColor = metrics?.status === 'error'
                ? 'text-red-400'
                : metrics?.status === 'active'
                  ? 'text-green-400'
                  : 'text-gray-400';

              return (
                <tr
                  key={config.channel}
                  className={`border-t border-gray-700 ${
                    metrics?.status === 'active' ? 'bg-blue-500/10' : ''
                  }`}
                  aria-label={`${config.channel}: ${modeLabel}`}
                  data-testid={`channel-status-row-${idx + 1}`}
                >
                  <td className="px-4 py-2 font-medium">{config.channel}</td>
                  <td className={`px-4 py-2 ${isActive ? 'text-blue-400' : 'text-gray-500'}`}>
                    {modeLabel}
                  </td>
                  <td className="px-4 py-2">
                    {isActive ? (
                      <div className="flex items-center gap-2">
                        <span className={`font-mono text-sm ${statusColor}`}>
                          {throughput > 0 ? `${throughput}` : '-'}
                        </span>
                        {throughput > 0 && (
                          <div className="flex-1 h-3 bg-gray-700 rounded overflow-hidden">
                            <div
                              className="h-full bg-green-500 transition-all duration-300"
                              style={{ width: `${getProgressWidth(throughput)}%` }}
                            />
                          </div>
                        )}
                      </div>
                    ) : (
                      <span className="text-gray-500">-</span>
                    )}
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
