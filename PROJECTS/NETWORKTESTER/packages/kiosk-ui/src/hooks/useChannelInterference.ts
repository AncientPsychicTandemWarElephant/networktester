// SOW-019: Per-channel interference test hook
import { useState, useCallback, useRef, useEffect } from 'react';
import type {
  ChannelState,
  ChannelMode,
  LogEntry,
  FeedbackType,
  FeedbackSeverity,
  FeedbackEntry,
} from '../components/InterferenceTest/types';
import { createInitialChannels, FEEDBACK_BUTTONS } from '../components/InterferenceTest/types';

type TestState = 'idle' | 'active' | 'completed';

const MAX_LOG_ENTRIES = 100;
const RAMP_INTERVAL_MS = 100;

function formatTime(date: Date): string {
  return date.toTimeString().slice(0, 8);
}

export interface UseChannelInterferenceReturn {
  testState: TestState;
  channels: ChannelState[];
  logEntries: LogEntry[];
  feedbackLog: FeedbackEntry[];
  testDuration: number;
  startTest: () => void;
  stopTest: () => void;
  applyMode: (channelNames: string[], mode: ChannelMode, level?: number) => void;
  recordFeedback: (type: FeedbackType, severity: FeedbackSeverity) => void;
  resetTest: () => void;
}

export function useChannelInterference(): UseChannelInterferenceReturn {
  const [testState, setTestState] = useState<TestState>('idle');
  const [channels, setChannels] = useState<ChannelState[]>(createInitialChannels());
  const [logEntries, setLogEntries] = useState<LogEntry[]>([]);
  const [feedbackLog, setFeedbackLog] = useState<FeedbackEntry[]>([]);
  const [testDuration, setTestDuration] = useState(0);

  const intervalsRef = useRef<Map<string, number>>(new Map());
  const startTimeRef = useRef<number>(0);
  const durationIntervalRef = useRef<number | null>(null);

  const addLog = useCallback((message: string, level: LogEntry['level'] = 'info') => {
    const timestamp = formatTime(new Date());
    setLogEntries((prev) => {
      const updated = [...prev, { timestamp, message, level }];
      return updated.slice(-MAX_LOG_ENTRIES);
    });
  }, []);

  // Clear interval for a specific channel
  const clearChannelInterval = useCallback((channel: string) => {
    const intervalId = intervalsRef.current.get(channel);
    if (intervalId !== undefined) {
      clearInterval(intervalId);
      intervalsRef.current.delete(channel);
    }
  }, []);

  // Clear all channel intervals
  const clearAllIntervals = useCallback(() => {
    intervalsRef.current.forEach((id) => clearInterval(id));
    intervalsRef.current.clear();
    if (durationIntervalRef.current) {
      clearInterval(durationIntervalRef.current);
      durationIntervalRef.current = null;
    }
  }, []);

  const startTest = useCallback(() => {
    setTestState('active');
    setChannels(createInitialChannels());
    setLogEntries([]);
    setFeedbackLog([]);
    setTestDuration(0);
    startTimeRef.current = Date.now();

    addLog('Test started', 'success');

    // Start duration counter
    durationIntervalRef.current = window.setInterval(() => {
      setTestDuration(Math.floor((Date.now() - startTimeRef.current) / 1000));
    }, 1000);
  }, [addLog]);

  const stopTest = useCallback(() => {
    clearAllIntervals();

    // Set all channels to idle
    setChannels((prev) =>
      prev.map((ch) => ({
        ...ch,
        mode: 'idle' as ChannelMode,
        level: 0,
      }))
    );

    addLog('Test stopped', 'warning');
    setTestState('completed');
  }, [addLog, clearAllIntervals]);

  const applyMode = useCallback(
    (channelNames: string[], mode: ChannelMode, level?: number) => {
      if (testState !== 'active') return;

      channelNames.forEach((channelName) => {
        // Clear any existing interval for this channel
        clearChannelInterval(channelName);

        if (mode === 'idle') {
          // Stop this channel
          setChannels((prev) =>
            prev.map((ch) =>
              ch.channel === channelName ? { ...ch, mode: 'idle', level: 0 } : ch
            )
          );
          addLog(`${channelName}: STOPPED`);
          return;
        }

        // Set initial state based on mode
        const initialLevel = mode === 'const' ? (level ?? 50) : 0;

        setChannels((prev) =>
          prev.map((ch) =>
            ch.channel === channelName ? { ...ch, mode, level: initialLevel } : ch
          )
        );

        // Handle different modes
        if (mode === 'const') {
          addLog(`${channelName}: CONST ${level ?? 50}%`);
        } else if (mode === 'burst') {
          // BURST: spike to 100% for 2 seconds, then back to 0%
          addLog(`${channelName}: BURST start`);
          setChannels((prev) =>
            prev.map((ch) =>
              ch.channel === channelName ? { ...ch, mode, level: 100 } : ch
            )
          );

          const burstTimeout = window.setTimeout(() => {
            setChannels((prev) =>
              prev.map((ch) =>
                ch.channel === channelName ? { ...ch, level: 0 } : ch
              )
            );
            addLog(`${channelName}: BURST complete`);
          }, 2000);
          intervalsRef.current.set(channelName, burstTimeout);
        } else {
          // Ramp modes: 10s, 20s, 30s, loop
          const rampDurations: Record<string, number> = {
            '10s': 10000,
            '20s': 20000,
            '30s': 30000,
          };

          let duration = rampDurations[mode] || 10000;
          const isLoop = mode === 'loop';

          // For loop, use 10s ramp by default
          if (isLoop) duration = 10000;

          const steps = duration / RAMP_INTERVAL_MS;
          const stepSize = 100 / steps;
          let currentLevel = 0;
          let direction = 1; // 1 = up, -1 = down

          addLog(`${channelName}: ${mode.toUpperCase()} start`);

          const intervalId = window.setInterval(() => {
            currentLevel += stepSize * direction;

            if (currentLevel >= 100) {
              currentLevel = 100;
              if (isLoop) {
                direction = -1; // Start going down
              } else {
                // Ramp complete, stay at 100%
                clearChannelInterval(channelName);
                setChannels((prev) =>
                  prev.map((ch) =>
                    ch.channel === channelName ? { ...ch, level: 100 } : ch
                  )
                );
                addLog(`${channelName}: ${mode} ramp complete`);
                return;
              }
            } else if (currentLevel <= 0 && isLoop) {
              currentLevel = 0;
              direction = 1; // Start going up again
            }

            setChannels((prev) =>
              prev.map((ch) =>
                ch.channel === channelName ? { ...ch, level: Math.round(currentLevel) } : ch
              )
            );
          }, RAMP_INTERVAL_MS);

          intervalsRef.current.set(channelName, intervalId);
        }
      });
    },
    [testState, addLog, clearChannelInterval]
  );

  const recordFeedback = useCallback(
    (type: FeedbackType, severity: FeedbackSeverity) => {
      const timestamp = formatTime(new Date());
      const avgLevel = Math.round(
        channels.reduce((sum, ch) => sum + ch.level, 0) / channels.length
      );

      const entry: FeedbackEntry = {
        type,
        severity,
        levelAtTime: avgLevel,
        timestamp,
      };

      setFeedbackLog((prev) => [...prev, entry]);

      // Get icon for log display
      const btn = FEEDBACK_BUTTONS.find((b) => b.type === type);
      const icon = btn?.icon || '';
      const label = btn?.label || type;

      const logLevel: LogEntry['level'] =
        severity === 'critical' ? 'error' : severity === 'warning' ? 'warning' : 'success';

      addLog(`${icon} ${label}`, logLevel);
    },
    [channels, addLog]
  );

  const resetTest = useCallback(() => {
    clearAllIntervals();
    setTestState('idle');
    setChannels(createInitialChannels());
    setLogEntries([]);
    setFeedbackLog([]);
    setTestDuration(0);
  }, [clearAllIntervals]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      clearAllIntervals();
    };
  }, [clearAllIntervals]);

  // Emergency stop on Escape
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && testState === 'active') {
        stopTest();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [testState, stopTest]);

  return {
    testState,
    channels,
    logEntries,
    feedbackLog,
    testDuration,
    startTest,
    stopTest,
    applyMode,
    recordFeedback,
    resetTest,
  };
}
