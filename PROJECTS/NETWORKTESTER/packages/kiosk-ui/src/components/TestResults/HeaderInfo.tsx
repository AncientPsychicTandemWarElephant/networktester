// SOW-062: Header Info Component
// Displays test metadata with editable asset identification fields

import { useState, useCallback } from 'react';

// SOW-062: Valid device types enum
const DEVICE_TYPES = [
  'BRIX Module (4-port)',
  'BRIX Module (8-port)',
  'Fiber Tether',
  'Network Switch',
  'Custom',
] as const;

type DeviceType = (typeof DEVICE_TYPES)[number];

interface HeaderInfoProps {
  testType: 'load' | 'interference';
  startedAt: string;
  completedAt?: string;
  duration: number;
  assetId?: string;
  deviceType?: DeviceType | string;
  notes?: string;
  onAssetUpdate?: (field: 'asset_id' | 'device_type' | 'notes', value: string) => Promise<void>;
  readOnly?: boolean;
}

export function HeaderInfo({
  testType,
  startedAt,
  completedAt,
  duration,
  assetId = '',
  deviceType = '',
  notes = '',
  onAssetUpdate,
  readOnly = false,
}: HeaderInfoProps) {
  const [editingAssetId, setEditingAssetId] = useState(assetId);
  const [editingNotes, setEditingNotes] = useState(notes);
  const [saving, setSaving] = useState(false);
  // Track if "Custom" is selected and the custom text
  const isCustomType = deviceType === 'Custom' || (deviceType && !DEVICE_TYPES.includes(deviceType as DeviceType));
  const [customDeviceText, setCustomDeviceText] = useState(isCustomType && deviceType !== 'Custom' ? deviceType : '');
  const [showCustomInput, setShowCustomInput] = useState(isCustomType);

  const formatDate = (isoString: string) => {
    try {
      return new Date(isoString).toLocaleString();
    } catch {
      return isoString;
    }
  };

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    if (mins === 0) return `${secs}s`;
    return `${mins}m ${secs}s`;
  };

  const handleAssetIdBlur = useCallback(async () => {
    if (onAssetUpdate && editingAssetId !== assetId) {
      setSaving(true);
      try {
        await onAssetUpdate('asset_id', editingAssetId);
      } finally {
        setSaving(false);
      }
    }
  }, [onAssetUpdate, editingAssetId, assetId]);

  const handleDeviceTypeChange = useCallback(async (value: string) => {
    if (value === 'Custom') {
      setShowCustomInput(true);
      // Don't save yet - wait for custom text
    } else {
      setShowCustomInput(false);
      setCustomDeviceText('');
      if (onAssetUpdate) {
        setSaving(true);
        try {
          await onAssetUpdate('device_type', value);
        } finally {
          setSaving(false);
        }
      }
    }
  }, [onAssetUpdate]);

  const handleCustomDeviceBlur = useCallback(async () => {
    if (onAssetUpdate && customDeviceText.trim()) {
      setSaving(true);
      try {
        await onAssetUpdate('device_type', customDeviceText.trim());
      } finally {
        setSaving(false);
      }
    }
  }, [onAssetUpdate, customDeviceText]);

  const handleNotesBlur = useCallback(async () => {
    if (onAssetUpdate && editingNotes !== notes) {
      setSaving(true);
      try {
        await onAssetUpdate('notes', editingNotes);
      } finally {
        setSaving(false);
      }
    }
  }, [onAssetUpdate, editingNotes, notes]);

  return (
    <div className="bg-card border border-card-border rounded-lg p-4 space-y-4" data-testid="header-info">
      {/* Test Info Row */}
      <div className="flex flex-wrap gap-6 text-sm">
        <div>
          <span className="text-gray-400">Test Type:</span>{' '}
          <span className="font-bold capitalize">{testType}</span>
        </div>
        <div>
          <span className="text-gray-400">Started:</span>{' '}
          <span className="font-medium">{formatDate(startedAt)}</span>
        </div>
        {completedAt && (
          <div>
            <span className="text-gray-400">Completed:</span>{' '}
            <span className="font-medium">{formatDate(completedAt)}</span>
          </div>
        )}
        <div>
          <span className="text-gray-400">Duration:</span>{' '}
          <span className="font-bold">{formatDuration(duration)}</span>
        </div>
      </div>

      {/* Asset Identification Row */}
      <div className="flex flex-wrap gap-4 items-start">
        {/* Asset ID */}
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs text-gray-400 mb-1">Asset ID</label>
          {/* SOW-077 REQ-3: On-screen keyboard support with enterKeyHint */}
          {readOnly ? (
            <div className="text-lg font-bold">{assetId || '—'}</div>
          ) : (
            <input
              type="text"
              inputMode="text"
              enterKeyHint="done"
              value={editingAssetId}
              onChange={(e) => setEditingAssetId(e.target.value.slice(0, 64))}
              onBlur={handleAssetIdBlur}
              placeholder="Enter Asset ID..."
              className="w-full px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg
                       text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              maxLength={64}
              disabled={saving}
              data-testid="asset-id-input"
            />
          )}
        </div>

        {/* Device Type */}
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs text-gray-400 mb-1">Device Type</label>
          {readOnly ? (
            <div className="text-lg font-bold">{deviceType || '—'}</div>
          ) : (
            <div className="flex gap-2">
              <select
                value={showCustomInput ? 'Custom' : (DEVICE_TYPES.includes(deviceType as DeviceType) ? deviceType : '')}
                onChange={(e) => handleDeviceTypeChange(e.target.value)}
                className="flex-1 px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg
                         text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                disabled={saving}
                data-testid="device-type-select"
              >
                <option value="">Select device type...</option>
                {DEVICE_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {type}
                  </option>
                ))}
              </select>
              {/* SOW-077 REQ-3 & REQ-11: On-screen keyboard + proper onBlur persistence */}
              {showCustomInput && (
                <input
                  type="text"
                  inputMode="text"
                  enterKeyHint="done"
                  value={customDeviceText}
                  onChange={(e) => setCustomDeviceText(e.target.value.slice(0, 64))}
                  onBlur={handleCustomDeviceBlur}
                  placeholder="Enter custom type..."
                  className="flex-1 px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg
                           text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  maxLength={64}
                  disabled={saving}
                  data-testid="custom-device-input"
                />
              )}
            </div>
          )}
        </div>
      </div>

      {/* Notes */}
      <div>
        <label className="block text-xs text-gray-400 mb-1">Notes</label>
        {/* SOW-077 REQ-3: On-screen keyboard support with enterKeyHint */}
        {readOnly ? (
          <div className="text-sm whitespace-pre-wrap">{notes || '—'}</div>
        ) : (
          <textarea
            inputMode="text"
            enterKeyHint="done"
            value={editingNotes}
            onChange={(e) => setEditingNotes(e.target.value.slice(0, 2000))}
            onBlur={handleNotesBlur}
            placeholder="Add notes..."
            rows={2}
            className="w-full px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg
                     text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
            maxLength={2000}
            disabled={saving}
            data-testid="notes-input"
          />
        )}
      </div>

      {saving && (
        <div className="text-xs text-blue-400">Saving...</div>
      )}
    </div>
  );
}

export type { HeaderInfoProps, DeviceType };
export { DEVICE_TYPES };
