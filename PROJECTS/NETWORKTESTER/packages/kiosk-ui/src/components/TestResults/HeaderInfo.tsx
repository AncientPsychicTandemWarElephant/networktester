// SOW-062: Header Info Component
// Displays test metadata with editable asset identification fields

import { useState, useCallback } from 'react';
// SOW-080 REQ-B1: Import OnScreenKeyboard for kiosk touchscreen input
import { OnScreenKeyboard } from '../common';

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

  // SOW-080 REQ-B1: On-screen keyboard state for kiosk touchscreen input
  const [showKeyboard, setShowKeyboard] = useState(false);
  const [keyboardTarget, setKeyboardTarget] = useState<'asset_id' | 'custom_device' | null>(null);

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

  // SOW-080: handleAssetIdBlur removed - replaced by keyboard handler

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

  // SOW-080: handleCustomDeviceBlur removed - replaced by keyboard handler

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

  // SOW-080 REQ-B2: Handle keyboard done - save value and close
  const handleKeyboardDone = useCallback(async (value: string) => {
    setShowKeyboard(false);

    if (keyboardTarget === 'custom_device') {
      setCustomDeviceText(value);
      if (onAssetUpdate && value.trim()) {
        setSaving(true);
        try {
          await onAssetUpdate('device_type', value.trim());
        } finally {
          setSaving(false);
        }
      }
    } else if (keyboardTarget === 'asset_id') {
      setEditingAssetId(value);
      if (onAssetUpdate && value !== assetId) {
        setSaving(true);
        try {
          await onAssetUpdate('asset_id', value);
        } finally {
          setSaving(false);
        }
      }
    }

    setKeyboardTarget(null);
  }, [keyboardTarget, onAssetUpdate, assetId]);

  // SOW-080 REQ-B2: Handle keyboard cancel - close without saving
  const handleKeyboardCancel = useCallback(() => {
    setShowKeyboard(false);
    setKeyboardTarget(null);
  }, []);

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
          {/* SOW-080 REQ-B5: Asset ID opens on-screen keyboard on tap */}
          {readOnly ? (
            <div className="text-lg font-bold">{assetId || '—'}</div>
          ) : (
            <div
              onClick={() => {
                setKeyboardTarget('asset_id');
                setShowKeyboard(true);
              }}
              className="w-full px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg
                       text-white cursor-pointer hover:bg-gray-700 min-h-[42px] flex items-center"
              data-testid="asset-id-input"
            >
              {editingAssetId || (
                <span className="text-gray-500">Tap to enter Asset ID...</span>
              )}
            </div>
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
              {/* SOW-080 REQ-B3: Custom device input opens on-screen keyboard on tap */}
              {showCustomInput && (
                <div
                  onClick={() => {
                    setKeyboardTarget('custom_device');
                    setShowKeyboard(true);
                  }}
                  className="flex-1 px-3 py-2 bg-gray-800 border border-gray-600 rounded-lg
                           text-white cursor-pointer hover:bg-gray-700 min-h-[42px] flex items-center"
                  data-testid="custom-device-input"
                >
                  {customDeviceText || (
                    <span className="text-gray-500">Tap to enter custom type...</span>
                  )}
                </div>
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

      {/* SOW-080 REQ-B4: On-Screen Keyboard Overlay */}
      {showKeyboard && (
        <OnScreenKeyboard
          initialValue={
            keyboardTarget === 'custom_device' ? customDeviceText :
            keyboardTarget === 'asset_id' ? editingAssetId :
            ''
          }
          placeholder={
            keyboardTarget === 'custom_device' ? 'Enter custom device type...' :
            keyboardTarget === 'asset_id' ? 'Enter Asset ID...' :
            ''
          }
          maxLength={64}
          onDone={handleKeyboardDone}
          onCancel={handleKeyboardCancel}
        />
      )}
    </div>
  );
}

export type { HeaderInfoProps, DeviceType };
export { DEVICE_TYPES };
