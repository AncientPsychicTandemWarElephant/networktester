import { useQuery } from '@tanstack/react-query';
import { getAgentStatus, type AgentStatusResult } from '../api/kiosk-backend';

const POLL_INTERVAL_MS = 5000;

export function useAgentStatus() {
  return useQuery<AgentStatusResult>({
    queryKey: ['agentStatus'],
    queryFn: getAgentStatus,
    refetchInterval: POLL_INTERVAL_MS,
    staleTime: POLL_INTERVAL_MS - 1000,
  });
}
