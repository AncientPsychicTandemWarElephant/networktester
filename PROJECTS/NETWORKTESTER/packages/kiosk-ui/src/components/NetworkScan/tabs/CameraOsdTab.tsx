/**
 * SOW-112: Camera OSD Tab Component (REQ-7)
 *
 * Edit camera OSD (on-screen display) settings from xml_13.xml.
 */

import { useState, useEffect } from 'react';
import { type CameraSettings } from '../../../hooks/useCameraSettings';

export interface CameraOsdTabProps {
  settings: CameraSettings | null;
  onUpdate: (section: 'osd', values: Partial<CameraSettings['osd']>) => Promise<boolean>;
  isSaving: boolean;
}

export function CameraOsdTab({ settings, onUpdate, isSaving }: CameraOsdTabProps) {
  const osd = settings?.osd;

  const [formData, setFormData] = useState({
    cameraName: '',
    showDate: true,
    dateFormat: 'YYYY-MM-DD',
    showName: true,
    position: 'top-left',
  });

  const [isDirty, setIsDirty] = useState(false);

  // Initialize form when settings load
  useEffect(() => {
    if (osd) {
      setFormData({
        cameraName: osd.cameraName,
        showDate: osd.showDate,
        dateFormat: osd.dateFormat,
        showName: osd.showName,
        position: osd.position,
      });
      setIsDirty(false);
    }
  }, [osd]);

  const handleChange = (field: string, value: string | boolean) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    setIsDirty(true);
  };

  const handleSave = async () => {
    const success = await onUpdate('osd', formData);
    if (success) {
      setIsDirty(false);
    }
  };

  const handleReset = () => {
    if (osd) {
      setFormData({
        cameraName: osd.cameraName,
        showDate: osd.showDate,
        dateFormat: osd.dateFormat,
        showName: osd.showName,
        position: osd.position,
      });
      setIsDirty(false);
    }
  };

  if (!settings) {
    return <div className="text-gray-500 text-sm">Loading settings...</div>;
  }

  return (
    <div className="space-y-4">
      <h4 className="text-sm font-medium text-gray-400">OSD Settings</h4>

      {/* Camera Name */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Camera Name</label>
        <input
          type="text"
          value={formData.cameraName}
          onChange={(e) => handleChange('cameraName', e.target.value)}
          maxLength={8}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                     focus:outline-none focus:ring-2 focus:ring-blue-500"
          placeholder="CAM01"
        />
        <p className="text-xs text-gray-500 mt-1">Max 8 characters (Parantek API limit)</p>
      </div>

      {/* Show Camera Name */}
      <div className="flex items-center justify-between py-2">
        <span className="text-sm text-gray-300">Show Camera Name</span>
        <button
          onClick={() => handleChange('showName', !formData.showName)}
          className={`
            w-12 h-6 rounded-full transition-all relative
            ${formData.showName ? 'bg-blue-600' : 'bg-gray-600'}
          `}
        >
          <span
            className={`
              absolute top-1 w-4 h-4 bg-white rounded-full transition-all
              ${formData.showName ? 'left-7' : 'left-1'}
            `}
          />
        </button>
      </div>

      {/* Show Date/Time */}
      <div className="flex items-center justify-between py-2">
        <span className="text-sm text-gray-300">Show Date/Time</span>
        <button
          onClick={() => handleChange('showDate', !formData.showDate)}
          className={`
            w-12 h-6 rounded-full transition-all relative
            ${formData.showDate ? 'bg-blue-600' : 'bg-gray-600'}
          `}
        >
          <span
            className={`
              absolute top-1 w-4 h-4 bg-white rounded-full transition-all
              ${formData.showDate ? 'left-7' : 'left-1'}
            `}
          />
        </button>
      </div>

      {/* Date Format */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Date Format</label>
        <select
          value={formData.dateFormat}
          onChange={(e) => handleChange('dateFormat', e.target.value)}
          disabled={!formData.showDate}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                     focus:outline-none focus:ring-2 focus:ring-blue-500
                     disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <option value="YYYY-MM-DD">YYYY-MM-DD</option>
          <option value="MM/DD/YYYY">MM/DD/YYYY</option>
          <option value="DD/MM/YYYY">DD/MM/YYYY</option>
        </select>
      </div>

      {/* Position */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Position</label>
        <select
          value={formData.position}
          onChange={(e) => handleChange('position', e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                     focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="top-left">Top Left</option>
          <option value="top-right">Top Right</option>
          <option value="bottom-left">Bottom Left</option>
          <option value="bottom-right">Bottom Right</option>
        </select>
      </div>

      {/* Action Buttons */}
      <div className="flex gap-2 pt-2">
        <button
          onClick={handleReset}
          disabled={!isDirty || isSaving}
          className="flex-1 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm font-medium
                     disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Reset
        </button>
        <button
          onClick={handleSave}
          disabled={!isDirty || isSaving}
          className="flex-1 py-2 bg-blue-600 hover:bg-blue-500 rounded text-sm font-medium
                     disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isSaving ? 'Saving...' : 'Save'}
        </button>
      </div>
    </div>
  );
}
