/**
 * SOW-069: Initialization Hook for Boot Loading Screen
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { api } from '../../api/kiosk-backend';
import type { InitializationStatus, BootState, InitializationCheck } from './types';

// Configuration
const CHECK_INTERVALS = {
  backend: 2000,
  agent: 2000,
  adapters: 3000,
  interfaces: 5000,
};

const TOTAL_TIMEOUT_MS = 90000; // 90 seconds
const INDIVIDUAL_TIMEOUT_MS = 5000;

// Get expected adapter count from localStorage
function getExpectedAdapters(): number {
  try {
    const stored = localStorage.getItem('networktester.expectedAdapters');
    if (stored !== null) {
      const count = parseInt(stored, 10);
      if (!isNaN(count) && count >= 0) {
        return count;
      }
    }
  } catch {
    // Ignore
  }
  return 4; // Default
}

// Calculate overall progress
function calculateProgress(status: InitializationStatus): number {
  let progress = 0;

  // Backend ready: 25%
  if (status.backendReady) progress += 25;

  // Agent ready: 25%
  if (status.agentReady) progress += 25;

  // Adapters detected: 25% (proportional)
  if (status.adaptersExpected > 0) {
    progress += 25 * Math.min(1, status.adaptersDetected / status.adaptersExpected);
  } else {
    progress += 25; // Skip if no adapters expected
  }

  // Interfaces configured: 25%
  if (status.interfacesConfigured) progress += 25;

  return Math.round(progress);
}

export function useInitialization() {
  const [isReady, setIsReady] = useState(false);
  const [bootState, setBootState] = useState<BootState>('booting');
  const [error, setError] = useState<string | null>(null);
  const [errorDetails, setErrorDetails] = useState<string[]>([]);
  const [checks, setChecks] = useState<InitializationCheck[]>([
    { id: 'backend', name: 'Backend API', status: 'pending' },
    { id: 'agent', name: 'Agent Connection', status: 'pending' },
    { id: 'adapters', name: 'Network Adapters', status: 'pending' },
    { id: 'interfaces', name: 'Interface Configuration', status: 'pending' },
  ]);
  const [status, setStatus] = useState<InitializationStatus>({
    backendReady: false,
    agentReady: false,
    adaptersDetected: 0,
    adaptersExpected: getExpectedAdapters(),
    interfacesConfigured: false,
    overallProgress: 0,
    currentStep: 'Starting...',
  });

  const abortRef = useRef(false);
  const startTimeRef = useRef<number>(0);

  // Update a specific check
  const updateCheck = useCallback((id: string, update: Partial<InitializationCheck>) => {
    setChecks(prev => prev.map(c => c.id === id ? { ...c, ...update } : c));
  }, []);

  // Check backend health
  const checkBackend = useCallback(async (): Promise<boolean> => {
    updateCheck('backend', { status: 'checking' });
    try {
      const response = await api.get('/health', { timeout: INDIVIDUAL_TIMEOUT_MS });
      if (response.status === 200) {
        updateCheck('backend', { status: 'pass', message: 'API responsive' });
        return true;
      }
    } catch {
      updateCheck('backend', { status: 'fail', message: 'Not responding' });
    }
    return false;
  }, [updateCheck]);

  // Check agent connection and routing
  const checkAgent = useCallback(async (): Promise<boolean> => {
    updateCheck('agent', { status: 'checking' });
    try {
      const response = await api.get('/health', { timeout: INDIVIDUAL_TIMEOUT_MS });
      const data = response.data;

      if (data.agent?.status === 'connected') {
        const routeIface = data.agent?.route_interface;
        const latency = data.agent?.ping_ms;
        updateCheck('agent', {
          status: 'pass',
          message: routeIface ? `via ${routeIface}` : 'Connected',
          value: latency ? `${latency}ms` : undefined,
        });
        setStatus(prev => ({
          ...prev,
          routeInterface: routeIface,
          routeLatencyMs: latency,
        }));
        return true;
      } else {
        updateCheck('agent', { status: 'fail', message: 'Disconnected' });
      }
    } catch {
      updateCheck('agent', { status: 'fail', message: 'Not reachable' });
    }
    return false;
  }, [updateCheck]);

  // Check network adapters
  const checkAdapters = useCallback(async (): Promise<{ detected: number; ready: boolean }> => {
    updateCheck('adapters', { status: 'checking' });
    try {
      const response = await api.get('/system/interfaces', { timeout: INDIVIDUAL_TIMEOUT_MS });
      const interfaces = response.data?.interfaces || [];
      const detected = interfaces.length;
      const expected = getExpectedAdapters();

      if (detected >= expected) {
        updateCheck('adapters', { status: 'pass', value: `${detected}/${expected}` });
        return { detected, ready: true };
      } else {
        updateCheck('adapters', { status: 'checking', value: `${detected}/${expected}` });
        return { detected, ready: false };
      }
    } catch {
      updateCheck('adapters', { status: 'warn', message: 'Check failed' });
      return { detected: 0, ready: false };
    }
  }, [updateCheck]);

  // Configure interfaces
  const configureInterfaces = useCallback(async (): Promise<boolean> => {
    updateCheck('interfaces', { status: 'checking' });
    try {
      const response = await api.post('/system/interfaces/scan', {}, { timeout: 15000 });
      const data = response.data;

      if (data.success || data.agent_reachable) {
        const routeInfo = data.agent_routing;
        if (routeInfo?.interface) {
          updateCheck('interfaces', {
            status: 'pass',
            message: `Route: ${routeInfo.interface}`,
          });
        } else {
          updateCheck('interfaces', { status: 'pass', message: 'Configured' });
        }
        return true;
      } else {
        updateCheck('interfaces', { status: 'warn', message: 'Partial' });
        return false;
      }
    } catch {
      updateCheck('interfaces', { status: 'fail', message: 'Failed' });
      return false;
    }
  }, [updateCheck]);

  // Main initialization sequence
  const runInitialization = useCallback(async () => {
    abortRef.current = false;
    startTimeRef.current = Date.now();
    setBootState('booting');
    setError(null);
    setErrorDetails([]);

    // Reset checks
    setChecks([
      { id: 'backend', name: 'Backend API', status: 'pending' },
      { id: 'agent', name: 'Agent Connection', status: 'pending' },
      { id: 'adapters', name: 'Network Adapters', status: 'pending' },
      { id: 'interfaces', name: 'Interface Configuration', status: 'pending' },
    ]);

    let newStatus: InitializationStatus = {
      backendReady: false,
      agentReady: false,
      adaptersDetected: 0,
      adaptersExpected: getExpectedAdapters(),
      interfacesConfigured: false,
      overallProgress: 0,
      currentStep: 'Checking backend...',
    };
    setStatus(newStatus);

    // Step 1: Check backend (retry until success or timeout)
    while (!abortRef.current) {
      const elapsed = Date.now() - startTimeRef.current;
      if (elapsed > TOTAL_TIMEOUT_MS) {
        setBootState('error');
        setError('Initialization Timeout');
        setErrorDetails(['Backend API did not respond within timeout period']);
        return;
      }

      const backendOk = await checkBackend();
      if (backendOk) {
        newStatus = { ...newStatus, backendReady: true };
        setStatus(prev => ({ ...prev, ...newStatus, overallProgress: calculateProgress(newStatus) }));
        break;
      }

      await new Promise(r => setTimeout(r, CHECK_INTERVALS.backend));
    }

    if (abortRef.current) return;
    setBootState('connecting');
    newStatus.currentStep = 'Connecting to agent...';
    setStatus(prev => ({ ...prev, currentStep: newStatus.currentStep }));

    // Step 2: Check adapters and agent in parallel, configure interfaces
    let adaptersReady = false;
    let agentReady = false;
    let attempts = 0;
    const maxAttempts = Math.ceil((TOTAL_TIMEOUT_MS - (Date.now() - startTimeRef.current)) / CHECK_INTERVALS.adapters);

    while (!abortRef.current && attempts < maxAttempts) {
      const elapsed = Date.now() - startTimeRef.current;
      if (elapsed > TOTAL_TIMEOUT_MS) break;

      // Check adapters
      if (!adaptersReady) {
        const adapterResult = await checkAdapters();
        newStatus.adaptersDetected = adapterResult.detected;
        adaptersReady = adapterResult.ready;
      }

      // Check agent
      if (!agentReady) {
        agentReady = await checkAgent();
        newStatus.agentReady = agentReady;
      }

      // If adapters are ready but agent isn't, try configuring interfaces
      if (adaptersReady && !agentReady) {
        setBootState('detecting');
        newStatus.currentStep = 'Configuring interfaces...';
        setStatus(prev => ({ ...prev, currentStep: newStatus.currentStep }));

        const configured = await configureInterfaces();
        if (configured) {
          newStatus.interfacesConfigured = true;
          // Recheck agent after configuration
          agentReady = await checkAgent();
          newStatus.agentReady = agentReady;
        }
      }

      // Update progress
      setStatus(prev => ({ ...prev, ...newStatus, overallProgress: calculateProgress(newStatus) }));

      // Exit if all checks pass
      if (adaptersReady && agentReady) {
        newStatus.interfacesConfigured = true;
        updateCheck('interfaces', { status: 'pass', message: 'Ready' });
        break;
      }

      attempts++;
      await new Promise(r => setTimeout(r, CHECK_INTERVALS.adapters));
    }

    if (abortRef.current) return;

    // Final state determination
    const elapsed = Date.now() - startTimeRef.current;
    const timedOut = elapsed > TOTAL_TIMEOUT_MS;

    if (agentReady) {
      // Success
      newStatus.interfacesConfigured = true;
      newStatus.overallProgress = 100;
      newStatus.currentStep = 'Ready';
      setStatus(prev => ({ ...prev, ...newStatus }));
      setBootState('ready');
      setIsReady(true);
    } else if (timedOut) {
      // Timeout
      setBootState('error');
      setError('Initialization Timeout');
      const details: string[] = [];
      if (!newStatus.backendReady) details.push('Backend API not responding');
      if (!newStatus.agentReady) details.push('Agent not connected');
      if (newStatus.adaptersDetected < newStatus.adaptersExpected) {
        details.push(`Network Adapters: ${newStatus.adaptersDetected}/${newStatus.adaptersExpected} detected`);
      }
      setErrorDetails(details);
    } else {
      // Partial success - allow continue anyway
      setBootState('error');
      setError('Initialization Incomplete');
      const details: string[] = [];
      if (!newStatus.agentReady) details.push('Agent not connected - check tether cable');
      if (newStatus.adaptersDetected < newStatus.adaptersExpected) {
        details.push(`Only ${newStatus.adaptersDetected} of ${newStatus.adaptersExpected} adapters detected`);
      }
      setErrorDetails(details);
    }
  }, [checkBackend, checkAgent, checkAdapters, configureInterfaces, updateCheck]);

  // Retry handler
  const retry = useCallback(() => {
    setIsReady(false);
    runInitialization();
  }, [runInitialization]);

  // Continue anyway handler
  const continueAnyway = useCallback(() => {
    setIsReady(true);
    setBootState('ready');
  }, []);

  // Start initialization on mount
  useEffect(() => {
    runInitialization();
    return () => {
      abortRef.current = true;
    };
  }, [runInitialization]);

  return {
    isReady,
    bootState,
    status,
    checks,
    error,
    errorDetails,
    retry,
    continueAnyway,
  };
}
