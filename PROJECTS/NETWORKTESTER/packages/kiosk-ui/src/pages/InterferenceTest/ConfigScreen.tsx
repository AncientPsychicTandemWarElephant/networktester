// SOW-090: Updated with TouchNumberInput for touchscreen accessibility
import { useState } from 'react';
import type { InterferenceTestConfig } from '../../components/InterferenceTest';
import { PageLayout } from '../../components/layout/PageLayout';
import { TouchNumberInput } from '../../components/common';

export interface ConfigScreenProps {
  config: InterferenceTestConfig;
  onSave: (config: InterferenceTestConfig) => void;
  onCancel: () => void;
}

export function ConfigScreen({ config, onSave, onCancel }: ConfigScreenProps) {
  const [draft, setDraft] = useState<InterferenceTestConfig>(config);
  const [customInput, setCustomInput] = useState('');

  const updateDraft = (updates: Partial<InterferenceTestConfig>) => {
    setDraft((prev) => ({ ...prev, ...updates }));
  };

  const updateAutoRamp = (updates: Partial<InterferenceTestConfig['autoRamp']>) => {
    setDraft((prev) => ({
      ...prev,
      autoRamp: { ...prev.autoRamp, ...updates },
    }));
  };

  const addCustomFeedback = () => {
    if (customInput.trim() && !draft.customFeedbackOptions.includes(customInput.trim())) {
      updateDraft({
        customFeedbackOptions: [...draft.customFeedbackOptions, customInput.trim()],
      });
      setCustomInput('');
    }
  };

  const removeCustomFeedback = (label: string) => {
    updateDraft({
      customFeedbackOptions: draft.customFeedbackOptions.filter((o) => o !== label),
    });
  };

  return (
    <PageLayout title="Interference Test - Configure">
      <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-center">
        <h1 className="text-xl font-bold">INTERFERENCE TEST - CONFIGURE</h1>
      </header>

      <main className="flex-1 min-h-0 p-4 overflow-auto touch-scroll">
        <div className="grid grid-cols-2 gap-4">
          {/* Link Speed */}
          <div className="bg-card border border-card-border rounded-lg p-4">
            <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">LINK SPEED</h3>
            <p className="text-base text-gray-400 mb-3">
              Baseline link speed for percentage calculations:
            </p>
            <TouchNumberInput
              value={draft.linkSpeedMbps}
              onChange={(value) => updateDraft({ linkSpeedMbps: value })}
              min={1}
              max={10000}
              step={100}
              unit="Mbps"
              size="md"
            />
          </div>

          {/* Traffic Type */}
          <div className="bg-card border border-card-border rounded-lg p-4">
            <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">TRAFFIC TYPE</h3>
            <div className="space-y-2">
              {(['udp', 'tcp'] as const).map((type) => (
                <label
                  key={type}
                  className="flex items-center gap-3 p-2 rounded cursor-pointer min-h-[44px] hover:bg-white/5"
                >
                  <input
                    type="radio"
                    name="trafficType"
                    value={type}
                    checked={draft.trafficType === type}
                    onChange={() => updateDraft({ trafficType: type })}
                    className="w-5 h-5 accent-blue-500"
                  />
                  <span>
                    {type.toUpperCase()} {type === 'udp' && '(recommended)'}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* Auto Ramp Settings */}
          <div className="bg-card border border-card-border rounded-lg p-4">
            <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">AUTO RAMP SETTINGS</h3>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <span className="text-base text-gray-400 block mb-1">Start at:</span>
                <TouchNumberInput
                  value={draft.autoRamp.startPercent}
                  onChange={(value) => updateAutoRamp({ startPercent: value })}
                  min={0}
                  max={100}
                  step={5}
                  unit="%"
                  size="sm"
                />
              </div>
              <div>
                <span className="text-base text-gray-400 block mb-1">End at:</span>
                <TouchNumberInput
                  value={draft.autoRamp.endPercent}
                  onChange={(value) => updateAutoRamp({ endPercent: value })}
                  min={0}
                  max={100}
                  step={5}
                  unit="%"
                  size="sm"
                />
              </div>
              <div>
                <span className="text-base text-gray-400 block mb-1">Step size:</span>
                <TouchNumberInput
                  value={draft.autoRamp.stepPercent}
                  onChange={(value) => updateAutoRamp({ stepPercent: value })}
                  min={1}
                  max={50}
                  step={1}
                  unit="%"
                  size="sm"
                />
              </div>
              <div>
                <span className="text-base text-gray-400 block mb-1">Interval:</span>
                <TouchNumberInput
                  value={draft.autoRamp.intervalSeconds}
                  onChange={(value) => updateAutoRamp({ intervalSeconds: value })}
                  min={1}
                  max={60}
                  step={1}
                  unit="s"
                  size="sm"
                />
              </div>
            </div>
          </div>

          {/* Safety Settings */}
          <div className="bg-card border border-card-border rounded-lg p-4">
            <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">SAFETY SETTINGS</h3>
            <div className="space-y-2">
              <label className="flex items-center gap-3 p-2 rounded cursor-pointer min-h-[44px] hover:bg-white/5">
                <input
                  type="checkbox"
                  checked={draft.stopOnCritical}
                  onChange={(e) => updateDraft({ stopOnCritical: e.target.checked })}
                  className="w-5 h-5 accent-blue-500"
                  data-testid="stop-on-critical-checkbox"
                />
                <span>Stop on critical feedback</span>
              </label>
              <label className="flex items-center gap-3 p-2 rounded cursor-pointer min-h-[44px] hover:bg-white/5">
                <input
                  type="checkbox"
                  checked={draft.confirmBeforeStart}
                  onChange={(e) => updateDraft({ confirmBeforeStart: e.target.checked })}
                  className="w-5 h-5 accent-blue-500"
                  data-testid="confirm-before-start-checkbox"
                />
                <span>Confirm before starting</span>
              </label>
              <label className="flex items-center gap-3 p-2 rounded cursor-pointer min-h-[44px] hover:bg-white/5">
                <input
                  type="checkbox"
                  checked={draft.autoRamp.pauseForFeedback}
                  onChange={(e) => updateAutoRamp({ pauseForFeedback: e.target.checked })}
                  className="w-5 h-5 accent-blue-500"
                  data-testid="pause-for-feedback-checkbox"
                />
                <span>Pause for feedback at each step</span>
              </label>
            </div>
          </div>

          {/* Custom Feedback Buttons */}
          <div className="col-span-2 bg-card border border-card-border rounded-lg p-4">
            <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">
              CUSTOM FEEDBACK BUTTONS (optional)
            </h3>
            <div className="flex gap-2 mb-3">
              <input
                type="text"
                value={customInput}
                onChange={(e) => setCustomInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && addCustomFeedback()}
                placeholder="Add custom feedback option..."
                className="flex-1 min-h-[44px] px-4 bg-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                aria-label="Custom feedback text"
                data-testid="custom-feedback-input"
              />
              <button
                type="button"
                onClick={addCustomFeedback}
                className="min-h-[44px] px-6 bg-blue-600 hover:bg-blue-700 rounded-lg font-bold focus-ring"
                aria-label="Add custom feedback option"
                data-testid="add-custom-button"
              >
                + ADD
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              <span className="text-gray-400">Built-in:</span>
              <span className="px-2 py-1 bg-green-600 rounded text-base">ALL GOOD</span>
              <span className="px-2 py-1 bg-yellow-600 rounded text-base">VIDEO CHOPPY</span>
              <span className="px-2 py-1 bg-yellow-600 rounded text-base">CONTROL LAG</span>
              <span className="px-2 py-1 bg-red-600 rounded text-base">LOST CONNECTION</span>
              {draft.customFeedbackOptions.map((label) => (
                <span key={label} className="px-2 py-1 bg-purple-600 rounded text-base flex items-center gap-1">
                  {label}
                  <button
                    type="button"
                    onClick={() => removeCustomFeedback(label)}
                    className="hover:text-red-300"
                    aria-label={`Remove ${label}`}
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          </div>
        </div>
      </main>

      <footer className="h-[120px] border-t border-card-border px-6 flex items-center justify-center gap-4">
        <button
          type="button"
          onClick={() => onSave(draft)}
          className="w-[240px] h-[85px] rounded-xl font-bold text-lg bg-green-600 hover:bg-green-700 focus-ring btn-press"
          aria-label="Save configuration"
          data-testid="save-button"
        >
          SAVE
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="w-[180px] h-[85px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
          aria-label="Cancel configuration"
          data-testid="cancel-button"
        >
          CANCEL
        </button>
      </footer>
    </PageLayout>
  );
}
