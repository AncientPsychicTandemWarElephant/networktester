/**
 * SOW-109: Export Dialog Component
 *
 * Dialog for exporting test results and profiles to USB.
 */

import { useState, useEffect, useCallback } from 'react';
import { useUSBStatus } from '../../hooks/useUSBStatus';
import { api } from '../../api/kiosk-backend';

export interface ExportDialogProps {
  isOpen: boolean;
  onClose: () => void;
}

type ExportState = 'idle' | 'exporting' | 'completed' | 'failed';

export function ExportDialog({ isOpen, onClose }: ExportDialogProps) {
  const { primaryDevice, hasWritableDevice, getStatusMessage } = useUSBStatus();
  const [exportType, setExportType] = useState<'test_results' | 'profiles' | 'full_backup'>('test_results');
  const [formats, setFormats] = useState<string[]>(['json']);
  const [exportState, setExportState] = useState<ExportState>('idle');
  const [progress, setProgress] = useState({ percent: 0, currentFile: '' });
  const [error, setError] = useState<string | null>(null);

  // Reset state when dialog opens
  useEffect(() => {
    if (isOpen) {
      setExportState('idle');
      setProgress({ percent: 0, currentFile: '' });
      setError(null);
    }
  }, [isOpen]);

  const toggleFormat = useCallback((fmt: string) => {
    setFormats((prev) => {
      if (prev.includes(fmt)) {
        return prev.filter((f) => f !== fmt);
      }
      return [...prev, fmt];
    });
  }, []);

  const startExport = useCallback(async () => {
    setExportState('exporting');
    setError(null);

    try {
      await api.post('/export/start', {
        export_type: exportType,
        formats,
      });

      // Poll for progress
      const pollInterval = setInterval(async () => {
        try {
          const res = await api.get('/export/progress');
          const p = res.data;

          setProgress({ percent: p.percent_complete, currentFile: p.current_file });

          if (p.state === 'completed') {
            clearInterval(pollInterval);
            setExportState('completed');
          } else if (p.state === 'failed') {
            clearInterval(pollInterval);
            setExportState('failed');
            setError(p.error_message || 'Export failed');
          }
        } catch {
          // Ignore polling errors
        }
      }, 500);

      // Safety timeout
      setTimeout(() => {
        clearInterval(pollInterval);
        if (exportState === 'exporting') {
          setExportState('failed');
          setError('Export timed out');
        }
      }, 300000); // 5 minute timeout
    } catch (err: unknown) {
      setExportState('failed');
      const errorObj = err as { response?: { data?: { detail?: string } } };
      setError(errorObj.response?.data?.detail || 'Failed to start export');
    }
  }, [exportType, formats, exportState]);

  if (!isOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
      <div className="bg-gray-800 rounded-lg p-6 w-[480px] max-h-[90vh] overflow-y-auto">
        <h2 className="text-2xl font-bold mb-4">Export to USB</h2>

        {/* USB Status */}
        <div className="mb-6 p-4 bg-gray-700 rounded-lg">
          <div className="flex items-center gap-3">
            <div
              className={`w-3 h-3 rounded-full ${
                hasWritableDevice ? 'bg-green-500' : 'bg-gray-500'
              }`}
            />
            <div>
              <div className="font-medium">{primaryDevice?.label || 'No USB Device'}</div>
              <div className="text-sm text-gray-400">
                {primaryDevice
                  ? getStatusMessage(primaryDevice)
                  : 'Insert a USB drive to export'}
              </div>
            </div>
          </div>
        </div>

        {/* Export Options */}
        {exportState === 'idle' && (
          <>
            <div className="mb-4">
              <label className="block text-sm text-gray-400 mb-2">Export Type</label>
              <select
                value={exportType}
                onChange={(e) => setExportType(e.target.value as typeof exportType)}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              >
                <option value="test_results">Test Results</option>
                <option value="profiles">Profiles Only</option>
                <option value="full_backup">Full Backup</option>
              </select>
            </div>

            <div className="mb-6">
              <label className="block text-sm text-gray-400 mb-2">Formats</label>
              <div className="flex gap-4">
                {['json', 'csv', 'markdown'].map((fmt) => (
                  <label key={fmt} className="flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formats.includes(fmt)}
                      onChange={() => toggleFormat(fmt)}
                      className="w-4 h-4 rounded border-gray-600 bg-gray-700 text-blue-500"
                    />
                    {fmt.toUpperCase()}
                  </label>
                ))}
              </div>
            </div>
          </>
        )}

        {/* Progress */}
        {exportState === 'exporting' && (
          <div className="mb-6">
            <div className="mb-2 flex justify-between text-sm">
              <span>Exporting...</span>
              <span>{progress.percent}%</span>
            </div>
            <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-blue-500 transition-all"
                style={{ width: `${progress.percent}%` }}
              />
            </div>
            <div className="mt-2 text-sm text-gray-400 truncate">{progress.currentFile}</div>
          </div>
        )}

        {/* Success */}
        {exportState === 'completed' && (
          <div className="mb-6 p-4 bg-green-900/50 border border-green-700 rounded-lg">
            <div className="text-green-400 font-medium">Export Complete!</div>
            <div className="text-sm text-gray-400 mt-1">
              Files exported to USB drive. You can safely remove the device.
            </div>
          </div>
        )}

        {/* Error */}
        {exportState === 'failed' && error && (
          <div className="mb-6 p-4 bg-red-900/50 border border-red-700 rounded-lg">
            <div className="text-red-400 font-medium">Export Failed</div>
            <div className="text-sm text-gray-400 mt-1">{error}</div>
          </div>
        )}

        {/* Buttons */}
        <div className="flex gap-3 justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded"
          >
            {exportState === 'completed' ? 'Done' : 'Cancel'}
          </button>
          {exportState === 'idle' && (
            <button
              type="button"
              onClick={startExport}
              disabled={!hasWritableDevice || formats.length === 0}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Start Export
            </button>
          )}
          {exportState === 'failed' && (
            <button
              type="button"
              onClick={() => setExportState('idle')}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded"
            >
              Try Again
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
