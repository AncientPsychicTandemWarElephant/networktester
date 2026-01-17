// SOW-023: Channel Card Component
// SOW-090: Updated with TouchNumberInput for touchscreen accessibility
// SOW-107 REQ-8: Added bandwidthPercent support for portable profiles
// SOW-107 REQ-8: Added live bandwidth preview with link speed fetch

import { memo, useState, useEffect } from 'react';
import type { ChannelConfig, TrafficType, CustomConfig, TrafficMetric } from '../../types/profiles';
import { getPreset, TRAFFIC_PRESETS } from '../../types/profiles';
import { TouchNumberInput } from '../common';
import { getLinkSpeed, formatLinkSpeed, percentToMbps } from '../../utils/bandwidth';

// SOW-107: Bandwidth input mode
type BandwidthMode = 'mbps' | 'percent';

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

  // SOW-107 REQ-8: Bandwidth mode state
  const [bandwidthMode, setBandwidthMode] = useState<BandwidthMode>(
    config.bandwidthPercent !== undefined ? 'percent' : 'mbps'
  );

  // SOW-107 REQ-8: Link speed for bandwidth preview
  const [linkSpeed, setLinkSpeed] = useState<number>(1000); // Default to 1 Gbps
  const [isLoadingLinkSpeed, setIsLoadingLinkSpeed] = useState(false);

  // Fetch link speed when in percent mode
  useEffect(() => {
    if (bandwidthMode !== 'percent') return;

    const fetchLinkSpeed = async () => {
      setIsLoadingLinkSpeed(true);
      try {
        const portName = `port${channelIndex + 1}`;
        const response = await getLinkSpeed(portName);
        setLinkSpeed(response.linkSpeedMbps);
      } catch (error) {
        console.error('Failed to fetch link speed:', error);
        // Keep default 1 Gbps
      } finally {
        setIsLoadingLinkSpeed(false);
      }
    };

    fetchLinkSpeed();
  }, [bandwidthMode, channelIndex]);

  // SOW-107: Handle bandwidth mode change
  const handleBandwidthModeChange = (mode: BandwidthMode) => {
    setBandwidthMode(mode);
    if (mode === 'mbps') {
      onChange({ ...config, bandwidthPercent: undefined });
    } else {
      onChange({ ...config, bandwidthMbps: undefined, bandwidthPercent: config.bandwidthPercent || 80 });
    }
  };

  // SOW-107: Handle bandwidth value changes
  const handleBandwidthMbpsChange = (value: number) => {
    onChange({ ...config, bandwidthMbps: value, bandwidthPercent: undefined });
  };

  const handleBandwidthPercentChange = (value: number) => {
    onChange({ ...config, bandwidthPercent: value, bandwidthMbps: undefined });
  };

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

          {/* SOW-107 REQ-8: Bandwidth Override (for non-custom, non-off types) */}
          {!isCustom && !isOff && (
            <div
              className="mt-3 bg-gray-900 rounded-lg px-4 py-3"
              data-testid={`bandwidth-override-${channelIndex + 1}`}
            >
              <div className="flex items-center justify-between mb-2">
                <label className="text-sm text-gray-400">
                  Bandwidth Override
                  <span
                    className="ml-1 text-gray-500 cursor-help"
                    title="Use % for portable profiles that adapt to link speed"
                  >
                    (?)
                  </span>
                </label>
                <div className="flex gap-1">
                  <button
                    type="button"
                    onClick={() => handleBandwidthModeChange('mbps')}
                    className={`px-2 py-1 rounded text-xs font-medium ${
                      bandwidthMode === 'mbps'
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-700 text-gray-400'
                    }`}
                  >
                    Mbps
                  </button>
                  <button
                    type="button"
                    onClick={() => handleBandwidthModeChange('percent')}
                    className={`px-2 py-1 rounded text-xs font-medium ${
                      bandwidthMode === 'percent'
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-700 text-gray-400'
                    }`}
                  >
                    % Link
                  </button>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {bandwidthMode === 'mbps' ? (
                  <TouchNumberInput
                    value={config.bandwidthMbps ?? 0}
                    onChange={handleBandwidthMbpsChange}
                    min={0}
                    max={10000}
                    step={50}
                    unit="Mbps"
                    size="sm"
                  />
                ) : (
                  <TouchNumberInput
                    value={config.bandwidthPercent ?? 80}
                    onChange={handleBandwidthPercentChange}
                    min={1}
                    max={100}
                    step={5}
                    unit="%"
                    size="sm"
                  />
                )}
                {bandwidthMode === 'mbps' && config.bandwidthMbps === 0 && (
                  <span className="text-xs text-gray-500">(uses preset default)</span>
                )}
                {bandwidthMode === 'percent' && (
                  <span className="text-xs text-gray-500">
                    {isLoadingLinkSpeed ? (
                      'detecting...'
                    ) : (
                      <>= {Math.round(percentToMbps(config.bandwidthPercent ?? 80, linkSpeed))} Mbps ({formatLinkSpeed(linkSpeed)} link)</>
                    )}
                  </span>
                )}
              </div>
            </div>
          )}

          {/* Bulk TCP Threshold */}
          {isBulkTcp && (
            <div className="bg-gray-900 rounded-lg px-4 py-3">
              <div className="text-sm text-gray-300 mb-2">TCP MAX throughput test</div>
              <div className="flex items-center gap-2">
                <span className="text-gray-400">Pass threshold:</span>
                <TouchNumberInput
                  value={config.bulkTcpConfig?.threshold ?? 900}
                  onChange={(value) => handleThresholdChange(value)}
                  min={0}
                  max={10000}
                  step={50}
                  unit="Mbps"
                  size="sm"
                />
              </div>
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
                  <TouchNumberInput
                    value={customConfig.bandwidthMbps}
                    onChange={(value) => handleCustomChange({ bandwidthMbps: value })}
                    min={1}
                    max={10000}
                    step={50}
                    unit="Mbps"
                    size="sm"
                  />
                </div>

                <div>
                  <label className="block text-sm text-gray-400 mb-1">Packet Size</label>
                  <TouchNumberInput
                    value={customConfig.packetSize}
                    onChange={(value) => handleCustomChange({ packetSize: value })}
                    min={64}
                    max={65535}
                    step={100}
                    unit="bytes"
                    size="sm"
                  />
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
                        <div className="flex items-center gap-2 ml-4 flex-wrap">
                          <span className="text-gray-400">On:</span>
                          <TouchNumberInput
                            value={customConfig.burstOnMs ?? 40}
                            onChange={(value) => handleCustomChange({ burstOnMs: value })}
                            min={1}
                            max={10000}
                            step={10}
                            unit="ms"
                            size="sm"
                          />
                          <span className="text-gray-400 ml-2">Off:</span>
                          <TouchNumberInput
                            value={customConfig.burstOffMs ?? 10}
                            onChange={(value) => handleCustomChange({ burstOffMs: value })}
                            min={1}
                            max={10000}
                            step={10}
                            unit="ms"
                            size="sm"
                          />
                        </div>
                      )}

                      {/* Rotation Options */}
                      {opt.value === 'rotation' && customConfig.pattern === 'rotation' && (
                        <div className="flex items-center gap-2 ml-4">
                          <span className="text-gray-400">Rate:</span>
                          <TouchNumberInput
                            value={customConfig.rotationHz ?? 20}
                            onChange={(value) => handleCustomChange({ rotationHz: value })}
                            min={1}
                            max={100}
                            step={1}
                            unit="Hz"
                            size="sm"
                          />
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
