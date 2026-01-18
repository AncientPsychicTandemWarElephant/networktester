/**
 * SOW-112: Camera Details View Component (REQ-2)
 *
 * Tabbed interface for viewing and editing camera settings.
 */

import { useState } from 'react';
import { type DiscoveredCamera } from '../../hooks/useCameraDiscovery';
import { useCameraSettings } from '../../hooks/useCameraSettings';
import { CameraInfoTab, CameraNetworkTab, CameraVideoTab, CameraOsdTab } from './tabs';

export type SettingsTab = 'info' | 'network' | 'video' | 'osd';

export interface CameraDetailsViewProps {
  camera: DiscoveredCamera | null;
  onBack: () => void;
}

export function CameraDetailsView({ camera, onBack }: CameraDetailsViewProps) {
  const [activeTab, setActiveTab] = useState<SettingsTab>('info');

  const {
    settings,
    isLoading,
    error,
    refetch,
    updateSettings,
    isSaving,
    rebootCamera,
  } = useCameraSettings(camera?.ip || null, camera?.httpPort || 80);

  if (!camera) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-500">
        <p>Select a camera to view details</p>
      </div>
    );
  }

  const tabs: { id: SettingsTab; label: string }[] = [
    { id: 'info', label: 'Info' },
    { id: 'network', label: 'Network' },
    { id: 'video', label: 'Video' },
    { id: 'osd', label: 'OSD' },
  ];

  const handleReboot = async () => {
    if (window.confirm('Reboot camera? This will temporarily interrupt the stream.')) {
      await rebootCamera();
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Camera Header */}
      <div className="p-3 border-b border-gray-700">
        <div className="flex items-center justify-between">
          <div>
            <div className="font-mono font-medium">{camera.ip}</div>
            <div className="text-sm text-gray-400">
              {camera.manufacturer || 'Unknown'} {camera.sensorName || ''}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={refetch}
              disabled={isLoading}
              className="p-2 hover:bg-gray-700 rounded text-lg"
              title="Refresh settings"
            >
              {isLoading ? '...' : '↻'}
            </button>
            <button
              onClick={handleReboot}
              className="p-2 hover:bg-gray-700 rounded text-lg"
              title="Reboot camera"
            >
              ⟳
            </button>
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex border-b border-gray-700">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`
              flex-1 py-2.5 text-sm font-medium transition-all
              ${activeTab === tab.id
                ? 'text-white border-b-2 border-blue-500'
                : 'text-gray-400 hover:text-gray-200'}
            `}
            data-testid={`tab-${tab.id}`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Error Display */}
      {error && (
        <div className="p-2 bg-red-900/50 border-b border-red-700 text-red-300 text-sm">
          {error}
        </div>
      )}

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-3">
        {activeTab === 'info' && (
          <CameraInfoTab camera={camera} settings={settings} />
        )}
        {activeTab === 'network' && (
          <CameraNetworkTab
            settings={settings}
            onUpdate={updateSettings}
            isSaving={isSaving}
          />
        )}
        {activeTab === 'video' && (
          <CameraVideoTab settings={settings} />
        )}
        {activeTab === 'osd' && (
          <CameraOsdTab
            settings={settings}
            onUpdate={updateSettings}
            isSaving={isSaving}
          />
        )}
      </div>

      {/* Back Button */}
      <div className="p-2 border-t border-gray-700">
        <button
          onClick={onBack}
          className="w-full py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm font-medium"
        >
          ← Back to List
        </button>
      </div>
    </div>
  );
}
