export interface InterfaceMapping {
  logicalPort: string;
  interfaceName: string;
  ip: string;
  namespace: string | null;
  status: 'up' | 'down';
  speed: string;
  enabled: boolean;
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

export const DEFAULT_SETTINGS: SettingsConfig = {
  network: {
    agentIp: '10.42.0.51',
    agentPort: 8080,
    interfaceMapping: [],
  },
  thresholds: {
    throughputMinMbps: 900,
    latencyMaxMs: 5,
    packetLossMaxPercent: 0.1,
    jitterMaxMs: 2,
  },
  display: {
    theme: 'dark',
    brightness: 75,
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
