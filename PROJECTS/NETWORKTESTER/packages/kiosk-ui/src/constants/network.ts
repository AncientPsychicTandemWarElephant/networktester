// SOW-043: Centralized network configuration
// These values match the standard robotics IP addressing scheme from CLAUDE.md

export const NETWORK_CONFIG = {
  // Test Equipment Range: 10.42.0.50 - 10.42.0.59
  kiosk: {
    ip: '10.42.0.50',
    name: 'Network Tester Controller',
  },
  agent: {
    ip: '10.42.0.51',
    name: 'Network Tester Agent',
    iperf3Port: 5201,
  },
  // Channel mapping MUST MATCH backend interface_manager.py PORT_INTERFACE_MAP
  // port1 (CH 1) = eth3, port2 (CH 2) = eth1, port3 (CH 3) = eth2, port4 (CH 4) = eth4
  channels: {
    'CH 1': { ip: '10.42.0.50', interface: 'eth3', description: 'Tether to Agent' },
    'CH 2': { ip: '10.42.0.52', interface: 'eth1', description: 'USB-ETH Adapter #2' },
    'CH 3': { ip: '10.42.0.53', interface: 'eth2', description: 'USB-ETH Adapter #3' },
    'CH 4': { ip: '10.42.0.54', interface: 'eth4', description: 'Additional Adapter' },
  },
  subnet: '10.42.0',
  scanRange: { start: 1, end: 255 },
} as const;

export type NetworkChannelName = keyof typeof NETWORK_CONFIG.channels;

// Helper to get interface name for a channel
export function getInterfaceForChannel(channel: string): string | undefined {
  const channelConfig = NETWORK_CONFIG.channels[channel as NetworkChannelName];
  return channelConfig?.interface;
}

// Helper to get IP for a channel
export function getIpForChannel(channel: string): string | undefined {
  const channelConfig = NETWORK_CONFIG.channels[channel as NetworkChannelName];
  return channelConfig?.ip;
}
