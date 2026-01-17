// SOW-023: Profile Editor Settings Tab
// SOW-090: Updated with TouchNumberInput for touchscreen accessibility

import { memo } from 'react';
import type { ProfileSettings, AgentMetric } from '../../types/profiles';
import { TouchNumberInput } from '../common';

export interface SettingsTabProps {
  settings: ProfileSettings;
  onChange: (settings: ProfileSettings) => void;
}

const AGENT_METRICS: { value: AgentMetric; label: string }[] = [
  { value: 'bytes', label: 'Bytes' },
  { value: 'packets', label: 'Packets' },
  { value: 'timestamps', label: 'Timestamps' },
  { value: 'cpu', label: 'CPU' },
  { value: 'memory', label: 'Memory' },
];

export const SettingsTab = memo(function SettingsTab({
  settings,
  onChange,
}: SettingsTabProps) {
  const updateThresholds = (
    category: 'bulkTcp' | 'video' | 'lidar' | 'rs485',
    field: string,
    value: number
  ) => {
    onChange({
      ...settings,
      thresholds: {
        ...settings.thresholds,
        [category]: {
          ...settings.thresholds[category],
          [field]: value,
        },
      },
    });
  };

  const toggleAgentMetric = (metric: AgentMetric) => {
    const metrics = settings.agentCollection.metrics;
    const hasMetric = metrics.includes(metric);
    onChange({
      ...settings,
      agentCollection: {
        ...settings.agentCollection,
        metrics: hasMetric
          ? metrics.filter((m) => m !== metric)
          : [...metrics, metric],
      },
    });
  };

  return (
    <div className="space-y-6">
      {/* Test Execution */}
      <section className="bg-gray-800 rounded-lg border border-gray-700 p-4">
        <h3 className="font-bold mb-4">TEST EXECUTION</h3>

        <div className="space-y-4">
          <div data-testid="test-mode-toggle">
            <label className="block text-sm text-gray-400 mb-2">Test Mode:</label>
            <div className="space-y-2">
              <label className="flex items-center gap-3">
                <input
                  type="radio"
                  name="testMode"
                  checked={settings.testMode === 'sequential'}
                  onChange={() => onChange({ ...settings, testMode: 'sequential' })}
                  className="w-5 h-5"
                />
                <span>Sequential (one channel at a time)</span>
              </label>
              <label className="flex items-center gap-3">
                <input
                  type="radio"
                  name="testMode"
                  checked={settings.testMode === 'parallel'}
                  onChange={() => onChange({ ...settings, testMode: 'parallel' })}
                  className="w-5 h-5"
                />
                <span>Parallel (all channels simultaneously)</span>
              </label>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-400">Duration:</span>
            <TouchNumberInput
              value={settings.duration}
              onChange={(value) => onChange({ ...settings, duration: value })}
              min={10}
              max={3600}
              step={10}
              unit="s"
              size="sm"
            />
            <label className="flex items-center gap-2 ml-4 text-sm text-gray-400">
              <input
                type="checkbox"
                checked={settings.duration === 0}
                onChange={(e) => onChange({ ...settings, duration: e.target.checked ? 0 : 60 })}
                className="w-5 h-5"
              />
              Run until complete
            </label>
          </div>
        </div>
      </section>

      {/* Pass/Fail Thresholds */}
      <section className="bg-gray-800 rounded-lg border border-gray-700 p-4">
        <h3 className="font-bold mb-4">PASS/FAIL THRESHOLDS</h3>

        <div className="grid grid-cols-2 gap-6">
          {/* Bulk TCP */}
          <div className="space-y-3" data-testid="bulk-tcp-thresholds">
            <h4 className="text-sm font-medium text-gray-300">Bulk TCP</h4>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[120px]">Min Throughput:</span>
              <TouchNumberInput
                value={settings.thresholds.bulkTcp.minThroughputMbps}
                onChange={(value) => updateThresholds('bulkTcp', 'minThroughputMbps', value)}
                min={0}
                max={10000}
                step={50}
                unit="Mbps"
                size="sm"
              />
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[120px]">Max Retransmit:</span>
              <TouchNumberInput
                value={settings.thresholds.bulkTcp.maxRetransmitPercent}
                onChange={(value) => updateThresholds('bulkTcp', 'maxRetransmitPercent', value)}
                min={0}
                max={100}
                step={0.1}
                unit="%"
                size="sm"
              />
            </div>
          </div>

          {/* Video */}
          <div className="space-y-3">
            <h4 className="text-sm font-medium text-gray-300">Video</h4>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Max Jitter:</span>
              <TouchNumberInput
                value={settings.thresholds.video.maxJitterMs}
                onChange={(value) => updateThresholds('video', 'maxJitterMs', value)}
                min={0}
                max={100}
                step={1}
                unit="ms"
                size="sm"
              />
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Max Loss:</span>
              <TouchNumberInput
                value={settings.thresholds.video.maxPacketLossPercent}
                onChange={(value) => updateThresholds('video', 'maxPacketLossPercent', value)}
                min={0}
                max={100}
                step={0.1}
                unit="%"
                size="sm"
              />
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Burst Loss:</span>
              <TouchNumberInput
                value={settings.thresholds.video.maxBurstLossPackets}
                onChange={(value) => updateThresholds('video', 'maxBurstLossPackets', value)}
                min={0}
                max={100}
                step={1}
                unit="pkts"
                size="sm"
              />
            </div>
          </div>

          {/* Lidar */}
          <div className="space-y-3">
            <h4 className="text-sm font-medium text-gray-300">Lidar</h4>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[130px]">Max Packet Loss:</span>
              <TouchNumberInput
                value={settings.thresholds.lidar.maxPacketLossPercent}
                onChange={(value) => updateThresholds('lidar', 'maxPacketLossPercent', value)}
                min={0}
                max={100}
                step={0.1}
                unit="%"
                size="sm"
              />
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[130px]">Max Out-of-Order:</span>
              <TouchNumberInput
                value={settings.thresholds.lidar.maxOutOfOrderPercent}
                onChange={(value) => updateThresholds('lidar', 'maxOutOfOrderPercent', value)}
                min={0}
                max={100}
                step={0.1}
                unit="%"
                size="sm"
              />
            </div>
          </div>

          {/* RS485 */}
          <div className="space-y-3">
            <h4 className="text-sm font-medium text-gray-300">RS485</h4>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Max RTT:</span>
              <TouchNumberInput
                value={settings.thresholds.rs485.maxRttMs}
                onChange={(value) => updateThresholds('rs485', 'maxRttMs', value)}
                min={0}
                max={1000}
                step={1}
                unit="ms"
                size="sm"
              />
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Max Jitter:</span>
              <TouchNumberInput
                value={settings.thresholds.rs485.maxJitterPercent}
                onChange={(value) => updateThresholds('rs485', 'maxJitterPercent', value)}
                min={0}
                max={100}
                step={1}
                unit="%"
                size="sm"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Agent Data Collection */}
      <section className="bg-gray-800 rounded-lg border border-gray-700 p-4">
        <h3 className="font-bold mb-4">AGENT DATA COLLECTION</h3>

        <div className="space-y-4">
          <label
            className="flex items-center gap-3"
            data-testid="agent-collection-toggle"
          >
            <input
              type="checkbox"
              checked={settings.agentCollection.enabled}
              onChange={(e) =>
                onChange({
                  ...settings,
                  agentCollection: { ...settings.agentCollection, enabled: e.target.checked },
                })
              }
              className="w-5 h-5"
            />
            <span>Enable agent-side metrics collection</span>
          </label>

          {settings.agentCollection.enabled && (
            <div className="pl-8 space-y-4">
              <div>
                <span className="text-sm text-gray-400">Collect:</span>
                <div className="flex flex-wrap gap-4 mt-2">
                  {AGENT_METRICS.map((m) => (
                    <label key={m.value} className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={settings.agentCollection.metrics.includes(m.value)}
                        onChange={() => toggleAgentMetric(m.value)}
                        className="w-5 h-5"
                      />
                      <span>{m.label}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
});
