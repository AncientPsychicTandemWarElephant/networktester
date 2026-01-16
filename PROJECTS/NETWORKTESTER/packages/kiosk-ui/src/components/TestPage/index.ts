// SOW-029: Test Page Unification - Exports
// SOW-099: Added decomposed hooks for testability

export { TestPageLayout } from './TestPageLayout';
export { TestPageHeader } from './TestPageHeader';
export { TestPageFooter } from './TestPageFooter';
export { PresetButtons, TEST_PRESETS, type TestPreset, type PresetButtonsProps } from './PresetButtons';
export { useTestEngine } from './hooks/useTestEngine';

// SOW-099: Decomposed hooks for single-responsibility
export { useSystemHealth, type UseSystemHealthOptions, type UseSystemHealthReturn } from './hooks/useSystemHealth';
export { useTestRecovery, type UseTestRecoveryOptions, type UseTestRecoveryReturn } from './hooks/useTestRecovery';

export * from './types';
export {
  LOAD_TEST_CONFIG,
  PRODUCTION_TEST_CONFIG,
} from './types';
