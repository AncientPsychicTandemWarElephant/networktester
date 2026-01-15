/**
 * SOW-065: Simplified Network Settings Section
 *
 * Includes:
 * - Agent IP/Port configuration
 * - Agent connection testing
 * - Simplified adapter status display with RE-LEARN button
 */

import { useState } from 'react';
import type { SettingsConfig } from '../../components/Settings';
import { AdapterStatus } from '../../components/Settings';
import { api, type HealthResponse } from '../../api/kiosk-backend';

export interface NetworkSectionProps {
  settings: SettingsConfig;
  onUpdate: (updates: Partial<SettingsConfig>) => void;
}

export function NetworkSection({
  settings,
  onUpdate,
}: NetworkSectionProps) {
  const [testResult, setTestResult] = useState<{ success: boolean; pingMs?: number } | null>(null);
  const [isTesting, setIsTesting] = useState(false);

  // SOW-076: Use backend's agent.ping_ms (actual network latency) instead of
  // measuring with performance.now() (which includes browser HTTP overhead)
  const handleTestConnection = async () => {
    setIsTesting(true);
    setTestResult(null);

    try {
      // Call kiosk-backend /health which returns actual agent ping
      const response = await api.get<HealthResponse>('/health', {
        timeout: 5000,
      });

      if (response.data.agent?.status === 'connected') {
        setTestResult({
          success: true,
          pingMs: response.data.agent.ping_ms,  // Use backend's actual ping value
        });
      } else {
        setTestResult({ success: false });
      }
    } catch {
      setTestResult({ success: false });
    } finally {
      setIsTesting(false);
    }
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
            className={`text-base ${testResult.success ? 'text-green-500' : 'text-red-500'}`}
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

      {/* SOW-065: Simplified Adapter Status */}
      <div className="border-t border-gray-700 pt-4">
        <AdapterStatus />
      </div>
    </div>
  );
}
