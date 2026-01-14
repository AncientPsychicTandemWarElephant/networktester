/**
 * SOW-065: Simplified Adapter Status Display
 *
 * Shows status-only view of USB ethernet adapters (CH1-CH4) and agent reachability.
 * Provides single RE-LEARN button for hardware changes.
 */

import { useState, useEffect } from 'react';
import { useInterfaceMapping } from '../../hooks/useInterfaceMapping';
import { ConfirmDialog } from '../shared/ConfirmDialog';

// Fixed IP convention per SOW-065
// SOW-066: Added DIAG for onboard ethernet (not used for testing)
const CHANNEL_IPS: Record<string, string> = {
  DIAG: '10.42.0.40',
  CH1: '10.42.0.50',
  CH2: '10.42.0.52',
  CH3: '10.42.0.53',
  CH4: '10.42.0.54',
};

const CHANNEL_LABELS: Record<string, string> = {
  DIAG: 'Onboard',
  CH1: 'Tether',
};

type AdapterRowStatus = 'configured' | 'issue' | 'missing';

interface AdapterRowData {
  channel: string;
  label?: string;
  status: AdapterRowStatus;
  interfaceName: string | null;
  ip: string | null;
}

export interface AdapterStatusProps {
  /** Additional CSS class names */
  className?: string;
}

/**
 * Status icon component with proper colors per SOW-065
 */
function StatusIcon({ status, testId }: { status: AdapterRowStatus; testId: string }) {
  if (status === 'configured') {
    return (
      <span
        className="text-[#22c55e] text-xl font-bold"
        data-testid={testId}
        aria-label="Configured and up"
      >
        ✓
      </span>
    );
  }
  if (status === 'issue') {
    return (
      <span
        className="text-[#f59e0b] text-xl font-bold"
        data-testid={testId}
        aria-label="Issue detected"
      >
        ⚠
      </span>
    );
  }
  return (
    <span
      className="text-[#ef4444] text-xl font-bold"
      data-testid={testId}
      aria-label="Not detected"
    >
      ✗
    </span>
  );
}

/**
 * Single adapter row displaying channel status
 */
function AdapterRow({ data }: { data: AdapterRowData }) {
  const testIdChannel = data.channel.toLowerCase().replace(' ', ''); // "ch1"

  return (
    <div
      className="flex items-center gap-4 py-3 min-h-[48px] border-b border-gray-700 last:border-0"
      data-testid={`adapter-row-${testIdChannel}`}
    >
      {/* Channel name with optional label */}
      <div className="w-32 font-medium">
        {data.channel}
        {data.label && (
          <span className="text-gray-400 text-sm ml-2">({data.label})</span>
        )}
      </div>

      {/* Status icon */}
      <div className="w-8">
        <StatusIcon status={data.status} testId={`status-icon-${testIdChannel}`} />
      </div>

      {/* Interface name */}
      <div className="w-24 text-gray-300">
        {data.interfaceName || 'Not detected'}
      </div>

      {/* IP address */}
      <div className="flex-1 text-gray-300 font-mono">
        {data.ip || '—'}
      </div>
    </div>
  );
}

/**
 * Agent status row
 */
function AgentRow({ reachable, ip }: { reachable: boolean; ip: string }) {
  return (
    <div
      className="flex items-center gap-4 py-3 min-h-[48px] border-t-2 border-gray-600 mt-2"
      data-testid="adapter-row-agent"
    >
      {/* Label */}
      <div className="w-32 font-medium">Agent</div>

      {/* Status icon */}
      <div className="w-8">
        <StatusIcon
          status={reachable ? 'configured' : 'missing'}
          testId="status-icon-agent"
        />
      </div>

      {/* Reachability text */}
      <div className="flex-1 text-gray-300">
        {reachable ? 'Reachable' : 'Unreachable'}
        <span className="ml-2 text-gray-500 font-mono">({ip})</span>
      </div>
    </div>
  );
}

export function AdapterStatus({ className = '' }: AdapterStatusProps) {
  const {
    interfaceStatus,
    mapping,
    isLoading,
    error,
    fetchInterfaceStatus,
    fetchMapping,
    scanAndApply,
    relearn,
  } = useInterfaceMapping();

  const [showConfirm, setShowConfirm] = useState(false);
  const [relearnError, setRelearnError] = useState<string | null>(null);
  const [relearnSuccess, setRelearnSuccess] = useState(false);
  const [isRescanning, setIsRescanning] = useState(false);

  // Fetch status and mapping on mount
  useEffect(() => {
    fetchInterfaceStatus().catch(() => {});
    fetchMapping().catch(() => {});
  }, [fetchInterfaceStatus, fetchMapping]);

  // Build adapter row data from interface status and mapping
  // SOW-066: Added DIAG channel for onboard ethernet
  const getAdapterRows = (): AdapterRowData[] => {
    const channels = ['DIAG', 'CH1', 'CH2', 'CH3', 'CH4'];

    return channels.map((ch) => {
      // Format display: "CH1" -> "CH 1", "DIAG" stays as "DIAG"
      const displayChannel = ch === 'DIAG' ? 'DIAG' : ch.replace('CH', 'CH ');
      const expectedIp = CHANNEL_IPS[ch];
      const label = CHANNEL_LABELS[ch];

      // Find interface assigned to this channel
      const iface = interfaceStatus?.interfaces.find((i) => i.channel === ch);

      if (!iface) {
        // Channel not detected
        return {
          channel: displayChannel,
          label,
          status: 'missing' as const,
          interfaceName: null,
          ip: null,
        };
      }

      // Check if configured correctly
      const isConfigured = iface.is_up && iface.ip === expectedIp;
      const hasIssue = !iface.is_up || (iface.ip && iface.ip !== expectedIp);

      return {
        channel: displayChannel,
        label,
        status: isConfigured ? 'configured' : hasIssue ? 'issue' : 'missing',
        interfaceName: iface.name,
        ip: iface.ip,
      };
    });
  };

  // SOW-066: Rescan applies saved mapping to current interfaces
  // This re-applies IPs after USB adapters are unplugged/replugged
  const handleRescan = async () => {
    setIsRescanning(true);
    setRelearnError(null);
    try {
      // Call scanAndApply which applies saved MAC->IP mapping to current interfaces
      await scanAndApply();
    } catch (err) {
      setRelearnError(err instanceof Error ? err.message : 'Failed to rescan adapters');
    } finally {
      setIsRescanning(false);
    }
  };

  const handleRelearnClick = () => {
    setShowConfirm(true);
    setRelearnError(null);
    setRelearnSuccess(false);
  };

  const handleConfirmRelearn = async () => {
    setShowConfirm(false);
    setRelearnError(null);
    setRelearnSuccess(false);

    try {
      await relearn();
      setRelearnSuccess(true);
      // Clear success message after a few seconds
      setTimeout(() => setRelearnSuccess(false), 3000);
    } catch (err) {
      setRelearnError(err instanceof Error ? err.message : 'Failed to relearn adapters');
    }
  };

  const adapterRows = getAdapterRows();
  const agentIp = interfaceStatus?.agent_ip || mapping?.agent_ip || '10.42.0.51';
  const agentReachable = interfaceStatus?.agent_reachable ?? false;

  return (
    <div className={`bg-gray-800 rounded-lg p-4 ${className}`} data-testid="adapter-status">
      <h3 className="text-lg font-bold mb-4 text-gray-100">ADAPTER STATUS</h3>

      {/* Error display */}
      {(error || relearnError) && (
        <div className="bg-red-900/50 border border-red-500 rounded-lg p-3 mb-4 text-red-200">
          {error || relearnError}
        </div>
      )}

      {/* Success message */}
      {relearnSuccess && (
        <div className="bg-green-900/50 border border-green-500 rounded-lg p-3 mb-4 text-green-200">
          Adapters re-learned successfully!
        </div>
      )}

      {/* Adapter rows */}
      <div className="mb-4">
        {adapterRows.map((row) => (
          <AdapterRow key={row.channel} data={row} />
        ))}

        {/* Agent row */}
        <AgentRow reachable={agentReachable} ip={agentIp} />
      </div>

      {/* Info text */}
      <p className="text-gray-400 text-sm mb-4">
        Adapters are auto-configured on boot.
      </p>

      {/* SOW-066: RESCAN and RE-LEARN buttons in row layout */}
      <div className="flex gap-4">
        {/* RESCAN button - refresh status without reassigning */}
        <button
          type="button"
          onClick={handleRescan}
          disabled={isRescanning || isLoading}
          className={`flex-1 min-h-[60px] rounded-lg font-bold text-lg transition-all focus-ring btn-press
            ${isRescanning || isLoading
              ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
              : 'bg-gray-600 hover:bg-gray-500 text-white'
            }`}
          data-testid="rescan-button"
          aria-busy={isRescanning}
        >
          {isRescanning ? 'SCANNING...' : '🔄 RESCAN'}
        </button>

        {/* RE-LEARN button - reassign channels */}
        <button
          type="button"
          onClick={handleRelearnClick}
          disabled={isLoading || isRescanning}
          className={`flex-1 min-h-[60px] rounded-lg font-bold text-lg transition-all focus-ring btn-press
            ${isLoading || isRescanning
              ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
              : 'bg-blue-600 hover:bg-blue-700 text-white'
            }`}
          data-testid="relearn-button"
          aria-busy={isLoading}
        >
          {isLoading ? 'WORKING...' : '📷 RE-LEARN'}
        </button>
      </div>

      {/* Help text */}
      <p className="text-gray-500 text-sm mt-3 text-center">
        RESCAN: Refresh status  •  RE-LEARN: Reassign channels (use only if hardware changed)
      </p>

      {/* Confirmation dialog */}
      <ConfirmDialog
        isOpen={showConfirm}
        title="Re-Learn Adapters?"
        message="This will reassign all adapters to channels based on current detection order. Continue?"
        confirmLabel="RE-LEARN"
        cancelLabel="CANCEL"
        variant="warning"
        onConfirm={handleConfirmRelearn}
        onCancel={() => setShowConfirm(false)}
      />
    </div>
  );
}
