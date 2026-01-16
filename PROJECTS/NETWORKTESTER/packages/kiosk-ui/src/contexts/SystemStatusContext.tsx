/**
 * SOW-100: System status context.
 *
 * Provides system health and status information.
 * Separates system status from test state for independent updates.
 */

import { createContext, useContext, useMemo, type ReactNode } from 'react';

export interface SystemCheck {
  name: string;
  status: 'pending' | 'checking' | 'pass' | 'fail';
  message?: string;
}

export interface SystemStatusContextValue {
  systemReady: boolean;
  isCheckingSystem: boolean;
  isAgentConnected: boolean;
  isAutoDetecting: boolean;
  isResetting: boolean;
  resetResult: 'success' | 'error' | null;
  systemChecks: SystemCheck[];
}

const SystemStatusContext = createContext<SystemStatusContextValue | null>(null);

export interface SystemStatusProviderProps {
  children: ReactNode;
  systemReady: boolean;
  isCheckingSystem: boolean;
  isAgentConnected: boolean;
  isAutoDetecting: boolean;
  isResetting: boolean;
  resetResult: 'success' | 'error' | null;
  systemChecks: SystemCheck[];
}

/**
 * Provider for system status context.
 *
 * Memoizes status values to prevent unnecessary re-renders.
 */
export function SystemStatusProvider({
  children,
  systemReady,
  isCheckingSystem,
  isAgentConnected,
  isAutoDetecting,
  isResetting,
  resetResult,
  systemChecks,
}: SystemStatusProviderProps) {
  const value = useMemo<SystemStatusContextValue>(
    () => ({
      systemReady,
      isCheckingSystem,
      isAgentConnected,
      isAutoDetecting,
      isResetting,
      resetResult,
      systemChecks,
    }),
    [
      systemReady,
      isCheckingSystem,
      isAgentConnected,
      isAutoDetecting,
      isResetting,
      resetResult,
      systemChecks,
    ]
  );

  return (
    <SystemStatusContext.Provider value={value}>
      {children}
    </SystemStatusContext.Provider>
  );
}

/**
 * Hook to access system status context.
 *
 * @throws Error if used outside of SystemStatusProvider
 */
export function useSystemStatus(): SystemStatusContextValue {
  const context = useContext(SystemStatusContext);
  if (!context) {
    throw new Error('useSystemStatus must be used within a SystemStatusProvider');
  }
  return context;
}

/**
 * Hook to access optional system status context.
 * Returns null if not within a provider (for backwards compatibility).
 */
export function useSystemStatusOptional(): SystemStatusContextValue | null {
  return useContext(SystemStatusContext);
}

export { SystemStatusContext };
