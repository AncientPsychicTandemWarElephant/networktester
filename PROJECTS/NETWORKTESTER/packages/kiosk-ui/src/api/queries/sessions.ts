/**
 * SOW-101: Test session query hooks.
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '../kiosk-backend';
import { queryKeys } from '../queryKeys';

export interface SessionConfig {
  ports: string[];
  duration_seconds: number;
  test_method: string;
  events?: unknown[];
}

export interface Session {
  id: string;
  status: 'running' | 'completed' | 'failed' | 'stopped';
  startTime: string;
  endTime?: string;
  config: SessionConfig;
}

export interface SessionMetrics {
  elapsed: number;
  channelMetrics: unknown[];
  currentEvent?: unknown;
}

/**
 * Session metrics query.
 * Polls every second during active test.
 */
export function useSessionMetrics(sessionId: string | null) {
  return useQuery({
    queryKey: queryKeys.sessionMetrics(sessionId ?? ''),
    queryFn: async () => {
      const { data } = await api.get<SessionMetrics>(`/sessions/${sessionId}/metrics`);
      return data;
    },
    enabled: !!sessionId,
    refetchInterval: 1000, // Poll every second during test
  });
}

/**
 * Start session mutation.
 */
export function useStartSession() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (config: SessionConfig) => {
      const { data } = await api.post<Session>('/load-test/start', config);
      return data;
    },
    onSuccess: (session) => {
      queryClient.setQueryData(queryKeys.session(session.id), session);
      queryClient.invalidateQueries({ queryKey: queryKeys.sessions });
    },
  });
}

/**
 * Stop session mutation.
 */
export function useStopSession() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async (_sessionId: string) => {
      const { data } = await api.post(`/load-test/stop`);
      return data;
    },
    onSuccess: (_, sessionId) => {
      queryClient.invalidateQueries({ queryKey: queryKeys.session(sessionId) });
      queryClient.invalidateQueries({ queryKey: queryKeys.sessions });
    },
  });
}

/**
 * Get session by ID.
 */
export function useSession(sessionId: string | null) {
  return useQuery({
    queryKey: queryKeys.session(sessionId ?? ''),
    queryFn: async () => {
      const { data } = await api.get<Session>(`/sessions/${sessionId}`);
      return data;
    },
    enabled: !!sessionId,
  });
}

/**
 * Get all sessions list.
 */
export function useSessions() {
  return useQuery({
    queryKey: queryKeys.sessions,
    queryFn: async () => {
      const { data } = await api.get<Session[]>('/sessions');
      return data;
    },
  });
}
