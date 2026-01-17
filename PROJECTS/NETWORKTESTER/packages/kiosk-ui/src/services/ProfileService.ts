// SOW-023: Profile CRUD Service

import type { TrafficProfile, ProfileStorage } from '../types/profiles';
import { createNewProfile } from '../types/profiles';

import { STORAGE_KEYS } from '../constants/storage';

// Use centralized storage key - must match useProfiles.ts
const STORAGE_KEY = STORAGE_KEYS.PROFILES;
const LEGACY_STORAGE_KEY = 'network-tester-profiles';

export class ProfileService {
  // Migrate profiles from legacy storage key to current key
  private static migrateLegacyStorage(): ProfileStorage | null {
    try {
      const legacyStored = localStorage.getItem(LEGACY_STORAGE_KEY);
      if (legacyStored) {
        const legacyData = JSON.parse(legacyStored) as ProfileStorage;
        // Remove legacy key after reading
        localStorage.removeItem(LEGACY_STORAGE_KEY);
        console.log(`Migrated ${legacyData.profiles?.length || 0} profiles from legacy storage`);
        return legacyData;
      }
    } catch {
      // ignore
    }
    return null;
  }

  private static getStorage(): ProfileStorage {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const data = JSON.parse(stored) as ProfileStorage;
        // Check for legacy profiles to merge
        const legacyData = this.migrateLegacyStorage();
        if (legacyData?.profiles?.length) {
          // Merge legacy profiles that don't exist in current storage
          const existingIds = new Set(data.profiles.map(p => p.id));
          const newProfiles = legacyData.profiles.filter(p => !existingIds.has(p.id));
          if (newProfiles.length > 0) {
            data.profiles = [...data.profiles, ...newProfiles];
            data.lastModified = new Date().toISOString();
            this.setStorage(data);
            console.log(`Merged ${newProfiles.length} profiles from legacy storage`);
          }
        }
        return data;
      }
      // No current storage - check for legacy storage to migrate
      const legacyData = this.migrateLegacyStorage();
      if (legacyData) {
        this.setStorage(legacyData);
        return legacyData;
      }
    } catch {
      // ignore
    }
    return {
      profiles: [],
      activeProfileId: null,
      lastLoadedId: null,
      lastModified: new Date().toISOString(),
    };
  }

  private static setStorage(storage: ProfileStorage): void {
    storage.lastModified = new Date().toISOString();
    localStorage.setItem(STORAGE_KEY, JSON.stringify(storage));
  }

  static getProfiles(): TrafficProfile[] {
    return this.getStorage().profiles;
  }

  static getProfile(id: string): TrafficProfile | undefined {
    return this.getProfiles().find((p) => p.id === id);
  }

  static getActiveProfileId(): string | null {
    return this.getStorage().activeProfileId;
  }

  static setActiveProfile(id: string | null): void {
    const storage = this.getStorage();
    storage.activeProfileId = id;
    this.setStorage(storage);
  }

  static saveProfile(profile: TrafficProfile): void {
    const storage = this.getStorage();
    const index = storage.profiles.findIndex((p) => p.id === profile.id);

    profile.modifiedAt = new Date().toISOString();

    if (index >= 0) {
      storage.profiles[index] = profile;
    } else {
      storage.profiles.push(profile);
    }

    this.setStorage(storage);
  }

  static createProfile(name: string): TrafficProfile {
    const profile = createNewProfile(name);
    this.saveProfile(profile);
    return profile;
  }

  static deleteProfile(id: string): void {
    const storage = this.getStorage();
    storage.profiles = storage.profiles.filter((p) => p.id !== id);
    if (storage.activeProfileId === id) {
      storage.activeProfileId = null;
    }
    this.setStorage(storage);
  }

  static duplicateProfile(id: string, newName: string): TrafficProfile | null {
    const original = this.getProfile(id);
    if (!original) return null;

    const now = new Date().toISOString();
    const duplicate: TrafficProfile = {
      ...original,
      id: `profile-${Date.now()}`,
      name: newName,
      createdAt: now,
      modifiedAt: now,
    };

    this.saveProfile(duplicate);
    return duplicate;
  }

  static exportProfile(id: string): string | null {
    const profile = this.getProfile(id);
    if (!profile) return null;

    return JSON.stringify(
      {
        version: '1.0',
        exportedAt: new Date().toISOString(),
        profile,
      },
      null,
      2
    );
  }

  static importProfile(json: string): TrafficProfile | null {
    try {
      const data = JSON.parse(json);
      if (!data.profile) return null;

      const profile = data.profile as TrafficProfile;
      profile.id = `profile-${Date.now()}`; // Generate new ID
      profile.createdAt = new Date().toISOString();
      profile.modifiedAt = new Date().toISOString();

      this.saveProfile(profile);
      return profile;
    } catch {
      return null;
    }
  }
}
