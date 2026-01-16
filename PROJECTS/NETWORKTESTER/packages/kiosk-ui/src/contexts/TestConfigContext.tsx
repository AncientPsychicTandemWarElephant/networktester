/**
 * SOW-100: Test configuration context.
 *
 * Provides static configuration that rarely changes during a test session.
 * Eliminates prop drilling for config-related data.
 */

import { createContext, useContext, useMemo, type ReactNode } from 'react';
import type { TestPageConfig, StressTestPlan, ChannelConfig } from '../components/TestPage/types';
import type { TrafficProfile } from '../types/profiles';

export interface TestConfigContextValue {
  config: TestPageConfig;
  profile: TrafficProfile | null;
  profiles: TrafficProfile[];
  channelCount: number;
  plan: StressTestPlan;
  channelConfigs: ChannelConfig[];
  threshold: number;

  // Actions
  onProfileChange: (profile: TrafficProfile) => void;
  onChannelCountChange: (count: number) => void;
  onSelectPreset: (preset: string) => void;
  onCreateProfile: () => void;
  onEditPlan: () => void;
}

const TestConfigContext = createContext<TestConfigContextValue | null>(null);

export interface TestConfigProviderProps {
  children: ReactNode;
  config: TestPageConfig;
  profile: TrafficProfile | null;
  profiles: TrafficProfile[];
  channelCount: number;
  plan: StressTestPlan;
  channelConfigs: ChannelConfig[];
  threshold: number;
  onProfileChange: (profile: TrafficProfile) => void;
  onChannelCountChange: (count: number) => void;
  onSelectPreset: (preset: string) => void;
  onCreateProfile: () => void;
  onEditPlan: () => void;
}

/**
 * Provider for test configuration context.
 *
 * Memoizes the context value to prevent unnecessary re-renders.
 */
export function TestConfigProvider({
  children,
  config,
  profile,
  profiles,
  channelCount,
  plan,
  channelConfigs,
  threshold,
  onProfileChange,
  onChannelCountChange,
  onSelectPreset,
  onCreateProfile,
  onEditPlan,
}: TestConfigProviderProps) {
  const value = useMemo<TestConfigContextValue>(
    () => ({
      config,
      profile,
      profiles,
      channelCount,
      plan,
      channelConfigs,
      threshold,
      onProfileChange,
      onChannelCountChange,
      onSelectPreset,
      onCreateProfile,
      onEditPlan,
    }),
    [
      config,
      profile,
      profiles,
      channelCount,
      plan,
      channelConfigs,
      threshold,
      onProfileChange,
      onChannelCountChange,
      onSelectPreset,
      onCreateProfile,
      onEditPlan,
    ]
  );

  return (
    <TestConfigContext.Provider value={value}>
      {children}
    </TestConfigContext.Provider>
  );
}

/**
 * Hook to access test configuration context.
 *
 * @throws Error if used outside of TestConfigProvider
 */
export function useTestConfig(): TestConfigContextValue {
  const context = useContext(TestConfigContext);
  if (!context) {
    throw new Error('useTestConfig must be used within a TestConfigProvider');
  }
  return context;
}

/**
 * Hook to access optional test configuration context.
 * Returns null if not within a provider (for backwards compatibility).
 */
export function useTestConfigOptional(): TestConfigContextValue | null {
  return useContext(TestConfigContext);
}

export { TestConfigContext };
