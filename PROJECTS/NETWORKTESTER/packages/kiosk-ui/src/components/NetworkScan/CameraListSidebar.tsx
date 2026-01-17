/**
 * SOW-110: Camera List Sidebar Component (REQ-9)
 *
 * Displays list of discovered cameras with preview buttons.
 */

import { type DiscoveredCamera } from '../../hooks/useCameraDiscovery';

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
  return (
    <div className="w-[280px] bg-gray-800 rounded-lg flex flex-col">
      {/* Header */}
      <div className="p-3 border-b border-gray-700">
        <h3 className="font-medium text-gray-300">Discovered ({cameras.length})</h3>
      </div>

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
            onClick={() => onSelect(camera.ip)}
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
              <div>RTSP:{camera.rtspPort || '?'}</div>
              {camera.httpPort && <div>HTTP:{camera.httpPort}</div>}
            </div>

            <button
              onClick={(e) => {
                e.stopPropagation();
                onPreview(camera);
              }}
              disabled={!camera.isReachable}
              className={`
                mt-2 w-full py-1.5 rounded font-medium text-sm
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
          </div>
        ))}
      </div>
    </div>
  );
}
