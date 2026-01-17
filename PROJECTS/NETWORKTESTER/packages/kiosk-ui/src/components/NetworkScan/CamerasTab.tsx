/**
 * SOW-110: Cameras Tab Main Component (REQ-11)
 *
 * Integrates all camera components into the cameras tab view.
 */

import { useState, useEffect, useMemo } from 'react';
import { useCameraDiscovery, type DiscoveredCamera } from '../../hooks/useCameraDiscovery';
import { useCameraStream } from '../../hooks/useCameraStream';
import { CameraPreview } from './CameraPreview';
import { CameraListSidebar } from './CameraListSidebar';
import { SubnetSelector } from './SubnetSelector';
import { CameraAuthDialog } from './CameraAuthDialog';

export function CamerasTab() {
  const {
    cameras,
    subnets,
    isScanning,
    progress,
    error: scanError,
    fetchSubnets,
    startScan,
    cancelScan,
  } = useCameraDiscovery();

  const {
    activeStream,
    isLoading: isStreamLoading,
    error: streamError,
    needsAuth,
    pendingCamera,
    startStream,
    stopStream,
    submitCredentials,
    cancelAuth,
  } = useCameraStream();

  const [selectedSubnet, setSelectedSubnet] = useState<string | null>(null);
  const [customSubnet, setCustomSubnet] = useState('');
  const [selectedCameraIp, setSelectedCameraIp] = useState<string | null>(null);

  // Fetch available subnets on mount
  useEffect(() => {
    fetchSubnets();
  }, [fetchSubnets]);

  // Auto-select first subnet (prefer 10.0.0.x for main network)
  useEffect(() => {
    if (subnets.length > 0 && !selectedSubnet) {
      const mainNet = subnets.find((s) => s.subnet === '10.0.0');
      setSelectedSubnet(mainNet?.subnet || subnets[0].subnet);
    }
  }, [subnets, selectedSubnet]);

  const effectiveSubnet = useMemo(() => {
    return selectedSubnet === 'custom' ? customSubnet : selectedSubnet;
  }, [selectedSubnet, customSubnet]);

  const handleScan = () => {
    if (effectiveSubnet) {
      startScan(effectiveSubnet);
    }
  };

  const handlePreview = (camera: DiscoveredCamera) => {
    // Stop any existing stream
    if (activeStream) {
      stopStream();
    }

    // Start new stream
    const cameraId = `cam-${camera.ip.replace(/\./g, '-')}`;
    startStream(cameraId, camera.ip, camera.rtspPort || 554, camera.rtspPath || '/');
    setSelectedCameraIp(camera.ip);
  };

  const handleClosePreview = () => {
    stopStream();
    setSelectedCameraIp(null);
  };

  return (
    <div className="flex-1 flex flex-col min-h-0">
      {/* Top bar with subnet selector and scan controls */}
      <div className="flex items-center justify-between p-3 bg-gray-800/50 rounded-lg mb-3">
        <SubnetSelector
          subnets={subnets}
          selectedSubnet={selectedSubnet}
          customSubnet={customSubnet}
          onSelect={setSelectedSubnet}
          onCustomChange={setCustomSubnet}
          disabled={isScanning}
        />

        <div className="flex items-center gap-4">
          {/* Progress indicator */}
          {isScanning && progress && (
            <div className="text-sm text-gray-400">
              Scanning: {progress.current}/{progress.total}
              {progress.camerasFound > 0 && (
                <span className="text-green-400 ml-2">Found: {progress.camerasFound}</span>
              )}
            </div>
          )}

          {/* Scan/Cancel button */}
          {isScanning ? (
            <button
              onClick={cancelScan}
              className="px-4 py-2 bg-red-600 hover:bg-red-700 rounded-lg font-medium"
              data-testid="cancel-scan-btn"
            >
              CANCEL
            </button>
          ) : (
            <button
              onClick={handleScan}
              disabled={!effectiveSubnet}
              className="px-4 py-2 bg-green-600 hover:bg-green-700 rounded-lg font-medium
                         disabled:bg-gray-600 disabled:cursor-not-allowed"
              data-testid="scan-cameras-btn"
            >
              SCAN
            </button>
          )}
        </div>
      </div>

      {/* Main content: Preview + Sidebar */}
      <div className="flex-1 flex gap-3 min-h-0">
        {/* Camera Preview (main area) */}
        <CameraPreview
          streamUrl={activeStream?.streamUrl || null}
          cameraIp={selectedCameraIp}
          isLoading={isStreamLoading}
          error={streamError}
          onClose={handleClosePreview}
        />

        {/* Camera List Sidebar (right) */}
        <CameraListSidebar
          cameras={cameras}
          selectedIp={selectedCameraIp}
          onSelect={setSelectedCameraIp}
          onPreview={handlePreview}
          isScanning={isScanning}
        />
      </div>

      {/* Error banner */}
      {scanError && (
        <div className="mt-3 p-3 bg-red-900/50 border border-red-700 rounded-lg text-red-300">
          {scanError}
        </div>
      )}

      {/* Auth dialog */}
      {needsAuth && pendingCamera && (
        <CameraAuthDialog
          cameraIp={pendingCamera.ip}
          onSubmit={submitCredentials}
          onCancel={cancelAuth}
          isLoading={isStreamLoading}
          error={streamError}
        />
      )}
    </div>
  );
}
