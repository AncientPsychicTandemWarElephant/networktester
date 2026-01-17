/**
 * SOW-110: Camera Stream Hook (REQ-7)
 *
 * Manages camera stream connections via go2rtc.
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import { api } from '../api/kiosk-backend';

export interface StreamInfo {
  cameraId: string;
  streamUrl: string;
  webrtcUrl: string;
}

export interface CameraCredentials {
  username: string;
  password: string;
}

export interface UseCameraStreamReturn {
  activeStream: StreamInfo | null;
  isLoading: boolean;
  error: string | null;
  needsAuth: boolean;
  pendingCamera: { ip: string; port: number; path: string } | null;
  startStream: (
    cameraId: string,
    ip: string,
    port?: number,
    path?: string,
    username?: string,
    password?: string
  ) => Promise<void>;
  stopStream: () => Promise<void>;
  submitCredentials: (username: string, password: string) => Promise<void>;
  cancelAuth: () => void;
  clearCredentials: (ip?: string) => void;
}

export function useCameraStream(): UseCameraStreamReturn {
  const [activeStream, setActiveStream] = useState<StreamInfo | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsAuth, setNeedsAuth] = useState(false);
  const [pendingCamera, setPendingCamera] = useState<{
    ip: string;
    port: number;
    path: string;
    cameraId: string;
  } | null>(null);

  // Use ref for credential cache to avoid re-renders on cache updates
  const credentialCacheRef = useRef<Map<string, CameraCredentials>>(new Map());

  // Clean up credentials on unmount (security: don't persist beyond session)
  useEffect(() => {
    return () => {
      credentialCacheRef.current.clear();
    };
  }, []);

  const startStream = useCallback(
    async (
      cameraId: string,
      ip: string,
      port: number = 554,
      path: string = '/',
      username?: string,
      password?: string
    ) => {
      setIsLoading(true);
      setError(null);
      setNeedsAuth(false);

      // Check credential cache first
      const cached = credentialCacheRef.current.get(ip);
      const finalUsername = username ?? cached?.username;
      const finalPassword = password ?? cached?.password;

      // Cache credentials if provided (for "remember this session")
      if (username && password) {
        credentialCacheRef.current.set(ip, { username, password });
      }

      try {
        const response = await api.post('/streams/start', {
          camera_id: cameraId,
          ip,
          port,
          path,
          username: finalUsername,
          password: finalPassword,
        });

        setActiveStream({
          cameraId: response.data.camera_id,
          streamUrl: response.data.stream_url,
          webrtcUrl: response.data.webrtc_url,
        });
      } catch (err: unknown) {
        const errorObj = err as { response?: { data?: { detail?: string }; status?: number } };
        const detail = errorObj.response?.data?.detail || 'Failed to start stream';
        const status = errorObj.response?.status;

        // Check if auth is needed (401 or specific error message)
        if (status === 401 || detail.toLowerCase().includes('unauthorized')) {
          setNeedsAuth(true);
          setPendingCamera({ ip, port, path, cameraId });
        } else {
          setError(detail);
        }
      } finally {
        setIsLoading(false);
      }
    },
    []
  );

  const stopStream = useCallback(async () => {
    if (!activeStream) return;

    try {
      await api.delete(`/streams/${activeStream.cameraId}`);
    } catch {
      // Ignore errors
    }

    setActiveStream(null);
  }, [activeStream]);

  const submitCredentials = useCallback(
    async (username: string, password: string) => {
      if (!pendingCamera) return;

      // Cache credentials
      credentialCacheRef.current.set(pendingCamera.ip, { username, password });

      // Retry stream with credentials
      await startStream(
        pendingCamera.cameraId,
        pendingCamera.ip,
        pendingCamera.port,
        pendingCamera.path,
        username,
        password
      );

      setNeedsAuth(false);
      setPendingCamera(null);
    },
    [pendingCamera, startStream]
  );

  const cancelAuth = useCallback(() => {
    setNeedsAuth(false);
    setPendingCamera(null);
  }, []);

  const clearCredentials = useCallback((ip?: string) => {
    if (ip) {
      credentialCacheRef.current.delete(ip);
    } else {
      credentialCacheRef.current.clear();
    }
  }, []);

  return {
    activeStream,
    isLoading,
    error,
    needsAuth,
    pendingCamera,
    startStream,
    stopStream,
    submitCredentials,
    cancelAuth,
    clearCredentials,
  };
}
