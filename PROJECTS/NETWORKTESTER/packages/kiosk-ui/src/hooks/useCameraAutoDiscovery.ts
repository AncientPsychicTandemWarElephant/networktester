/**
 * SOW-113: Camera Auto-Discovery Hook
 *
 * Provides state and actions for automatic camera discovery across subnets.
 */

import { useState, useCallback } from 'react';
import { api } from '../api/kiosk-backend';

export interface AutoDiscoveryResult {
  success: boolean;
  cameraIp: string | null;
  cameraSubnet: string | null;
  interface: string;
  cameraInfo: {
    sensorName?: string;
    firmware?: string;
    resolution?: string;
  } | null;
  stepsLog: string[];
}

export function useCameraAutoDiscovery() {
  const [isDiscovering, setIsDiscovering] = useState(false);
  const [result, setResult] = useState<AutoDiscoveryResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const startAutoDiscovery = useCallback(async () => {
    setIsDiscovering(true);
    setError(null);
    setResult(null);

    try {
      const response = await api.post('/cameras/auto-discover', {}, {
        timeout: 60000, // Auto-discovery can take a while
      });

      // Map snake_case API response to camelCase TypeScript interface
      const rawCameraInfo = response.data.camera_info;
      setResult({
        success: response.data.success,
        cameraIp: response.data.camera_ip,
        cameraSubnet: response.data.camera_subnet,
        interface: response.data.interface,
        cameraInfo: rawCameraInfo ? {
          sensorName: rawCameraInfo.sensor_name,
          firmware: rawCameraInfo.firmware,
          resolution: rawCameraInfo.resolution,
        } : null,
        stepsLog: response.data.steps_log,
      });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Auto-discovery failed');
    } finally {
      setIsDiscovering(false);
    }
  }, []);

  const configureSubnet = useCallback(async (
    iface: string,
    subnet: string,
    ipSuffix: number = 1
  ) => {
    try {
      await api.post('/cameras/configure-subnet', {
        interface: iface,
        subnet: subnet,
        ip_suffix: ipSuffix,
      });
      return true;
    } catch (err: any) {
      console.error('Failed to configure subnet:', err.response?.data?.message || err.message);
      return false;
    }
  }, []);

  const clearResult = useCallback(() => {
    setResult(null);
    setError(null);
  }, []);

  return {
    isDiscovering,
    result,
    error,
    startAutoDiscovery,
    configureSubnet,
    clearResult,
  };
}
