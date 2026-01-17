// SOW-025: Profile Management Hook

import { useState, useEffect, useCallback, useMemo, useRef } from 'react';
import type { TrafficProfile, ProfileStorage, LoadTestEvent } from '../types/profiles';
import { createNewProfile } from '../types/profiles';

import { STORAGE_KEYS } from '../constants/storage';

const STORAGE_KEY = STORAGE_KEYS.PROFILES;
const BUILTIN_PROFILES_LOADED_KEY = 'networktester-builtin-loaded';
const LEGACY_STORAGE_KEY = 'network-tester-profiles';

// List of built-in profile files to load
// SOW-051: Added 18 new profiles for comprehensive testing
const BUILTIN_PROFILE_FILES = [
  // Existing comprehensive test
  'matrix-sweep-100mbps.json',
  // Quick validation profiles
  'quick-tcp-check.json',
  'quick-video-check.json',
  'quick-lidar-check.json',
  'quick-rs485-check.json',
  // HD Video profiles
  'single-hd-camera.json',
  'dual-hd-camera.json',
  'triple-hd-camera.json',
  'hd-4k-mixed.json',
  'hd-video-stress.json',
  // Lidar profiles
  'lidar-mid360-single.json',
  'lidar-mid360-dual.json',
  'lidar-vlp16-array.json',
  'lidar-os1-stress.json',
  // RS485 profiles
  'rs485-standard-single.json',
  'rs485-multi-device.json',
  'rs485-fast-array.json',
  // Mixed/Realistic profiles
  'robot-basic.json',
  'robot-full-load.json',
  'production-baseline.json',
  'max-stress-all-types.json',
];

// Convert static JSON profile to TrafficProfile format
interface StaticProfile {
  name: string;
  description?: string;
  durationSeconds: number;
  events: LoadTestEvent[];
}

function convertStaticProfile(filename: string, data: StaticProfile): TrafficProfile {
  const id = `builtin-${filename.replace('.json', '')}`;
  return {
    id,
    name: data.name,
    description: data.description,
    isProductionProfile: false,
    createdAt: new Date().toISOString(),
    modifiedAt: new Date().toISOString(),
    settings: {
      testMode: 'sequential',
      testMethod: 'event-chunked',
      duration: data.durationSeconds,
      thresholds: {
        bulkTcp: { minThroughputMbps: 80, maxRetransmitPercent: 5 },
        video: { maxJitterMs: 20, maxPacketLossPercent: 1, maxBurstLossPackets: 3 },
        lidar: { maxPacketLossPercent: 1, maxOutOfOrderPercent: 0.5 },
        rs485: { maxRttMs: 100, maxJitterPercent: 10 },
      },
      agentCollection: {
        enabled: true,
        collectInterval: 1000,
        metrics: ['bytes', 'packets'],
      },
      loadTestEvents: data.events,
    },
    channels: [],
    timeline: [],
  };
}

const DEFAULT_STORAGE: ProfileStorage = {
  profiles: [],
  activeProfileId: null,
  lastLoadedId: null,
  lastModified: new Date().toISOString(),
};

function saveStorage(storage: ProfileStorage): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(storage));
  } catch (e) {
    console.error('Failed to save profile storage:', e);
  }
}

function loadStorage(): ProfileStorage {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      const parsed = JSON.parse(stored);
      return {
        ...DEFAULT_STORAGE,
        ...parsed,
      };
    }
  } catch (e) {
    console.error('Failed to load profile storage:', e);
  }
  return DEFAULT_STORAGE;
}

// Migrate profiles from legacy storage key - returns merged data if migration needed
function checkAndMigrateLegacy(current: ProfileStorage): ProfileStorage | null {
  try {
    const legacyStored = localStorage.getItem(LEGACY_STORAGE_KEY);
    if (legacyStored) {
      const legacyData = JSON.parse(legacyStored) as ProfileStorage;
      localStorage.removeItem(LEGACY_STORAGE_KEY);
      console.log(`[useProfiles] Found ${legacyData.profiles?.length || 0} profiles in legacy storage`);

      if (legacyData.profiles?.length) {
        const existingIds = new Set(current.profiles.map(p => p.id));
        const newProfiles = legacyData.profiles.filter(p => !existingIds.has(p.id));
        if (newProfiles.length > 0) {
          return {
            ...current,
            profiles: [...current.profiles, ...newProfiles],
            lastModified: new Date().toISOString(),
          };
        }
      }
    }
  } catch {
    // ignore
  }
  return null;
}

export interface UseProfilesReturn {
  profiles: TrafficProfile[];
  currentProfile: TrafficProfile | null;
  productionProfile: TrafficProfile | null;
  loadProfile: (id: string) => void;
  createProfile: () => TrafficProfile;
  updateProfile: (id: string, updates: Partial<TrafficProfile>) => void;
  deleteProfile: (id: string) => void;
  duplicateProfile: (id: string) => TrafficProfile;
  setProductionProfile: (id: string) => void;
  clearProductionProfile: () => void;
}

export function useProfiles(): UseProfilesReturn {
  const [storage, setStorage] = useState<ProfileStorage>(loadStorage);
  const builtinLoadedRef = useRef(false);
  const migrationCheckedRef = useRef(false);

  // Save to localStorage on change
  useEffect(() => {
    saveStorage(storage);
  }, [storage]);

  // Check for legacy storage migration on first mount
  useEffect(() => {
    if (migrationCheckedRef.current) return;
    migrationCheckedRef.current = true;

    const migrated = checkAndMigrateLegacy(storage);
    if (migrated) {
      console.log('[useProfiles] Migrating legacy profiles');
      setStorage(migrated);
    }
  }, []);

  // Load built-in profiles on first mount
  useEffect(() => {
    if (builtinLoadedRef.current) return;
    builtinLoadedRef.current = true;

    async function loadBuiltinProfiles() {
      const newProfiles: TrafficProfile[] = [];
      const updatedProfiles: Map<string, TrafficProfile> = new Map();

      for (const filename of BUILTIN_PROFILE_FILES) {
        try {
          const response = await fetch(`/profiles/${filename}`);
          if (response.ok) {
            const data = await response.json();
            const profile = convertStaticProfile(filename, data);

            // Check if profile already exists
            const existingProfile = storage.profiles.find(p => p.id === profile.id);
            if (existingProfile) {
              // Always refresh built-in profile events from JSON (fixes corrupted data)
              updatedProfiles.set(profile.id, {
                ...existingProfile,
                settings: profile.settings, // Refresh settings including loadTestEvents
              });
            } else {
              newProfiles.push(profile);
            }
          }
        } catch (e) {
          console.warn(`Failed to load built-in profile ${filename}:`, e);
        }
      }

      // Update storage with new and refreshed profiles
      if (newProfiles.length > 0 || updatedProfiles.size > 0) {
        setStorage(prev => ({
          ...prev,
          profiles: [
            ...newProfiles,
            ...prev.profiles.map(p => updatedProfiles.get(p.id) || p),
          ],
          lastModified: new Date().toISOString(),
        }));
      }

      // Mark as loaded so we don't re-add on every reload
      localStorage.setItem(BUILTIN_PROFILES_LOADED_KEY, 'true');
    }

    // Always try to load - will skip if IDs already exist
    loadBuiltinProfiles();
  }, []);

  // Get current profile
  const currentProfile = useMemo(() => {
    if (!storage.activeProfileId) return null;
    return storage.profiles.find((p) => p.id === storage.activeProfileId) || null;
  }, [storage.profiles, storage.activeProfileId]);

  // Get production profile
  const productionProfile = useMemo(() => {
    return storage.profiles.find((p) => p.isProductionProfile) || null;
  }, [storage.profiles]);

  // Load profile by ID
  const loadProfile = useCallback((id: string) => {
    setStorage((prev) => ({
      ...prev,
      activeProfileId: id,
      lastLoadedId: id,
      lastModified: new Date().toISOString(),
    }));
  }, []);

  // Create new profile
  const createProfile = useCallback(() => {
    const newProfile = createNewProfile('Untitled Profile');
    setStorage((prev) => ({
      ...prev,
      profiles: [...prev.profiles, newProfile],
      activeProfileId: newProfile.id,
      lastLoadedId: newProfile.id,
      lastModified: new Date().toISOString(),
    }));
    return newProfile;
  }, []);

  // Update profile
  const updateProfile = useCallback((id: string, updates: Partial<TrafficProfile>) => {
    setStorage((prev) => ({
      ...prev,
      profiles: prev.profiles.map((p) =>
        p.id === id
          ? { ...p, ...updates, modifiedAt: new Date().toISOString() }
          : p
      ),
      lastModified: new Date().toISOString(),
    }));
  }, []);

  // Delete profile
  const deleteProfile = useCallback((id: string) => {
    setStorage((prev) => {
      const newProfiles = prev.profiles.filter((p) => p.id !== id);
      return {
        ...prev,
        profiles: newProfiles,
        activeProfileId:
          prev.activeProfileId === id ? (newProfiles[0]?.id || null) : prev.activeProfileId,
        lastModified: new Date().toISOString(),
      };
    });
  }, []);

  // Duplicate profile
  const duplicateProfile = useCallback((id: string) => {
    const original = storage.profiles.find((p) => p.id === id);
    if (!original) {
      throw new Error('Profile not found');
    }

    const copy: TrafficProfile = {
      ...original,
      id: `profile-${Date.now()}`,
      name: `${original.name} (Copy)`,
      isProductionProfile: false, // Copy is never production
      createdAt: new Date().toISOString(),
      modifiedAt: new Date().toISOString(),
    };

    setStorage((prev) => ({
      ...prev,
      profiles: [...prev.profiles, copy],
      activeProfileId: copy.id,
      lastLoadedId: copy.id,
      lastModified: new Date().toISOString(),
    }));

    return copy;
  }, [storage.profiles]);

  // Set profile as production profile (only one allowed)
  const setProductionProfile = useCallback((id: string) => {
    setStorage((prev) => ({
      ...prev,
      profiles: prev.profiles.map((p) => ({
        ...p,
        isProductionProfile: p.id === id,
        modifiedAt: p.id === id ? new Date().toISOString() : p.modifiedAt,
      })),
      lastModified: new Date().toISOString(),
    }));
  }, []);

  // Clear production profile designation
  const clearProductionProfile = useCallback(() => {
    setStorage((prev) => ({
      ...prev,
      profiles: prev.profiles.map((p) => ({
        ...p,
        isProductionProfile: false,
      })),
      lastModified: new Date().toISOString(),
    }));
  }, []);

  return {
    profiles: storage.profiles,
    currentProfile,
    productionProfile,
    loadProfile,
    createProfile,
    updateProfile,
    deleteProfile,
    duplicateProfile,
    setProductionProfile,
    clearProductionProfile,
  };
}
