// SOW-018: Shared Traffic Engine Hook
// Used by both Load Test (SOW-018) and Production Test (SOW-017)

import { useCallback, useRef, useState } from 'react';
import { api } from '../api/kiosk-backend';
import type { ChannelConfig, ChannelMetrics, TrafficType } from '../components/LoadTest/types';

interface UseTrafficEngineOptions {
  onMetricsUpdate?: (metrics: ChannelMetrics[]) => void;
  onChannelComplete?: (channel: string, throughputMbps: number) => void;
  onError?: (channel: string, error: Error) => void;
  pollIntervalMs?: number;
}

interface TrafficSession {
  sessionId: string;
  channel: string;
  trafficType: TrafficType;
  startTime: number;
}

export interface UseTrafficEngineResult {
  isRunning: boolean;
  activeSessions: TrafficSession[];
  startChannel: (config: ChannelConfig) => Promise<string>;
  stopChannel: (channel: string) => Promise<void>;
  stopAll: () => Promise<void>;
  getMetrics: (channel: string) => ChannelMetrics | undefined;
}

export function useTrafficEngine(options: UseTrafficEngineOptions = {}): UseTrafficEngineResult {
  const {
    onMetricsUpdate,
    onChannelComplete,
    onError,
    pollIntervalMs = 500,
  } = options;

  const [activeSessions, setActiveSessions] = useState<TrafficSession[]>([]);
  const [metrics, setMetrics] = useState<Map<string, ChannelMetrics>>(new Map());
  const pollIntervalsRef = useRef<Map<string, number>>(new Map());

  const isRunning = activeSessions.length > 0;

  // Start traffic generation for a channel
  const startChannel = useCallback(async (config: ChannelConfig): Promise<string> => {
    const channelId = config.channel.toLowerCase().replace(' ', '');

    try {
      // Map traffic type to API parameters
      const apiParams = mapTrafficTypeToApiParams(config.trafficType);

      const response = await api.post('/traffic/start', {
        channel: channelId,
        ...apiParams,
      });

      const sessionId = response.data.sessionId || response.data.session_id;

      const session: TrafficSession = {
        sessionId,
        channel: config.channel,
        trafficType: config.trafficType,
        startTime: Date.now(),
      };

      setActiveSessions(prev => [...prev, session]);

      // Start polling for metrics
      const intervalId = window.setInterval(async () => {
        try {
          const metricsRes = await api.get(`/traffic/${sessionId}/metrics`);
          const data = metricsRes.data;

          const channelMetrics: ChannelMetrics = {
            channel: config.channel,
            throughputMbps: data.throughputMbps || data.throughput_mbps || 0,
            status: data.status === 'error' ? 'error' : data.status === 'active' ? 'active' : 'idle',
          };

          setMetrics(prev => {
            const next = new Map(prev);
            next.set(config.channel, channelMetrics);
            return next;
          });

          // Notify callback
          if (onMetricsUpdate) {
            const allMetrics = Array.from(metrics.values());
            allMetrics.push(channelMetrics);
            onMetricsUpdate(allMetrics);
          }

          // Check if completed
          if (data.completed || data.status === 'completed') {
            window.clearInterval(intervalId);
            pollIntervalsRef.current.delete(config.channel);

            setActiveSessions(prev => prev.filter(s => s.channel !== config.channel));

            if (onChannelComplete) {
              onChannelComplete(config.channel, data.throughputMbps || data.throughput_mbps || 0);
            }
          }
        } catch (err) {
          console.error('Failed to poll metrics:', err);
        }
      }, pollIntervalMs);

      pollIntervalsRef.current.set(config.channel, intervalId);

      return sessionId;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      if (onError) {
        onError(config.channel, error);
      }
      throw error;
    }
  }, [metrics, onMetricsUpdate, onChannelComplete, onError, pollIntervalMs]);

  // Stop traffic generation for a channel
  const stopChannel = useCallback(async (channel: string): Promise<void> => {
    // Clear polling interval
    const intervalId = pollIntervalsRef.current.get(channel);
    if (intervalId) {
      window.clearInterval(intervalId);
      pollIntervalsRef.current.delete(channel);
    }

    // Find session
    const session = activeSessions.find(s => s.channel === channel);
    if (session) {
      try {
        await api.post(`/traffic/${session.sessionId}/stop`);
      } catch {
        // Best effort
      }

      setActiveSessions(prev => prev.filter(s => s.channel !== channel));
    }
  }, [activeSessions]);

  // Stop all traffic
  const stopAll = useCallback(async (): Promise<void> => {
    // Clear all polling intervals
    for (const intervalId of pollIntervalsRef.current.values()) {
      window.clearInterval(intervalId);
    }
    pollIntervalsRef.current.clear();

    // Stop all sessions
    try {
      await api.post('/emergency-stop');
    } catch {
      // Best effort - try individual stops
      for (const session of activeSessions) {
        try {
          await api.post(`/traffic/${session.sessionId}/stop`);
        } catch {
          // Ignore
        }
      }
    }

    setActiveSessions([]);
    setMetrics(new Map());
  }, [activeSessions]);

  // Get metrics for a channel
  const getMetrics = useCallback((channel: string): ChannelMetrics | undefined => {
    return metrics.get(channel);
  }, [metrics]);

  return {
    isRunning,
    activeSessions,
    startChannel,
    stopChannel,
    stopAll,
    getMetrics,
  };
}

// Map TrafficType to API parameters
function mapTrafficTypeToApiParams(trafficType: TrafficType): Record<string, unknown> {
  switch (trafficType) {
    case 'off':
      return { enabled: false };

    case 'bulk-tcp':
      return {
        protocol: 'tcp',
        bandwidth: 'max',
        enabled: true,
      };

    case 'video-4k30':
      return { protocol: 'udp', bandwidth: 25, packetSize: 1316, enabled: true };
    case 'video-4k60':
      return { protocol: 'udp', bandwidth: 50, packetSize: 1316, enabled: true };
    case 'video-1080p30':
      return { protocol: 'udp', bandwidth: 8, packetSize: 1316, enabled: true };
    case 'video-1080p60':
      return { protocol: 'udp', bandwidth: 12, packetSize: 1316, enabled: true };
    case 'video-720p30':
      return { protocol: 'udp', bandwidth: 5, packetSize: 1316, enabled: true };

    case 'lidar-vlp16':
      return { protocol: 'udp', bandwidth: 6.4, burstMode: true, enabled: true };
    case 'lidar-vlp32':
      return { protocol: 'udp', bandwidth: 12.8, burstMode: true, enabled: true };
    case 'lidar-os1-64':
      return { protocol: 'udp', bandwidth: 38, burstMode: true, enabled: true };

    case 'rs485-slow':
      return { protocol: 'rs485', baudRate: 9600, enabled: true };
    case 'rs485-standard':
      return { protocol: 'rs485', baudRate: 115200, enabled: true };
    case 'rs485-fast':
      return { protocol: 'rs485', baudRate: 921600, enabled: true };

    case 'custom':
    default:
      return { enabled: true };
  }
}
