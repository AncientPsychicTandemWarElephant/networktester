export interface InterfaceMapping {
  logicalPort: string;
  interfaceName: string;
  ip: string;
  namespace: string | null;
  status: 'up' | 'down';
  speed: string;
  enabled: boolean;
}

// SOW-046: Channel mapping for user-configurable interface assignments
export interface ChannelConfig {
  channel: string;           // "CH 1", "CH 2", etc.
  interfaceName: string;     // "eth0", "eth1", etc. or "auto" for auto-detect
  enabled: boolean;          // Whether this channel is enabled for testing
}

// System interface info from OS (different from InterfaceMapping which is config-based)
export interface SystemInterface {
  name: string;              // "eth0", "eth1", etc.
  ip: string | null;         // IP address if assigned
  status: 'up' | 'down';     // Link status
  speed: string | null;      // "1000Mb/s" or null if down
  mac: string;               // MAC address
}

export interface ThresholdsConfig {
  throughputMinMbps: number;
  latencyMaxMs: number;
  packetLossMaxPercent: number;
  jitterMaxMs: number;
}

export interface DisplayConfig {
  theme: 'dark' | 'light';
  brightness: number;
  touchSound: boolean;
}

export interface NetworkConfig {
  agentIp: string;
  agentPort: number;
  interfaceMapping: InterfaceMapping[];
  channelMappings: ChannelConfig[];  // SOW-046: User-configurable channel mappings
}

export interface SettingsConfig {
  network: NetworkConfig;
  thresholds: ThresholdsConfig;
  display: DisplayConfig;
}

export interface LoadTestPreset {
  id: string;
  name: string;
  type: 'tcp' | 'udp' | 'bidirectional';
  durationSeconds: number;
  bandwidth: string;
  builtIn: boolean;
}

export interface InterferencePreset {
  id: string;
  name: string;
  autoRamp: boolean;
  stepPercent: number;
  intervalSeconds: number;
  builtIn: boolean;
}

export interface SystemInfo {
  kioskVersion: string;
  backendVersion: string;
  agentVersion: string;
  hostname: string;
  uptime: string;
  cpuUsage: number;
  memoryUsage: number;
  memoryTotal: number;
  diskUsage: number;
  diskTotal: number;
  temperature: number;
  kioskIp: string;
  agentIp: string;
  agentPing: number | null;
}

// SOW-046: Default channel mappings (auto = auto-detect interface)
export const DEFAULT_CHANNEL_MAPPINGS: ChannelConfig[] = [
  { channel: 'CH 1', interfaceName: 'auto', enabled: true },
  { channel: 'CH 2', interfaceName: 'auto', enabled: true },
  { channel: 'CH 3', interfaceName: 'auto', enabled: true },
  { channel: 'CH 4', interfaceName: 'auto', enabled: true },
];

export const DEFAULT_SETTINGS: SettingsConfig = {
  network: {
    agentIp: '10.42.0.51',
    agentPort: 8080,
    interfaceMapping: [],
    channelMappings: DEFAULT_CHANNEL_MAPPINGS,
  },
  thresholds: {
    throughputMinMbps: 900,
    latencyMaxMs: 5,
    packetLossMaxPercent: 0.1,
    jitterMaxMs: 2,
  },
  display: {
    theme: 'dark',
    brightness: 100,
    touchSound: true,
  },
};

export const BUILTIN_LOAD_PRESETS: LoadTestPreset[] = [
  { id: 'quick', name: 'Quick Test', type: 'tcp', durationSeconds: 10, bandwidth: 'Max', builtIn: true },
  { id: 'standard', name: 'Standard Test', type: 'tcp', durationSeconds: 120, bandwidth: 'Max', builtIn: true },
  { id: 'stress', name: 'Stress Test', type: 'udp', durationSeconds: 300, bandwidth: 'Max', builtIn: true },
];

export const BUILTIN_INTERFERENCE_PRESETS: InterferencePreset[] = [
  { id: 'standard-ramp', name: 'Standard Ramp', autoRamp: true, stepPercent: 10, intervalSeconds: 30, builtIn: true },
  { id: 'fine-ramp', name: 'Fine Ramp', autoRamp: true, stepPercent: 5, intervalSeconds: 20, builtIn: true },
];

export type SettingsSection = 'network' | 'thresholds' | 'presets' | 'display' | 'system';

// =============================================================================
// SOW-064: USB Ethernet Interface Mapping Types
// =============================================================================

/**
 * MAC-based channel configuration for persistent interface mapping
 */
export interface MACChannelConfig {
  mac: string;       // MAC address (e.g., "00:e0:4c:68:02:ec")
  ip: string;        // IP address to assign (e.g., "10.42.0.50")
  label: string;     // Optional label (e.g., "Tether")
}

/**
 * Full interface mapping configuration
 */
export interface InterfaceMappingConfig {
  version: number;
  channels: Record<string, MACChannelConfig>;  // CH1, CH2, etc.
  agent_ip: string;
  auto_configure_on_boot: boolean;
}

/**
 * Interface status returned from GET /system/interfaces
 */
export interface MappedInterfaceStatus {
  name: string;             // Interface name (eth1, eth2, etc.)
  mac: string;              // MAC address
  ip: string | null;        // Current IP
  is_up: boolean;           // Link state
  channel: string | null;   // Assigned channel (CH1, etc.) or null
  usb_path: string | null;  // USB device path
}

/**
 * Result from SCAN & APPLY operation
 */
export interface ScanApplyResult {
  channel: string;
  status: 'configured' | 'not_found' | 'error';
  interface: string | null;
  ip: string | null;
  error?: string;
}

/**
 * Full response from GET /system/interfaces
 */
export interface InterfaceStatusResponse {
  interfaces: MappedInterfaceStatus[];
  agent_reachable: boolean;
  agent_ip: string;
}

/**
 * Full response from POST /system/interfaces/scan
 */
export interface ScanResponse {
  success: boolean;
  results: ScanApplyResult[];
  agent_reachable: boolean;
}
