// SOW-019: Per-channel interference test hook
// SOW-027: Added auto-stop on critical, headroom calculation, configurable stopOnCritical
import { useState, useCallback, useRef, useEffect } from 'react';
import type {
  ChannelState,
  ChannelMode,
  LogEntry,
  FeedbackType,
  FeedbackEntry,
} from '../components/InterferenceTest/types';
import { createInitialChannels, FEEDBACK_BUTTONS } from '../components/InterferenceTest/types';
import type { InterferenceTestSummary } from '../types/shared';

type TestState = 'idle' | 'active' | 'completed';

const MAX_LOG_ENTRIES = 100;
const RAMP_INTERVAL_MS = 100;

function formatTime(date: Date): string {
  return date.toTimeString().slice(0, 8);
}

// SOW-027: Configuration options
export interface InterferenceTestConfig {
  stopOnCritical: boolean;
  autoRamp: {
    startPercent: number;
    endPercent: number;
    stepPercent: number;
    intervalSeconds: number;
  };
}

const DEFAULT_CONFIG: InterferenceTestConfig = {
  stopOnCritical: true,
  autoRamp: {
    startPercent: 0,
    endPercent: 100,
    stepPercent: 10,
    intervalSeconds: 30,
  },
};

export interface UseChannelInterferenceReturn {
  testState: TestState;
  channels: ChannelState[];
  logEntries: LogEntry[];
  feedbackLog: FeedbackEntry[];
  testDuration: number;
  summary: InterferenceTestSummary | null;  // SOW-027: Test summary with headroom
  config: InterferenceTestConfig;           // SOW-027: Current config
  isAutoRamping: boolean;                   // SOW-027: Auto ramp active
  startTest: () => void;
  stopTest: () => void;
  applyMode: (channelNames: string[], mode: ChannelMode, level?: number) => void;
  recordFeedback: (type: FeedbackType) => void;
  resetTest: () => void;
  setConfig: (config: Partial<InterferenceTestConfig>) => void;  // SOW-027: Update config
  setMasterLevel: (level: number) => void;  // SOW-027: Set level on all active channels
  startAutoRamp: (channelNames: string[]) => void;  // SOW-027: Start auto ramp
  stopAutoRamp: () => void;                 // SOW-027: Stop auto ramp
}

export function useChannelInterference(): UseChannelInterferenceReturn {
  const [testState, setTestState] = useState<TestState>('idle');
  const [channels, setChannels] = useState<ChannelState[]>(createInitialChannels());
  const [logEntries, setLogEntries] = useState<LogEntry[]>([]);
  const [feedbackLog, setFeedbackLog] = useState<FeedbackEntry[]>([]);
  const [testDuration, setTestDuration] = useState(0);
  const [config, setConfigState] = useState<InterferenceTestConfig>(DEFAULT_CONFIG);
  const [summary, setSummary] = useState<InterferenceTestSummary | null>(null);
  const [isAutoRamping, setIsAutoRamping] = useState(false);

  // SOW-027: Track max level and first warning/critical levels for headroom
  const maxLevelRef = useRef<number>(0);
  const firstWarningLevelRef = useRef<number | null>(null);
  const firstCriticalLevelRef = useRef<number | null>(null);

  const intervalsRef = useRef<Map<string, number>>(new Map());
  const startTimeRef = useRef<number>(0);
  const durationIntervalRef = useRef<number | null>(null);
  const autoRampIntervalRef = useRef<number | null>(null);
  const autoRampChannelsRef = useRef<string[]>([]);
  const autoRampLevelRef = useRef<number>(0);

  // SOW-027: Update config
  const setConfig = useCallback((updates: Partial<InterferenceTestConfig>) => {
    setConfigState((prev) => ({ ...prev, ...updates }));
  }, []);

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
    setSummary(null);
    startTimeRef.current = Date.now();

    // SOW-027: Reset headroom tracking refs
    maxLevelRef.current = 0;
    firstWarningLevelRef.current = null;
    firstCriticalLevelRef.current = null;

    addLog('Test started', 'success');

    // Start duration counter
    durationIntervalRef.current = window.setInterval(() => {
      setTestDuration(Math.floor((Date.now() - startTimeRef.current) / 1000));
    }, 1000);
  }, [addLog]);

  // SOW-027: Compute summary with headroom calculation
  const computeSummary = useCallback((): InterferenceTestSummary => {
    const duration = Math.floor((Date.now() - startTimeRef.current) / 1000);
    const activeChannels = channels.filter((c) => c.mode !== 'idle').length;

    // Calculate headroom: level before first warning, or maxLevel if no warnings
    const headroomPercent =
      firstWarningLevelRef.current !== null
        ? Math.max(0, firstWarningLevelRef.current - 1)
        : maxLevelRef.current;

    // Count feedback by severity
    const feedbackCounts = {
      good: feedbackLog.filter((f) => f.severity === 'info').length,
      warning: feedbackLog.filter((f) => f.severity === 'warning').length,
      critical: feedbackLog.filter((f) => f.severity === 'critical').length,
    };

    return {
      duration,
      activeChannels,
      maxLevelReached: maxLevelRef.current,
      firstWarningLevel: firstWarningLevelRef.current,
      firstCriticalLevel: firstCriticalLevelRef.current,
      headroomPercent,
      feedbackCounts,
    };
  }, [channels, feedbackLog]);

  const stopTest = useCallback(() => {
    clearAllIntervals();

    // SOW-027: Compute and set summary before stopping
    const testSummary = computeSummary();
    setSummary(testSummary);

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
  }, [addLog, clearAllIntervals, computeSummary]);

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
    (type: FeedbackType) => {
      const timestamp = formatTime(new Date());

      // SOW-027: Track max level across active channels
      const activeChannels = channels.filter((c) => c.mode !== 'idle');
      const maxLevel = activeChannels.length > 0
        ? Math.max(...activeChannels.map((c) => c.level))
        : 0;

      // Update max level ref
      if (maxLevel > maxLevelRef.current) {
        maxLevelRef.current = maxLevel;
      }

      // Get button config to derive severity
      const btn = FEEDBACK_BUTTONS.find((b) => b.type === type);
      const severity = btn?.severity || 'info';

      // SOW-027: Track first warning and critical levels
      if (severity === 'warning' && firstWarningLevelRef.current === null) {
        firstWarningLevelRef.current = maxLevel;
      }
      if (severity === 'critical' && firstCriticalLevelRef.current === null) {
        firstCriticalLevelRef.current = maxLevel;
      }

      const entry: FeedbackEntry = {
        type,
        severity,
        levelAtTime: maxLevel,
        timestamp,
      };

      setFeedbackLog((prev) => [...prev, entry]);

      // Get icon for log display
      const icon = btn?.icon || '';
      const label = btn?.label || type;

      const logLevel: LogEntry['level'] =
        severity === 'critical' ? 'error' : severity === 'warning' ? 'warning' : 'success';

      addLog(`${icon} ${label} @ ${maxLevel}%`, logLevel);

      // SOW-027: Auto-stop on critical if configured
      if (severity === 'critical' && config.stopOnCritical) {
        addLog('Auto-stopping due to critical feedback', 'error');
        // Use setTimeout to allow state update before stopping
        setTimeout(() => stopTest(), 100);
      }
    },
    [channels, addLog, config.stopOnCritical, stopTest]
  );

  // SOW-027: Set level on all active channels (for master slider)
  const setMasterLevel = useCallback(
    (level: number) => {
      if (testState !== 'active') return;

      const clampedLevel = Math.max(0, Math.min(100, level));

      setChannels((prev) =>
        prev.map((ch) =>
          ch.mode !== 'idle' ? { ...ch, level: clampedLevel } : ch
        )
      );

      // Update max level tracking
      if (clampedLevel > maxLevelRef.current) {
        maxLevelRef.current = clampedLevel;
      }

      addLog(`Master level set to ${clampedLevel}%`);
    },
    [testState, addLog]
  );

  // SOW-027: Stop auto ramp
  const stopAutoRamp = useCallback(() => {
    if (autoRampIntervalRef.current) {
      clearInterval(autoRampIntervalRef.current);
      autoRampIntervalRef.current = null;
    }
    setIsAutoRamping(false);
    autoRampChannelsRef.current = [];
    addLog('Auto ramp stopped');
  }, [addLog]);

  // SOW-027: Start auto ramp on specified channels
  const startAutoRamp = useCallback(
    (channelNames: string[]) => {
      if (testState !== 'active' || channelNames.length === 0) return;

      // Stop any existing auto ramp
      if (autoRampIntervalRef.current) {
        clearInterval(autoRampIntervalRef.current);
      }

      // Set channels to const mode at start level
      const { startPercent, endPercent, stepPercent, intervalSeconds } = config.autoRamp;
      autoRampLevelRef.current = startPercent;
      autoRampChannelsRef.current = channelNames;

      // Set initial level on channels
      setChannels((prev) =>
        prev.map((ch) =>
          channelNames.includes(ch.channel)
            ? { ...ch, mode: 'const' as ChannelMode, level: startPercent }
            : ch
        )
      );

      setIsAutoRamping(true);
      addLog(`Auto ramp started: ${startPercent}% → ${endPercent}% (${stepPercent}% every ${intervalSeconds}s)`);

      // Set up interval to increase level
      autoRampIntervalRef.current = window.setInterval(() => {
        autoRampLevelRef.current += stepPercent;

        if (autoRampLevelRef.current > endPercent) {
          autoRampLevelRef.current = endPercent;
          stopAutoRamp();
          addLog('Auto ramp complete');
          return;
        }

        // Update max level tracking
        if (autoRampLevelRef.current > maxLevelRef.current) {
          maxLevelRef.current = autoRampLevelRef.current;
        }

        setChannels((prev) =>
          prev.map((ch) =>
            autoRampChannelsRef.current.includes(ch.channel)
              ? { ...ch, level: autoRampLevelRef.current }
              : ch
          )
        );

        addLog(`Auto ramp: ${autoRampLevelRef.current}%`);
      }, intervalSeconds * 1000);
    },
    [testState, config.autoRamp, addLog, stopAutoRamp]
  );

  const resetTest = useCallback(() => {
    clearAllIntervals();
    // SOW-027: Stop auto ramp if running
    if (autoRampIntervalRef.current) {
      clearInterval(autoRampIntervalRef.current);
      autoRampIntervalRef.current = null;
    }
    setIsAutoRamping(false);
    autoRampChannelsRef.current = [];
    autoRampLevelRef.current = 0;

    setTestState('idle');
    setChannels(createInitialChannels());
    setLogEntries([]);
    setFeedbackLog([]);
    setTestDuration(0);
    setSummary(null);
    // SOW-027: Reset tracking refs
    maxLevelRef.current = 0;
    firstWarningLevelRef.current = null;
    firstCriticalLevelRef.current = null;
  }, [clearAllIntervals]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      clearAllIntervals();
    };
  }, [clearAllIntervals]);

  // SOW-027 § 3.10: Emergency stop on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && testState === 'active') {
        addLog('EMERGENCY STOP (Escape key)', 'warning');
        stopTest();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [testState, stopTest, addLog]);

  return {
    testState,
    channels,
    logEntries,
    feedbackLog,
    testDuration,
    summary,        // SOW-027: Test summary with headroom
    config,         // SOW-027: Current config
    isAutoRamping,  // SOW-027: Auto ramp active
    startTest,
    stopTest,
    applyMode,
    recordFeedback,
    resetTest,
    setConfig,      // SOW-027: Update config
    setMasterLevel, // SOW-027: Set level on all active channels
    startAutoRamp,  // SOW-027: Start auto ramp
    stopAutoRamp,   // SOW-027: Stop auto ramp
  };
}
