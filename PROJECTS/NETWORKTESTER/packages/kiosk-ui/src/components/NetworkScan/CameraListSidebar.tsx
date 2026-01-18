/**
 * SOW-110/112: Camera List Sidebar Component (REQ-9, REQ-1)
 *
 * Displays list of discovered cameras with preview buttons.
 * SOW-112: Added LIST/DETAILS view toggle.
 */

import { useState } from 'react';
import { type DiscoveredCamera } from '../../hooks/useCameraDiscovery';
import { CameraDetailsView } from './CameraDetailsView';

export type SidebarView = 'list' | 'details';

export interface CameraListSidebarProps {
  cameras: DiscoveredCamera[];
  selectedIp: string | null;
  onSelect: (ip: string) => void;
  onPreview: (camera: DiscoveredCamera) => void;
  isScanning: boolean;
}

export function CameraListSidebar({
  cameras,
  selectedIp,
  onSelect,
  onPreview,
  isScanning,
}: CameraListSidebarProps) {
  const [view, setView] = useState<SidebarView>('list');

  const selectedCamera = cameras.find(c => c.ip === selectedIp) || null;

  const handleSelectCamera = (camera: DiscoveredCamera) => {
    onSelect(camera.ip);
  };

  return (
    <div className="w-[320px] bg-gray-800 rounded-lg flex flex-col">
      {/* View Toggle Header */}
      <div className="p-2 border-b border-gray-700 flex gap-1">
        <button
          onClick={() => setView('list')}
          className={`
            flex-1 py-2 px-3 rounded font-medium text-sm transition-all
            ${view === 'list'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-400 hover:bg-gray-600'}
          `}
          data-testid="sidebar-view-list"
        >
          LIST ({cameras.length})
        </button>
        <button
          onClick={() => setView('details')}
          disabled={!selectedCamera}
          className={`
            flex-1 py-2 px-3 rounded font-medium text-sm transition-all
            ${view === 'details'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-400 hover:bg-gray-600'}
            ${!selectedCamera ? 'opacity-50 cursor-not-allowed' : ''}
          `}
          data-testid="sidebar-view-details"
        >
          DETAILS
        </button>
      </div>

      {/* View Content */}
      <div className="flex-1 overflow-hidden">
        {view === 'list' ? (
          <div className="h-full flex flex-col">
            {/* Camera list */}
            <div className="flex-1 overflow-y-auto p-2 space-y-2">
              {cameras.length === 0 && !isScanning && (
                <div className="text-center text-gray-500 py-8">
                  <p>No cameras found</p>
                  <p className="text-sm mt-1">Run a scan to discover cameras</p>
                </div>
              )}

              {isScanning && cameras.length === 0 && (
                <div className="text-center text-gray-500 py-8">
                  <div className="animate-pulse">Scanning...</div>
                </div>
              )}

              {cameras.map((camera) => (
                <div
                  key={camera.ip}
                  className={`
                    p-3 rounded-lg cursor-pointer transition-all
                    ${
                      selectedIp === camera.ip
                        ? 'bg-blue-600 ring-2 ring-blue-400'
                        : 'bg-gray-700 hover:bg-gray-650'
                    }
                  `}
                  onClick={() => handleSelectCamera(camera)}
                  data-testid={`camera-card-${camera.ip}`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-mono font-medium">{camera.ip}</span>
                    <span
                      className={`w-2 h-2 rounded-full ${
                        camera.isReachable ? 'bg-green-500' : 'bg-gray-500'
                      }`}
                    />
                  </div>

                  <div className="text-sm text-gray-400 space-y-0.5">
                    {camera.name && <div>{camera.name}</div>}
                    {camera.manufacturer && <div>{camera.manufacturer}</div>}
                    <div>RTSP:{camera.rtspPort || '?'}</div>
                  </div>

                  <div className="mt-2 flex gap-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onPreview(camera);
                      }}
                      disabled={!camera.isReachable}
                      className={`
                        flex-1 py-1.5 rounded font-medium text-sm
                        ${
                          camera.isReachable
                            ? 'bg-green-600 hover:bg-green-700'
                            : 'bg-gray-600 cursor-not-allowed'
                        }
                      `}
                      data-testid={`preview-btn-${camera.ip}`}
                    >
                      PREVIEW
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleSelectCamera(camera);
                        setView('details');
                      }}
                      className="px-3 py-1.5 bg-gray-600 hover:bg-gray-500 rounded font-medium text-sm"
                      data-testid={`details-btn-${camera.ip}`}
                    >
                      ⚙
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <CameraDetailsView
            camera={selectedCamera}
            onBack={() => setView('list')}
          />
        )}
      </div>
    </div>
  );
}
