/**
 * SOW-112: Camera Video Tab Component (REQ-8)
 *
 * Display video stream settings from xml_2.xml (read-only).
 */

import { type CameraSettings } from '../../../hooks/useCameraSettings';

export interface CameraVideoTabProps {
  settings: CameraSettings | null;
}

export function CameraVideoTab({ settings }: CameraVideoTabProps) {
  const video = settings?.video;

  if (!settings) {
    return <div className="text-gray-500 text-sm">Loading settings...</div>;
  }

  const rows = [
    { label: 'Codec', value: video?.codec || 'Unknown' },
    { label: 'Resolution', value: video?.resolution || 'Unknown' },
    { label: 'Bitrate', value: video?.bitrate ? `${video.bitrate} kbps` : 'Unknown' },
  ];

  return (
    <div className="space-y-4">
      <div>
        <h4 className="text-sm font-medium text-gray-400 mb-3">Video Settings</h4>
        <p className="text-xs text-gray-500 mb-3">
          Video settings are read-only. Use camera web interface to modify.
        </p>
      </div>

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

      {/* Stream URLs */}
      <div>
        <h4 className="text-sm font-medium text-gray-400 mb-2">Stream URLs</h4>
        <div className="bg-gray-900/50 rounded-lg p-3 space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-gray-400">Stream 1 (Main)</span>
            <span className="font-mono text-gray-300">{video?.stream1Url || '/stream1'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">Stream 2 (Sub)</span>
            <span className="font-mono text-gray-300">{video?.stream2Url || '/stream2'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-400">Stream 3 (JPEG)</span>
            <span className="font-mono text-gray-300">{video?.stream3Url || '/stream3'}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
