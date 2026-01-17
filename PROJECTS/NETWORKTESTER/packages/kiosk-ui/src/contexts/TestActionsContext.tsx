/**
 * SOW-100: Test actions context.
 *
 * Provides stable action callbacks that rarely change.
 * Separates actions from state to minimize re-renders.
 */

import { createContext, useContext, useMemo, type ReactNode } from 'react';

export interface TestActionsContextValue {
  onStartTest: () => void;
  onStopTest: () => void;
  onNewTest: () => void;
  onViewResults: () => void;
  // Optional actions (not all modes need these)
  onAutoDetect?: () => void;
  onSystemReset?: () => void;
}

const TestActionsContext = createContext<TestActionsContextValue | null>(null);

export interface TestActionsProviderProps {
  children: ReactNode;
  onStartTest: () => void;
  onStopTest: () => void;
  onNewTest: () => void;
  onViewResults: () => void;
  // Optional actions (not all modes need these)
  onAutoDetect?: () => void;
  onSystemReset?: () => void;
}

/**
 * Provider for test actions context.
 *
 * Memoizes action callbacks to provide stable references.
 */
export function TestActionsProvider({
  children,
  onStartTest,
  onStopTest,
  onNewTest,
  onViewResults,
  onAutoDetect,
  onSystemReset,
}: TestActionsProviderProps) {
  const value = useMemo<TestActionsContextValue>(
    () => ({
      onStartTest,
      onStopTest,
      onNewTest,
      onViewResults,
      onAutoDetect,
      onSystemReset,
    }),
    [onStartTest, onStopTest, onNewTest, onViewResults, onAutoDetect, onSystemReset]
  );

  return (
    <TestActionsContext.Provider value={value}>
      {children}
    </TestActionsContext.Provider>
  );
}

/**
 * Hook to access test actions context.
 *
 * @throws Error if used outside of TestActionsProvider
 */
export function useTestActions(): TestActionsContextValue {
  const context = useContext(TestActionsContext);
  if (!context) {
    throw new Error('useTestActions must be used within a TestActionsProvider');
  }
  return context;
}

/**
 * Hook to access optional test actions context.
 * Returns null if not within a provider (for backwards compatibility).
 */
export function useTestActionsOptional(): TestActionsContextValue | null {
  return useContext(TestActionsContext);
}

export { TestActionsContext };
