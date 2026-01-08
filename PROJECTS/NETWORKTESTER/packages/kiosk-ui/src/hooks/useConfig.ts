import { useQuery } from '@tanstack/react-query';
import { getConfig, type ConfigResponse } from '../api/kiosk-backend';

const DEFAULT_CONFIG: ConfigResponse = {
  kioskIp: '10.42.0.50',
  agentIp: '10.42.0.51',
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
