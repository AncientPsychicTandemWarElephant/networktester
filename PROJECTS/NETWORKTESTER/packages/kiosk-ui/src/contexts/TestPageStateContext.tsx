/**
 * SOW-100: Test page state context.
 *
 * Provides detailed test execution state for test pages.
 * Eliminates prop drilling for state-related data in TestPageLayout.
 */

import { createContext, useContext, useMemo, type ReactNode, useRef } from 'react';
import type {
  TestState,
  ChannelMetrics,
  ChannelResult,
  LogEntry,
  ChannelConfig,
  TimelineEvent,
} from '../components/TestPage/types';
import type { VideoSegmentResult } from '../components/TestPage/hooks/useTestEngine';

export interface TestPageStateContextValue {
  testState: TestState;
  elapsed: number;
  channelMetrics: ChannelMetrics[];
  channelResults: ChannelResult[];
  currentChannel: string | null;
  currentEventConfigs: ChannelConfig[] | null;
  currentSegmentIndex: number;
  videoSegmentResults: VideoSegmentResult[];
  enrichedEvents: TimelineEvent[];
  logEntries: LogEntry[];
}

const TestPageStateContext = createContext<TestPageStateContextValue | null>(null);

export interface TestPageStateProviderProps {
  children: ReactNode;
  testState: TestState;
  elapsed: number;
  channelMetrics: ChannelMetrics[];
  channelResults: ChannelResult[];
  currentChannel: string | null;
  currentEventConfigs: ChannelConfig[] | null;
  currentSegmentIndex: number;
  videoSegmentResults: VideoSegmentResult[];
  enrichedEvents: TimelineEvent[];
  logEntries: LogEntry[];
}

/**
 * Provider for test page state context.
 */
export function TestPageStateProvider({
  children,
  testState,
  elapsed,
  channelMetrics,
  channelResults,
  currentChannel,
  currentEventConfigs,
  currentSegmentIndex,
  videoSegmentResults,
  enrichedEvents,
  logEntries,
}: TestPageStateProviderProps) {
  const value = useMemo<TestPageStateContextValue>(
    () => ({
      testState,
      elapsed,
      channelMetrics,
      channelResults,
      currentChannel,
      currentEventConfigs,
      currentSegmentIndex,
      videoSegmentResults,
      enrichedEvents,
      logEntries,
    }),
    [
      testState,
      elapsed,
      channelMetrics,
      channelResults,
      currentChannel,
      currentEventConfigs,
      currentSegmentIndex,
      videoSegmentResults,
      enrichedEvents,
      logEntries,
    ]
  );

  return (
    <TestPageStateContext.Provider value={value}>
      {children}
    </TestPageStateContext.Provider>
  );
}

/**
 * Hook to access test page state context.
 */
export function useTestPageState(): TestPageStateContextValue {
  const context = useContext(TestPageStateContext);
  if (!context) {
    throw new Error('useTestPageState must be used within a TestPageStateProvider');
  }
  return context;
}

/**
 * Hook to access optional test page state context.
 */
export function useTestPageStateOptional(): TestPageStateContextValue | null {
  return useContext(TestPageStateContext);
}

/**
 * Selector hook for fine-grained subscriptions.
 */
export function useTestPageStateSelector<T>(selector: (state: TestPageStateContextValue) => T): T {
  const state = useTestPageState();
  const selectedRef = useRef<T>();
  const selected = selector(state);

  if (!Object.is(selectedRef.current, selected)) {
    selectedRef.current = selected;
  }

  return selectedRef.current!;
}

export { TestPageStateContext };
