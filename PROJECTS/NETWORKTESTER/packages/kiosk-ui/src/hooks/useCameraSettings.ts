/**
 * SOW-112: Camera Settings Hook
 *
 * Provides state and actions for reading and writing camera settings.
 */

import { useState, useCallback, useEffect } from 'react';
import { api } from '../api/kiosk-backend';

export interface CameraInfoSettings {
  sensorName: string;
  sensorWidth: number;
  sensorHeight: number;
  fps: number;
  firmware: string;
}

export interface CameraNetworkSettings {
  ip: string;
  subnet: string;
  gateway: string;
  dns: string;
  rtspPort: number;
  httpPort: number;
  dhcp: boolean;
}

export interface CameraVideoSettings {
  stream1Url: string;
  stream2Url: string;
  stream3Url: string;
  codec: string;
  bitrate: number;
  resolution: string;
}

export interface CameraOsdSettings {
  cameraName: string;
  showDate: boolean;
  dateFormat: string;
  showName: boolean;
  position: string;
}

export interface CameraSettings {
  info: CameraInfoSettings;
  network: CameraNetworkSettings;
  video: CameraVideoSettings;
  osd: CameraOsdSettings;
}

export function useCameraSettings(cameraIp: string | null, httpPort: number = 80) {
  const [settings, setSettings] = useState<CameraSettings | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const fetchSettings = useCallback(async () => {
    if (!cameraIp) {
      setSettings(null);
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await api.get(`/cameras/${cameraIp}/settings`, {
        params: { port: httpPort },
        timeout: 10000,
      });

      setSettings(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to fetch settings');
      setSettings(null);
    } finally {
      setIsLoading(false);
    }
  }, [cameraIp, httpPort]);

  // Fetch settings when camera changes
  useEffect(() => {
    if (cameraIp) {
      fetchSettings();
    } else {
      setSettings(null);
      setError(null);
    }
  }, [cameraIp, fetchSettings]);

  const updateSettings = useCallback(async (
    section: keyof CameraSettings,
    values: Partial<any>
  ): Promise<boolean> => {
    if (!cameraIp) return false;

    setIsSaving(true);
    setError(null);

    try {
      await api.put(`/cameras/${cameraIp}/settings/${section}`, values, {
        params: { port: httpPort },
        timeout: 10000,
      });

      // Refresh settings after update
      await fetchSettings();
      return true;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to save settings');
      return false;
    } finally {
      setIsSaving(false);
    }
  }, [cameraIp, httpPort, fetchSettings]);

  const rebootCamera = useCallback(async (): Promise<boolean> => {
    if (!cameraIp) return false;

    try {
      await api.post(`/cameras/${cameraIp}/reboot`, null, {
        params: { port: httpPort },
        timeout: 10000,
      });
      return true;
    } catch (err: any) {
      // Timeout is expected during reboot
      if (err.code === 'ECONNABORTED' || err.message?.includes('timeout')) {
        return true;
      }
      setError(err.response?.data?.detail || 'Failed to reboot camera');
      return false;
    }
  }, [cameraIp, httpPort]);

  return {
    settings,
    isLoading,
    error,
    refetch: fetchSettings,
    updateSettings,
    isSaving,
    rebootCamera,
  };
}
