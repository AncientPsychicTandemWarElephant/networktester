import type { SettingsConfig } from '../../components/Settings';
import { SliderInput } from '../../components/Settings';

export interface ThresholdsSectionProps {
  settings: SettingsConfig;
  onUpdate: (updates: Partial<SettingsConfig>) => void;
}

export function ThresholdsSection({ settings, onUpdate }: ThresholdsSectionProps) {
  const updateThreshold = (key: keyof SettingsConfig['thresholds'], value: number) => {
    onUpdate({
      thresholds: { ...settings.thresholds, [key]: value },
    });
  };

  return (
    <div className="space-y-6" data-testid="thresholds-section">
      <h3 className="text-lg font-bold border-b border-gray-700 pb-2">TEST THRESHOLDS</h3>
      <p className="text-gray-400">
        These thresholds determine pass/fail for Production Tests.
      </p>

      <SliderInput
        label="Throughput (minimum)"
        value={settings.thresholds.throughputMinMbps}
        onChange={(v) => updateThreshold('throughputMinMbps', v)}
        min={100}
        max={1000}
        step={50}
        unit="Mbps"
      />

      <SliderInput
        label="Latency (maximum)"
        value={settings.thresholds.latencyMaxMs}
        onChange={(v) => updateThreshold('latencyMaxMs', v)}
        min={1}
        max={50}
        step={1}
        unit="ms"
      />

      <SliderInput
        label="Packet Loss (maximum)"
        value={settings.thresholds.packetLossMaxPercent}
        onChange={(v) => updateThreshold('packetLossMaxPercent', v)}
        min={0}
        max={1}
        step={0.01}
        unit="%"
      />

      <SliderInput
        label="Jitter (maximum)"
        value={settings.thresholds.jitterMaxMs}
        onChange={(v) => updateThreshold('jitterMaxMs', v)}
        min={0.5}
        max={10}
        step={0.5}
        unit="ms"
      />
    </div>
  );
}
