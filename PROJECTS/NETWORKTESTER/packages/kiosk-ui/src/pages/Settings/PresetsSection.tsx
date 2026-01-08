import type { LoadTestPreset, InterferencePreset } from '../../components/Settings';
import { LoadPresetTable, InterferencePresetTable } from '../../components/Settings';

export interface PresetsSectionProps {
  loadPresets: LoadTestPreset[];
  interferencePresets: InterferencePreset[];
  onDeleteLoadPreset: (presetId: string) => void;
  onDeleteInterferencePreset: (presetId: string) => void;
}

export function PresetsSection({
  loadPresets,
  interferencePresets,
  onDeleteLoadPreset,
  onDeleteInterferencePreset,
}: PresetsSectionProps) {
  return (
    <div className="space-y-6" data-testid="presets-section">
      <h3 className="text-lg font-bold border-b border-gray-700 pb-2">PRESETS</h3>

      <LoadPresetTable presets={loadPresets} onDelete={onDeleteLoadPreset} />

      <div className="flex gap-2">
        <button
          type="button"
          className="min-h-[60px] px-6 rounded-lg bg-blue-600 hover:bg-blue-700 font-bold focus-ring"
          aria-label="Create load test preset"
          data-testid="create-load-preset-button"
        >
          CREATE PRESET
        </button>
        <button
          type="button"
          className="min-h-[60px] px-6 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold focus-ring"
          aria-label="Import or export presets"
          data-testid="import-export-button"
        >
          IMPORT / EXPORT
        </button>
      </div>

      <div className="border-t border-gray-700 pt-4">
        <InterferencePresetTable presets={interferencePresets} onDelete={onDeleteInterferencePreset} />
      </div>
    </div>
  );
}
