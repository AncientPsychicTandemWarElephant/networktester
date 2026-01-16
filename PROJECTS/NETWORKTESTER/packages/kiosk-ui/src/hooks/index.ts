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
