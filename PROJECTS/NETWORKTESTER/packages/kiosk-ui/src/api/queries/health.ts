/**
 * SOW-101: Health and system status query hooks.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../kiosk-backend';
import { queryKeys } from '../queryKeys';

/**
 * Health check query.
 */
export function useHealth() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: async () => {
      const { data } = await api.get('/health');
      return data;
    },
    refetchInterval: 5000, // Poll every 5s
  });
}

/**
 * Preflight check query.
 */
export function usePreflight() {
  return useQuery({
    queryKey: queryKeys.preflight,
    queryFn: async () => {
      const { data } = await api.get('/preflight');
      return data;
    },
    staleTime: 10000, // 10 seconds
  });
}

/**
 * Agent status query.
 */
export function useAgentStatus() {
  return useQuery({
    queryKey: queryKeys.agentStatus,
    queryFn: async () => {
      const { data } = await api.get('/agent/status');
      return data;
    },
    staleTime: 2000,
    retry: 1,
  });
}

/**
 * System reset mutation.
 */
export function useSystemReset() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post('/system/reset');
      return data;
    },
    onSuccess: () => {
      // Invalidate all system-related queries
      queryClient.invalidateQueries({ queryKey: queryKeys.health });
      queryClient.invalidateQueries({ queryKey: queryKeys.agentStatus });
      queryClient.invalidateQueries({ queryKey: queryKeys.preflight });
    },
  });
}

/**
 * Emergency stop mutation.
 */
export function useEmergencyStop() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post('/emergency-stop');
      return data;
    },
    onSuccess: () => {
      // Invalidate session-related queries
      queryClient.invalidateQueries({ queryKey: queryKeys.sessions });
      queryClient.invalidateQueries({ queryKey: queryKeys.loadTest });
    },
  });
}
