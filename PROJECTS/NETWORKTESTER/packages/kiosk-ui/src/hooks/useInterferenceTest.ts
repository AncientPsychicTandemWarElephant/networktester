import { useState, useCallback, useRef, useEffect } from 'react';
import type {
  InterferenceTestConfig,
  TestEvent,
  FeedbackType,
  FeedbackSeverity,
  InterferenceTestResult,
} from '../components/InterferenceTest';
import { DEFAULT_CONFIG } from '../components/InterferenceTest';
import { api } from '../api/kiosk-backend';

type TestState = 'idle' | 'running' | 'completed';

const MAX_STORED_EVENTS = 1000;

function formatTime(date: Date): string {
  return date.toTimeString().slice(0, 8);
}

export function useInterferenceTest() {
  const [config, setConfig] = useState<InterferenceTestConfig>(DEFAULT_CONFIG);
  const [testState, setTestState] = useState<TestState>('idle');
  const [level, setLevel] = useState(0);
  const [events, setEvents] = useState<TestEvent[]>([]);
  const [isAutoRamping, setIsAutoRamping] = useState(false);

  const autoRampIntervalRef = useRef<number | null>(null);
  const startTimeRef = useRef<string | null>(null);

  const addEvent = useCallback((event: Omit<TestEvent, 'timestamp'>) => {
    const timestamp = formatTime(new Date());
    setEvents((prev) => {
      const updated = [...prev, { ...event, timestamp }];
      if (updated.length > MAX_STORED_EVENTS) {
        const trimPoint = Math.floor(MAX_STORED_EVENTS * 0.1);
        return [...updated.slice(0, trimPoint), ...updated.slice(-(MAX_STORED_EVENTS - trimPoint))];
      }
      return updated;
    });
  }, []);

  const startInjection = useCallback(async () => {
    setTestState('running');
    setLevel(0);
    setEvents([]);
    startTimeRef.current = new Date().toISOString();
    addEvent({ type: 'start', level: 0 });

    try {
      await api.post('/interference/start', {
        levelPercent: 0,
        trafficType: config.trafficType,
      });
    } catch {
      // Continue with simulation mode
    }
  }, [config.trafficType, addEvent]);

  const stopInjection = useCallback(async () => {
    if (autoRampIntervalRef.current) {
      clearInterval(autoRampIntervalRef.current);
      autoRampIntervalRef.current = null;
    }
    setIsAutoRamping(false);
    addEvent({ type: 'stop', level });
    setTestState('completed');

    try {
      await api.post('/interference/stop');
    } catch {
      // Best effort
    }
  }, [level, addEvent]);

  const changeLevel = useCallback(
    async (newLevel: number) => {
      const clamped = Math.max(0, Math.min(100, newLevel));
      setLevel(clamped);
      addEvent({ type: 'level_change', level: clamped });

      try {
        await api.put('/interference/level', { levelPercent: clamped });
      } catch {
        // Continue with local state
      }
    },
    [addEvent]
  );

  const recordFeedback = useCallback(
    async (type: FeedbackType, severity: FeedbackSeverity, customText?: string) => {
      const feedback = { type, severity, customText, levelAtTime: level };
      addEvent({ type: 'feedback', level, feedback });

      // Auto-stop on critical feedback if configured
      if (severity === 'critical' && config.stopOnCritical) {
        stopInjection();
      }

      try {
        await api.post('/interference/feedback', { type, levelAtTime: level });
      } catch {
        // Continue with local logging
      }
    },
    [level, config.stopOnCritical, addEvent, stopInjection]
  );

  const startAutoRamp = useCallback(() => {
    if (testState !== 'running') return;
    setIsAutoRamping(true);

    const { stepPercent, intervalSeconds, endPercent } = config.autoRamp;

    autoRampIntervalRef.current = window.setInterval(() => {
      setLevel((currentLevel) => {
        const nextLevel = currentLevel + stepPercent;
        if (nextLevel > endPercent) {
          if (autoRampIntervalRef.current) {
            clearInterval(autoRampIntervalRef.current);
            autoRampIntervalRef.current = null;
          }
          setIsAutoRamping(false);
          return currentLevel;
        }
        addEvent({ type: 'level_change', level: nextLevel });
        return nextLevel;
      });
    }, intervalSeconds * 1000);
  }, [testState, config.autoRamp, addEvent]);

  const stopAutoRamp = useCallback(() => {
    if (autoRampIntervalRef.current) {
      clearInterval(autoRampIntervalRef.current);
      autoRampIntervalRef.current = null;
    }
    setIsAutoRamping(false);
  }, []);

  const resetTest = useCallback(() => {
    setTestState('idle');
    setLevel(0);
    setEvents([]);
    setIsAutoRamping(false);
    startTimeRef.current = null;
  }, []);

  const getResult = useCallback((): InterferenceTestResult => {
    const feedbackEvents = events.filter((e) => e.type === 'feedback');
    const warningEvent = feedbackEvents.find((e) => e.feedback?.severity === 'warning');
    const criticalEvent = feedbackEvents.find((e) => e.feedback?.severity === 'critical');

    const firstWarningLevel = warningEvent?.level ?? null;
    const firstCriticalLevel = criticalEvent?.level ?? null;
    const maxLevelReached = Math.max(...events.filter((e) => e.level !== undefined).map((e) => e.level!), 0);

    // Headroom is the level just before first warning
    const headroomPercent = firstWarningLevel !== null ? Math.max(0, firstWarningLevel - config.autoRamp.stepPercent) : null;

    return {
      config,
      startTime: startTimeRef.current || new Date().toISOString(),
      endTime: new Date().toISOString(),
      events,
      summary: {
        maxLevelReached,
        firstWarningLevel,
        firstCriticalLevel,
        headroomPercent,
      },
    };
  }, [config, events]);

  // Emergency stop on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && testState === 'running') {
        stopInjection();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [testState, stopInjection]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (autoRampIntervalRef.current) {
        clearInterval(autoRampIntervalRef.current);
      }
    };
  }, []);

  return {
    config,
    setConfig,
    testState,
    level,
    events,
    isAutoRamping,
    startInjection,
    stopInjection,
    changeLevel,
    recordFeedback,
    startAutoRamp,
    stopAutoRamp,
    resetTest,
    getResult,
  };
}
