/**
 * SOW-107 REQ-18: Pre-Flight Checklist UI Component
 *
 * Shows checklist before test starts with pass/fail/warn status for each check.
 */

import { useState, useCallback, useEffect } from 'react';
import { api } from '../../api/kiosk-backend';

export interface PreFlightCheckResult {
  name: string;
  status: 'pass' | 'fail' | 'warn' | 'skip' | 'checking';
  message?: string;
  details?: Record<string, unknown>;
  remediation?: string;
}

export interface PreFlightChecklistProps {
  onReady?: (ready: boolean) => void;
  autoRun?: boolean;
  extended?: boolean;
  className?: string;
}

/**
 * Pre-Flight Checklist Component
 *
 * Displays system checks before test execution.
 */
export function PreFlightChecklist({
  onReady,
  autoRun = true,
  extended = true,
  className = '',
}: PreFlightChecklistProps) {
  const [checks, setChecks] = useState<Record<string, PreFlightCheckResult>>({});
  const [isRunning, setIsRunning] = useState(false);
  const [overall, setOverall] = useState<'pass' | 'fail' | 'warn' | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);

  const runChecks = useCallback(async () => {
    setIsRunning(true);
    setOverall(null);

    // Initialize all checks as checking
    setChecks({
      backend_api: { name: 'Backend API', status: 'checking' },
      agent_connection: { name: 'Agent Connection', status: 'checking' },
      network_interfaces: { name: 'Network Interfaces', status: 'checking' },
      iperf3_agent: { name: 'iperf3 on Agent', status: 'checking' },
      connectivity_test: { name: 'Connectivity Test', status: 'checking' },
      ...(extended ? {
        storage_space: { name: 'Storage Space', status: 'checking' },
        udp_buffer: { name: 'UDP Buffer Size', status: 'checking' },
        link_speed: { name: 'Link Speed Detection', status: 'checking' },
        thermal_status: { name: 'Thermal Status', status: 'checking' },
        memory_pressure: { name: 'Memory Pressure', status: 'checking' },
      } : {}),
    });

    try {
      const response = await api.get<{
        overall: string;
        checks: Record<string, {
          name: string;
          status: string;
          message?: string;
          details?: Record<string, unknown>;
          remediation?: string;
        }>;
        warnings?: string[];
        ready_to_test: boolean;
      }>(`/preflight?extended=${extended}`);

      const data = response.data;

      // Update checks
      const updatedChecks: Record<string, PreFlightCheckResult> = {};
      for (const [id, check] of Object.entries(data.checks)) {
        updatedChecks[id] = {
          name: check.name,
          status: check.status as PreFlightCheckResult['status'],
          message: check.message,
          details: check.details,
          remediation: check.remediation,
        };
      }
      setChecks(updatedChecks);
      setOverall(data.overall as 'pass' | 'fail' | 'warn');
      setWarnings(data.warnings || []);

      // Notify parent
      onReady?.(data.ready_to_test);
    } catch (error) {
      console.error('Pre-flight check failed:', error);
      setOverall('fail');
      setChecks(prev => {
        const updated = { ...prev };
        for (const id of Object.keys(updated)) {
          if (updated[id].status === 'checking') {
            updated[id] = { ...updated[id], status: 'fail', message: 'Check failed' };
          }
        }
        return updated;
      });
      onReady?.(false);
    } finally {
      setIsRunning(false);
    }
  }, [extended, onReady]);

  // Auto-run on mount if enabled
  useEffect(() => {
    if (autoRun) {
      runChecks();
    }
  }, [autoRun, runChecks]);

  const getStatusIcon = (status: PreFlightCheckResult['status']) => {
    switch (status) {
      case 'pass':
        return <span className="text-green-400 text-lg">✓</span>;
      case 'fail':
        return <span className="text-red-400 text-lg">✗</span>;
      case 'warn':
        return <span className="text-amber-400 text-lg">⚠</span>;
      case 'skip':
        return <span className="text-gray-500 text-lg">─</span>;
      case 'checking':
        return <span className="text-blue-400 text-lg animate-spin">◌</span>;
      default:
        return <span className="text-gray-400 text-lg">?</span>;
    }
  };

  const passCount = Object.values(checks).filter(c => c.status === 'pass').length;
  const failCount = Object.values(checks).filter(c => c.status === 'fail').length;
  const warnCount = Object.values(checks).filter(c => c.status === 'warn').length;

  return (
    <div
      className={`bg-gray-800 rounded-lg p-4 ${className}`}
      data-testid="preflight-checklist"
      aria-busy={isRunning}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-medium text-white">Pre-Flight Checks</h3>
        <button
          onClick={runChecks}
          disabled={isRunning}
          className="flex items-center gap-2 px-3 py-1.5 bg-gray-700 hover:bg-gray-600
                     text-white rounded text-sm disabled:opacity-50"
          data-testid="run-checks-button"
        >
          <span className={isRunning ? 'animate-spin' : ''}>↻</span>
          {isRunning ? 'Checking...' : 'Run Checks'}
        </button>
      </div>

      {/* Checklist */}
      <div className="space-y-2">
        {Object.entries(checks).map(([id, check]) => (
          <div
            key={id}
            className="flex items-start gap-3 py-2 border-b border-gray-700 last:border-0"
            data-testid={`check-${id}`}
          >
            <div className="mt-0.5 w-6 text-center">{getStatusIcon(check.status)}</div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-white font-medium">{check.name}</span>
              </div>
              {check.message && (
                <p className="text-sm text-gray-400 mt-0.5">{check.message}</p>
              )}
              {check.remediation && check.status === 'warn' && (
                <div className="mt-1 p-2 bg-amber-900/30 rounded text-xs text-amber-300 font-mono">
                  {check.remediation}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Summary */}
      {overall && (
        <div className="mt-4 pt-4 border-t border-gray-700" aria-live="polite">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4 text-sm">
              <span className="text-green-400">✓ {passCount} passed</span>
              {failCount > 0 && <span className="text-red-400">✗ {failCount} failed</span>}
              {warnCount > 0 && <span className="text-amber-400">⚠ {warnCount} warnings</span>}
            </div>
            <div className={`px-3 py-1 rounded font-medium text-sm ${
              overall === 'pass' ? 'bg-green-600 text-white' :
              overall === 'warn' ? 'bg-amber-600 text-white' :
              'bg-red-600 text-white'
            }`}>
              {overall === 'pass' ? 'Ready' : overall === 'warn' ? 'Ready (with warnings)' : 'Not Ready'}
            </div>
          </div>
          {warnings.length > 0 && (
            <div className="mt-3 text-sm text-amber-400">
              <p className="font-medium">Warnings:</p>
              <ul className="list-disc list-inside mt-1">
                {warnings.map((warning, i) => (
                  <li key={i}>{warning}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default PreFlightChecklist;
