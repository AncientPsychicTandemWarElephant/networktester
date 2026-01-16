/**
 * WebSocket hook for real-time metrics streaming per SOW-015.
 *
 * Provides automatic reconnection with exponential backoff and
 * state recovery on reconnect.
 */

import { useEffect, useRef, useState, useCallback } from 'react';

export interface MetricsMessage {
  port_name: string;
  throughput_bps: number;
  timestamp: string;
  jitter_ms?: number;
  packet_loss_pct?: number;
  retransmits?: number;
}

export interface UseMetricsStreamOptions {
  sessionId: string;
  onMetrics: (metrics: MetricsMessage) => void;
  onError?: (error: Error) => void;
  reconnectAttempts?: number;
  reconnectDelay?: number;
  enabled?: boolean;
}

export interface UseMetricsStreamResult {
  connected: boolean;
  attempts: number;
  reconnect: () => void;
  disconnect: () => void;
}

export function useMetricsStream({
  sessionId,
  onMetrics,
  onError,
  reconnectAttempts = 5,
  reconnectDelay = 1000,
  enabled = true,
}: UseMetricsStreamOptions): UseMetricsStreamResult {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [attempts, setAttempts] = useState(0);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout>>();
  const enabledRef = useRef(enabled);
  // SOW-093: Store latest connect function in ref to prevent stale closure
  const connectRef = useRef<() => void>(() => {});

  // Keep enabled ref in sync
  useEffect(() => {
    enabledRef.current = enabled;
  }, [enabled]);

  const connect = useCallback(() => {
    if (!enabledRef.current) return;
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    // Build WebSocket URL
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const ws = new WebSocket(`${protocol}//${host}/ws/metrics/${sessionId}`);

    ws.onopen = () => {
      setConnected(true);
      setAttempts(0);
      console.log('Metrics stream connected');
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data) as MetricsMessage;
        onMetrics(data);
      } catch (e) {
        console.error('Failed to parse metrics:', e);
      }
    };

    ws.onerror = (event) => {
      console.error('WebSocket error:', event);
      onError?.(new Error('WebSocket connection error'));
    };

    ws.onclose = () => {
      setConnected(false);
      wsRef.current = null;

      // Attempt reconnection with exponential backoff
      // SOW-093: Use ref to always call latest connect function
      if (enabledRef.current && attempts < reconnectAttempts) {
        const delay = reconnectDelay * Math.pow(2, attempts);
        reconnectTimeoutRef.current = setTimeout(() => {
          setAttempts((a) => a + 1);
          connectRef.current();
        }, delay);
      }
    };

    wsRef.current = ws;
  }, [sessionId, onMetrics, onError, attempts, reconnectAttempts, reconnectDelay]);

  // SOW-093: Keep connectRef in sync with latest connect function
  useEffect(() => {
    connectRef.current = connect;
  }, [connect]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setConnected(false);
    setAttempts(0);
  }, []);

  useEffect(() => {
    if (enabled && sessionId) {
      connect();
    }
    return () => disconnect();
  }, [enabled, sessionId, connect, disconnect]);

  return { connected, attempts, reconnect: connect, disconnect };
}
