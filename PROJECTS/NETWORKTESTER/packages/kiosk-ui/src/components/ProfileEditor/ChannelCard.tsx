// SOW-023: Channel Card Component

import { memo } from 'react';
import type { ChannelConfig, TrafficType, CustomConfig, TrafficMetric } from '../../types/profiles';
import { getPreset, TRAFFIC_PRESETS } from '../../types/profiles';

export interface ChannelCardProps {
  config: ChannelConfig;
  channelIndex: number;
  onChange: (config: ChannelConfig) => void;
}

const PATTERN_OPTIONS = [
  { value: 'continuous', label: 'Continuous' },
  { value: 'burst-pause', label: 'Burst-Pause' },
  { value: 'rotation', label: 'Rotation' },
];

const METRIC_OPTIONS: { value: TrafficMetric; label: string }[] = [
  { value: 'jitter', label: 'Jitter' },
  { value: 'loss', label: 'Packet Loss' },
  { value: 'out-of-order', label: 'Out-of-Order' },
  { value: 'rtt', label: 'RTT' },
];

export const ChannelCard = memo(function ChannelCard({
  config,
  channelIndex,
  onChange,
}: ChannelCardProps) {
  const preset = getPreset(config.trafficType);
  const isCustom = config.trafficType === 'custom';
  const isBulkTcp = config.trafficType === 'bulk-tcp';
  const isOff = config.trafficType === 'off';

  const handleTypeChange = (type: TrafficType) => {
    onChange({
      ...config,
      trafficType: type,
      customConfig: type === 'custom' ? {
        protocol: 'udp',
        bandwidthMbps: 10,
        packetSize: 1400,
        pattern: 'continuous',
        metrics: ['loss'],
      } : undefined,
      bulkTcpConfig: type === 'bulk-tcp' ? { threshold: 900 } : undefined,
    });
  };

  const handleCustomChange = (updates: Partial<CustomConfig>) => {
    onChange({
      ...config,
      customConfig: {
        ...config.customConfig!,
        ...updates,
      },
    });
  };

  const handleThresholdChange = (threshold: number) => {
    onChange({
      ...config,
      bulkTcpConfig: { threshold },
    });
  };

  const toggleMetric = (metric: TrafficMetric) => {
    const metrics = config.customConfig?.metrics || [];
    const hasMetric = metrics.includes(metric);
    handleCustomChange({
      metrics: hasMetric
        ? metrics.filter((m) => m !== metric)
        : [...metrics, metric],
    });
  };

  // Group presets by category for dropdown
  const categories = [
    { label: 'Basic', presets: TRAFFIC_PRESETS.filter((p) => p.category === 'basic') },
    { label: 'Video', presets: TRAFFIC_PRESETS.filter((p) => p.category === 'video') },
    { label: 'Lidar', presets: TRAFFIC_PRESETS.filter((p) => p.category === 'lidar') },
    { label: 'RS485', presets: TRAFFIC_PRESETS.filter((p) => p.category === 'rs485') },
  ];

  return (
    <div
      className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden"
      data-testid={`channel-card-${channelIndex + 1}`}
    >
      {/* Header */}
      <div className="px-4 py-3 flex items-center justify-between bg-gray-800/50">
        <span className="font-bold">CHANNEL {channelIndex + 1}</span>
        <select
          value={config.trafficType}
          onChange={(e) => handleTypeChange(e.target.value as TrafficType)}
          className="bg-gray-700 border border-gray-600 rounded-lg px-3 py-2 min-w-[200px] focus-ring"
          data-testid={`traffic-type-${channelIndex + 1}`}
        >
          {categories.map((cat) => (
            <optgroup key={cat.label} label={cat.label}>
              {cat.presets.map((p) => (
                <option key={p.type} value={p.type}>
                  {p.label}
                </option>
              ))}
            </optgroup>
          ))}
          <optgroup label="Advanced">
            <option value="custom">Custom...</option>
          </optgroup>
        </select>
      </div>

      {/* Content */}
      {!isOff && (
        <div className="p-4">
          {/* Preset Summary (Read-only) */}
          {!isCustom && preset && (
            <div
              className="bg-gray-900 rounded-lg px-4 py-3 text-sm text-gray-300"
              data-testid={`preset-summary-${channelIndex + 1}`}
            >
              <span className="uppercase">{preset.protocol}</span>
              {' • '}
              {preset.bandwidthLabel}
              {' • '}
              {preset.packetSize > 0 ? `${preset.packetSize} byte packets` : ''}
              {preset.patternLabel !== '-' && ` • ${preset.patternLabel}`}
              <div className="mt-1 text-gray-500">
                Metrics: {preset.metrics.join(', ')}
              </div>
            </div>
          )}

          {/* Bulk TCP Threshold */}
          {isBulkTcp && (
            <div className="bg-gray-900 rounded-lg px-4 py-3">
              <div className="text-sm text-gray-300 mb-2">TCP MAX throughput test</div>
              <label className="flex items-center gap-2">
                <span className="text-gray-400">Pass threshold:</span>
                <input
                  type="number"
                  value={config.bulkTcpConfig?.threshold ?? 900}
                  onChange={(e) => handleThresholdChange(Number(e.target.value))}
                  className="w-[100px] bg-gray-700 border border-gray-600 rounded px-3 py-1 focus-ring"
                  min={1}
                />
                <span className="text-gray-400">Mbps</span>
              </label>
            </div>
          )}

          {/* Custom Config */}
          {isCustom && config.customConfig && (() => {
            const customConfig = config.customConfig;
            return (
            <div
              className="space-y-4"
              data-testid={`custom-config-${channelIndex + 1}`}
            >
              {/* Protocol / Bandwidth / Packet Size Row */}
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-1">Protocol</label>
                  <div
                    className="flex gap-2"
                    data-testid={`protocol-toggle-${channelIndex + 1}`}
                  >
                    <button
                      type="button"
                      onClick={() => handleCustomChange({ protocol: 'udp' })}
                      className={`flex-1 px-3 py-2 rounded-lg font-medium ${
                        customConfig.protocol === 'udp'
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-700 text-gray-400'
                      }`}
                    >
                      UDP
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCustomChange({ protocol: 'tcp' })}
                      className={`flex-1 px-3 py-2 rounded-lg font-medium ${
                        customConfig.protocol === 'tcp'
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-700 text-gray-400'
                      }`}
                    >
                      TCP
                    </button>
                  </div>
                </div>

                <div>
                  <label className="block text-sm text-gray-400 mb-1">Bandwidth</label>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      value={customConfig.bandwidthMbps}
                      onChange={(e) => handleCustomChange({ bandwidthMbps: Number(e.target.value) })}
                      className="flex-1 bg-gray-700 border border-gray-600 rounded px-3 py-2 focus-ring"
                      data-testid={`bandwidth-input-${channelIndex + 1}`}
                      min={0}
                    />
                    <span className="text-gray-400">Mbps</span>
                  </div>
                </div>

                <div>
                  <label className="block text-sm text-gray-400 mb-1">Packet Size</label>
                  <div className="flex items-center gap-2">
                    <input
                      type="number"
                      value={customConfig.packetSize}
                      onChange={(e) => handleCustomChange({ packetSize: Number(e.target.value) })}
                      className="flex-1 bg-gray-700 border border-gray-600 rounded px-3 py-2 focus-ring"
                      data-testid={`packet-size-${channelIndex + 1}`}
                      min={1}
                      max={65535}
                    />
                    <span className="text-gray-400">bytes</span>
                  </div>
                </div>
              </div>

              {/* Traffic Pattern */}
              <div data-testid={`pattern-selector-${channelIndex + 1}`}>
                <label className="block text-sm text-gray-400 mb-2">Traffic Pattern</label>
                <div className="space-y-2">
                  {PATTERN_OPTIONS.map((opt) => (
                    <label key={opt.value} className="flex items-center gap-3">
                      <input
                        type="radio"
                        name={`pattern-${channelIndex}`}
                        checked={customConfig.pattern === opt.value}
                        onChange={() => handleCustomChange({ pattern: opt.value as any })}
                        className="w-5 h-5"
                      />
                      <span>{opt.label}</span>

                      {/* Burst-Pause Options */}
                      {opt.value === 'burst-pause' && customConfig.pattern === 'burst-pause' && (
                        <div className="flex items-center gap-2 ml-4">
                          <span className="text-gray-400">On:</span>
                          <input
                            type="number"
                            value={customConfig.burstOnMs ?? 40}
                            onChange={(e) => handleCustomChange({ burstOnMs: Number(e.target.value) })}
                            className="w-[80px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                            min={1}
                          />
                          <span className="text-gray-400">ms</span>
                          <span className="text-gray-400 ml-2">Off:</span>
                          <input
                            type="number"
                            value={customConfig.burstOffMs ?? 10}
                            onChange={(e) => handleCustomChange({ burstOffMs: Number(e.target.value) })}
                            className="w-[80px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                            min={1}
                          />
                          <span className="text-gray-400">ms</span>
                        </div>
                      )}

                      {/* Rotation Options */}
                      {opt.value === 'rotation' && customConfig.pattern === 'rotation' && (
                        <div className="flex items-center gap-2 ml-4">
                          <span className="text-gray-400">Rate:</span>
                          <input
                            type="number"
                            value={customConfig.rotationHz ?? 20}
                            onChange={(e) => handleCustomChange({ rotationHz: Number(e.target.value) })}
                            className="w-[80px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                            min={1}
                          />
                          <span className="text-gray-400">Hz</span>
                        </div>
                      )}
                    </label>
                  ))}
                </div>
              </div>

              {/* Metrics */}
              <div>
                <label className="block text-sm text-gray-400 mb-2">Metrics to track:</label>
                <div className="flex flex-wrap gap-3">
                  {METRIC_OPTIONS.map((opt) => (
                    <label
                      key={opt.value}
                      className="flex items-center gap-2"
                      data-testid={`metrics-${opt.value}-${channelIndex + 1}`}
                    >
                      <input
                        type="checkbox"
                        checked={customConfig.metrics.includes(opt.value)}
                        onChange={() => toggleMetric(opt.value)}
                        className="w-5 h-5"
                      />
                      <span>{opt.label}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          );
          })()}
        </div>
      )}
    </div>
  );
});
