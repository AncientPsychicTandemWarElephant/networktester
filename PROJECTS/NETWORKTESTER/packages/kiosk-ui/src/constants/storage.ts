// SOW-027: Centralized localStorage keys to prevent conflicts

export const STORAGE_KEYS = {
  // Profile management
  PROFILES: 'networktester-profiles',
  LAST_PROFILE: 'networktester-last-profile',

  // Settings
  SETTINGS: 'networktester-settings',
  GLOVE_MODE: 'networktester-glove-mode',

  // Network scan
  WATCH_LIST: 'networktester-watch-list',

  // Interference test
  INTERFERENCE_CONFIG: 'networktester-interference-config',
  CUSTOM_FEEDBACK_BUTTONS: 'networktester-custom-feedback',

  // Load test
  LOAD_TEST_PRESETS: 'networktester-load-presets',
} as const;

export type StorageKey = typeof STORAGE_KEYS[keyof typeof STORAGE_KEYS];
