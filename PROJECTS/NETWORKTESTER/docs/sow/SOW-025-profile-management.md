# SOW-025: Test Profile Management System

## Overview

**Purpose:** Implement device-local storage and management of test profiles with drop-up selection menu. Profiles can be created, edited, deleted, and one profile can be designated as the "Production Test Profile".

**Location:** Kiosk Pi (10.42.0.50)

**Technology:** React + TypeScript + localStorage

**Applies to:** Load Test page (SOW-018), Production Test page (SOW-017)

## Requirements

### Functional Requirements

1. **Local Profile Storage**
   - All test profiles stored locally on device using localStorage
   - Profiles persist across browser restarts
   - Storage key: `networktester-profiles`

2. **Profile Drop-Up Menu**
   - Located in footer area of Load Test page
   - Shows list of all saved profiles
   - Production profile shows star icon (★) next to name
   - "Create New" option at bottom of list
   - Currently loaded profile is highlighted

3. **Create New Profile**
   - Click "Create New" in drop-up menu
   - Creates blank profile with default name "Untitled Profile"
   - Opens profile in editor immediately
   - Blank profile has: 5 minute duration, no events, all channels off

4. **Edit Profile**
   - Accessible from profile editor screen
   - Edit profile name (text input)
   - Delete profile (with confirmation)
   - "Use as Template" creates copy with "(Copy)" suffix
   - "Set as Production Profile" checkbox

5. **Production Profile Designation**
   - Checkbox in edit menu: "Use as Production Test Profile"
   - Only ONE profile can be production profile at a time
   - Selecting this on one profile removes it from any other
   - Production profile shows ★ star in drop-up menu
   - Production Test page (SOW-017) automatically loads this profile

6. **Profile Data Structure**
   - id: unique identifier (UUID)
   - name: display name
   - isProductionProfile: boolean
   - createdAt: ISO timestamp
   - updatedAt: ISO timestamp
   - duration: number (seconds)
   - events: TimelineEvent[]
   - channelConfigs: ChannelConfig[]

## Screen Layout

### Drop-Up Menu (in Footer)
```
┌─────────────────────────────────────┐
│ ★ Production Baseline         [✓]  │  ← Currently loaded
├─────────────────────────────────────┤
│   Stress Test - Max Load           │
├─────────────────────────────────────┤
│   Quick Validation                 │
├─────────────────────────────────────┤
│   Long Duration Test               │
├─────────────────────────────────────┤
│ + Create New                       │
└─────────────────────────────────────┘
         ▼
┌─────────────────────────────────────┐
│  [ PROFILES ▲ ]    [ RUN PLAN ]    │  ← Footer buttons
└─────────────────────────────────────┘
```

### Edit Profile Panel (in Timeline Editor)
```
┌──────────────────────────────────────────────────────────────────┐
│ PROFILE SETTINGS                                                  │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Profile Name: [ Production Baseline_____________ ]              │
│                                                                  │
│  ☑ Use as Production Test Profile                                │
│    (This profile will be used by Production Test page)           │
│                                                                  │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐      │
│  │ USE AS         │  │                │  │                │      │
│  │ TEMPLATE       │  │    DELETE      │  │     DONE       │      │
│  │                │  │                │  │                │      │
│  └────────────────┘  └────────────────┘  └────────────────┘      │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

## Component Structure

### Props Interfaces

```typescript
// Profile data structure
interface TestProfile {
  id: string;                       // UUID
  name: string;                     // Display name
  isProductionProfile: boolean;     // Only one can be true
  createdAt: string;                // ISO timestamp
  updatedAt: string;                // ISO timestamp
  duration: number;                 // Seconds
  events: TimelineEvent[];
  channelConfigs: ChannelConfig[];
}

// ProfileMenu.tsx
interface ProfileMenuProps {
  profiles: TestProfile[];
  currentProfileId: string | null;
  onSelectProfile: (id: string) => void;
  onCreateNew: () => void;
  isOpen: boolean;
  onToggle: () => void;
}

// ProfileSettingsPanel.tsx
interface ProfileSettingsPanelProps {
  profile: TestProfile;
  onUpdateName: (name: string) => void;
  onSetProductionProfile: (isProduction: boolean) => void;
  onUseAsTemplate: () => void;
  onDelete: () => void;
  onClose: () => void;
}
```

### Test IDs

| Element | Test ID |
|---------|---------|
| Profile menu button | `profile-menu-button` |
| Profile menu dropdown | `profile-menu-dropdown` |
| Profile item (per id) | `profile-item-{id}` |
| Create new button | `create-new-profile` |
| Profile name input | `profile-name-input` |
| Production checkbox | `production-profile-checkbox` |
| Use as template button | `use-as-template-button` |
| Delete profile button | `delete-profile-button` |
| Profile settings done | `profile-settings-done` |

## State Management

### localStorage Schema
```typescript
interface ProfileStorage {
  profiles: TestProfile[];
  lastLoadedId: string | null;
}

// Storage key
const STORAGE_KEY = 'networktester-profiles';

// Default empty storage
const DEFAULT_STORAGE: ProfileStorage = {
  profiles: [],
  lastLoadedId: null,
};
```

### Hook: useProfiles
```typescript
interface UseProfilesReturn {
  profiles: TestProfile[];
  currentProfile: TestProfile | null;
  productionProfile: TestProfile | null;
  loadProfile: (id: string) => void;
  createProfile: () => TestProfile;
  updateProfile: (id: string, updates: Partial<TestProfile>) => void;
  deleteProfile: (id: string) => void;
  duplicateProfile: (id: string) => TestProfile;
  setProductionProfile: (id: string) => void;
}
```

## File Structure

```
packages/kiosk-ui/src/
├── hooks/
│   └── useProfiles.ts              # Profile CRUD operations
├── components/
│   └── LoadTest/
│       ├── ProfileMenu.tsx         # Drop-up menu component
│       └── ProfileSettingsPanel.tsx # Edit profile panel
```

## Integration with Production Test

Production Test page (SOW-017) uses the designated production profile:

```typescript
// In ProductionTest/index.tsx
const { productionProfile } = useProfiles();

// Load production profile on mount
useEffect(() => {
  if (productionProfile) {
    setChannelConfigs(productionProfile.channelConfigs);
    // Apply profile settings...
  }
}, [productionProfile]);
```

## Footer Button Layout Change

### Load Test Footer (Updated)
| State | Left Buttons | Right Buttons |
|-------|--------------|---------------|
| Idle | PROFILES ▲ | RUN PLAN |
| Running | PROFILES (disabled) | STOP |
| Completed | PROFILES ▲ | NEW TEST, VIEW RESULTS |

## Acceptance Criteria

### Must Have
- [ ] Profiles stored in localStorage
- [ ] Drop-up menu shows all profiles
- [ ] Create new blank profile
- [ ] Edit profile name
- [ ] Delete profile with confirmation
- [ ] Use as template (duplicate)
- [ ] Set production profile (checkbox)
- [ ] Only one production profile allowed
- [ ] Star icon on production profile in menu
- [ ] Production Test page loads production profile

### Should Have
- [ ] Profile name validation (non-empty)
- [ ] Confirm before delete
- [ ] Last loaded profile remembered
- [ ] Unsaved changes warning

### Could Have
- [ ] Export profile to file
- [ ] Import profile from file
- [ ] Profile categories/folders
