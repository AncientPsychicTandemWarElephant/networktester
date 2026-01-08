import { useState } from 'react';
import type { SettingsConfig, InterfaceMapping } from '../../components/Settings';
import { InterfaceTable } from '../../components/Settings';

export interface NetworkSectionProps {
  settings: SettingsConfig;
  onUpdate: (updates: Partial<SettingsConfig>) => void;
  interfaces: InterfaceMapping[];
  onRefreshInterfaces: () => void;
  onTestConnection: () => Promise<{ success: boolean; pingMs?: number }>;
  isLoading: boolean;
}

export function NetworkSection({
  settings,
  onUpdate,
  interfaces,
  onRefreshInterfaces,
  onTestConnection,
  isLoading,
}: NetworkSectionProps) {
  const [testResult, setTestResult] = useState<{ success: boolean; pingMs?: number } | null>(null);
  const [isTesting, setIsTesting] = useState(false);

  const handleTestConnection = async () => {
    setIsTesting(true);
    setTestResult(null);
    const result = await onTestConnection();
    setTestResult(result);
    setIsTesting(false);
  };

  return (
    <div className="space-y-6" data-testid="network-section">
      <h3 className="text-lg font-bold border-b border-gray-700 pb-2">NETWORK CONFIGURATION</h3>

      {/* Agent IP */}
      <div className="space-y-2">
        <label className="block font-medium">Agent IP Address:</label>
        <div className="flex gap-2">
          <input
            type="text"
            value={settings.network.agentIp}
            onChange={(e) =>
              onUpdate({ network: { ...settings.network, agentIp: e.target.value } })
            }
            className="flex-1 min-h-[60px] px-4 bg-gray-700 rounded-lg text-lg font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="10.42.0.51"
            aria-label="Agent IP address"
            data-testid="agent-ip-input"
          />
          <button
            type="button"
            onClick={handleTestConnection}
            disabled={isTesting}
            className="min-w-[120px] min-h-[60px] px-4 rounded-lg bg-blue-600 hover:bg-blue-700 font-bold focus-ring disabled:opacity-50"
            aria-label="Test agent connection"
            data-testid="test-connection-button"
          >
            {isTesting ? 'TESTING...' : 'TEST'}
          </button>
        </div>
        {testResult !== null && (
          <p
            className={`text-sm ${testResult.success ? 'text-green-500' : 'text-red-500'}`}
            aria-live="polite"
          >
            {testResult.success
              ? `● Connected (${testResult.pingMs?.toFixed(1)}ms ping)`
              : '● Connection failed'}
          </p>
        )}
      </div>

      {/* Agent Port */}
      <div className="space-y-2">
        <label className="block font-medium">Agent Port:</label>
        <input
          type="number"
          value={settings.network.agentPort}
          onChange={(e) =>
            onUpdate({
              network: { ...settings.network, agentPort: parseInt(e.target.value, 10) || 8080 },
            })
          }
          className="w-32 min-h-[60px] px-4 bg-gray-700 rounded-lg text-lg font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
          aria-label="Agent port"
          data-testid="agent-port-input"
        />
      </div>

      {/* Interface Table */}
      <div className="border-t border-gray-700 pt-4">
        <InterfaceTable
          interfaces={interfaces}
          onRefresh={onRefreshInterfaces}
          isLoading={isLoading}
        />
      </div>
    </div>
  );
}
