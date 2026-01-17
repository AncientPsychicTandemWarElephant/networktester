import type { AgentStatus } from '../../api/kiosk-backend';

export interface StatusBarProps {
  status: AgentStatus;
  ip?: string;
  pingMs?: number;
  cpuTemp?: number;
  cpuPercent?: number;
  errorMessage?: string;
}

// Get temperature color based on value
function getTempColor(temp: number): string {
  if (temp >= 80) return 'text-red-500';
  if (temp >= 70) return 'text-orange-500';
  if (temp >= 60) return 'text-yellow-500';
  return 'text-green-500';
}

// Get CPU load color based on value
function getLoadColor(percent: number): string {
  if (percent >= 90) return 'text-red-500';
  if (percent >= 70) return 'text-orange-500';
  if (percent >= 50) return 'text-yellow-500';
  return 'text-green-500';
}

const STATUS_CONFIG: Record<
  AgentStatus,
  { icon: string; color: string; textColor: string; ariaLive: 'polite' | 'assertive' }
> = {
  connected: {
    icon: '\u25CF', // ●
    color: 'text-status-connected',
    textColor: 'text-status-connected',
    ariaLive: 'polite',
  },
  connecting: {
    icon: '\u25D0', // ◐
    color: 'text-status-connecting',
    textColor: 'text-status-connecting',
    ariaLive: 'polite',
  },
  disconnected: {
    icon: '\u25CF', // ●
    color: 'text-status-error',
    textColor: 'text-status-error',
    ariaLive: 'assertive',
  },
  error: {
    icon: '\u26A0', // ⚠
    color: 'text-status-error',
    textColor: 'text-status-error',
    ariaLive: 'assertive',
  },
};

function getStatusText(
  status: AgentStatus,
  ip?: string,
  pingMs?: number,
  errorMessage?: string
): string {
  switch (status) {
    case 'connected':
      // SOW-104: Show "--" if ping measurement fails or is 0, otherwise show actual latency
      const pingDisplay = pingMs && pingMs > 0 ? `${pingMs.toFixed(0)}ms` : '--';
      return `CONNECTED ${ip || ''} (${pingDisplay})`;
    case 'connecting':
      return 'CONNECTING...';
    case 'disconnected':
      return 'DISCONNECTED';
    case 'error':
      return errorMessage ? `ERROR: ${errorMessage}` : 'CONNECTION ERROR';
  }
}

export function StatusBar({ status, ip, pingMs, cpuTemp, cpuPercent, errorMessage }: StatusBarProps) {
  const config = STATUS_CONFIG[status];
  const statusText = getStatusText(status, ip, pingMs, errorMessage);

  return (
    <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
      <h1 className="text-2xl font-bold tracking-wide">NETWORK TESTER</h1>

      <div className="flex items-center gap-6">
        {/* CPU Stats */}
        {(cpuTemp != null && cpuTemp > 0) || (cpuPercent != null) ? (
          <div className="flex items-center gap-4" data-testid="cpu-stats">
            {cpuTemp != null && cpuTemp > 0 && (
              <div className="flex items-center gap-1">
                <span className="text-gray-400">CPU:</span>
                <span className={getTempColor(cpuTemp)}>{cpuTemp}°C</span>
              </div>
            )}
            {cpuPercent != null && (
              <div className="flex items-center gap-1">
                <span className="text-gray-400">Load:</span>
                <span className={getLoadColor(cpuPercent)}>{cpuPercent.toFixed(0)}%</span>
              </div>
            )}
          </div>
        ) : null}

        {/* Agent Status */}
        <div
          className="flex items-center gap-2"
          role="status"
          aria-live={config.ariaLive}
          aria-label={`Agent status: ${statusText}`}
          data-testid="agent-status"
        >
          <span className="text-gray-400">Agent:</span>
          <span
            className={`${config.color} ${status === 'connecting' ? 'status-pulse' : ''}`}
            aria-hidden="true"
          >
            {config.icon}
          </span>
          <span className={config.textColor}>{statusText}</span>
        </div>
      </div>
    </header>
  );
}
