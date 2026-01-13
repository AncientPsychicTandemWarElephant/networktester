// SOW-018: Channel Status Table with real-time throughput

import type { ChannelConfig, ChannelMetrics } from './types';
import { getTrafficTypeShortLabel, getTrafficTypeOption } from './types';
import { CHANNEL_COLORS } from './constants';

export interface ChannelStatusTableProps {
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
  channelCount?: number; // How many channels are enabled (rest are greyed out)
}

// Max channels to display (matches DiagramPanel)
const MAX_CHANNELS = 4;

// Parse bandwidth string to Mbps number (e.g., "25 Mbps" -> 25, "MAX" -> null)
function parseBandwidthToMbps(bandwidth: string | undefined): number | null {
  if (!bandwidth || bandwidth === 'MAX' || bandwidth === '-') return null;
  const match = bandwidth.match(/^([\d.]+)\s*(Mbps|kbps|Gbps)?/i);
  if (!match) return null;
  const value = parseFloat(match[1]);
  const unit = (match[2] || 'Mbps').toLowerCase();
  if (unit === 'kbps') return value / 1000;
  if (unit === 'gbps') return value * 1000;
  return value;
}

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

  // Calculate aggregates for tally row
  const aggregates = displayConfigs.reduce(
    (acc, config, idx) => {
      const isEnabled = idx < channelCount;
      const isActive = isEnabled && config.trafficType !== 'off';
      if (!isActive) return acc;

      const option = getTrafficTypeOption(config.trafficType);
      const targetMbps = parseBandwidthToMbps(option?.bandwidth);
      const metrics = getMetrics(config.channel);
      const actualMbps = metrics?.throughputMbps ?? 0;

      return {
        targetTotal: targetMbps !== null ? acc.targetTotal + targetMbps : acc.targetTotal,
        hasMaxTarget: acc.hasMaxTarget || option?.bandwidth === 'MAX',
        actualTotal: acc.actualTotal + actualMbps,
        activeCount: acc.activeCount + 1,
      };
    },
    { targetTotal: 0, hasMaxTarget: false, actualTotal: 0, activeCount: 0 }
  );

  // Format target display
  const targetDisplay = aggregates.hasMaxTarget
    ? aggregates.targetTotal > 0
      ? `${aggregates.targetTotal.toFixed(0)} + MAX`
      : 'MAX'
    : aggregates.targetTotal > 0
      ? `${aggregates.targetTotal.toFixed(0)} Mbps`
      : '-';

  // Format actual display
  const actualDisplay = aggregates.actualTotal > 0
    ? `${aggregates.actualTotal.toFixed(0)} Mbps`
    : '-';

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-2 h-full overflow-auto"
      data-testid="channel-status-table"
    >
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
              const isTesting = metrics?.status === 'testing';
              const isDisconnected = metrics?.status === 'disconnected';
              const statusColor = metrics?.status === 'error'
                ? 'text-red-400'
                : metrics?.status === 'disconnected'
                  ? 'text-orange-400'
                  : metrics?.status === 'active'
                    ? 'text-green-400'
                    : metrics?.status === 'testing'
                      ? 'text-blue-400'
                      : 'text-gray-400';

              return (
                <tr
                  key={config.channel}
                  className={`border-t border-gray-700 ${
                    !isEnabled
                      ? 'opacity-40 bg-gray-900/50'
                      : isDisconnected
                        ? 'bg-orange-500/10'
                        : metrics?.status === 'active'
                          ? 'bg-blue-500/10'
                          : metrics?.status === 'testing'
                            ? 'bg-yellow-500/10 animate-pulse'
                            : ''
                  }`}
                  aria-label={`${config.channel}: ${isEnabled ? modeLabel : 'disabled'}`}
                  data-testid={`channel-status-row-${idx + 1}`}
                >
                  <td
                    className="px-2 py-1 font-bold whitespace-nowrap"
                    style={{ color: isEnabled ? CHANNEL_COLORS[config.channel] || '#888888' : '#4B5563' }}
                  >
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
                          {isDisconnected ? (
                            <span className="text-orange-400">N/C</span>
                          ) : throughput > 0 ? (
                            `${throughput.toFixed(0)} Mbps`
                          ) : isTesting ? (
                            <span className="animate-pulse">...</span>
                          ) : (
                            '-'
                          )}
                        </span>
                        {throughput > 0 && (
                          <div className="flex-1 h-2 bg-gray-700 rounded overflow-hidden min-w-[40px]">
                            <div
                              className={`h-full transition-all duration-300 ${isTesting ? 'bg-yellow-500' : 'bg-green-500'}`}
                              style={{ width: `${getProgressWidth(throughput)}%` }}
                            />
                          </div>
                        )}
                        {isTesting && throughput === 0 && (
                          <div className="flex-1 h-2 bg-gray-700 rounded overflow-hidden min-w-[40px]">
                            <div
                              className="h-full bg-yellow-500/50 animate-pulse"
                              style={{ width: '100%' }}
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
          <tfoot className="bg-gray-800 border-t-2 border-gray-600">
            <tr>
              <td className="px-2 py-1.5 font-bold text-gray-300" colSpan={3}>
                TOTAL
              </td>
              <td className="px-2 py-1.5 font-mono text-yellow-400 whitespace-nowrap">
                {targetDisplay}
              </td>
              <td className="px-2 py-1.5">
                <div className="flex items-center gap-2">
                  <span className={`font-mono ${aggregates.actualTotal > 0 ? 'text-green-400' : 'text-gray-400'}`}>
                    {actualDisplay}
                  </span>
                  {aggregates.actualTotal > 0 && (
                    <div className="flex-1 h-2 bg-gray-700 rounded overflow-hidden min-w-[40px]">
                      <div
                        className="h-full bg-green-500 transition-all duration-300"
                        style={{ width: `${getProgressWidth(aggregates.actualTotal)}%` }}
                      />
                    </div>
                  )}
                </div>
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  );
}
