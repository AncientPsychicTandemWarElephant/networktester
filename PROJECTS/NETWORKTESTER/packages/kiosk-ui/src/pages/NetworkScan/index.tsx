// SOW-007 + SOW-030: Network Scan Page with Live Ping (optimized)
// SOW-043: Now uses centralized KNOWN_DEVICES from constants
// SOW-098: Parallel batch processing for faster scans
// SOW-101: Uses useScanDevice hook for re-poll operations
// SOW-105: Uses deployment config for known devices
// SOW-110: Camera discovery and preview tabs

import { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import { processBatch } from '../../utils/concurrency';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { usePingWatcher } from '../../hooks/usePingWatcher';
import { useDeploymentConfig, type KnownDevice } from '../../hooks/useDeploymentConfig';
import { FALLBACK_KNOWN_DEVICES } from '../../constants/fallbacks';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  DeviceTable,
  ProgressBar,
  LivePingPopup,
  WarningBanner,
  TabNavigation,
  CamerasTab,
  type DeviceResult,
  type DeviceStatus,
  type ScanMode,
  type NetworkScanTab,
} from '../../components/NetworkScan';
import { api } from '../../api/kiosk-backend';
import { useScanDevice } from '../../api/queries/devices';

// SOW-030: Simplified scan state (removed 'watching')
type ScanState = 'idle' | 'scanning';

// SOW-105: Transform known devices from config to DeviceResult format
function transformKnownDevices(knownDevices: KnownDevice[]): Omit<DeviceResult, 'status' | 'pingMs'>[] {
  return knownDevices.map(device => {
    // Parse ports string to port objects
    const ports = device.ports
      ? device.ports.split(',').map(p => ({ port: parseInt(p.trim()), open: true }))
      : [];

    // Use type from config if available, otherwise derive from name
    let type: DeviceResult['type'] = 'sensor';
    if (device.type) {
      // Map config types to DeviceResult types
      const typeMap: Record<string, DeviceResult['type']> = {
        'controller': 'controller',
        'camera': 'camera',
        'serial': 'serial',
        'lidar': 'lidar',
        'kiosk': 'kiosk',
        'agent': 'agent',
        'compute': 'compute',
        'control': 'control',
        'plc': 'controller',
        'sensor': 'sensor',
      };
      type = typeMap[device.type] || 'sensor';
    } else {
      // Fallback: Determine device type from name
      const nameLower = device.name.toLowerCase();
      if (nameLower.includes('controller') || nameLower.includes('pc')) type = 'controller';
      else if (nameLower.includes('camera') || nameLower.includes('femto') || nameLower.includes('scope')) type = 'camera';
      else if (nameLower.includes('serial') || nameLower.includes('rs485') || nameLower.includes('tcp2serial')) type = 'serial';
      else if (nameLower.includes('lidar')) type = 'lidar';
      else if (nameLower.includes('kiosk') || nameLower.includes('tester controller')) type = 'kiosk';
      else if (nameLower.includes('agent')) type = 'agent';
      else if (nameLower.includes('magneto') || nameLower.includes('lattepanda')) type = 'compute';
      else if (nameLower.includes('pwm') || nameLower.includes('pcb')) type = 'control';
    }

    return { ip: device.ip, name: device.name, type, ports };
  });
}

// Initialize devices from a transformed list
function initializeDevices(transformedDevices: Omit<DeviceResult, 'status' | 'pingMs'>[]): DeviceResult[] {
  return transformedDevices.map((d) => ({
    ...d,
    status: 'offline' as DeviceStatus,
    pingMs: null,
  }));
}

export default function NetworkScan() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();
  const { data: deploymentConfig } = useDeploymentConfig();

  // SOW-105: Use deployment config known devices with fallback
  const knownDevicesList = useMemo(() => {
    const configDevices = deploymentConfig?.knownDevices || [];
    return configDevices.length > 0 ? configDevices : FALLBACK_KNOWN_DEVICES;
  }, [deploymentConfig]);

  // Transform known devices to DeviceResult format
  const transformedKnownDevices = useMemo(() => {
    return transformKnownDevices(knownDevicesList);
  }, [knownDevicesList]);

  // SOW-110: Tab state for Devices/Cameras
  const [activeTab, setActiveTab] = useState<NetworkScanTab>('devices');

  const [scanState, setScanState] = useState<ScanState>('idle');
  const [devices, setDevices] = useState<DeviceResult[]>(() => initializeDevices(transformedKnownDevices));
  const [selectedIp, setSelectedIp] = useState<string | null>(null);
  const [scanProgress, setScanProgress] = useState({ current: 0, total: 0 });
  const [lastScanTime, setLastScanTime] = useState<string | null>(null);
  const [showOnlineOnly, setShowOnlineOnly] = useState(true);

  // SOW-030: Scan mode state
  const [scanMode, setScanMode] = useState<ScanMode>('known');

  // Watch mode hook with SOW-030 new controls
  const {
    watchedDevices,
    watchedIds,
    isWatchViewOpen,
    toggleWatch,
    openWatchView,
    closeWatchView,
    clearHistory,
    // SOW-030: New controls
    pingRate,
    setPingRate,
    windowSize,
    setWindowSize,
    yAxisState,
    setYAxisState,
  } = usePingWatcher();

  const stopRequestedRef = useRef(false);
  // SOW-098: AbortController for cancelling parallel scans
  const abortControllerRef = useRef<AbortController | null>(null);

  // SOW-101: Use query hook for single device re-poll
  const scanDeviceMutation = useScanDevice();

  const isAgentConnected = agentStatus?.status === 'connected';

  // SOW-105: Reinitialize devices when deployment config changes
  useEffect(() => {
    setDevices(initializeDevices(transformedKnownDevices));
  }, [transformedKnownDevices]);

  const updateDevice = useCallback((ip: string, updates: Partial<DeviceResult>) => {
    setDevices((prev) => prev.map((d) => (d.ip === ip ? { ...d, ...updates } : d)));
  }, []);

  const scanDevice = useCallback(async (device: DeviceResult): Promise<DeviceResult> => {
    try {
      const response = await api.get(`/devices/scan/${device.ip}`, {
        timeout: 2000,
      });
      const data = response.data;
      return {
        ...device,
        status: data.status || 'online',
        pingMs: data.ping_ms ?? data.pingMs ?? null,
        ports: data.ports || device.ports,
      };
    } catch {
      return {
        ...device,
        status: 'offline',
        pingMs: null,
      };
    }
  }, []);

  // SOW-098: Parallel batch processing for 4-5x faster scans
  const scanAll = useCallback(async () => {
    // Cancel any existing scan
    abortControllerRef.current?.abort();
    abortControllerRef.current = new AbortController();
    const signal = abortControllerRef.current.signal;

    setScanState('scanning');
    stopRequestedRef.current = false;
    setScanProgress({ current: 0, total: devices.length });

    try {
      // Process devices in parallel with concurrency limit of 5
      // Each device has a 2000ms timeout
      await processBatch(
        devices,
        scanDevice,
        {
          concurrency: 5,
          itemTimeout: 2500, // 2.5s per device (includes some buffer)
          signal,
          onProgress: (current, total) => {
            setScanProgress({ current, total });
          },
          onResult: (result) => {
            // Update device as soon as result is available (streaming)
            updateDevice(result.ip, result);
          },
        }
      );
    } catch (error) {
      // Ignore abort errors (user cancelled)
      if (error instanceof DOMException && error.name === 'AbortError') {
        // Scan was cancelled
      } else {
        console.error('Scan error:', error);
      }
    }

    setScanState('idle');
    setLastScanTime(new Date().toLocaleTimeString());
  }, [devices, scanDevice, updateDevice]);

  // SOW-101: Re-poll using query mutation hook
  const repollSelected = useCallback(async () => {
    if (!selectedIp) return;

    const device = devices.find((d) => d.ip === selectedIp);
    if (!device) return;

    setScanState('scanning');
    setScanProgress({ current: 0, total: 1 });

    try {
      const result = await scanDeviceMutation.mutateAsync(selectedIp);
      updateDevice(selectedIp, {
        status: result.status as DeviceStatus,
        pingMs: result.latency ?? null,
        ports: (result as { ports?: DeviceResult['ports'] }).ports || device.ports,
      });
    } catch {
      updateDevice(selectedIp, {
        status: 'offline',
        pingMs: null,
      });
    }

    setScanProgress({ current: 1, total: 1 });
    setScanState('idle');
    setLastScanTime(new Date().toLocaleTimeString());
  }, [selectedIp, devices, scanDeviceMutation, updateDevice]);

  // SOW-098: Cancel scan using AbortController
  const cancelScan = useCallback(() => {
    stopRequestedRef.current = true;
    abortControllerRef.current?.abort();
    setScanState('idle');
  }, []);

  // Handle escape key to cancel scan
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && scanState === 'scanning') {
        cancelScan();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [scanState, cancelScan]);

  const handleBack = () => {
    cancelScan();
    navigate('/');
  };

  const summary = {
    online: devices.filter((d) => d.status === 'online' || d.status === 'degraded').length,
    offline: devices.filter((d) => d.status === 'offline').length,
  };

  // Filter devices based on toggle
  const filteredDevices = showOnlineOnly
    ? devices.filter((d) => d.status === 'online' || d.status === 'degraded')
    : devices;

  // SOW-030: Check if any watched device has a warning
  const hasLatencyWarning = watchedDevices.some((d) => d.stats.hasWarning);

  // Available devices for Live Ping popup
  const availableDevices = devices.filter((d) => d.status === 'online' || d.status === 'degraded');

  return (
    <PageLayout title="Network Scan - Network Tester">
      <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
        <button
          type="button"
          onClick={handleBack}
          className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg focus-ring"
          aria-label="Back to main menu"
          data-testid="back-button"
        >
          <span>◄</span>
          <span>BACK</span>
        </button>

        {/* SOW-110: Tab navigation */}
        <div className="flex items-center gap-4">
          <h1 className="text-xl font-bold">NETWORK SCAN</h1>
          <TabNavigation
            activeTab={activeTab}
            onTabChange={setActiveTab}
            cameraCount={0}
            hasLivePreview={false}
          />
        </div>

        <div className="flex items-center gap-4 min-w-[450px] justify-end">
          <WarningBanner visible={hasLatencyWarning} />

          {/* CPU Stats */}
          {agentStatus?.cpuTemp != null && agentStatus.cpuTemp > 0 && (
            <div className="flex items-center gap-1">
              <span className="text-gray-400">CPU:</span>
              <span className={
                agentStatus.cpuTemp >= 80 ? 'text-red-500' :
                agentStatus.cpuTemp >= 70 ? 'text-orange-500' :
                agentStatus.cpuTemp >= 60 ? 'text-yellow-500' : 'text-green-500'
              }>{agentStatus.cpuTemp}°C</span>
            </div>
          )}
          {agentStatus?.cpuPercent != null && (
            <div className="flex items-center gap-1">
              <span className="text-gray-400">Load:</span>
              <span className={
                agentStatus.cpuPercent >= 90 ? 'text-red-500' :
                agentStatus.cpuPercent >= 70 ? 'text-orange-500' :
                agentStatus.cpuPercent >= 50 ? 'text-yellow-500' : 'text-green-500'
              }>{agentStatus.cpuPercent.toFixed(0)}%</span>
            </div>
          )}

          <div className="flex items-center gap-2">
            <span className="text-gray-400">Agent:</span>
            <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
              ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
            </span>
          </div>
        </div>
      </header>

      <main className="flex-1 min-h-0 p-4 flex flex-col overflow-auto touch-scroll">
        {/* SOW-110: Conditional rendering based on active tab */}
        {activeTab === 'devices' ? (
          <>
            <div className="flex items-center justify-between mb-3">
              <ProgressBar
                scanning={scanState === 'scanning'}
                current={scanProgress.current}
                total={scanProgress.total || devices.length}
                lastScanTime={lastScanTime}
              />

              {/* Show Online Only Toggle */}
              <button
                type="button"
                onClick={() => setShowOnlineOnly(!showOnlineOnly)}
                className={`
                  px-4 py-2 rounded-lg font-medium text-sm
                  transition-all focus-ring
                  ${showOnlineOnly ? 'bg-green-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}
                `}
                aria-pressed={showOnlineOnly}
                data-testid="online-only-toggle"
              >
                {showOnlineOnly ? '● ONLINE ONLY' : '○ SHOW ALL'}
              </button>
            </div>

            {/* SOW-030: DeviceTable with summary footer (no watch column) */}
            <DeviceTable
              devices={filteredDevices}
              selectedIp={selectedIp}
              onSelect={setSelectedIp}
              scanning={scanState === 'scanning'}
              summary={summary}
            />
          </>
        ) : (
          <CamerasTab />
        )}
      </main>

      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-between">
        {/* SOW-110: Different footer content per tab */}
        {activeTab === 'devices' ? (
          <>
            {/* Left: Scan Mode Toggle */}
            <div
              className="flex gap-2"
              role="radiogroup"
              aria-label="Scan mode"
              data-testid="scan-mode-toggle"
            >
              <button
                type="button"
                role="radio"
                aria-checked={scanMode === 'known'}
                onClick={() => setScanMode('known')}
                disabled={scanState === 'scanning'}
                className={`
                  px-4 py-2 rounded-lg min-h-[44px] flex flex-col items-center
                  transition-all focus-ring
                  ${scanState === 'scanning' ? 'opacity-50 cursor-not-allowed' : ''}
                  ${scanMode === 'known' ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}
                `}
                data-testid="scan-mode-known"
              >
                <span className="font-bold">KNOWN</span>
                <span className="text-xs opacity-80">{transformedKnownDevices.length} devices</span>
              </button>
              <button
                type="button"
                role="radio"
                aria-checked={scanMode === 'wide'}
                onClick={() => setScanMode('wide')}
                disabled={scanState === 'scanning'}
                className={`
                  px-4 py-2 rounded-lg min-h-[44px] flex flex-col items-center
                  transition-all focus-ring
                  ${scanState === 'scanning' ? 'opacity-50 cursor-not-allowed' : ''}
                  ${scanMode === 'wide' ? 'bg-blue-600 text-white' : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}
                `}
                data-testid="scan-mode-wide"
              >
                <span className="font-bold">WIDE</span>
                <span className="text-xs opacity-80">10.42.0.1-255</span>
              </button>
            </div>

            {/* Right: Action Buttons */}
            <div className="flex items-center gap-4">
              <button
                type="button"
                onClick={repollSelected}
                disabled={scanState !== 'idle' || !selectedIp}
                className={`
                  w-[140px] h-[60px] rounded-xl font-bold text-lg
                  transition-all focus-ring btn-press
                  ${scanState !== 'idle' || !selectedIp ? 'bg-gray-700 text-gray-400 opacity-50 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'}
                `}
                aria-label="Re-poll selected device"
                data-testid="repoll-button"
              >
                RE-POLL
              </button>

              {/* SOW-030: LIVE PING button (renamed from OPEN WATCH VIEW) */}
              <button
                type="button"
                onClick={openWatchView}
                disabled={scanState === 'scanning'}
                className={`
                  w-[160px] h-[60px] rounded-xl font-bold text-lg
                  transition-all focus-ring btn-press
                  ${scanState === 'scanning' ? 'bg-gray-700 text-gray-400 opacity-50 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'}
                `}
                aria-label="Open Live Ping monitor"
                data-testid="live-ping-button"
              >
                LIVE PING
              </button>

              {/* SCAN ALL / CANCEL button */}
              {scanState === 'scanning' ? (
                <button
                  type="button"
                  onClick={cancelScan}
                  className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-red-600 hover:bg-red-700 transition-all focus-ring btn-press"
                  aria-label="Cancel scan"
                  data-testid="cancel-scan-button"
                >
                  CANCEL
                </button>
              ) : (
                <button
                  type="button"
                  onClick={scanAll}
                  className="w-[160px] h-[60px] rounded-xl font-bold text-lg bg-green-600 hover:bg-green-700 transition-all focus-ring btn-press"
                  aria-label="Scan all devices"
                  data-testid="scan-all-button"
                >
                  SCAN ALL
                </button>
              )}
            </div>
          </>
        ) : (
          <>
            {/* Camera tab footer - minimal, scan controls are in CamerasTab */}
            <div />
            <div className="text-gray-500 text-sm">go2rtc proxy on port 1984</div>
          </>
        )}
      </footer>

      {/* SOW-030: Live Ping Popup with configurable controls */}
      <LivePingPopup
        isOpen={isWatchViewOpen}
        watchedDevices={watchedDevices}
        availableDevices={availableDevices}
        watchedIds={watchedIds}
        onToggleWatch={toggleWatch}
        onClearHistory={clearHistory}
        onClose={closeWatchView}
        pingRate={pingRate}
        onPingRateChange={setPingRate}
        windowSize={windowSize}
        onWindowSizeChange={setWindowSize}
        yAxisState={yAxisState}
        onYAxisChange={setYAxisState}
      />
    </PageLayout>
  );
}
