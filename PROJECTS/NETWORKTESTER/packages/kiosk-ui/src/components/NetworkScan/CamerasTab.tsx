/**
 * SOW-110/113: Cameras Tab Main Component (REQ-11)
 *
 * Integrates all camera components into the cameras tab view.
 * SOW-113: Added touch-friendly controls and AUTO-FIND button.
 */

import { useState, useEffect, useMemo } from 'react';
import { useCameraDiscovery, type DiscoveredCamera, type UseCameraDiscoveryReturn } from '../../hooks/useCameraDiscovery';
import { useCameraStream, type UseCameraStreamReturn } from '../../hooks/useCameraStream';
import { useCameraAutoDiscovery } from '../../hooks/useCameraAutoDiscovery';
import { CameraPreview } from './CameraPreview';
import { CameraListSidebar } from './CameraListSidebar';
import { SubnetSelector } from './SubnetSelector';
import { CameraAuthDialog } from './CameraAuthDialog';

export interface CamerasTabProps {
  /** Optional pre-initialized camera discovery hook (for shared state with parent) */
  cameraDiscovery?: UseCameraDiscoveryReturn;
  /** Optional pre-initialized camera stream hook (for shared state with parent) */
  cameraStream?: UseCameraStreamReturn;
}

export function CamerasTab({ cameraDiscovery: externalDiscovery, cameraStream: externalStream }: CamerasTabProps = {}) {
  // Use external hooks if provided, otherwise create local ones
  const localDiscovery = useCameraDiscovery();
  const localStream = useCameraStream();
  const {
    isDiscovering,
    result: autoDiscoveryResult,
    error: autoDiscoveryError,
    startAutoDiscovery,
    configureSubnet,
    clearResult: clearAutoDiscoveryResult,
  } = useCameraAutoDiscovery();

  const {
    cameras,
    subnets,
    isScanning,
    progress,
    error: scanError,
    fetchSubnets,
    startScan,
    cancelScan,
    addCamera,
  } = externalDiscovery || localDiscovery;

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
  } = externalStream || localStream;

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

  // When auto-discovery finds a camera, configure subnet and add to list
  useEffect(() => {
    if (autoDiscoveryResult?.success && autoDiscoveryResult.cameraSubnet && autoDiscoveryResult.cameraIp) {
      // Configure permanent IP on the interface so we can communicate
      if (autoDiscoveryResult.interface) {
        configureSubnet(autoDiscoveryResult.interface, autoDiscoveryResult.cameraSubnet, 1);
      }

      // Add discovered camera to the list
      addCamera({
        ip: autoDiscoveryResult.cameraIp,
        rtspPort: 554,
        httpPort: 80,
        rtspPath: '/stream1',
        name: autoDiscoveryResult.cameraInfo?.sensorName || 'Discovered Camera',
        isReachable: true,
        isVerified: true,
        manufacturer: 'Parantek',
        sensorName: autoDiscoveryResult.cameraInfo?.sensorName,
        firmware: autoDiscoveryResult.cameraInfo?.firmware,
        resolution: autoDiscoveryResult.cameraInfo?.resolution,
      });

      // Update subnet selector
      const existingSubnet = subnets.find(s => s.subnet === autoDiscoveryResult.cameraSubnet);
      if (existingSubnet) {
        setSelectedSubnet(existingSubnet.subnet);
      } else {
        setCustomSubnet(autoDiscoveryResult.cameraSubnet);
        setSelectedSubnet('custom');
      }

      // Refresh subnets to show the newly configured interface
      fetchSubnets();
    }
  }, [autoDiscoveryResult, subnets, fetchSubnets, addCamera, configureSubnet]);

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

  const isBusy = isScanning || isDiscovering;

  return (
    <div className="flex-1 flex flex-col min-h-0">
      {/* Top bar with subnet selector and scan controls - TALLER for touch */}
      <div className="flex flex-col gap-2 p-4 bg-gray-800/50 rounded-lg mb-3">
        {/* Main controls row */}
        <div className="flex items-center justify-between gap-4">
          <SubnetSelector
            subnets={subnets}
            selectedSubnet={selectedSubnet}
            customSubnet={customSubnet}
            onSelect={setSelectedSubnet}
            onCustomChange={setCustomSubnet}
            disabled={isBusy}
          />

          <div className="flex items-center gap-3">
            {/* AUTO-DISCOVER button - prominent */}
            <button
              onClick={startAutoDiscovery}
              disabled={isBusy}
              className={`
                px-5 py-3 rounded-lg font-bold text-base transition-all min-w-[120px]
                ${isDiscovering
                  ? 'bg-purple-700 animate-pulse'
                  : 'bg-purple-600 hover:bg-purple-500 active:bg-purple-700'}
                disabled:opacity-50 disabled:cursor-not-allowed
              `}
              data-testid="auto-discover-btn"
            >
              {isDiscovering ? 'FINDING...' : 'AUTO-FIND'}
            </button>

            {/* Scan/Cancel button - larger */}
            {isScanning ? (
              <button
                onClick={cancelScan}
                className="px-5 py-3 bg-red-600 hover:bg-red-700 active:bg-red-800
                           rounded-lg font-bold text-base min-w-[100px]"
                data-testid="cancel-scan-btn"
              >
                CANCEL
              </button>
            ) : (
              <button
                onClick={handleScan}
                disabled={!effectiveSubnet || isDiscovering}
                className="px-5 py-3 bg-green-600 hover:bg-green-700 active:bg-green-800
                           rounded-lg font-bold text-base min-w-[100px]
                           disabled:bg-gray-600 disabled:cursor-not-allowed"
                data-testid="scan-cameras-btn"
              >
                SCAN
              </button>
            )}
          </div>
        </div>

        {/* Progress bar (when scanning) */}
        {isScanning && progress && (
          <div className="mt-2">
            <div className="flex justify-between text-sm text-gray-400 mb-1">
              <span>Scanning {effectiveSubnet}.x</span>
              <span>
                {progress.current}/{progress.total}
                {progress.camerasFound > 0 && (
                  <span className="text-green-400 ml-2">Found: {progress.camerasFound}</span>
                )}
              </span>
            </div>
            <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-blue-500 transition-all duration-300"
                style={{ width: `${(progress.current / progress.total) * 100}%` }}
              />
            </div>
          </div>
        )}

        {/* Auto-discovery result banner (inline, not popup) */}
        {autoDiscoveryResult && (
          <div className={`
            mt-2 p-3 rounded-lg border text-sm flex items-center justify-between
            ${autoDiscoveryResult.success
              ? 'bg-green-900/50 border-green-600 text-green-300'
              : 'bg-yellow-900/50 border-yellow-600 text-yellow-300'}
          `}>
            {autoDiscoveryResult.success ? (
              <span>
                <strong>Found:</strong> {autoDiscoveryResult.cameraIp}
                {autoDiscoveryResult.cameraInfo?.sensorName && (
                  <> ({autoDiscoveryResult.cameraInfo.sensorName})</>
                )}
                {autoDiscoveryResult.cameraSubnet && (
                  <> on {autoDiscoveryResult.cameraSubnet}.x</>
                )}
              </span>
            ) : (
              <span>No camera found. Checked: 192.168.1.x, 192.168.0.x, 10.0.0.x</span>
            )}
            <button
              onClick={clearAutoDiscoveryResult}
              className="text-gray-400 hover:text-white ml-4"
            >
              ✕
            </button>
          </div>
        )}

        {/* Auto-discovery error */}
        {autoDiscoveryError && (
          <div className="mt-2 p-3 bg-red-900/50 border border-red-600 rounded-lg text-sm text-red-300">
            Auto-discovery failed: {autoDiscoveryError}
          </div>
        )}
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
