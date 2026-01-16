/**
 * SOW-097: Polling utilities with jitter and adaptive backoff.
 *
 * Prevents thundering herd issues by adding randomized jitter to poll intervals.
 * Implements adaptive backoff when backends are slow or failing.
 */

/**
 * Add jitter to a base interval to prevent synchronized requests.
 *
 * @param baseInterval - Base interval in milliseconds
 * @param jitterPercent - Jitter range as percentage (default 0.1 = ±10%)
 * @returns Interval with jitter applied, minimum 50% of base
 *
 * @example
 * addJitter(1000, 0.2); // Returns 800-1200ms
 */
export function addJitter(baseInterval: number, jitterPercent: number = 0.1): number {
  const jitter = baseInterval * jitterPercent * (Math.random() * 2 - 1);
  return Math.max(baseInterval * 0.5, Math.round(baseInterval + jitter));
}

/**
 * Configuration for adaptive polling.
 */
export interface AdaptivePollConfig {
  /** Base interval in milliseconds */
  baseInterval: number;
  /** Maximum interval after backoffs */
  maxInterval: number;
  /** Jitter percentage (0.1 = ±10%) */
  jitterPercent: number;
  /** Multiplier for exponential backoff on failure */
  backoffMultiplier: number;
  /** Number of successes before reducing interval */
  successThreshold?: number;
}

/**
 * State for an adaptive poller.
 */
export interface AdaptivePollState {
  currentInterval: number;
  successCount: number;
  failureCount: number;
  isBackedOff: boolean;
}

/**
 * Create an adaptive poller that adjusts interval based on success/failure.
 *
 * @param config - Polling configuration
 * @returns Object with poll control methods
 */
export function createAdaptivePoller(config: AdaptivePollConfig) {
  const {
    baseInterval,
    maxInterval,
    jitterPercent,
    backoffMultiplier,
    successThreshold = 3,
  } = config;

  const state: AdaptivePollState = {
    currentInterval: baseInterval,
    successCount: 0,
    failureCount: 0,
    isBackedOff: false,
  };

  let intervalId: ReturnType<typeof setInterval> | null = null;
  let pollFn: (() => Promise<void>) | null = null;

  const getNextInterval = (): number => {
    return addJitter(state.currentInterval, jitterPercent);
  };

  const onSuccess = (): void => {
    state.successCount++;
    state.failureCount = 0;

    // Gradually reduce interval back to base after consecutive successes
    if (state.isBackedOff && state.successCount >= successThreshold) {
      state.currentInterval = Math.max(
        baseInterval,
        Math.round(state.currentInterval / backoffMultiplier)
      );
      state.successCount = 0;

      if (state.currentInterval <= baseInterval) {
        state.isBackedOff = false;
      }

      reschedule();
    }
  };

  const onFailure = (): void => {
    state.successCount = 0;
    state.failureCount++;
    state.isBackedOff = true;

    // Increase interval with exponential backoff
    state.currentInterval = Math.min(
      maxInterval,
      Math.round(state.currentInterval * backoffMultiplier)
    );

    reschedule();
  };

  const poll = async (): Promise<void> => {
    if (!pollFn) return;

    try {
      await pollFn();
      onSuccess();
    } catch {
      onFailure();
    }
  };

  const reschedule = (): void => {
    if (intervalId !== null) {
      clearInterval(intervalId);
    }
    if (pollFn) {
      intervalId = setInterval(poll, getNextInterval());
    }
  };

  const start = (fn: () => Promise<void>): void => {
    pollFn = fn;
    state.currentInterval = baseInterval;
    state.successCount = 0;
    state.failureCount = 0;
    state.isBackedOff = false;
    reschedule();
  };

  const stop = (): void => {
    if (intervalId !== null) {
      clearInterval(intervalId);
      intervalId = null;
    }
    pollFn = null;
  };

  const reset = (): void => {
    state.currentInterval = baseInterval;
    state.successCount = 0;
    state.failureCount = 0;
    state.isBackedOff = false;
  };

  const getState = (): AdaptivePollState => ({ ...state });

  return {
    start,
    stop,
    reset,
    getState,
    onSuccess,
    onFailure,
    getNextInterval,
  };
}

/**
 * Create a one-shot jittered timeout.
 *
 * @param callback - Function to call after delay
 * @param baseDelay - Base delay in milliseconds
 * @param jitterPercent - Jitter percentage
 * @returns Timeout ID for cancellation
 */
export function setJitteredTimeout(
  callback: () => void,
  baseDelay: number,
  jitterPercent: number = 0.1
): ReturnType<typeof setTimeout> {
  return setTimeout(callback, addJitter(baseDelay, jitterPercent));
}

/**
 * Create a jittered interval.
 *
 * @param callback - Function to call repeatedly
 * @param baseInterval - Base interval in milliseconds
 * @param jitterPercent - Jitter percentage
 * @returns Interval ID for cancellation
 */
export function setJitteredInterval(
  callback: () => void,
  baseInterval: number,
  jitterPercent: number = 0.1
): ReturnType<typeof setInterval> {
  // Note: This uses a fixed jittered interval calculated once.
  // For variable jitter each cycle, use createAdaptivePoller instead.
  return setInterval(callback, addJitter(baseInterval, jitterPercent));
}
