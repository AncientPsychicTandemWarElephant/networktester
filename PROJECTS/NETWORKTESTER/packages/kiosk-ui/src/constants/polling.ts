/**
 * SOW-097: Centralized polling and debounce configuration.
 *
 * All timing constants for polling, health checks, and debouncing.
 */

import type { AdaptivePollConfig } from '../utils/polling';

/**
 * Metrics polling configuration.
 * Used during active tests to fetch throughput/latency data.
 */
export const METRICS_POLL_CONFIG: AdaptivePollConfig = {
  baseInterval: 1000,
  maxInterval: 5000,
  jitterPercent: 0.2,
  backoffMultiplier: 1.5,
  successThreshold: 3,
};

/**
 * Health check polling configuration.
 * Used to monitor backend/agent connectivity.
 */
export const HEALTH_CHECK_POLL_CONFIG: AdaptivePollConfig = {
  baseInterval: 2000,
  maxInterval: 10000,
  jitterPercent: 0.15,
  backoffMultiplier: 2,
  successThreshold: 3,
};

/**
 * Preflight check interval configuration.
 * Used during system initialization.
 */
export const PREFLIGHT_POLL_CONFIG = {
  backend: { base: 2000, jitter: 0.1 },
  agent: { base: 2000, jitter: 0.1 },
  adapters: { base: 3000, jitter: 0.1 },
  interfaces: { base: 5000, jitter: 0.1 },
} as const;

/**
 * Debounce configuration for various operations.
 */
export const DEBOUNCE_CONFIG = {
  /** Delay before auto-saving profile changes */
  profileSave: 500,
  /** Delay before applying config changes */
  configChange: 300,
  /** Delay before triggering search */
  search: 250,
} as const;

/**
 * Default poll intervals (without adaptive behavior).
 * Used as fallback or for simple polling scenarios.
 */
export const DEFAULT_POLL_INTERVALS = {
  metrics: 1000,
  healthCheck: 2000,
  deviceScan: 5000,
  watchMode: 2000,
} as const;
