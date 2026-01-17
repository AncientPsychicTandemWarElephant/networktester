// SOW-075: System Selector - Dropdown for selecting system under test
// SOW-104 Bug 5: Added custom system input fields
// SOW-105: Now accepts systems via props from deployment config

import { useState, useCallback } from 'react';
import type { SystemUnderTest } from './types';
import { FALLBACK_SYSTEMS } from '../../constants/fallbacks';

export interface SystemSelectorProps {
  value: SystemUnderTest | null;
  onChange: (system: SystemUnderTest | null) => void;
  disabled?: boolean;
  /** Systems to display. Defaults to FALLBACK_SYSTEMS if not provided. */
  systems?: SystemUnderTest[];
}

// Protocol options for custom system
const PROTOCOL_OPTIONS = ['RTSP 554', 'TCP', 'UDP', 'HTTP 80'];

export function SystemSelector({ value, onChange, disabled = false, systems = FALLBACK_SYSTEMS }: SystemSelectorProps) {
  // SOW-104 REQ-5.3: Persist custom values when switching away and back
  const [customLabel, setCustomLabel] = useState('');
  const [customIp, setCustomIp] = useState('');
  const [customProtocol, setCustomProtocol] = useState('TCP');

  const handleChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const selectedId = e.target.value;
    if (!selectedId) {
      onChange(null);
      return;
    }
    const system = systems.find(s => s.id === selectedId);
    if (system) {
      // If switching to custom, restore saved custom values if available
      if (system.id === 'custom' && customLabel && customIp) {
        onChange({
          id: 'custom',
          label: customLabel,
          ip: customIp,
          protocol: customProtocol,
        });
      } else {
        onChange(system);
      }
    }
  };

  // SOW-104 REQ-5.2: Update parent on blur to avoid infinite loop
  const handleCustomBlur = useCallback(() => {
    if (value?.id === 'custom' && customLabel && customIp) {
      onChange({
        id: 'custom',
        label: customLabel,
        ip: customIp,
        protocol: customProtocol,
      });
    }
  }, [value?.id, customLabel, customIp, customProtocol, onChange]);

  // Handle protocol change - update parent immediately (select doesn't need blur)
  const handleProtocolChange = useCallback((e: React.ChangeEvent<HTMLSelectElement>) => {
    const newProtocol = e.target.value;
    setCustomProtocol(newProtocol);
    if (value?.id === 'custom' && customLabel && customIp) {
      onChange({
        id: 'custom',
        label: customLabel,
        ip: customIp,
        protocol: newProtocol,
      });
    }
  }, [value?.id, customLabel, customIp, onChange]);

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="system-selector"
    >
      <h3 className="text-sm text-gray-400 font-semibold mb-3">SYSTEM UNDER TEST</h3>

      <select
        value={value?.id || ''}
        onChange={handleChange}
        disabled={disabled}
        className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white focus:ring-2 focus:ring-blue-500"
        data-testid="system-dropdown"
      >
        <option value="">Select system...</option>
        {systems.map((system) => (
          <option key={system.id} value={system.id}>
            {system.label}
          </option>
        ))}
      </select>

      {/* SOW-104 REQ-5.1: Custom input fields when "Custom..." is selected */}
      {value?.id === 'custom' && (
        <div className="mt-3 space-y-2" data-testid="custom-system-fields">
          <input
            type="text"
            placeholder="System name (e.g., My Device)"
            value={customLabel}
            onChange={(e) => setCustomLabel(e.target.value)}
            onBlur={handleCustomBlur}
            disabled={disabled}
            className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white placeholder-gray-500 focus:ring-2 focus:ring-blue-500"
            data-testid="custom-label-input"
          />
          <input
            type="text"
            placeholder="IP address (e.g., 10.42.0.100)"
            value={customIp}
            onChange={(e) => setCustomIp(e.target.value)}
            onBlur={handleCustomBlur}
            disabled={disabled}
            className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white placeholder-gray-500 focus:ring-2 focus:ring-blue-500 font-mono"
            data-testid="custom-ip-input"
          />
          <select
            value={customProtocol}
            onChange={handleProtocolChange}
            disabled={disabled}
            className="w-full bg-gray-800 border border-gray-700 rounded px-3 py-2 text-white focus:ring-2 focus:ring-blue-500"
            data-testid="custom-protocol-select"
          >
            {PROTOCOL_OPTIONS.map((protocol) => (
              <option key={protocol} value={protocol}>
                {protocol}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Show IP/Protocol details for non-custom selections */}
      {value && value.ip && value.id !== 'custom' && (
        <div className="mt-3 space-y-1 text-sm">
          <div className="flex justify-between">
            <span className="text-gray-400">IP:</span>
            <span className="font-mono text-gray-200">{value.ip}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">Protocol:</span>
            <span className="text-gray-200">{value.protocol}</span>
          </div>
        </div>
      )}

      {/* Show summary for custom when filled in */}
      {value?.id === 'custom' && customLabel && customIp && (
        <div className="mt-3 space-y-1 text-sm border-t border-gray-700 pt-2">
          <div className="flex justify-between">
            <span className="text-gray-400">Name:</span>
            <span className="text-gray-200">{customLabel}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">IP:</span>
            <span className="font-mono text-gray-200">{customIp}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">Protocol:</span>
            <span className="text-gray-200">{customProtocol}</span>
          </div>
        </div>
      )}
    </div>
  );
}
