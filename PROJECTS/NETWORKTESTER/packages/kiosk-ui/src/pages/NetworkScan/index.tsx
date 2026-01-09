// SOW-007 + SOW-022: Network Scan Page with Watch Mode

import { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { usePingWatcher } from '../../hooks/usePingWatcher';
import { PageLayout } from '../../components/layout/PageLayout';
import {
  DeviceTable,
  ProgressBar,
  WatchStatus,
  SummaryBar,
  WatchViewPopup,
  type DeviceResult,
  type DeviceStatus,
} from '../../components/NetworkScan';
import { api } from '../../api/kiosk-backend';

type ScanState = 'idle' | 'scanning' | 'watching';

const KNOWN_DEVICES: Omit<DeviceResult, 'status' | 'pingMs'>[] = [
  { ip: '10.42.0.1', name: 'Controller PC', type: 'controller', ports: [] },
  { ip: '10.42.0.10', name: 'Robot TCP-RS485', type: 'serial', ports: [{ port: 1002, open: true }, { port: 1003, open: true }] },
  { ip: '10.42.0.11', name: 'Front Camera', type: 'camera', ports: [{ port: 554, open: true }, { port: 8554, open: true }] },
  { ip: '10.42.0.12', name: 'Payload Camera', type: 'camera', ports: [{ port: 554, open: true }] },
  { ip: '10.42.0.13', name: 'Rear Camera', type: 'camera', ports: [{ port: 554, open: true }] },
  { ip: '10.42.0.20', name: 'Auxiliary TCP-Serial', type: 'serial', ports: [{ port: 1002, open: true }] },
  { ip: '10.42.0.50', name: 'Kiosk Pi', type: 'kiosk', ports: [{ port: 3001, open: true }] },
  { ip: '10.42.0.51', name: 'Agent Pi', type: 'agent', ports: [{ port: 8080, open: true }] },
  { ip: '10.42.0.100', name: 'Magneto (LattePanda)', type: 'compute', ports: [] },
  { ip: '10.42.0.101', name: 'Magneto Femto', type: 'camera', ports: [] },
  { ip: '10.42.0.111', name: 'Scope 4K Femto', type: 'camera', ports: [{ port: 1002, open: true }, { port: 1003, open: true }] },
  { ip: '10.42.0.113', name: 'Monic PWM PCB', type: 'control', ports: [{ port: 1002, open: true }] },
  { ip: '10.42.0.201', name: 'Argus Lidar', type: 'lidar', ports: [{ port: 2368, open: true }, { port: 56300, open: true }] },
  { ip: '10.42.0.202', name: 'Argus TCP2Serial/IMU', type: 'serial', ports: [{ port: 1002, open: true }, { port: 1003, open: true }] },
  { ip: '10.42.0.205', name: 'Sonobotics UT Module', type: 'sensor', ports: [] },
  { ip: '10.42.0.206', name: 'Thornetix UT Module', type: 'sensor', ports: [{ port: 3134, open: true }] },
];

function initializeDevices(): DeviceResult[] {
  return KNOWN_DEVICES.map((d) => ({
    ...d,
    status: 'offline' as DeviceStatus,
    pingMs: null,
  }));
}

export default function NetworkScan() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();

  const [scanState, setScanState] = useState<ScanState>('idle');
  const [devices, setDevices] = useState<DeviceResult[]>(initializeDevices);
  const [selectedIp, setSelectedIp] = useState<string | null>(null);
  const [scanProgress, setScanProgress] = useState({ current: 0, total: 0 });
  const [lastScanTime, setLastScanTime] = useState<string | null>(null);
  const [watchPollCount, setWatchPollCount] = useState(0);
  const [watchLastResult, setWatchLastResult] = useState<DeviceStatus | null>(null);
  const [watchSecondsAgo, setWatchSecondsAgo] = useState(0);
  const [showOnlineOnly, setShowOnlineOnly] = useState(true);

  // SOW-022: Watch mode hook
  const {
    watchedDevices,
    watchedIds,
    isWatchViewOpen,
    toggleWatch,
    openWatchView,
    closeWatchView,
    clearHistory,
  } = usePingWatcher();

  const stopRequestedRef = useRef(false);
  const watchIntervalRef = useRef<number | null>(null);

  const isAgentConnected = agentStatus?.status === 'connected';

  useEffect(() => {
    return () => {
      if (watchIntervalRef.current) {
        clearInterval(watchIntervalRef.current);
      }
    };
  }, []);

  const updateDevice = useCallback((ip: string, updates: Partial<DeviceResult>) => {
    setDevices((prev) =>
      prev.map((d) => (d.ip === ip ? { ...d, ...updates } : d))
    );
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
      // Device unreachable or scan failed
      return {
        ...device,
        status: 'offline',
        pingMs: null,
      };
    }
  }, []);

  const scanAll = useCallback(async () => {
    setScanState('scanning');
    stopRequestedRef.current = false;
    setScanProgress({ current: 0, total: devices.length });

    for (let i = 0; i < devices.length; i++) {
      if (stopRequestedRef.current) break;

      setScanProgress({ current: i + 1, total: devices.length });
      const result = await scanDevice(devices[i]);
      updateDevice(result.ip, result);

      await new Promise((resolve) => setTimeout(resolve, 100));
    }

    setScanState('idle');
    setLastScanTime(new Date().toLocaleTimeString());
  }, [devices, scanDevice, updateDevice]);

  const repollSelected = useCallback(async () => {
    if (!selectedIp) return;

    const device = devices.find((d) => d.ip === selectedIp);
    if (!device) return;

    setScanState('scanning');
    setScanProgress({ current: 0, total: 1 });

    const result = await scanDevice(device);
    updateDevice(result.ip, result);

    setScanProgress({ current: 1, total: 1 });
    setScanState('idle');
    setLastScanTime(new Date().toLocaleTimeString());
  }, [selectedIp, devices, scanDevice, updateDevice]);

  const startWatch = useCallback(async () => {
    if (!selectedIp) return;

    setScanState('watching');
    stopRequestedRef.current = false;
    setWatchPollCount(0);
    setWatchSecondsAgo(0);

    const device = devices.find((d) => d.ip === selectedIp);
    if (!device) return;

    const pollDevice = async () => {
      if (stopRequestedRef.current) return;

      const result = await scanDevice(device);
      updateDevice(result.ip, result);
      setWatchLastResult(result.status);
      setWatchPollCount((c) => c + 1);
      setWatchSecondsAgo(0);
    };

    await pollDevice();

    watchIntervalRef.current = window.setInterval(async () => {
      if (stopRequestedRef.current) {
        if (watchIntervalRef.current) {
          clearInterval(watchIntervalRef.current);
        }
        setScanState('idle');
        return;
      }
      await pollDevice();
    }, 1500);

    const timeTracker = window.setInterval(() => {
      if (stopRequestedRef.current) {
        clearInterval(timeTracker);
        return;
      }
      setWatchSecondsAgo((s) => s + 0.1);
    }, 100);
  }, [selectedIp, devices, scanDevice, updateDevice]);

  const stopScan = useCallback(() => {
    stopRequestedRef.current = true;
    if (watchIntervalRef.current) {
      clearInterval(watchIntervalRef.current);
      watchIntervalRef.current = null;
    }
    setScanState('idle');
  }, []);

  const handleBack = () => {
    stopScan();
    navigate('/');
  };

  const selectedDevice = devices.find((d) => d.ip === selectedIp);
  const summary = {
    online: devices.filter((d) => d.status === 'online').length,
    degraded: devices.filter((d) => d.status === 'degraded').length,
    offline: devices.filter((d) => d.status === 'offline').length,
    unknown: devices.filter((d) => d.status === 'unknown').length,
    total: devices.length,
  };

  // Filter devices based on toggle
  const filteredDevices = showOnlineOnly
    ? devices.filter((d) => d.status === 'online' || d.status === 'degraded')
    : devices;

  const watchCount = watchedIds.size;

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

        <h1 className="text-xl font-bold">NETWORK SCAN</h1>

        <div className="flex items-center gap-2 min-w-[250px] justify-end">
          <span className="text-gray-400">Agent:</span>
          <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
            ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
        </div>
      </header>

      <main className="flex-1 min-h-0 p-4 space-y-3 overflow-auto touch-scroll">
        <div className="flex items-center justify-between">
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
              ${showOnlineOnly
                ? 'bg-green-600 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'}
            `}
            aria-pressed={showOnlineOnly}
            data-testid="online-only-toggle"
          >
            {showOnlineOnly ? '● ONLINE ONLY' : '○ SHOW ALL'}
          </button>
        </div>

        <DeviceTable
          devices={filteredDevices}
          selectedIp={selectedIp}
          onSelect={setSelectedIp}
          scanning={scanState === 'scanning'}
          watchedIds={watchedIds}
          onToggleWatch={toggleWatch}
        />

        <WatchStatus
          visible={scanState === 'watching'}
          deviceIp={selectedIp}
          deviceName={selectedDevice?.name || null}
          pollCount={watchPollCount}
          lastResult={watchLastResult}
          secondsAgo={watchSecondsAgo}
        />

        <SummaryBar {...summary} />

        {/* SOW-022: Watch count indicator */}
        {watchCount > 0 && (
          <div className="text-sm text-gray-400" data-testid="watch-count">
            {watchCount} device{watchCount !== 1 ? 's' : ''} being watched
          </div>
        )}
      </main>

      <footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-end gap-4">
        {/* SOW-022: Open Watch View Button */}
        <button
          type="button"
          onClick={openWatchView}
          disabled={watchCount === 0}
          className={`
            w-[220px] h-[60px] rounded-xl font-bold text-lg
            transition-all focus-ring btn-press
            ${watchCount === 0
              ? 'bg-gray-700 text-gray-400 opacity-50 cursor-not-allowed'
              : 'bg-blue-600 hover:bg-blue-700'}
          `}
          aria-label={`Open watch view with ${watchCount} devices`}
          data-testid="open-watch-view-button"
        >
          OPEN WATCH VIEW{watchCount > 0 ? ` (${watchCount})` : ''}
        </button>

        <button
          type="button"
          onClick={stopScan}
          disabled={scanState === 'idle'}
          className={`
            w-[120px] h-[60px] rounded-xl font-bold text-lg
            transition-all focus-ring btn-press
            ${scanState === 'idle' ? 'bg-gray-700 text-gray-400 cursor-not-allowed' : 'bg-red-600 hover:bg-red-700'}
          `}
          aria-label="Stop scan"
          data-testid="stop-button"
        >
          STOP
        </button>

        <button
          type="button"
          onClick={scanState === 'watching' ? stopScan : startWatch}
          disabled={!selectedIp && scanState !== 'watching'}
          aria-pressed={scanState === 'watching'}
          className={`
            w-[140px] h-[60px] rounded-xl font-bold text-lg
            transition-all focus-ring btn-press
            ${!selectedIp && scanState !== 'watching'
              ? 'bg-gray-700 text-gray-400 cursor-not-allowed'
              : scanState === 'watching'
                ? 'bg-green-600 hover:bg-green-700'
                : 'bg-purple-600 hover:bg-purple-700'}
          `}
          aria-label={scanState === 'watching' ? 'Stop watching' : 'Watch selected device'}
          data-testid="watch-button"
        >
          {scanState === 'watching' ? 'WATCHING' : 'WATCH'}
        </button>

        <button
          type="button"
          onClick={repollSelected}
          disabled={scanState !== 'idle' || !selectedIp}
          className={`
            w-[140px] h-[60px] rounded-xl font-bold text-lg
            transition-all focus-ring btn-press
            ${scanState !== 'idle' || !selectedIp ? 'bg-gray-700 text-gray-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'}
          `}
          aria-label="Re-poll selected device"
          data-testid="repoll-button"
        >
          RE-POLL
        </button>

        <button
          type="button"
          onClick={scanAll}
          disabled={scanState !== 'idle'}
          className={`
            w-[160px] h-[60px] rounded-xl font-bold text-lg
            transition-all focus-ring btn-press
            ${scanState !== 'idle' ? 'bg-gray-700 text-gray-400 cursor-not-allowed' : 'bg-green-600 hover:bg-green-700'}
          `}
          aria-label="Scan all devices"
          data-testid="scan-all-button"
        >
          SCAN ALL
        </button>
      </footer>

      {/* SOW-022: Watch View Popup */}
      <WatchViewPopup
        isOpen={isWatchViewOpen}
        watchedDevices={watchedDevices}
        onClearHistory={clearHistory}
        onClose={closeWatchView}
      />
    </PageLayout>
  );
}
