// SOW-018: Channel Status Table with real-time throughput

import type { ChannelConfig, ChannelMetrics } from './types';
import { getTrafficTypeShortLabel, getTrafficTypeOption } from './types';

export interface ChannelStatusTableProps {
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
  channelCount?: number; // How many channels are enabled (rest are greyed out)
}

// Max channels to display (matches DiagramPanel)
const MAX_CHANNELS = 4;

export function ChannelStatusTable({ channelConfigs, channelMetrics, channelCount = MAX_CHANNELS }: ChannelStatusTableProps) {
  // Only show first 4 channels
  const displayConfigs = channelConfigs.slice(0, MAX_CHANNELS);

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
      className="bg-card border border-card-border rounded-lg p-3 h-full overflow-auto"
      data-testid="channel-status-table"
    >
      <h3 className="font-bold mb-2 text-sm">CHANNEL STATUS</h3>
      <div className="overflow-hidden rounded-lg border border-gray-700 flex-1">
        <table className="w-full text-xs" role="table" aria-label="Channel throughput status">
          <thead className="bg-gray-800">
            <tr>
              <th className="w-[50px] px-2 py-1.5 text-left whitespace-nowrap">CH</th>
              <th className="w-[100px] px-2 py-1.5 text-left whitespace-nowrap">TRAFFIC</th>
              <th className="w-[50px] px-2 py-1.5 text-left whitespace-nowrap">PROTO</th>
              <th className="w-[70px] px-2 py-1.5 text-left whitespace-nowrap">TARGET</th>
              <th className="px-2 py-1.5 text-left whitespace-nowrap">ACTUAL</th>
            </tr>
          </thead>
          <tbody>
            {displayConfigs.map((config, idx) => {
              const isEnabled = idx < channelCount; // Channel is enabled based on channelCount
              const metrics = getMetrics(config.channel);
              const isActive = isEnabled && config.trafficType !== 'off';
              const modeLabel = isActive ? getTrafficTypeShortLabel(config.trafficType) : 'off';
              const option = getTrafficTypeOption(config.trafficType);
              const protocol = option?.protocol || '-';
              const targetBw = option?.bandwidth || '-';
              const throughput = isEnabled ? (metrics?.throughputMbps ?? 0) : 0;
              const statusColor = metrics?.status === 'error'
                ? 'text-red-400'
                : metrics?.status === 'active'
                  ? 'text-green-400'
                  : 'text-gray-400';

              return (
                <tr
                  key={config.channel}
                  className={`border-t border-gray-700 ${
                    !isEnabled
                      ? 'opacity-40 bg-gray-900/50'
                      : metrics?.status === 'active'
                        ? 'bg-blue-500/10'
                        : ''
                  }`}
                  aria-label={`${config.channel}: ${isEnabled ? modeLabel : 'disabled'}`}
                  data-testid={`channel-status-row-${idx + 1}`}
                >
                  <td className={`px-2 py-1 font-medium whitespace-nowrap ${!isEnabled ? 'text-gray-600' : ''}`}>
                    {config.channel}
                  </td>
                  <td className={`px-2 py-1 whitespace-nowrap ${!isEnabled ? 'text-gray-600' : isActive ? 'text-blue-400' : 'text-gray-500'}`}>
                    {isEnabled ? modeLabel : '-'}
                  </td>
                  <td className={`px-2 py-1 whitespace-nowrap ${!isEnabled ? 'text-gray-600' : isActive ? 'text-gray-300' : 'text-gray-500'}`}>
                    {isEnabled && isActive ? protocol : '-'}
                  </td>
                  <td className={`px-2 py-1 whitespace-nowrap font-mono ${!isEnabled ? 'text-gray-600' : isActive ? 'text-yellow-400' : 'text-gray-500'}`}>
                    {isEnabled && isActive ? targetBw : '-'}
                  </td>
                  <td className="px-2 py-1 whitespace-nowrap">
                    {isEnabled && isActive ? (
                      <div className="flex items-center gap-2">
                        <span className={`font-mono ${statusColor}`}>
                          {throughput > 0 ? `${throughput} Mbps` : '-'}
                        </span>
                        {throughput > 0 && (
                          <div className="flex-1 h-2 bg-gray-700 rounded overflow-hidden min-w-[40px]">
                            <div
                              className="h-full bg-green-500 transition-all duration-300"
                              style={{ width: `${getProgressWidth(throughput)}%` }}
                            />
                          </div>
                        )}
                      </div>
                    ) : (
                      <span className="text-gray-600">-</span>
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
