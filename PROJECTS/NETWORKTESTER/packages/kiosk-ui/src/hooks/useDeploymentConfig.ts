/**
 * SOW-105: Deployment configuration hook.
 *
 * Fetches deployment-specific settings from the backend's config.json
 * including known devices, systems under test, and default values.
 */

import { useQuery } from '@tanstack/react-query';
import { api } from '../api/kiosk-backend';

/**
 * Known device for network scan
 */
export interface KnownDevice {
  name: string;
  ip: string;
  type?: string;
  protocol?: string;
  ports?: string;
}

/**
 * System under test for interference test
 */
export interface SystemUnderTest {
  id: string;
  label: string;
  ip: string;
  protocol: string;
}

/**
 * Default configuration values
 */
export interface ConfigDefaults {
  linkSpeedMbps: number;
  testDurationSeconds: number;
  throughputThresholdMbps: number;
}

/**
 * Complete deployment configuration response
 */
export interface DeploymentConfig {
  knownDevices: KnownDevice[];
  systemsUnderTest: SystemUnderTest[];
  defaults: ConfigDefaults;
}

/**
 * Hook to fetch deployment configuration from backend.
 *
 * The config is fetched once on app startup and cached for the session.
 * Use `refetch()` to manually reload after config changes.
 *
 * @example
 * ```typescript
 * const { data: config, isLoading, error } = useDeploymentConfig();
 *
 * // Use with fallback
 * const systems = config?.systemsUnderTest ?? FALLBACK_SYSTEMS;
 * ```
 */
export function useDeploymentConfig() {
  return useQuery({
    queryKey: ['deployment-config'],
    queryFn: async () => {
      const response = await api.get('/deployment-config');
      return response.data as DeploymentConfig;
    },
    staleTime: Infinity, // Config doesn't change during session
    retry: 2, // Retry twice on failure
    retryDelay: 1000, // Wait 1s between retries
  });
}

/**
 * Hook to reload deployment config from disk.
 * Use after editing config.json on the Pi.
 */
export function useReloadDeploymentConfig() {
  return useQuery({
    queryKey: ['reload-deployment-config'],
    queryFn: async () => {
      const response = await api.post('/deployment-config/reload');
      return response.data as { status: string; configVersion: string; agentIp: string };
    },
    enabled: false, // Only run when manually triggered
  });
}
