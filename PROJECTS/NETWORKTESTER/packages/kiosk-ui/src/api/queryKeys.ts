/**
 * SOW-101: Query key factory.
 *
 * Centralized query key definitions for consistent cache management.
 * Using factory functions enables type-safe dynamic keys.
 */

export const queryKeys = {
  // Health & Status
  health: ['health'] as const,
  preflight: ['preflight'] as const,
  agentStatus: ['agent', 'status'] as const,
  systemStatus: ['system', 'status'] as const,

  // Config & Interfaces
  config: ['config'] as const,
  interfaces: ['interfaces'] as const,
  systemInterfaces: ['system', 'interfaces'] as const,
  systemInfo: ['system', 'info'] as const,
  settings: ['settings'] as const,

  // Devices
  devices: ['devices'] as const,
  device: (ip: string) => ['devices', ip] as const,

  // Profiles
  profiles: ['profiles'] as const,
  profile: (id: string) => ['profiles', id] as const,

  // Sessions
  sessions: ['sessions'] as const,
  session: (id: string) => ['sessions', id] as const,
  sessionMetrics: (id: string) => ['sessions', id, 'metrics'] as const,

  // Test Results
  results: ['results'] as const,
  result: (id: string) => ['results', id] as const,

  // Load Test
  loadTest: ['loadTest'] as const,
  loadTestMetrics: (sessionId: string) => ['loadTest', sessionId, 'metrics'] as const,
};

/**
 * Type helper for query keys.
 */
export type QueryKeys = typeof queryKeys;
