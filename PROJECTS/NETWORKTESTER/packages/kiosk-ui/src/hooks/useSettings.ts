import { useState, useCallback, useEffect } from 'react';
import type {
  SettingsConfig,
  LoadTestPreset,
  InterferencePreset,
  SystemInfo,
  SystemInterface,
} from '../components/Settings';
import {
  DEFAULT_SETTINGS,
  DEFAULT_CHANNEL_MAPPINGS,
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
        const parsed = JSON.parse(stored);
        // SOW-046: Ensure channel mappings exist (migration from older settings)
        if (!parsed.network?.channelMappings) {
          parsed.network = { ...parsed.network, channelMappings: DEFAULT_CHANNEL_MAPPINGS };
        }
        return { ...DEFAULT_SETTINGS, ...parsed };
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

  const [systemInterfaces, setSystemInterfaces] = useState<SystemInterface[]>([]);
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
      // Fetch system interfaces for channel mapping configuration
      const response = await api.get('/interfaces/system');
      setSystemInterfaces(response.data.interfaces || []);
    } catch (err) {
      console.error('Failed to refresh interfaces:', err);
      setSystemInterfaces([]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  const refreshSystemInfo = useCallback(async () => {
    try {
      const response = await api.get('/system/info');
      const data = response.data;

      // Map API response to SystemInfo type
      // SOW-085: Use new backend fields with fallbacks
      const systemInfo: SystemInfo = {
        kioskVersion: '1.9.0', // From Footer.tsx APP_VERSION
        backendVersion: data.platform_release || 'unknown',
        agentVersion: data.agent_version || 'unknown',          // SOW-085
        hostname: data.hostname || 'unknown',
        uptime: data.uptime || 'unknown',
        cpuUsage: data.cpu_percent || 0,
        memoryUsage: data.memory?.used_gb || 0,
        memoryTotal: data.memory?.total_gb || 1, // Avoid division by zero
        diskUsage: data.disk?.used_gb || 0,
        diskTotal: data.disk?.total_gb || 1, // Avoid division by zero
        temperature: data.temperature || 0,                      // SOW-085
        kioskIp: data.kiosk_ip || window.location.hostname,     // SOW-085 (with fallback)
        agentIp: data.agent_ip || '10.42.0.51',                 // SOW-085 (with fallback)
        agentPing: data.agent_ping_ms ?? null,                  // SOW-085
      };

      setSystemInfo(systemInfo);
    } catch (err) {
      console.error('Failed to refresh system info:', err);
      // Leave system info null on API error
      setSystemInfo(null);
    }
  }, []);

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
    systemInterfaces,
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
