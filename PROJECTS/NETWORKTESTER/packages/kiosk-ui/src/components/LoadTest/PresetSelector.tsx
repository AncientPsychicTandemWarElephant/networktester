// SOW-027: Preset Selector for Load Test built-in presets

import { BUILT_IN_PRESETS, type LoadTestPreset } from './types';

export interface PresetSelectorProps {
  onSelectPreset: (preset: LoadTestPreset) => void;
  disabled?: boolean;
}

export function PresetSelector({ onSelectPreset, disabled = false }: PresetSelectorProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="preset-selector"
    >
      <h3 className="font-bold mb-3 text-sm text-gray-400">QUICK START PRESETS</h3>
      <div className="grid grid-cols-5 gap-2">
        {BUILT_IN_PRESETS.map((preset) => (
          <button
            key={preset.id}
            type="button"
            onClick={() => onSelectPreset(preset)}
            disabled={disabled}
            className={`
              h-[80px] px-2 rounded-lg border-2 border-gray-600
              bg-gray-800 hover:bg-gray-700 hover:border-blue-500
              transition-all focus-ring btn-press
              flex flex-col items-center justify-center gap-1
              ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
            `}
            aria-label={`Load ${preset.name} preset: ${preset.description}`}
            data-testid={`preset-${preset.id}`}
          >
            <span className="text-2xl">{preset.icon}</span>
            <span className="text-xs font-bold text-center leading-tight">{preset.name}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
