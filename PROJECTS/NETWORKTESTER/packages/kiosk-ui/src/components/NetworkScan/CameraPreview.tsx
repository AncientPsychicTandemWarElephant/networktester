/**
 * SOW-110: Camera Preview Component (REQ-8)
 *
 * Displays live video feed from camera via go2rtc iframe embed.
 */

import { useEffect, useState } from 'react';

export interface CameraPreviewProps {
  streamUrl: string | null;
  cameraIp: string | null;
  isLoading?: boolean;
  error?: string | null;
  onClose?: () => void;
}

export function CameraPreview({
  streamUrl,
  cameraIp,
  isLoading = false,
  error = null,
  onClose,
}: CameraPreviewProps) {
  const [streamError, setStreamError] = useState(false);

  // Reset error state when stream URL changes
  useEffect(() => {
    setStreamError(false);
  }, [streamUrl]);

  if (!streamUrl && !isLoading && !error) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-900 rounded-lg">
        <div className="text-center text-gray-500">
          <div className="text-6xl mb-4">📷</div>
          <p className="text-xl">Select a camera to preview</p>
          <p className="text-sm mt-2">Click PREVIEW on a discovered camera</p>
        </div>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-900 rounded-lg">
        <div className="text-center">
          <div className="animate-spin text-4xl mb-4">⏳</div>
          <p className="text-xl">Connecting to {cameraIp}...</p>
        </div>
      </div>
    );
  }

  if (error || streamError) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-900 rounded-lg">
        <div className="text-center text-red-400">
          <div className="text-6xl mb-4">⚠️</div>
          <p className="text-xl">Stream Error</p>
          <p className="text-sm mt-2">{error || 'Failed to load video stream'}</p>
          {onClose && (
            <button
              onClick={onClose}
              className="mt-4 px-4 py-2 bg-gray-700 rounded-lg hover:bg-gray-600"
            >
              Close
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 relative bg-black rounded-lg overflow-hidden">
      {/* go2rtc iframe embed */}
      <iframe
        src={streamUrl!}
        className="w-full h-full border-0"
        allow="autoplay"
        onError={() => setStreamError(true)}
        data-testid="camera-preview-iframe"
        title={`Camera preview for ${cameraIp}`}
      />

      {/* Overlay with camera info */}
      <div className="absolute top-4 left-4 bg-black/70 px-3 py-1 rounded text-sm">
        <span className="text-red-500 mr-2">● LIVE</span>
        <span>{cameraIp}</span>
      </div>

      {/* Close button */}
      {onClose && (
        <button
          onClick={onClose}
          className="absolute top-4 right-4 w-10 h-10 bg-black/70 rounded-full
                     flex items-center justify-center hover:bg-black/90 transition-colors"
          aria-label="Close preview"
        >
          ✕
        </button>
      )}
    </div>
  );
}
