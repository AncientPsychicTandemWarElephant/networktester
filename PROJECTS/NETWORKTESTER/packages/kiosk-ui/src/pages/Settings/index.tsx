import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAgentStatus } from '../../hooks/useAgentStatus';
import { useSettings } from '../../hooks/useSettings';
import { PageLayout } from '../../components/layout/PageLayout';
import { SettingsMenu, type SettingsSection } from '../../components/Settings';
import { NetworkSection } from './NetworkSection';
import { ThresholdsSection } from './ThresholdsSection';
import { PresetsSection } from './PresetsSection';
import { DisplaySection } from './DisplaySection';
import { SystemSection } from './SystemSection';

export default function Settings() {
  const navigate = useNavigate();
  const { data: agentStatus } = useAgentStatus();
  const [activeSection, setActiveSection] = useState<SettingsSection>('network');

  const {
    settings,
    updateSettings,
    saveSettings,
    resetToDefaults,
    hasChanges,
    interfaces,
    refreshInterfaces,
    systemInfo,
    refreshSystemInfo,
    testAgentConnection,
    isLoading,
    loadPresets,
    interferencePresets,
    deleteLoadPreset,
    deleteInterferencePreset,
  } = useSettings();

  const isAgentConnected = agentStatus?.status === 'connected';

  const handleBack = () => {
    if (hasChanges) {
      // Could show confirmation dialog here
    }
    navigate('/');
  };

  const handleSave = async () => {
    const success = await saveSettings();
    if (success) {
      // Could show success toast
    }
  };

  const renderSection = () => {
    switch (activeSection) {
      case 'network':
        return (
          <NetworkSection
            settings={settings}
            onUpdate={updateSettings}
            interfaces={interfaces}
            onRefreshInterfaces={refreshInterfaces}
            onTestConnection={testAgentConnection}
            isLoading={isLoading}
          />
        );
      case 'thresholds':
        return <ThresholdsSection settings={settings} onUpdate={updateSettings} />;
      case 'presets':
        return (
          <PresetsSection
            loadPresets={loadPresets}
            interferencePresets={interferencePresets}
            onDeleteLoadPreset={deleteLoadPreset}
            onDeleteInterferencePreset={deleteInterferencePreset}
          />
        );
      case 'display':
        return <DisplaySection settings={settings} onUpdate={updateSettings} />;
      case 'system':
        return (
          <SystemSection
            systemInfo={systemInfo}
            onRefresh={refreshSystemInfo}
            isLoading={isLoading}
          />
        );
      default:
        return null;
    }
  };

  return (
    <PageLayout title="Settings - Network Tester">
      {/* Header */}
      <header className="h-[60px] bg-card border-b border-card-border px-6 flex items-center justify-between">
        <button
          type="button"
          onClick={handleBack}
          className="min-w-[100px] min-h-[60px] px-4 flex items-center gap-2 hover:bg-white/10 rounded-lg focus-ring"
          aria-label="Back to main menu"
          data-testid="back-button"
        >
          <span>◄</span>
          <span>BACK</span>
        </button>

        <h1 className="text-xl font-bold">SETTINGS</h1>

        <div className="flex items-center gap-2 min-w-[250px] justify-end">
          <span className="text-gray-400">Agent:</span>
          <span className={isAgentConnected ? 'text-green-500' : 'text-red-500'}>
            ● {isAgentConnected ? 'CONNECTED' : 'DISCONNECTED'}
          </span>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 p-4 flex gap-4 overflow-hidden">
        <SettingsMenu activeSection={activeSection} onSectionChange={setActiveSection} />
        <div
          className="flex-1 bg-card border border-card-border rounded-lg p-6 overflow-y-auto"
          role="tabpanel"
          aria-label={`${activeSection} settings`}
        >
          {renderSection()}
        </div>
      </main>

      {/* Footer */}
      <footer className="h-[100px] border-t border-card-border px-6 flex items-center justify-center gap-4">
        <button
          type="button"
          onClick={handleSave}
          disabled={!hasChanges}
          className={`w-[280px] h-[70px] rounded-xl font-bold text-lg transition-all focus-ring btn-press ${
            hasChanges
              ? 'bg-green-600 hover:bg-green-700'
              : 'bg-gray-700 text-gray-500 cursor-not-allowed'
          }`}
          aria-label="Save changes"
          data-testid="save-button"
        >
          SAVE CHANGES
        </button>
        <button
          type="button"
          onClick={resetToDefaults}
          className="w-[200px] h-[70px] rounded-xl font-bold text-lg bg-gray-700 hover:bg-gray-600 focus-ring btn-press"
          aria-label="Reset to defaults"
          data-testid="reset-button"
        >
          RESET DEFAULTS
        </button>
      </footer>
    </PageLayout>
  );
}
