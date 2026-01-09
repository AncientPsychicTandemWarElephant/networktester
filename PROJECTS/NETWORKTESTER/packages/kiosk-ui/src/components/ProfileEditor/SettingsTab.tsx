// SOW-023: Profile Editor Settings Tab

import { memo } from 'react';
import type { ProfileSettings, AgentMetric } from '../../types/profiles';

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
            <label className="text-sm text-gray-400">Duration:</label>
            <input
              type="number"
              value={settings.duration}
              onChange={(e) => onChange({ ...settings, duration: Number(e.target.value) })}
              className="w-[100px] bg-gray-700 border border-gray-600 rounded px-3 py-2 focus-ring"
              data-testid="duration-input"
              min={0}
            />
            <span className="text-gray-400">seconds</span>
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
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-gray-300">Bulk TCP</h4>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[120px]">Min Throughput:</span>
              <input
                type="number"
                value={settings.thresholds.bulkTcp.minThroughputMbps}
                onChange={(e) => updateThresholds('bulkTcp', 'minThroughputMbps', Number(e.target.value))}
                className="w-[80px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-bulkTcp-minThroughputMbps"
              />
              <span className="text-sm text-gray-400">Mbps</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[120px]">Max Retransmit:</span>
              <input
                type="number"
                value={settings.thresholds.bulkTcp.maxRetransmitPercent}
                onChange={(e) => updateThresholds('bulkTcp', 'maxRetransmitPercent', Number(e.target.value))}
                className="w-[80px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-bulkTcp-maxRetransmitPercent"
                step="0.01"
              />
              <span className="text-sm text-gray-400">%</span>
            </div>
          </div>

          {/* Video */}
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-gray-300">Video</h4>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Max Jitter:</span>
              <input
                type="number"
                value={settings.thresholds.video.maxJitterMs}
                onChange={(e) => updateThresholds('video', 'maxJitterMs', Number(e.target.value))}
                className="w-[60px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-video-maxJitterMs"
              />
              <span className="text-sm text-gray-400">ms</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Max Loss:</span>
              <input
                type="number"
                value={settings.thresholds.video.maxPacketLossPercent}
                onChange={(e) => updateThresholds('video', 'maxPacketLossPercent', Number(e.target.value))}
                className="w-[60px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-video-maxPacketLossPercent"
                step="0.01"
              />
              <span className="text-sm text-gray-400">%</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Burst Loss:</span>
              <input
                type="number"
                value={settings.thresholds.video.maxBurstLossPackets}
                onChange={(e) => updateThresholds('video', 'maxBurstLossPackets', Number(e.target.value))}
                className="w-[60px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-video-maxBurstLossPackets"
              />
              <span className="text-sm text-gray-400">pkt</span>
            </div>
          </div>

          {/* Lidar */}
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-gray-300">Lidar</h4>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[130px]">Max Packet Loss:</span>
              <input
                type="number"
                value={settings.thresholds.lidar.maxPacketLossPercent}
                onChange={(e) => updateThresholds('lidar', 'maxPacketLossPercent', Number(e.target.value))}
                className="w-[60px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-lidar-maxPacketLossPercent"
                step="0.01"
              />
              <span className="text-sm text-gray-400">%</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[130px]">Max Out-of-Order:</span>
              <input
                type="number"
                value={settings.thresholds.lidar.maxOutOfOrderPercent}
                onChange={(e) => updateThresholds('lidar', 'maxOutOfOrderPercent', Number(e.target.value))}
                className="w-[60px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-lidar-maxOutOfOrderPercent"
                step="0.01"
              />
              <span className="text-sm text-gray-400">%</span>
            </div>
          </div>

          {/* RS485 */}
          <div className="space-y-2">
            <h4 className="text-sm font-medium text-gray-300">RS485</h4>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Max RTT:</span>
              <input
                type="number"
                value={settings.thresholds.rs485.maxRttMs}
                onChange={(e) => updateThresholds('rs485', 'maxRttMs', Number(e.target.value))}
                className="w-[60px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-rs485-maxRttMs"
              />
              <span className="text-sm text-gray-400">ms</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-sm text-gray-400 w-[100px]">Max Jitter:</span>
              <input
                type="number"
                value={settings.thresholds.rs485.maxJitterPercent}
                onChange={(e) => updateThresholds('rs485', 'maxJitterPercent', Number(e.target.value))}
                className="w-[60px] bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                data-testid="threshold-rs485-maxJitterPercent"
              />
              <span className="text-sm text-gray-400">%</span>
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
