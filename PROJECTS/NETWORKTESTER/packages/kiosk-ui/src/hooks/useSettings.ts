import { useState, useCallback, useEffect } from 'react';
import type {
  SettingsConfig,
  InterfaceMapping,
  LoadTestPreset,
  InterferencePreset,
  SystemInfo,
} from '../components/Settings';
import {
  DEFAULT_SETTINGS,
  BUILTIN_LOAD_PRESETS,
  BUILTIN_INTERFERENCE_PRESETS,
} from '../components/Settings';
import { api } from '../api/kiosk-backend';

const STORAGE_KEY = 'networktester_settings';
const PRESETS_KEY = 'networktester_presets';

export function useSettings() {
  const [settings, setSettings] = useState<SettingsConfig>(() => {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        return { ...DEFAULT_SETTINGS, ...JSON.parse(stored) };
      }
    } catch {
      // Ignore parse errors
    }
    return DEFAULT_SETTINGS;
  });

  const [customLoadPresets, setCustomLoadPresets] = useState<LoadTestPreset[]>(() => {
    try {
      const stored = localStorage.getItem(PRESETS_KEY);
      if (stored) {
        const data = JSON.parse(stored);
        return data.loadPresets || [];
      }
    } catch {
      // Ignore
    }
    return [];
  });

  const [customInterferencePresets, setCustomInterferencePresets] = useState<InterferencePreset[]>(() => {
    try {
      const stored = localStorage.getItem(PRESETS_KEY);
      if (stored) {
        const data = JSON.parse(stored);
        return data.interferencePresets || [];
      }
    } catch {
      // Ignore
    }
    return [];
  });

  const [interfaces, setInterfaces] = useState<InterfaceMapping[]>([]);
  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  const loadPresets = [...BUILTIN_LOAD_PRESETS, ...customLoadPresets];
  const interferencePresets = [...BUILTIN_INTERFERENCE_PRESETS, ...customInterferencePresets];

  const updateSettings = useCallback((updates: Partial<SettingsConfig>) => {
    setSettings((prev) => {
      const updated = {
        ...prev,
        ...updates,
        network: { ...prev.network, ...(updates.network || {}) },
        thresholds: { ...prev.thresholds, ...(updates.thresholds || {}) },
        display: { ...prev.display, ...(updates.display || {}) },
      };
      return updated;
    });
    setHasChanges(true);
  }, []);

  const saveSettings = useCallback(async () => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
      localStorage.setItem(
        PRESETS_KEY,
        JSON.stringify({
          loadPresets: customLoadPresets,
          interferencePresets: customInterferencePresets,
        })
      );
      setHasChanges(false);
      return true;
    } catch {
      return false;
    }
  }, [settings, customLoadPresets, customInterferencePresets]);

  const resetToDefaults = useCallback(() => {
    setSettings(DEFAULT_SETTINGS);
    setCustomLoadPresets([]);
    setCustomInterferencePresets([]);
    setHasChanges(true);
  }, []);

  const refreshInterfaces = useCallback(async () => {
    setIsLoading(true);
    try {
      const response = await api.get('/interfaces');
      setInterfaces(response.data);
    } catch {
      // Use mock data for demo
      setInterfaces([
        { logicalPort: 'Tether', interfaceName: 'eth0', ip: '10.42.0.50', namespace: null, status: 'up', speed: '1 Gbps', enabled: true },
        { logicalPort: 'Port 1', interfaceName: 'eth1', ip: '10.42.0.54', namespace: null, status: 'up', speed: '1 Gbps', enabled: true },
        { logicalPort: 'Port 2', interfaceName: 'eth2', ip: '10.42.0.52', namespace: null, status: 'up', speed: '1 Gbps', enabled: true },
        { logicalPort: 'Port 3', interfaceName: 'eth3', ip: '10.42.0.53', namespace: null, status: 'down', speed: '', enabled: true },
      ]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const refreshSystemInfo = useCallback(async () => {
    try {
      const response = await api.get('/system/info');
      setSystemInfo(response.data);
    } catch {
      // Use mock data for demo
      setSystemInfo({
        kioskVersion: '1.0.0',
        backendVersion: '1.0.0',
        agentVersion: '1.0.0',
        hostname: 'NickPi',
        uptime: '2 days, 5 hours, 32 minutes',
        cpuUsage: 12,
        memoryUsage: 1.7,
        memoryTotal: 4,
        diskUsage: 7.2,
        diskTotal: 32,
        temperature: 48,
        kioskIp: '10.42.0.50',
        agentIp: settings.network.agentIp,
        agentPing: 1.2,
      });
    }
  }, [settings.network.agentIp]);

  const testAgentConnection = useCallback(async (): Promise<{ success: boolean; pingMs?: number }> => {
    try {
      const start = Date.now();
      await api.get('/health');
      return { success: true, pingMs: Date.now() - start };
    } catch {
      return { success: false };
    }
  }, []);

  const addLoadPreset = useCallback((preset: Omit<LoadTestPreset, 'id' | 'builtIn'>) => {
    const newPreset: LoadTestPreset = {
      ...preset,
      id: `custom-${Date.now()}`,
      builtIn: false,
    };
    setCustomLoadPresets((prev) => [...prev, newPreset]);
    setHasChanges(true);
  }, []);

  const deleteLoadPreset = useCallback((presetId: string) => {
    setCustomLoadPresets((prev) => prev.filter((p) => p.id !== presetId));
    setHasChanges(true);
  }, []);

  const addInterferencePreset = useCallback((preset: Omit<InterferencePreset, 'id' | 'builtIn'>) => {
    const newPreset: InterferencePreset = {
      ...preset,
      id: `custom-${Date.now()}`,
      builtIn: false,
    };
    setCustomInterferencePresets((prev) => [...prev, newPreset]);
    setHasChanges(true);
  }, []);

  const deleteInterferencePreset = useCallback((presetId: string) => {
    setCustomInterferencePresets((prev) => prev.filter((p) => p.id !== presetId));
    setHasChanges(true);
  }, []);

  // Load initial data
  useEffect(() => {
    refreshInterfaces();
    refreshSystemInfo();
  }, [refreshInterfaces, refreshSystemInfo]);

  return {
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
    addLoadPreset,
    deleteLoadPreset,
    addInterferencePreset,
    deleteInterferencePreset,
  };
}
