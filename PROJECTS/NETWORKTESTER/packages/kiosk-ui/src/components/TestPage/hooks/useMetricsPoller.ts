/**
 * SOW-108: Extracted metrics polling hook.
 *
 * Handles polling metrics from the backend during load tests,
 * processing event-chunked segments, and tracking video results.
 */

import { useState, useCallback, useRef, useEffect } from 'react';
import { api } from '../../../api/kiosk-backend';
import { addJitter } from '../../../utils/polling';
import { METRICS_POLL_CONFIG } from '../../../constants/polling';
import type {
  TestState,
  ChannelMetrics,
  ChannelConfig,
  TimelineEvent,
  StressTestPlan,
} from '../types';
import type { LogDetails } from '../../../types/shared';
import type { VideoPerSecondMetric } from '../../../types/plotMetrics';
import { toApiChannelName } from '../types';

// Constants
const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4'] as const;

// Create initial metrics
function createInitialMetrics(): ChannelMetrics[] {
  return CHANNELS.map((ch) => ({
    channel: ch,
    throughputMbps: 0,
    status: 'idle',
  }));
}

// SOW-052: Video segment result with per-second metrics
export interface VideoSegmentResult {
  channel: string;
  segmentIndex: number;
  segmentName: string;
  segmentStartTime: number;
  perSecondMetrics: VideoPerSecondMetric[];
}

export interface UseMetricsPollerOptions {
  /** Current session ID (null when not running) */
  sessionId: string | null;
  /** Test plan with events and duration */
  plan: StressTestPlan;
  /** Callback for log entries */
  addLogEntry: (message: string, level: 'info' | 'warning' | 'error' | 'success' | 'event', details?: LogDetails) => void;
  /** Callback when test completes */
  onTestCompleted: (status: 'completed' | 'failed') => void;
  /** Callback to update elapsed time */
  onElapsedUpdate: (elapsed: number) => void;
  /** Callback to update test state */
  onTestStateChange: (state: TestState) => void;
  /** Current test state for cooldown handling */
  testState: TestState;
  /** Reference to stop flag */
  stopRequestedRef: React.MutableRefObject<boolean>;
}

export interface UseMetricsPollerReturn {
  /** Current channel metrics */
  channelMetrics: ChannelMetrics[];
  /** Current event's channel configs for per-event plot mode */
  currentEventConfigs: ChannelConfig[] | null;
  /** Video segment results with per-second metrics */
  videoSegmentResults: VideoSegmentResult[];
  /** Events enriched with actualStartTime from backend */
  enrichedEvents: TimelineEvent[];
  /** Current segment index for statistics reset */
  currentSegmentIndex: number;
  /** Start polling metrics */
  startPolling: () => void;
  /** Stop polling metrics */
  stopPolling: () => void;
  /** Reset all metrics state */
  resetMetrics: () => void;
}

/**
 * Hook for polling and processing test metrics during load tests.
 */
export function useMetricsPoller({
  sessionId,
  plan,
  addLogEntry,
  onTestCompleted,
  onElapsedUpdate,
  onTestStateChange,
  testState,
  stopRequestedRef,
}: UseMetricsPollerOptions): UseMetricsPollerReturn {
  // State
  const [channelMetrics, setChannelMetrics] = useState<ChannelMetrics[]>(createInitialMetrics);
  const [currentEventConfigs, setCurrentEventConfigs] = useState<ChannelConfig[] | null>(null);
  const [videoSegmentResults, setVideoSegmentResults] = useState<VideoSegmentResult[]>([]);
  const [enrichedEvents, setEnrichedEvents] = useState<TimelineEvent[]>(() => plan.events);
  const [currentSegmentIndex, setCurrentSegmentIndex] = useState<number>(0);

  // Refs
  const pollRef = useRef<number | null>(null);
  const pollCountRef = useRef(0);
  const loggedSkippedChannelsRef = useRef<Set<string>>(new Set());
  const loggedCompletedSegmentsRef = useRef<Set<number>>(new Set());
  const loggedSegmentStartedRef = useRef<Set<number>>(new Set());
  const loggedSegmentEndingRef = useRef<Set<number>>(new Set());
  const segmentStartTimesRef = useRef<Record<number, number>>({});
  const sessionIdRef = useRef<string | null>(sessionId);

  // Keep sessionId ref in sync
  useEffect(() => {
    sessionIdRef.current = sessionId;
  }, [sessionId]);

  // Poll metrics
  const pollMetrics = useCallback(async () => {
    if (!sessionIdRef.current) return;

    try {
      const response = await api.get(`/load-test/${sessionIdRef.current}/metrics`);
      const data = response.data;

      pollCountRef.current += 1;

      // Handle event-chunked segments
      if (data.test_method === 'event-chunked' && data.segments) {
        // Check if backend reports test completed
        if (data.status === 'completed' || data.status === 'failed') {
          // Stop polling
          if (pollRef.current) {
            clearInterval(pollRef.current);
            pollRef.current = null;
          }

          // Log final results for any remaining segments
          for (const segment of data.segments) {
            if (segment.state === 'populated' && !loggedCompletedSegmentsRef.current.has(segment.index)) {
              loggedCompletedSegmentsRef.current.add(segment.index);
              const aggregate = segment.aggregate;
              const hasChannels = segment.channels && segment.channels.length > 0;
              const totalThroughput = aggregate?.throughput_mbps || 0;

              if (!hasChannels || totalThroughput === 0) {
                addLogEntry(`⚠ SEGMENT "${segment.event_name}": No active traffic (channels OFF or interface DOWN)`, 'warning');
                if (segment.skipped_channels && segment.skipped_channels.length > 0) {
                  segment.skipped_channels.forEach((skip: { port: string; reason: string }) => {
                    const portNum = skip.port.replace('port', '');
                    addLogEntry(`  ⊘ CH ${portNum}: ${skip.reason}`, 'warning');
                  });
                }
              } else if (aggregate && aggregate.throughput_mbps !== undefined) {
                const formatted = aggregate.throughput_mbps >= 1000
                  ? `${(aggregate.throughput_mbps / 1000).toFixed(2)} Gbps`
                  : `${aggregate.throughput_mbps.toFixed(0)} Mbps`;
                addLogEntry(`✓ SEGMENT COMPLETE: "${segment.event_name}" - ${formatted} (${aggregate.efficiency_percent?.toFixed(0) || 0}% efficiency)`, 'success');

                segment.channels.forEach((ch: { port: string; throughputMbps: number; status: string }) => {
                  const portNum = ch.port.replace('port', '');
                  const channelName = `CH ${portNum}`;
                  const chFormatted = ch.throughputMbps >= 1000
                    ? `${(ch.throughputMbps / 1000).toFixed(2)} Gbps`
                    : `${ch.throughputMbps.toFixed(0)} Mbps`;
                  const statusIcon = ch.status === 'healthy' ? '✓' : ch.status === 'degraded' ? '⚠' : '✗';
                  addLogEntry(`  ${statusIcon} ${channelName}: ${chFormatted}`, ch.status === 'healthy' ? 'success' : ch.status === 'degraded' ? 'warning' : 'error');
                });
              }
            }
          }

          addLogEntry(`Load test ${data.status}`, data.status === 'completed' ? 'success' : 'error');
          onElapsedUpdate(plan.duration);
          onTestCompleted(data.status);
          setChannelMetrics(prev => prev.map(m => ({ ...m, status: 'idle' as const })));
          setCurrentEventConfigs(null);
          return;
        }

        // Find the current testing or cooldown segment
        const currentSegment = data.segments.find(
          (s: { state: string }) => s.state === 'testing' || s.state === 'cooldown'
        ) || data.segments.find(
          (s: { state: string }) => s.state === 'populated'
        );

        // Handle cooldown state
        if (data.current_segment?.state === 'cooldown') {
          onTestStateChange('cooldown');
          const remaining = data.current_segment.cooldown_remaining || 0;
          if (pollCountRef.current % 2 === 0) {
            addLogEntry(`⏳ Cooldown: ${remaining}s remaining (fetching RX metrics)`, 'info');
          }
        } else if (testState === 'cooldown') {
          onTestStateChange('running');
        }

        // Update currentEventConfigs and currentSegmentIndex
        if (currentSegment) {
          if (currentSegment.channel_configs && currentSegment.channel_configs.length > 0) {
            setCurrentEventConfigs(currentSegment.channel_configs);
          }

          if (typeof currentSegment.index === 'number') {
            setCurrentSegmentIndex(currentSegment.index);
          }
        }

        // Check for skipped channels in segments
        for (const segment of data.segments) {
          if (segment.skipped_channels && segment.skipped_channels.length > 0) {
            for (const skipped of segment.skipped_channels) {
              const skipKey = `${segment.index}-${skipped.port}`;
              if (!loggedSkippedChannelsRef.current.has(skipKey)) {
                loggedSkippedChannelsRef.current.add(skipKey);
                const portNum = skipped.port.replace('port', '');
                const channelName = `CH ${portNum}`;
                addLogEntry(`⚠ ${channelName} skipped: ${skipped.reason}`, 'warning');
              }
            }
          }

          // Track segment start time when it begins testing
          if (segment.state === 'testing' && !segmentStartTimesRef.current[segment.index]) {
            segmentStartTimesRef.current[segment.index] = Date.now();
          }

          // Log SEGMENT STARTED when we first detect a segment is testing
          if (segment.state === 'testing' && !loggedSegmentStartedRef.current.has(segment.index)) {
            loggedSegmentStartedRef.current.add(segment.index);
            const actualStartTime = segment.actual_start_time !== undefined
              ? segment.actual_start_time
              : data.elapsed_seconds;
            addLogEntry(`▶ SEGMENT STARTED: "${segment.event_name}" @ ${actualStartTime?.toFixed(1) || '?'}s`, 'event');

            // Update enrichedEvents with actualStartTime
            if (actualStartTime !== undefined) {
              setEnrichedEvents(prev => prev.map(e =>
                e.name === segment.event_name
                  ? { ...e, actualStartTime }
                  : e
              ));
            }
          }

          // Log segment completion results once
          if (segment.state === 'populated' && !loggedCompletedSegmentsRef.current.has(segment.index)) {
            loggedCompletedSegmentsRef.current.add(segment.index);
            const aggregate = segment.aggregate;
            const hasChannels = segment.channels && segment.channels.length > 0;
            const totalThroughput = aggregate?.throughput_mbps || 0;

            if (!hasChannels || totalThroughput === 0) {
              addLogEntry(`⚠ SEGMENT "${segment.event_name}": No active traffic (channels OFF or interface DOWN)`, 'warning');
              if (segment.skipped_channels && segment.skipped_channels.length > 0) {
                segment.skipped_channels.forEach((skip: { port: string; reason: string }) => {
                  const portNum = skip.port.replace('port', '');
                  addLogEntry(`  ⊘ CH ${portNum}: ${skip.reason}`, 'warning');
                });
              }
            } else if (aggregate && aggregate.throughput_mbps !== undefined) {
              const formatted = aggregate.throughput_mbps >= 1000
                ? `${(aggregate.throughput_mbps / 1000).toFixed(2)} Gbps`
                : `${aggregate.throughput_mbps.toFixed(0)} Mbps`;
              addLogEntry(`✓ SEGMENT COMPLETE: "${segment.event_name}" - ${formatted} (${aggregate.efficiency_percent?.toFixed(0) || 0}% efficiency)`, 'success');

              segment.channels.forEach((ch: { port: string; throughputMbps: number; status: string }) => {
                const portNum = ch.port.replace('port', '');
                const channelName = `CH ${portNum}`;
                const chFormatted = ch.throughputMbps >= 1000
                  ? `${(ch.throughputMbps / 1000).toFixed(2)} Gbps`
                  : `${ch.throughputMbps.toFixed(0)} Mbps`;
                const statusIcon = ch.status === 'healthy' ? '✓' : ch.status === 'degraded' ? '⚠' : '✗';
                addLogEntry(`  ${statusIcon} ${channelName}: ${chFormatted}`, ch.status === 'healthy' ? 'success' : ch.status === 'degraded' ? 'warning' : 'error');
              });

              // Extract video per-second metrics for plotting
              if (segment.channels && segment.channels.length > 0) {
                const segmentStartTime = segmentStartTimesRef.current[segment.index] || Date.now();
                segment.channels.forEach((ch: { port: string; videoMetrics?: { perSecondMetrics?: VideoPerSecondMetric[] } }) => {
                  const perSecondMetrics = ch.videoMetrics?.perSecondMetrics;
                  if (perSecondMetrics && perSecondMetrics.length > 0) {
                    const portNum = ch.port.replace('port', '');
                    const channelName = `CH ${portNum}`;
                    setVideoSegmentResults(prev => [
                      ...prev,
                      {
                        channel: channelName,
                        segmentIndex: segment.index,
                        segmentName: segment.event_name,
                        segmentStartTime,
                        perSecondMetrics,
                      },
                    ]);
                  }
                });
              }
            }
          }
        }

        // Update metrics from current segment channels
        if (currentSegment && currentSegment.channels && currentSegment.channels.length > 0) {
          const updatedMetrics = CHANNELS.map((ch) => {
            const apiChannel = currentSegment.channels.find(
              (c: { port: string }) => {
                const portNum = c.port.replace('port', '');
                return `CH ${portNum}` === ch || c.port === toApiChannelName(ch);
              }
            );
            const throughput = apiChannel?.throughputMbps || 0;
            return {
              channel: ch,
              throughputMbps: throughput,
              status: apiChannel?.status || 'idle',
              jitterMs: apiChannel?.jitterMs,
              lossPercent: apiChannel?.lossPercent,
              trafficType: apiChannel?.trafficType,
            };
          });
          setChannelMetrics(updatedMetrics);

          // Log throughput every 2 seconds
          if (pollCountRef.current % 2 === 0) {
            const activeChannels = updatedMetrics.filter(m => m.throughputMbps > 0);
            if (activeChannels.length > 0) {
              activeChannels.forEach((m: { channel: string; throughputMbps: number; jitterMs?: number; lossPercent?: number }) => {
                const throughputFormatted = m.throughputMbps >= 1000
                  ? `${(m.throughputMbps / 1000).toFixed(2)} Gbps`
                  : `${m.throughputMbps.toFixed(1)} Mbps`;

                let metricsStr = throughputFormatted;
                if (m.jitterMs !== undefined && m.jitterMs !== null) {
                  metricsStr += ` | jitter: ${m.jitterMs.toFixed(2)}ms`;
                }
                if (m.lossPercent !== undefined && m.lossPercent !== null) {
                  metricsStr += ` | loss: ${m.lossPercent.toFixed(2)}%`;
                }

                addLogEntry(`📊 ${m.channel}: ${metricsStr}`, 'info');
              });

              if (activeChannels.length > 1) {
                const totalMbps = activeChannels.reduce((sum, m) => sum + m.throughputMbps, 0);
                const formatted = totalMbps >= 1000
                  ? `${(totalMbps / 1000).toFixed(2)} Gbps`
                  : `${totalMbps.toFixed(1)} Mbps`;
                addLogEntry(`📈 Total: ${formatted}`, 'info');
              }
            }
          }
        } else if (currentSegment && currentSegment.state === 'testing') {
          // Handle live metrics from backend
          const liveMetrics = data.live_metrics;
          const segmentIndex = currentSegment.index;
          const segmentData = data.segments?.[segmentIndex];
          const segChannelConfigs = segmentData?.channel_configs || [];

          if (liveMetrics && liveMetrics.length > 0) {
            const liveMetricsMap = new Map(
              liveMetrics.map((m: { port: string; throughputMbps: number; status: string; jitterMs?: number; lossPercent?: number }) => [m.port, m])
            );

            const testingMetrics = CHANNELS.map((ch) => {
              const portName = `port${ch.replace('CH ', '')}`;
              const liveData = liveMetricsMap.get(portName) as { throughputMbps: number; status: string; jitterMs?: number; lossPercent?: number } | undefined;
              const channelConfig = segChannelConfigs.find(
                (cc: { channel: string; trafficType: string }) => cc.channel === ch
              );

              return {
                channel: ch,
                throughputMbps: liveData?.throughputMbps || 0,
                status: (liveData?.status || 'idle') as 'testing' | 'idle' | 'active' | 'error' | 'disconnected',
                trafficType: channelConfig?.trafficType,
                jitterMs: liveData?.jitterMs,
                lossPercent: liveData?.lossPercent,
              };
            });
            setChannelMetrics(testingMetrics);

            // Log live throughput every 2 polls
            if (pollCountRef.current % 2 === 0) {
              const activeChannels = testingMetrics.filter(m => m.throughputMbps > 0);
              if (activeChannels.length > 0) {
                activeChannels.forEach((m) => {
                  const throughputFormatted = m.throughputMbps >= 1000
                    ? `${(m.throughputMbps / 1000).toFixed(2)} Gbps`
                    : `${m.throughputMbps.toFixed(1)} Mbps`;
                  let metricsStr = throughputFormatted;
                  if (m.jitterMs !== undefined && m.jitterMs !== null) {
                    metricsStr += ` | jitter: ${m.jitterMs.toFixed(2)}ms`;
                  }
                  if (m.lossPercent !== undefined && m.lossPercent !== null) {
                    metricsStr += ` | loss: ${m.lossPercent.toFixed(2)}%`;
                  }
                  addLogEntry(`📊 ${m.channel}: ${metricsStr}`, 'info');
                });
              }
            }
          } else if (segChannelConfigs.length > 0) {
            // Fallback: No live metrics yet
            const testingMetrics = CHANNELS.map((ch) => {
              const channelConfig = segChannelConfigs.find(
                (cc: { channel: string; trafficType: string }) => cc.channel === ch
              );
              const isActive = channelConfig && channelConfig.trafficType !== 'off';

              return {
                channel: ch,
                throughputMbps: 0,
                status: (isActive ? 'testing' : 'idle') as 'testing' | 'idle',
                trafficType: channelConfig?.trafficType,
              };
            });
            setChannelMetrics(testingMetrics);

            if (pollCountRef.current % 3 === 0) {
              const activeConfigs = segChannelConfigs.filter(
                (cc: { trafficType: string }) => cc.trafficType !== 'off'
              );
              const trafficTypes = activeConfigs.map(
                (cc: { channel: string; trafficType: string }) => `${cc.channel}: ${cc.trafficType}`
              ).join(', ');
              addLogEntry(`⏳ "${currentSegment.event_name}" testing: ${trafficTypes}`, 'info');
            }
          } else {
            if (pollCountRef.current % 3 === 0) {
              addLogEntry(`⏳ Segment "${currentSegment.event_name}" running...`, 'info');
            }
          }
        }
        return;
      }

      // Handle continuous test method (original logic)
      if (data.channels) {
        const updatedMetrics = CHANNELS.map((ch) => {
          const apiChannel = data.channels.find(
            (c: { channel: string }) => c.channel === toApiChannelName(ch)
          );
          return {
            channel: ch,
            throughputMbps: apiChannel?.throughputMbps || apiChannel?.throughput_mbps || 0,
            status: apiChannel?.status || 'idle',
          };
        });
        setChannelMetrics(updatedMetrics);

        if (pollCountRef.current % 2 === 0) {
          const activeChannels = updatedMetrics.filter(m => m.throughputMbps > 0);
          if (activeChannels.length > 0) {
            activeChannels.forEach(m => {
              const formatted = m.throughputMbps >= 1000
                ? `${(m.throughputMbps / 1000).toFixed(2)} Gbps`
                : `${m.throughputMbps.toFixed(0)} Mbps`;
              addLogEntry(`📊 ${m.channel}: ${formatted}`, 'info');
            });
          }
        }
      }
    } catch (err) {
      console.error('Failed to poll metrics:', err);
      addLogEntry('⚠ Failed to poll metrics', 'warning');
    }
  }, [addLogEntry, onTestCompleted, onElapsedUpdate, onTestStateChange, plan.duration, testState]);

  // Start polling
  const startPolling = useCallback(() => {
    pollCountRef.current = 0;
    loggedSkippedChannelsRef.current.clear();
    loggedCompletedSegmentsRef.current.clear();
    loggedSegmentStartedRef.current.clear();
    loggedSegmentEndingRef.current.clear();
    segmentStartTimesRef.current = {};

    const interval = addJitter(
      METRICS_POLL_CONFIG.baseInterval,
      METRICS_POLL_CONFIG.jitterPercent
    );

    pollRef.current = window.setInterval(() => {
      if (stopRequestedRef.current) return;
      pollMetrics();
    }, interval);
  }, [pollMetrics, stopRequestedRef]);

  // Stop polling
  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  // Reset all metrics state
  const resetMetrics = useCallback(() => {
    setChannelMetrics(createInitialMetrics());
    setCurrentEventConfigs(null);
    setVideoSegmentResults([]);
    setEnrichedEvents(plan.events.map(e => ({ ...e, actualStartTime: undefined })));
    setCurrentSegmentIndex(0);
    pollCountRef.current = 0;
    loggedSkippedChannelsRef.current.clear();
    loggedCompletedSegmentsRef.current.clear();
    loggedSegmentStartedRef.current.clear();
    loggedSegmentEndingRef.current.clear();
    segmentStartTimesRef.current = {};
  }, [plan.events]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  return {
    channelMetrics,
    currentEventConfigs,
    videoSegmentResults,
    enrichedEvents,
    currentSegmentIndex,
    startPolling,
    stopPolling,
    resetMetrics,
  };
}
