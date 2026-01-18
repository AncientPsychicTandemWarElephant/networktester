/**
 * SOW-112: Camera Info Tab Component (REQ-5)
 *
 * Display camera information from xml_4.xml (read-only).
 */

import { type DiscoveredCamera } from '../../../hooks/useCameraDiscovery';
import { type CameraSettings } from '../../../hooks/useCameraSettings';

export interface CameraInfoTabProps {
  camera: DiscoveredCamera;
  settings: CameraSettings | null;
}

export function CameraInfoTab({ camera, settings }: CameraInfoTabProps) {
  const info = settings?.info;

  const rows = [
    { label: 'IP Address', value: camera.ip },
    { label: 'Manufacturer', value: camera.manufacturer || 'Unknown' },
    { label: 'Sensor', value: info?.sensorName || camera.sensorName || 'Unknown' },
    { label: 'Resolution', value: info ? `${info.sensorWidth}x${info.sensorHeight}` : camera.resolution || 'Unknown' },
    { label: 'Max FPS', value: info?.fps?.toString() || 'Unknown' },
    { label: 'Firmware', value: info?.firmware || camera.firmware || 'Unknown' },
    { label: 'RTSP Port', value: camera.rtspPort?.toString() || '554' },
    { label: 'HTTP Port', value: camera.httpPort?.toString() || '80' },
    { label: 'Verified', value: camera.isVerified ? 'Yes' : 'No' },
  ];

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-medium text-gray-400 mb-3">Camera Information</h4>

      <div className="bg-gray-900/50 rounded-lg overflow-hidden">
        {rows.map((row, idx) => (
          <div
            key={row.label}
            className={`
              flex justify-between py-2 px-3 text-sm
              ${idx % 2 === 0 ? 'bg-gray-800/30' : ''}
            `}
          >
            <span className="text-gray-400">{row.label}</span>
            <span className="text-gray-200 font-mono">{row.value}</span>
          </div>
        ))}
      </div>

      {camera.streamUrls && camera.streamUrls.length > 0 && (
        <div className="mt-4">
          <h4 className="text-sm font-medium text-gray-400 mb-2">Stream URLs</h4>
          <div className="bg-gray-900/50 rounded-lg p-3 space-y-1">
            {camera.streamUrls.map((url, idx) => (
              <div key={idx} className="text-sm font-mono text-gray-300">
                Stream {idx + 1}: {url}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
