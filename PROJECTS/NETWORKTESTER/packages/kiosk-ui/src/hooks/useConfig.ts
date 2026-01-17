// SOW-043: Use centralized network configuration for defaults
import { useQuery } from '@tanstack/react-query';
import { getConfig, type ConfigResponse } from '../api/kiosk-backend';
import { NETWORK_CONFIG } from '../constants';

const DEFAULT_CONFIG: ConfigResponse = {
  kioskIp: NETWORK_CONFIG.kiosk.ip,
  agentIp: NETWORK_CONFIG.agent.ip,
  version: '1.0.0',
};

export function useConfig() {
  return useQuery<ConfigResponse>({
    queryKey: ['config'],
    queryFn: getConfig,
    staleTime: 60000,
    placeholderData: DEFAULT_CONFIG,
  });
}
