/**
 * SOW-108: Test Page Hooks - Barrel Export
 *
 * Exports all hooks for the test page functionality.
 */

// Main facade hook (most consumers should use this)
export {
  useTestEngine,
  type UseTestEngineOptions,
  type UseTestEngineReturn,
  type SystemCheck,
  type SystemChecks,
  type CheckStatus,
  type VideoSegmentResult,
} from './useTestEngine';

// Sub-hooks (for advanced use cases or testing)
export {
  useSystemHealth,
  type UseSystemHealthOptions,
  type UseSystemHealthReturn,
} from './useSystemHealth';

export {
  useMetricsPoller,
  type UseMetricsPollerOptions,
  type UseMetricsPollerReturn,
} from './useMetricsPoller';

export {
  useTestRunner,
  type UseTestRunnerOptions,
  type UseTestRunnerReturn,
} from './useTestRunner';

// Recovery hook (if exists)
export * from './useTestRecovery';
