/**
 * SOW-101: Settings hook migrated to use React Query.
 *
 * Combines local settings (localStorage) with server data (interfaces, system info).
 */

import { useState, useCallback, useMemo } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import type {
  SettingsConfig,
  LoadTestPreset,
  InterferencePreset,
} from '../components/Settings';
import {
  DEFAULT_SETTINGS,
  DEFAULT_CHANNEL_MAPPINGS,
  BUILTIN_LOAD_PRESETS,
  BUILTIN_INTERFERENCE_PRESETS,
} from '../components/Settings';
import {
  useSystemInterfaces,
  useSystemInfo,
  type SystemInfo,
  type SystemInterface,
} from '../api/queries/settings';
import { useHealth } from '../api/queries/health';
import { queryKeys } from '../api/queryKeys';

const STORAGE_KEY = 'networktester_settings';
const PRESETS_KEY = 'networktester_presets';

export function useSettings() {
  // Local settings state (from localStorage)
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

  const [hasChanges, setHasChanges] = useState(false);

  // SOW-101: Use React Query for server data
  const queryClient = useQueryClient();
  const {
    data: systemInterfacesData,
    isLoading: isLoadingInterfaces,
    refetch: refetchInterfaces,
  } = useSystemInterfaces();
  const {
    data: systemInfoData,
    refetch: refetchSystemInfo,
  } = useSystemInfo();
  const { refetch: refetchHealth } = useHealth();

  // Map query data to hook interface (backwards compatible)
  const systemInterfaces: SystemInterface[] = systemInterfacesData || [];
  const systemInfo: SystemInfo | null = systemInfoData || null;
  const isLoading = isLoadingInterfaces;

  const loadPresets = useMemo(
    () => [...BUILTIN_LOAD_PRESETS, ...customLoadPresets],
    [customLoadPresets]
  );
  const interferencePresets = useMemo(
    () => [...BUILTIN_INTERFERENCE_PRESETS, ...customInterferencePresets],
    [customInterferencePresets]
  );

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
      // Invalidate settings query to sync with localStorage
      queryClient.invalidateQueries({ queryKey: queryKeys.settings });
      setHasChanges(false);
      return true;
    } catch {
      return false;
    }
  }, [settings, customLoadPresets, customInterferencePresets, queryClient]);

  const resetToDefaults = useCallback(() => {
    setSettings(DEFAULT_SETTINGS);
    setCustomLoadPresets([]);
    setCustomInterferencePresets([]);
    setHasChanges(true);
  }, []);

  // SOW-101: Wrapper for backwards compatibility
  const refreshInterfaces = useCallback(async () => {
    await refetchInterfaces();
  }, [refetchInterfaces]);

  const refreshSystemInfo = useCallback(async () => {
    await refetchSystemInfo();
  }, [refetchSystemInfo]);

  const testAgentConnection = useCallback(async (): Promise<{ success: boolean; pingMs?: number }> => {
    try {
      const start = Date.now();
      await refetchHealth();
      return { success: true, pingMs: Date.now() - start };
    } catch {
      return { success: false };
    }
  }, [refetchHealth]);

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
