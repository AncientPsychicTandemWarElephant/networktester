/**
 * SOW-109: USB Status Hook
 *
 * Monitors USB device status for export functionality.
 */

import { useState, useEffect, useCallback } from 'react';
import { api } from '../api/kiosk-backend';

export interface USBDevice {
  devicePath: string;
  mountPoint: string | null;
  label: string | null;
  filesystem: string | null;
  totalBytes: number;
  freeBytes: number;
  state: 'not_present' | 'detected' | 'mounting' | 'mounted' | 'error';
  error: 'none' | 'unreadable_filesystem' | 'mount_failed' | 'write_protected' | 'permission_denied';
  isWritable: boolean;
  vendor: string | null;
  model: string | null;
}

export interface UseUSBStatusReturn {
  devices: USBDevice[];
  primaryDevice: USBDevice | null;
  hasWritableDevice: boolean;
  isLoading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  ejectDevice: (devicePath: string) => Promise<boolean>;
  formatFreeSpace: (bytes: number) => string;
  getStatusMessage: (device: USBDevice) => string;
}

export function useUSBStatus(): UseUSBStatusReturn {
  const [devices, setDevices] = useState<USBDevice[]>([]);
  const [hasWritableDevice, setHasWritableDevice] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const response = await api.get('/usb/status');
      const data = response.data;

      setDevices(
        (data.devices || []).map((d: Record<string, unknown>) => ({
          devicePath: d.device_path as string,
          mountPoint: d.mount_point as string | null,
          label: d.label as string | null,
          filesystem: d.filesystem as string | null,
          totalBytes: d.total_bytes as number,
          freeBytes: d.free_bytes as number,
          state: d.state as USBDevice['state'],
          error: d.error as USBDevice['error'],
          isWritable: d.is_writable as boolean,
          vendor: d.vendor as string | null,
          model: d.model as string | null,
        }))
      );
      setHasWritableDevice(data.has_writable_device || false);
      setError(null);
    } catch (err) {
      setError('Failed to get USB status');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, 2000); // Poll every 2 seconds
    return () => clearInterval(interval);
  }, [refresh]);

  const ejectDevice = useCallback(
    async (devicePath: string) => {
      try {
        const encodedPath = encodeURIComponent(devicePath);
        await api.post(`/usb/${encodedPath}/eject`);
        await refresh();
        return true;
      } catch {
        return false;
      }
    },
    [refresh]
  );

  const formatFreeSpace = useCallback((bytes: number): string => {
    if (bytes >= 1024 * 1024 * 1024) {
      return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
    }
    return `${(bytes / (1024 * 1024)).toFixed(0)} MB`;
  }, []);

  const getStatusMessage = useCallback(
    (device: USBDevice): string => {
      switch (device.error) {
        case 'unreadable_filesystem':
          return `Unsupported format: ${device.filesystem || 'unknown'}`;
        case 'mount_failed':
          return 'Failed to mount device';
        case 'write_protected':
          return 'Device is write-protected';
        case 'permission_denied':
          return 'Permission denied';
        default:
          if (device.state === 'mounted' && device.isWritable) {
            return `Ready - ${formatFreeSpace(device.freeBytes)} free`;
          }
          return device.state;
      }
    },
    [formatFreeSpace]
  );

  return {
    devices,
    primaryDevice: devices.find((d) => d.state === 'mounted' && d.isWritable) || null,
    hasWritableDevice,
    isLoading,
    error,
    refresh,
    ejectDevice,
    formatFreeSpace,
    getStatusMessage,
  };
}
