/**
 * SOW-064: Hook for USB Ethernet Interface Mapping
 *
 * Provides state and actions for:
 * - Getting current interface status
 * - Loading/saving interface mapping config
 * - Scanning and applying saved mapping
 * - Learning current state as new mapping
 */

import { useState, useCallback } from 'react';
import type {
  InterfaceMappingConfig,
  InterfaceStatusResponse,
  ScanResponse,
} from '../components/Settings/types';

// API base URL - must use port 3001 (backend), not relative URL
const getBackendUrl = () => {
  const host = window.location.hostname || 'localhost';
  return `http://${host}:3001`;
};
const API_BASE = `${getBackendUrl()}/api/v1/system`;

export interface UseInterfaceMappingReturn {
  // State
  interfaceStatus: InterfaceStatusResponse | null;
  mapping: InterfaceMappingConfig | null;
  isLoading: boolean;
  error: string | null;
  lastScanResults: ScanResponse | null;

  // Actions
  fetchInterfaceStatus: () => Promise<void>;
  fetchMapping: () => Promise<void>;
  saveMapping: (mapping: InterfaceMappingConfig) => Promise<void>;
  scanAndApply: () => Promise<ScanResponse>;
  learnCurrent: () => Promise<InterfaceMappingConfig>;
  relearn: () => Promise<ScanResponse>;  // SOW-065: Combined learn + apply
}

export function useInterfaceMapping(): UseInterfaceMappingReturn {
  const [interfaceStatus, setInterfaceStatus] = useState<InterfaceStatusResponse | null>(null);
  const [mapping, setMapping] = useState<InterfaceMappingConfig | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastScanResults, setLastScanResults] = useState<ScanResponse | null>(null);

  /**
   * Fetch current interface status from GET /system/interfaces
   */
  const fetchInterfaceStatus = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/interfaces`);
      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Failed to fetch: ${response.statusText}`);
      }
      const data = await response.json();
      setInterfaceStatus(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch interface status';
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  /**
   * Fetch saved mapping from GET /system/interfaces/mapping
   */
  const fetchMapping = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/interfaces/mapping`);
      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Failed to fetch: ${response.statusText}`);
      }
      const data = await response.json();
      setMapping(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to fetch mapping';
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  /**
   * Save mapping via PUT /system/interfaces/mapping
   */
  const saveMapping = useCallback(async (newMapping: InterfaceMappingConfig) => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/interfaces/mapping`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newMapping),
      });
      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Failed to save: ${response.statusText}`);
      }
      const data = await response.json();
      setMapping(data);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to save mapping';
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, []);

  /**
   * Scan and apply mapping via POST /system/interfaces/scan
   */
  const scanAndApply = useCallback(async (): Promise<ScanResponse> => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/interfaces/scan`, {
        method: 'POST',
      });
      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Failed to scan: ${response.statusText}`);
      }
      const data: ScanResponse = await response.json();
      setLastScanResults(data);

      // Refresh interface status after applying
      await fetchInterfaceStatus();

      return data;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to scan and apply';
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, [fetchInterfaceStatus]);

  /**
   * Learn current state via POST /system/interfaces/learn
   */
  const learnCurrent = useCallback(async (): Promise<InterfaceMappingConfig> => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/interfaces/learn`, {
        method: 'POST',
      });
      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Failed to learn: ${response.statusText}`);
      }
      const data: InterfaceMappingConfig = await response.json();
      setMapping(data);

      // Refresh interface status after learning
      await fetchInterfaceStatus();

      return data;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to learn current mapping';
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, [fetchInterfaceStatus]);

  /**
   * SOW-065: Re-learn adapters and apply IPs via POST /system/interfaces/relearn
   * Combined operation that learns current adapters and applies IPs in one step.
   */
  const relearn = useCallback(async (): Promise<ScanResponse> => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/interfaces/relearn`, {
        method: 'POST',
      });
      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Failed to relearn: ${response.statusText}`);
      }
      const data: ScanResponse = await response.json();
      setLastScanResults(data);

      // Refresh interface status and mapping after relearning
      await fetchInterfaceStatus();
      await fetchMapping();

      return data;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to relearn adapters';
      setError(message);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, [fetchInterfaceStatus, fetchMapping]);

  return {
    interfaceStatus,
    mapping,
    isLoading,
    error,
    lastScanResults,
    fetchInterfaceStatus,
    fetchMapping,
    saveMapping,
    scanAndApply,
    learnCurrent,
    relearn,
  };
}
