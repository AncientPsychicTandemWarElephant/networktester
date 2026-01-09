// SOW-022: Ping Watcher Hook

import { useState, useCallback, useRef, useEffect } from 'react';
import type { WatchedDevice, PingDataPoint } from '../components/NetworkScan/types';
import { calculateStats, WATCH_COLORS } from '../components/NetworkScan/types';
import { api } from '../api/kiosk-backend';

interface DeviceInfo {
  ip: string;
  name: string;
}

const PING_INTERVAL = 1000; // 1 second
const HISTORY_WINDOW = 60; // 60 seconds

export interface UsePingWatcherReturn {
  watchedDevices: WatchedDevice[];
  watchedIds: Set<string>;
  isWatchViewOpen: boolean;
  toggleWatch: (device: DeviceInfo) => void;
  openWatchView: () => void;
  closeWatchView: () => void;
  clearHistory: () => void;
}

export function usePingWatcher(): UsePingWatcherReturn {
  const [watchedIds, setWatchedIds] = useState<Set<string>>(new Set());
  const [pingHistory, setPingHistory] = useState<Map<string, PingDataPoint[]>>(new Map());
  const [deviceInfo, setDeviceInfo] = useState<Map<string, DeviceInfo>>(new Map());
  const [isWatchViewOpen, setIsWatchViewOpen] = useState(false);

  const intervalRef = useRef<number | null>(null);

  // Ping a single device
  const pingDevice = useCallback(async (ip: string): Promise<number | null> => {
    try {
      const response = await api.get(`/devices/scan/${ip}`, {
        timeout: 2000,
      });
      return response.data.ping_ms ?? response.data.pingMs ?? null;
    } catch {
      return null;
    }
  }, []);

  // Add a ping data point
  const addPingDataPoint = useCallback((ip: string, point: PingDataPoint) => {
    setPingHistory((prev) => {
      const newMap = new Map(prev);
      const history = newMap.get(ip) || [];
      const cutoff = Date.now() - HISTORY_WINDOW * 1000;

      // Add new point and trim old data
      const updated = [...history.filter((p) => p.timestamp >= cutoff), point];
      newMap.set(ip, updated);
      return newMap;
    });
  }, []);

  // Start/stop ping interval based on watched devices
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

    // Initial ping
    doPing();

    // Set up interval
    intervalRef.current = window.setInterval(doPing, PING_INTERVAL);

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [watchedIds, pingDevice, addPingDataPoint]);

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
  };
}
