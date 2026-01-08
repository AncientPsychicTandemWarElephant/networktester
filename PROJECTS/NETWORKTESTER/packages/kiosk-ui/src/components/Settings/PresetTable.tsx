import type { LoadTestPreset, InterferencePreset } from './types';

export interface LoadPresetTableProps {
  presets: LoadTestPreset[];
  onEdit?: (preset: LoadTestPreset) => void;
  onDelete?: (presetId: string) => void;
}

export interface InterferencePresetTableProps {
  presets: InterferencePreset[];
  onEdit?: (preset: InterferencePreset) => void;
  onDelete?: (presetId: string) => void;
}

export function LoadPresetTable({ presets, onEdit, onDelete }: LoadPresetTableProps) {
  return (
    <div className="space-y-2" data-testid="load-preset-table">
      <h4 className="font-bold">LOAD TEST PRESETS</h4>
      <div className="overflow-x-auto">
        <table className="w-full text-left" role="grid" aria-label="Load test presets">
          <thead>
            <tr className="border-b border-gray-700">
              <th className="py-3 px-2">Name</th>
              <th className="py-3 px-2">Type</th>
              <th className="py-3 px-2">Duration</th>
              <th className="py-3 px-2">Bandwidth</th>
              <th className="py-3 px-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {presets.map((preset) => (
              <tr
                key={preset.id}
                className="border-b border-gray-700/50 min-h-[56px]"
                data-testid={`load-preset-${preset.id}`}
              >
                <td className="py-3 px-2 font-medium">{preset.name}</td>
                <td className="py-3 px-2 uppercase">{preset.type}</td>
                <td className="py-3 px-2">
                  {preset.durationSeconds < 60
                    ? `${preset.durationSeconds}s`
                    : `${Math.floor(preset.durationSeconds / 60)}min`}
                </td>
                <td className="py-3 px-2">{preset.bandwidth}</td>
                <td className="py-3 px-2">
                  {preset.builtIn ? (
                    <span className="text-gray-500">Built-in</span>
                  ) : (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => onEdit?.(preset)}
                        className="min-w-[60px] min-h-[44px] px-3 py-2 rounded bg-blue-600 hover:bg-blue-700 font-medium focus-ring"
                        aria-label={`Edit ${preset.name}`}
                        data-testid={`edit-load-preset-${preset.id}`}
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => onDelete?.(preset.id)}
                        className="min-w-[60px] min-h-[44px] px-3 py-2 rounded bg-red-600 hover:bg-red-700 font-medium focus-ring"
                        aria-label={`Delete ${preset.name}`}
                        data-testid={`delete-load-preset-${preset.id}`}
                      >
                        Delete
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function InterferencePresetTable({ presets, onEdit, onDelete }: InterferencePresetTableProps) {
  return (
    <div className="space-y-2" data-testid="interference-preset-table">
      <h4 className="font-bold">INTERFERENCE TEST PRESETS</h4>
      <div className="overflow-x-auto">
        <table className="w-full text-left" role="grid" aria-label="Interference test presets">
          <thead>
            <tr className="border-b border-gray-700">
              <th className="py-3 px-2">Name</th>
              <th className="py-3 px-2">Auto-Ramp</th>
              <th className="py-3 px-2">Steps</th>
              <th className="py-3 px-2">Interval</th>
              <th className="py-3 px-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {presets.map((preset) => (
              <tr
                key={preset.id}
                className="border-b border-gray-700/50 min-h-[56px]"
                data-testid={`interference-preset-${preset.id}`}
              >
                <td className="py-3 px-2 font-medium">{preset.name}</td>
                <td className="py-3 px-2">{preset.autoRamp ? 'Yes' : 'No'}</td>
                <td className="py-3 px-2">{preset.stepPercent}%</td>
                <td className="py-3 px-2">{preset.intervalSeconds}s</td>
                <td className="py-3 px-2">
                  {preset.builtIn ? (
                    <span className="text-gray-500">Built-in</span>
                  ) : (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => onEdit?.(preset)}
                        className="min-w-[60px] min-h-[44px] px-3 py-2 rounded bg-blue-600 hover:bg-blue-700 font-medium focus-ring"
                        aria-label={`Edit ${preset.name}`}
                        data-testid={`edit-interference-preset-${preset.id}`}
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => onDelete?.(preset.id)}
                        className="min-w-[60px] min-h-[44px] px-3 py-2 rounded bg-red-600 hover:bg-red-700 font-medium focus-ring"
                        aria-label={`Delete ${preset.name}`}
                        data-testid={`delete-interference-preset-${preset.id}`}
                      >
                        Delete
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
