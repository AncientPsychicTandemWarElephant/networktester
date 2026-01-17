import type { SystemInfo } from '../../components/Settings';

export interface SystemSectionProps {
  systemInfo: SystemInfo | null;
  onRefresh: () => void;
  isLoading?: boolean;
}

export function SystemSection({ systemInfo, onRefresh, isLoading = false }: SystemSectionProps) {
  if (!systemInfo) {
    return (
      <div className="space-y-6" data-testid="system-section">
        <h3 className="text-lg font-bold border-b border-gray-700 pb-2">SYSTEM INFORMATION</h3>
        <div className="text-center py-8 text-gray-500">Loading system information...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="system-section">
      <h3 className="text-lg font-bold border-b border-gray-700 pb-2">SYSTEM INFORMATION</h3>

      {/* Software */}
      <div>
        <h4 className="font-bold text-gray-400 mb-2">SOFTWARE</h4>
        <div className="space-y-1 text-base">
          <div className="flex justify-between">
            <span>Kiosk Version:</span>
            <span className="font-mono">{systemInfo.kioskVersion}</span>
          </div>
          <div className="flex justify-between">
            <span>Backend Version:</span>
            <span className="font-mono">{systemInfo.backendVersion}</span>
          </div>
          <div className="flex justify-between">
            <span>Agent Version:</span>
            <span className="font-mono">{systemInfo.agentVersion}</span>
          </div>
        </div>
      </div>

      {/* System */}
      <div>
        <h4 className="font-bold text-gray-400 mb-2">SYSTEM</h4>
        <div className="space-y-1 text-base">
          <div className="flex justify-between">
            <span>Hostname:</span>
            <span className="font-mono">{systemInfo.hostname}</span>
          </div>
          <div className="flex justify-between">
            <span>Uptime:</span>
            <span className="font-mono">{systemInfo.uptime}</span>
          </div>
          <div className="flex justify-between">
            <span>CPU Usage:</span>
            <span className="font-mono">{systemInfo.cpuUsage}%</span>
          </div>
          <div className="flex justify-between">
            <span>Memory Usage:</span>
            <span className="font-mono">
              {systemInfo.memoryUsage.toFixed(1)} GB / {systemInfo.memoryTotal} GB (
              {((systemInfo.memoryUsage / systemInfo.memoryTotal) * 100).toFixed(0)}%)
            </span>
          </div>
          <div className="flex justify-between">
            <span>Disk Usage:</span>
            <span className="font-mono">
              {systemInfo.diskUsage.toFixed(1)} GB / {systemInfo.diskTotal} GB (
              {((systemInfo.diskUsage / systemInfo.diskTotal) * 100).toFixed(0)}%)
            </span>
          </div>
          <div className="flex justify-between">
            <span>Temperature:</span>
            <span className="font-mono">{systemInfo.temperature}°C</span>
          </div>
        </div>
      </div>

      {/* Network */}
      <div>
        <h4 className="font-bold text-gray-400 mb-2">NETWORK</h4>
        <div className="space-y-1 text-base">
          <div className="flex justify-between">
            <span>Kiosk IP:</span>
            <span className="font-mono">{systemInfo.kioskIp}</span>
          </div>
          <div className="flex justify-between">
            <span>Agent IP:</span>
            <span className="font-mono">{systemInfo.agentIp}</span>
          </div>
          <div className="flex justify-between">
            <span>Agent Ping:</span>
            <span className="font-mono">
              {systemInfo.agentPing !== null ? `${systemInfo.agentPing} ms` : 'N/A'}
            </span>
          </div>
        </div>
      </div>

      {/* Refresh & Actions */}
      <div className="border-t border-gray-700 pt-4 space-y-3">
        <button
          type="button"
          onClick={onRefresh}
          disabled={isLoading}
          className="w-full min-h-[60px] rounded-lg bg-gray-700 hover:bg-gray-600 font-bold focus-ring disabled:opacity-50"
          aria-label="Refresh system information"
          data-testid="refresh-system-button"
        >
          {isLoading ? 'REFRESHING...' : 'REFRESH'}
        </button>
        <div className="flex gap-3">
          <button
            type="button"
            className="flex-1 min-h-[60px] rounded-lg bg-yellow-600 hover:bg-yellow-700 font-bold focus-ring"
            aria-label="Restart kiosk application"
            data-testid="restart-app-button"
          >
            RESTART KIOSK APP
          </button>
          <button
            type="button"
            className="flex-1 min-h-[60px] rounded-lg bg-red-600 hover:bg-red-700 font-bold focus-ring"
            aria-label="Reboot system"
            data-testid="reboot-system-button"
          >
            REBOOT SYSTEM
          </button>
        </div>
      </div>
    </div>
  );
}
