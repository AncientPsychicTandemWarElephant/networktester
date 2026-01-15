// SOW-018: Channel Status Table with real-time throughput
// SOW-074: Add Min/Max/Avg statistics columns

import { useState, useEffect } from 'react';
import type { ChannelConfig, ChannelMetrics, ChannelStats } from './types';
import { getTrafficTypeShortLabel, getTrafficTypeOption } from './types';
import { CHANNEL_COLORS } from './constants';

export interface ChannelStatusTableProps {
  channelConfigs: ChannelConfig[];
  channelMetrics: ChannelMetrics[];
  channelCount?: number; // How many channels are enabled (rest are greyed out)
  currentSegmentIndex?: number;  // SOW-074: For resetting stats per segment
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

// SOW-074: Format value with appropriate precision
function formatStatValue(value: number | null): string {
  if (value === null) return '-';
  if (value >= 100) return value.toFixed(0);
  if (value >= 10) return value.toFixed(1);
  return value.toFixed(2);
}

export function ChannelStatusTable({
  channelConfigs,
  channelMetrics,
  channelCount = MAX_CHANNELS,
  currentSegmentIndex = 0,
}: ChannelStatusTableProps) {
  // Only show first 4 channels
  const displayConfigs = channelConfigs.slice(0, MAX_CHANNELS);

  // SOW-074: Statistics tracking state
  const [channelStats, setChannelStats] = useState<Map<string, ChannelStats>>(new Map());

  // Get metrics for a channel
  const getMetrics = (channel: string): ChannelMetrics | undefined => {
    return channelMetrics.find(m => m.channel === channel);
  };

  // Calculate progress bar width (0-1000 Mbps scale)
  const getProgressWidth = (throughput: number): number => {
    return Math.min((throughput / 1000) * 100, 100);
  };

  // SOW-074: Update statistics when metrics change
  useEffect(() => {
    channelMetrics.forEach(metric => {
      if (metric.throughputMbps === undefined || metric.throughputMbps === 0) return;

      setChannelStats(prev => {
        const existing = prev.get(metric.channel);
        const value = metric.throughputMbps;

        // Reset if segment changed
        if (existing && existing.segmentIndex !== currentSegmentIndex) {
          const next = new Map(prev);
          next.set(metric.channel, {
            channel: metric.channel,
            min: value,
            max: value,
            sum: value,
            count: 1,
            segmentIndex: currentSegmentIndex,
          });
          return next;
        }

        // Update existing stats
        if (existing) {
          const next = new Map(prev);
          next.set(metric.channel, {
            ...existing,
            min: Math.min(existing.min ?? value, value),
            max: Math.max(existing.max ?? value, value),
            sum: existing.sum + value,
            count: existing.count + 1,
          });
          return next;
        }

        // Initialize new channel
        const next = new Map(prev);
        next.set(metric.channel, {
          channel: metric.channel,
          min: value,
          max: value,
          sum: value,
          count: 1,
          segmentIndex: currentSegmentIndex,
        });
        return next;
      });
    });
  }, [channelMetrics, currentSegmentIndex]);

  // SOW-074: Get average from stats
  const getAverage = (stats: ChannelStats | undefined): number | null => {
    if (!stats || stats.count === 0) return null;
    return stats.sum / stats.count;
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
      const stats = channelStats.get(config.channel);
      const actualMbps = metrics?.throughputMbps ?? 0;

      return {
        targetTotal: targetMbps !== null ? acc.targetTotal + targetMbps : acc.targetTotal,
        hasMaxTarget: acc.hasMaxTarget || option?.bandwidth === 'MAX',
        actualTotal: acc.actualTotal + actualMbps,
        minTotal: stats?.min !== null ? acc.minTotal + (stats?.min ?? 0) : acc.minTotal,
        maxTotal: stats?.max !== null ? acc.maxTotal + (stats?.max ?? 0) : acc.maxTotal,
        sumTotal: acc.sumTotal + (stats?.sum ?? 0),
        countTotal: acc.countTotal + (stats?.count ?? 0),
        activeCount: acc.activeCount + 1,
        hasStats: acc.hasStats || (stats?.count ?? 0) > 0,
      };
    },
    {
      targetTotal: 0,
      hasMaxTarget: false,
      actualTotal: 0,
      minTotal: 0,
      maxTotal: 0,
      sumTotal: 0,
      countTotal: 0,
      activeCount: 0,
      hasStats: false,
    }
  );

  // Format target display
  const targetDisplay = aggregates.hasMaxTarget
    ? aggregates.targetTotal > 0
      ? `${aggregates.targetTotal.toFixed(0)}+MAX`
      : 'MAX'
    : aggregates.targetTotal > 0
      ? `${aggregates.targetTotal.toFixed(0)}`
      : '-';

  // Format actual display
  const actualDisplay = aggregates.actualTotal > 0
    ? `${aggregates.actualTotal.toFixed(0)}`
    : '-';

  // SOW-074: Calculate total average
  const totalAvg = aggregates.countTotal > 0
    ? aggregates.sumTotal / aggregates.countTotal * aggregates.activeCount
    : null;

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
              <th className="w-[80px] px-2 py-1.5 text-left whitespace-nowrap">TRAFFIC</th>
              <th className="w-[45px] px-2 py-1.5 text-left whitespace-nowrap">PROTO</th>
              <th className="w-[50px] px-2 py-1.5 text-right whitespace-nowrap">TGT</th>
              <th className="w-[90px] px-2 py-1.5 text-left whitespace-nowrap">CURRENT</th>
              <th className="w-[50px] px-2 py-1.5 text-right whitespace-nowrap">MIN</th>
              <th className="w-[50px] px-2 py-1.5 text-right whitespace-nowrap">MAX</th>
              <th className="w-[50px] px-2 py-1.5 text-right whitespace-nowrap">AVG</th>
            </tr>
          </thead>
          <tbody>
            {displayConfigs.map((config, idx) => {
              const isEnabled = idx < channelCount; // Channel is enabled based on channelCount
              const metrics = getMetrics(config.channel);
              const stats = channelStats.get(config.channel);
              const isActive = isEnabled && config.trafficType !== 'off';
              const modeLabel = isActive ? getTrafficTypeShortLabel(config.trafficType) : 'off';
              const option = getTrafficTypeOption(config.trafficType);
              const protocol = option?.protocol || '-';
              const targetBw = option?.bandwidth || '-';
              const targetMbps = parseBandwidthToMbps(targetBw);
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

              // SOW-074: Statistics for this channel
              const minVal = stats?.min ?? null;
              const maxVal = stats?.max ?? null;
              const avgVal = getAverage(stats);

              // SOW-074: Highlight colors based on target
              const minColor = minVal !== null && targetMbps && minVal < targetMbps * 0.8
                ? 'text-amber-400'
                : 'text-gray-300';
              const avgColor = avgVal !== null && targetMbps && avgVal >= targetMbps * 0.95
                ? 'text-green-400'
                : 'text-gray-300';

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
                  <td className={`px-2 py-1 whitespace-nowrap truncate ${!isEnabled ? 'text-gray-600' : isActive ? 'text-blue-400' : 'text-gray-500'}`}>
                    {isEnabled ? modeLabel : '-'}
                  </td>
                  <td className={`px-2 py-1 whitespace-nowrap ${!isEnabled ? 'text-gray-600' : isActive ? 'text-gray-300' : 'text-gray-500'}`}>
                    {isEnabled && isActive ? protocol : '-'}
                  </td>
                  <td className={`px-2 py-1 whitespace-nowrap font-mono text-right ${!isEnabled ? 'text-gray-600' : isActive ? 'text-yellow-400' : 'text-gray-500'}`}>
                    {isEnabled && isActive ? (targetBw === 'MAX' ? 'MAX' : formatStatValue(targetMbps)) : '-'}
                  </td>
                  <td className="px-2 py-1 whitespace-nowrap">
                    {isEnabled && isActive ? (
                      <div className="flex items-center gap-1">
                        <span className={`font-mono text-xs ${statusColor}`}>
                          {isDisconnected ? (
                            <span className="text-orange-400">N/C</span>
                          ) : throughput > 0 ? (
                            formatStatValue(throughput)
                          ) : isTesting ? (
                            <span className="animate-pulse">...</span>
                          ) : (
                            '-'
                          )}
                        </span>
                        {/* SOW-074: Compact progress bar */}
                        {throughput > 0 && (
                          <div className="w-10 h-2 bg-gray-700 rounded overflow-hidden">
                            <div
                              className={`h-full transition-all duration-300 ${isTesting ? 'bg-yellow-500' : 'bg-green-500'}`}
                              style={{ width: `${getProgressWidth(throughput)}%` }}
                            />
                          </div>
                        )}
                        {isTesting && throughput === 0 && (
                          <div className="w-10 h-2 bg-gray-700 rounded overflow-hidden">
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
                  {/* SOW-074: Statistics columns */}
                  <td
                    className={`px-2 py-1 font-mono text-right ${!isEnabled || !isActive ? 'text-gray-600' : minColor}`}
                    data-testid={`channel-stat-min-${config.channel.replace(' ', '-')}`}
                  >
                    {isEnabled && isActive ? formatStatValue(minVal) : '-'}
                  </td>
                  <td
                    className={`px-2 py-1 font-mono text-right ${!isEnabled || !isActive ? 'text-gray-600' : 'text-gray-300'}`}
                    data-testid={`channel-stat-max-${config.channel.replace(' ', '-')}`}
                  >
                    {isEnabled && isActive ? formatStatValue(maxVal) : '-'}
                  </td>
                  <td
                    className={`px-2 py-1 font-mono text-right ${!isEnabled || !isActive ? 'text-gray-600' : avgColor}`}
                    data-testid={`channel-stat-avg-${config.channel.replace(' ', '-')}`}
                  >
                    {isEnabled && isActive ? formatStatValue(avgVal) : '-'}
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
              <td className="px-2 py-1.5 font-mono text-yellow-400 text-right whitespace-nowrap">
                {targetDisplay}
              </td>
              <td className="px-2 py-1.5">
                <div className="flex items-center gap-1">
                  <span className={`font-mono ${aggregates.actualTotal > 0 ? 'text-green-400' : 'text-gray-400'}`}>
                    {actualDisplay}
                  </span>
                  {aggregates.actualTotal > 0 && (
                    <div className="w-10 h-2 bg-gray-700 rounded overflow-hidden">
                      <div
                        className="h-full bg-green-500 transition-all duration-300"
                        style={{ width: `${getProgressWidth(aggregates.actualTotal)}%` }}
                      />
                    </div>
                  )}
                </div>
              </td>
              {/* SOW-074: Total statistics */}
              <td
                className="px-2 py-1.5 font-mono text-right text-gray-300"
                data-testid="total-stat-min"
              >
                {aggregates.hasStats ? formatStatValue(aggregates.minTotal) : '-'}
              </td>
              <td
                className="px-2 py-1.5 font-mono text-right text-gray-300"
                data-testid="total-stat-max"
              >
                {aggregates.hasStats ? formatStatValue(aggregates.maxTotal) : '-'}
              </td>
              <td
                className="px-2 py-1.5 font-mono text-right text-gray-300"
                data-testid="total-stat-avg"
              >
                {formatStatValue(totalAvg)}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  );
}
