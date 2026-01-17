export { useAgentStatus } from './useAgentStatus';
export { useConfig } from './useConfig';
export { useMetricsStream } from './useMetricsStream';
export type { MetricsMessage, UseMetricsStreamOptions, UseMetricsStreamResult } from './useMetricsStream';
export { useProfiles, type UseProfilesReturn } from './useProfiles';

// SOW-035: Metrics history hooks
export { useMetricsHistory } from './useMetricsHistory';
export type { UseMetricsHistoryOptions, UseMetricsHistoryReturn } from './useMetricsHistory';
export { useThroughputHistory } from './useThroughputHistory';
export type { UseThroughputHistoryOptions, UseThroughputHistoryReturn, LegacyChannelMetrics } from './useThroughputHistory';

// SOW-064: Interface mapping hook
export { useInterfaceMapping, type UseInterfaceMappingReturn } from './useInterfaceMapping';

// SOW-079 Part M: Kiosk detection hook
export { useIsKiosk } from './useIsKiosk';

// SOW-097: Debounced effect hook
export { useDebouncedEffect } from './useDebouncedEffect';

// SOW-105: Deployment configuration hook
export {
  useDeploymentConfig,
  useReloadDeploymentConfig,
  type KnownDevice,
  type SystemUnderTest,
  type ConfigDefaults,
  type DeploymentConfig,
} from './useDeploymentConfig';

// SOW-109: USB status hook
export { useUSBStatus, type USBDevice, type UseUSBStatusReturn } from './useUSBStatus';

// SOW-110: Camera discovery and streaming hooks
export {
  useCameraDiscovery,
  type DiscoveredCamera,
  type Subnet,
  type ScanProgress,
  type UseCameraDiscoveryReturn,
} from './useCameraDiscovery';
export {
  useCameraStream,
  type StreamInfo,
  type CameraCredentials,
  type UseCameraStreamReturn,
} from './useCameraStream';
