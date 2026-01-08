import type { AgentStatus } from '../../api/kiosk-backend';

export interface StatusBarProps {
  status: AgentStatus;
  ip?: string;
  pingMs?: number;
  errorMessage?: string;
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
      return `CONNECTED ${ip || ''} (${pingMs || 0}ms)`;
    case 'connecting':
      return 'CONNECTING...';
    case 'disconnected':
      return 'DISCONNECTED';
    case 'error':
      return errorMessage ? `ERROR: ${errorMessage}` : 'CONNECTION ERROR';
  }
}

export function StatusBar({ status, ip, pingMs, errorMessage }: StatusBarProps) {
  const config = STATUS_CONFIG[status];
  const statusText = getStatusText(status, ip, pingMs, errorMessage);

  return (
    <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
      <h1 className="text-2xl font-bold tracking-wide">NETWORK TESTER</h1>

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
    </header>
  );
}
