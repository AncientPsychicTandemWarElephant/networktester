/**
 * SOW-100: Context exports for prop drilling elimination.
 *
 * These contexts replace prop drilling in TestPageLayout and related components.
 */

// Global test state context (for emergency stop)
export {
  TestStateContext,
  TestStateProvider,
  useTestState,
  useTestStateOptional,
  type TestStateContextValue,
  type TestStateProviderProps,
} from './TestStateContext';

// Test page state context (for test execution state)
export {
  TestPageStateContext,
  TestPageStateProvider,
  useTestPageState,
  useTestPageStateOptional,
  useTestPageStateSelector,
  type TestPageStateContextValue,
  type TestPageStateProviderProps,
} from './TestPageStateContext';

// Config context - static configuration
export {
  TestConfigContext,
  TestConfigProvider,
  useTestConfig,
  useTestConfigOptional,
  type TestConfigContextValue,
  type TestConfigProviderProps,
} from './TestConfigContext';

// Actions context - stable action callbacks
export {
  TestActionsContext,
  TestActionsProvider,
  useTestActions,
  useTestActionsOptional,
  type TestActionsContextValue,
  type TestActionsProviderProps,
} from './TestActionsContext';

// System status context - system health
export {
  SystemStatusContext,
  SystemStatusProvider,
  useSystemStatus,
  useSystemStatusOptional,
  type SystemStatusContextValue,
  type SystemStatusProviderProps,
  type SystemCheck,
} from './SystemStatusContext';

// Theme context - display theming
export { ThemeProvider, useTheme } from './ThemeContext';
