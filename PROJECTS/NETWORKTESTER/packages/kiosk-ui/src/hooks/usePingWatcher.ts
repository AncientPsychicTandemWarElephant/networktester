// SOW-022 + SOW-030: Ping Watcher Hook with configurable rate, window, and Y-axis

import { useState, useCallback, useRef, useEffect } from 'react';
import type {
  WatchedDevice,
  PingDataPoint,
  PingRate,
  WindowSize,
  YAxisState,
} from '../components/NetworkScan/types';
import { calculateStats, WATCH_COLORS } from '../components/NetworkScan/types';
// SOW-101: Use query hook instead of direct API call
import { useScanDevice } from '../api/queries/devices';

interface DeviceInfo {
  ip: string;
  name: string;
}

// SOW-030: Buffer 5 minutes to support all window sizes
const HISTORY_BUFFER = 300; // 5 minutes in seconds

export interface UsePingWatcherReturn {
  // Existing
  watchedDevices: WatchedDevice[];
  watchedIds: Set<string>;
  isWatchViewOpen: boolean;
  toggleWatch: (device: DeviceInfo) => void;
  openWatchView: () => void;
  closeWatchView: () => void;
  clearHistory: () => void;
  // SOW-030: New controls
  pingRate: PingRate;
  setPingRate: (rate: PingRate) => void;
  windowSize: WindowSize;
  setWindowSize: (size: WindowSize) => void;
  yAxisState: YAxisState;
  setYAxisState: (state: YAxisState) => void;
}

export function usePingWatcher(): UsePingWatcherReturn {
  const [watchedIds, setWatchedIds] = useState<Set<string>>(new Set());
  const [pingHistory, setPingHistory] = useState<Map<string, PingDataPoint[]>>(new Map());
  const [deviceInfo, setDeviceInfo] = useState<Map<string, DeviceInfo>>(new Map());
  const [isWatchViewOpen, setIsWatchViewOpen] = useState(false);

  // SOW-030: Configurable ping rate, window size, and Y-axis
  const [pingRate, setPingRate] = useState<PingRate>(2000);
  const [windowSize, setWindowSize] = useState<WindowSize>(60);
  const [yAxisState, setYAxisState] = useState<YAxisState>({
    mode: 'auto',
    fixedMax: 50,
  });

  const intervalRef = useRef<number | null>(null);

  // SOW-101: Use query hook for device scanning
  const scanDevice = useScanDevice();

  // Ping a single device using the query hook mutation
  const pingDevice = useCallback(async (ip: string): Promise<number | null> => {
    try {
      const result = await scanDevice.mutateAsync(ip);
      return result.latency ?? null;
    } catch {
      return null;
    }
  }, [scanDevice]);

  // Add a ping data point
  const addPingDataPoint = useCallback((ip: string, point: PingDataPoint) => {
    setPingHistory((prev) => {
      const newMap = new Map(prev);
      const history = newMap.get(ip) || [];
      const cutoff = Date.now() - HISTORY_BUFFER * 1000;

      // Add new point and trim old data
      const updated = [...history.filter((p) => p.timestamp >= cutoff), point];
      newMap.set(ip, updated);
      return newMap;
    });
  }, []);

  // Start/stop ping interval based on watched devices and ping rate
  // SOW-030: Restart interval when pingRate changes
  useEffect(() => {
    if (watchedIds.size === 0) {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      return;
    }

    const doPing = async () => {
      const ids = Array.from(watchedIds);
      await Promise.all(
        ids.map(async (ip) => {
          const latencyMs = await pingDevice(ip);
          addPingDataPoint(ip, {
            timestamp: Date.now(),
            latencyMs,
          });
        })
      );
    };

    // Clear existing interval before starting new one
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
    }

    // Initial ping
    doPing();

    // Set up interval with current pingRate
    intervalRef.current = window.setInterval(doPing, pingRate);

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [watchedIds, pingRate, pingDevice, addPingDataPoint]);

  // Toggle watch for a device
  const toggleWatch = useCallback((device: DeviceInfo) => {
    setWatchedIds((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(device.ip)) {
        newSet.delete(device.ip);
      } else if (newSet.size < 10) {
        // Max 10 devices
        newSet.add(device.ip);
        setDeviceInfo((prevInfo) => {
          const newInfo = new Map(prevInfo);
          newInfo.set(device.ip, device);
          return newInfo;
        });
      }
      return newSet;
    });
  }, []);

  // Open watch view popup
  const openWatchView = useCallback(() => {
    setIsWatchViewOpen(true);
  }, []);

  // Close watch view popup
  const closeWatchView = useCallback(() => {
    setIsWatchViewOpen(false);
  }, []);

  // Clear all history
  const clearHistory = useCallback(() => {
    setPingHistory(new Map());
  }, []);

  // Build watched devices array with stats
  const watchedDevices: WatchedDevice[] = Array.from(watchedIds).map((ip, index) => {
    const info = deviceInfo.get(ip) || { ip, name: ip };
    const history = pingHistory.get(ip) || [];
    const stats = calculateStats(history);

    return {
      id: ip,
      name: info.name,
      ip,
      color: WATCH_COLORS[index % WATCH_COLORS.length],
      pingHistory: history,
      stats,
    };
  });

  return {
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
  };
}
