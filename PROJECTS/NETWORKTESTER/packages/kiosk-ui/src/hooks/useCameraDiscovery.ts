/**
 * SOW-110: Camera Discovery Hook (REQ-6)
 *
 * Provides camera discovery functionality with subnet scanning.
 */

import { useState, useCallback } from 'react';
import { api } from '../api/kiosk-backend';

export interface DiscoveredCamera {
  ip: string;
  rtspPort: number | null;
  httpPort: number | null;
  rtspPath: string | null;
  name: string | null;
  isReachable: boolean;
  // SOW-112: Additional camera properties from API
  isVerified?: boolean;
  manufacturer?: string;
  sensorName?: string;
  firmware?: string;
  resolution?: string;
  streamUrls?: string[];
}

export interface Subnet {
  interface: string;
  subnet: string;
  ip: string;
}

export interface ScanProgress {
  current: number;
  total: number;
  camerasFound: number;
  isComplete: boolean;
}

export interface UseCameraDiscoveryReturn {
  cameras: DiscoveredCamera[];
  subnets: Subnet[];
  isScanning: boolean;
  progress: ScanProgress | null;
  error: string | null;
  fetchSubnets: () => Promise<void>;
  startScan: (subnet: string, start?: number, end?: number) => Promise<void>;
  cancelScan: () => Promise<void>;
  addCamera: (camera: DiscoveredCamera) => void;
}

export function useCameraDiscovery(): UseCameraDiscoveryReturn {
  const [cameras, setCameras] = useState<DiscoveredCamera[]>([]);
  const [subnets, setSubnets] = useState<Subnet[]>([]);
  const [isScanning, setIsScanning] = useState(false);
  const [progress, setProgress] = useState<ScanProgress | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchSubnets = useCallback(async () => {
    try {
      const response = await api.get('/cameras/subnets');
      setSubnets(response.data.subnets || []);
    } catch (err) {
      setError('Failed to fetch network interfaces');
    }
  }, []);

  const startScan = useCallback(async (subnet: string, start = 1, end = 254) => {
    setIsScanning(true);
    setError(null);
    setCameras([]);

    try {
      await api.post('/cameras/scan', { subnet, start, end });

      // Poll for progress
      const pollInterval = setInterval(async () => {
        try {
          const progressRes = await api.get('/cameras/scan/progress');
          const prog = progressRes.data;

          setProgress({
            current: prog.current,
            total: prog.total,
            camerasFound: prog.cameras_found,
            isComplete: prog.is_complete,
          });

          if (prog.is_complete) {
            clearInterval(pollInterval);
            setIsScanning(false);

            // Fetch final camera list
            const camerasRes = await api.get('/cameras/discovered');
            setCameras(
              camerasRes.data.map((c: Record<string, unknown>) => ({
                ip: c.ip as string,
                rtspPort: c.rtsp_port as number | null,
                httpPort: c.http_port as number | null,
                rtspPath: c.rtsp_path as string | null,
                name: c.name as string | null,
                isReachable: c.is_reachable as boolean,
              }))
            );
          }
        } catch {
          clearInterval(pollInterval);
          setIsScanning(false);
        }
      }, 500);
    } catch (err) {
      setError('Failed to start scan');
      setIsScanning(false);
    }
  }, []);

  const cancelScan = useCallback(async () => {
    try {
      await api.post('/cameras/scan/cancel');
      setIsScanning(false);
    } catch {
      // Ignore errors
    }
  }, []);

  const addCamera = useCallback((camera: DiscoveredCamera) => {
    setCameras(prev => {
      // Don't add duplicates
      if (prev.some(c => c.ip === camera.ip)) {
        return prev;
      }
      return [...prev, camera];
    });
  }, []);

  return {
    cameras,
    subnets,
    isScanning,
    progress,
    error,
    fetchSubnets,
    startScan,
    cancelScan,
    addCamera,
  };
}
