/**
 * SOW-100: Global test state context.
 *
 * Provides app-level test state for emergency stop functionality.
 * Used by App.tsx and EmergencyStop component.
 */

import { createContext, useContext, useState, useCallback, type ReactNode } from 'react';
import { api } from '../api/kiosk-backend';

export interface TestStateContextValue {
  /** Whether any test is currently running */
  isTestRunning: boolean;
  /** Set the test running state */
  setIsTestRunning: (running: boolean) => void;
  /** Trigger emergency stop - stops all running tests */
  triggerEmergencyStop: () => Promise<void>;
}

const TestStateContext = createContext<TestStateContextValue | null>(null);

export interface TestStateProviderProps {
  children: ReactNode;
}

/**
 * Global test state provider.
 *
 * Manages app-level test state for emergency stop functionality.
 */
export function TestStateProvider({ children }: TestStateProviderProps) {
  const [isTestRunning, setIsTestRunning] = useState(false);

  const triggerEmergencyStop = useCallback(async () => {
    try {
      // Call emergency stop API
      await api.post('/emergency-stop');
      setIsTestRunning(false);
    } catch (error) {
      console.error('Emergency stop failed:', error);
      // Still set test as not running to allow UI recovery
      setIsTestRunning(false);
    }
  }, []);

  return (
    <TestStateContext.Provider
      value={{
        isTestRunning,
        setIsTestRunning,
        triggerEmergencyStop,
      }}
    >
      {children}
    </TestStateContext.Provider>
  );
}

/**
 * Hook to access global test state.
 *
 * @throws Error if used outside of TestStateProvider
 */
export function useTestState(): TestStateContextValue {
  const context = useContext(TestStateContext);
  if (!context) {
    throw new Error('useTestState must be used within a TestStateProvider');
  }
  return context;
}

/**
 * Hook to access optional test state context.
 */
export function useTestStateOptional(): TestStateContextValue | null {
  return useContext(TestStateContext);
}

export { TestStateContext };
