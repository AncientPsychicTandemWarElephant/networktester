// SOW-025: Profile Management Hook

import { useState, useEffect, useCallback, useMemo } from 'react';
import type { TrafficProfile, ProfileStorage } from '../types/profiles';
import { createNewProfile } from '../types/profiles';

const STORAGE_KEY = 'networktester-profiles';

const DEFAULT_STORAGE: ProfileStorage = {
  profiles: [],
  activeProfileId: null,
  lastLoadedId: null,
  lastModified: new Date().toISOString(),
};

function loadStorage(): ProfileStorage {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      const parsed = JSON.parse(stored);
      // Ensure lastLoadedId exists (backwards compatibility)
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

function saveStorage(storage: ProfileStorage): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(storage));
  } catch (e) {
    console.error('Failed to save profile storage:', e);
  }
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

  // Save to localStorage on change
  useEffect(() => {
    saveStorage(storage);
  }, [storage]);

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
