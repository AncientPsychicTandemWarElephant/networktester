/**
 * SOW-101: Device scanning query hooks.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../kiosk-backend';
import { queryKeys } from '../queryKeys';

export interface Device {
  ip: string;
  mac?: string;
  hostname?: string;
  status: 'online' | 'offline' | 'unknown';
  latency?: number;
  lastSeen?: string;
}

/**
 * Devices list query.
 */
export function useDevices() {
  return useQuery({
    queryKey: queryKeys.devices,
    queryFn: async () => {
      const { data } = await api.get<Device[]>('/devices');
      return data;
    },
  });
}

/**
 * Single device query.
 */
export function useDevice(ip: string) {
  return useQuery({
    queryKey: queryKeys.device(ip),
    queryFn: async () => {
      const { data } = await api.get<Device>(`/devices/${ip}`);
      return data;
    },
    enabled: !!ip,
  });
}

/**
 * Scan device mutation.
 * Uses GET to ping/scan a single device.
 */
export function useScanDevice() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (ip: string) => {
      // Backend uses GET for single device scan
      const { data } = await api.get(`/devices/scan/${ip}`, { timeout: 2000 });
      return {
        ip,
        status: data.status || 'online',
        latency: data.ping_ms ?? data.pingMs ?? null,
        ports: data.ports,
      } as Device & { ports?: unknown };
    },
    onSuccess: (data, ip) => {
      // Update single device in cache
      queryClient.setQueryData(queryKeys.device(ip), data);
      // Invalidate devices list
      queryClient.invalidateQueries({ queryKey: queryKeys.devices });
    },
  });
}

/**
 * Scan all devices mutation.
 */
export function useScanAllDevices() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post<Device[]>('/devices/scan');
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.devices });
    },
  });
}

/**
 * Ping device mutation.
 */
export function usePingDevice() {
  return useMutation({
    mutationFn: async (ip: string) => {
      const { data } = await api.post(`/devices/ping/${ip}`);
      return data;
    },
  });
}
