/**
 * SOW-101: Settings and interfaces query hooks.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../kiosk-backend';
import { queryKeys } from '../queryKeys';

export interface NetworkInterface {
  name: string;
  ip?: string;
  mac?: string;
  status: 'up' | 'down' | 'unknown';
  channel?: string;
}

export interface SystemSettings {
  display?: {
    brightness: number;
    theme: 'dark' | 'light';
  };
  network?: {
    interfaces: NetworkInterface[];
  };
}

/**
 * Get network interfaces.
 */
export function useInterfaces() {
  return useQuery({
    queryKey: queryKeys.interfaces,
    queryFn: async () => {
      const { data } = await api.get<NetworkInterface[]>('/system/interfaces');
      return data;
    },
    staleTime: 30000, // 30 seconds - interfaces don't change often
  });
}

/**
 * Rescan interfaces mutation.
 */
export function useRescanInterfaces() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post<NetworkInterface[]>('/system/interfaces/rescan');
      return data;
    },
    onSuccess: (interfaces) => {
      queryClient.setQueryData(queryKeys.interfaces, interfaces);
    },
  });
}

/**
 * Get system config.
 */
export function useConfig() {
  return useQuery({
    queryKey: queryKeys.config,
    queryFn: async () => {
      const { data } = await api.get('/config');
      return data;
    },
    staleTime: 60000, // 1 minute - config rarely changes
  });
}

/**
 * Update config mutation.
 */
export function useUpdateConfig() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (config: Record<string, unknown>) => {
      const { data } = await api.patch('/config', config);
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.config });
    },
  });
}

/**
 * Get settings (from localStorage, not API).
 * This is a simple wrapper for consistency.
 */
export function useSettings() {
  return useQuery({
    queryKey: queryKeys.settings,
    queryFn: async (): Promise<SystemSettings> => {
      try {
        const stored = localStorage.getItem('networktester_settings');
        if (stored) {
          return JSON.parse(stored);
        }
      } catch {
        // Ignore parse errors
      }
      return {};
    },
    staleTime: Infinity, // LocalStorage doesn't need refetching
  });
}

/**
 * Update settings mutation.
 */
export function useUpdateSettings() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (settings: Partial<SystemSettings>) => {
      const current = queryClient.getQueryData<SystemSettings>(queryKeys.settings) || {};
      const merged = { ...current, ...settings };
      localStorage.setItem('networktester_settings', JSON.stringify(merged));
      return merged;
    },
    onSuccess: (newSettings) => {
      queryClient.setQueryData(queryKeys.settings, newSettings);
    },
  });
}
