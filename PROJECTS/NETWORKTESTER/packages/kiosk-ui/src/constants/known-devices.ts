// SOW-043: Known devices on the robotics network
// Source: CLAUDE.md § Standard Robotics IP Addresses
//
// @deprecated SOW-105: Use useDeploymentConfig() hook with FALLBACK_KNOWN_DEVICES instead.
// This file is kept for backwards compatibility but may be removed in future versions.

export interface KnownDevice {
  ip: string;
  name: string;
  ports?: string;
}

export const KNOWN_DEVICES: KnownDevice[] = [
  // Controller Range: 10.42.0.1 - 10.42.0.10
  { ip: '10.42.0.1', name: 'Controller PC' },
  { ip: '10.42.0.10', name: 'Robot TCP-RS485', ports: '1002, 1003' },

  // Camera Primary Range: 10.42.0.11 - 10.42.0.19
  { ip: '10.42.0.11', name: 'Front Camera', ports: '554, 1000, 1002' },
  { ip: '10.42.0.12', name: 'Payload Camera' },
  { ip: '10.42.0.13', name: 'Rear Camera', ports: '554' },

  // Auxiliary Range: 10.42.0.20 - 10.42.0.49
  { ip: '10.42.0.20', name: 'Auxiliary TCP-Serial', ports: '1002' },

  // Test Equipment Range: 10.42.0.50 - 10.42.0.59
  // SOW-076: Controller's own interfaces (10.42.0.50, 52-54) excluded from Network Scan
  // Only external Agent device listed
  { ip: '10.42.0.51', name: 'Network Tester Agent', ports: '5201' },

  // Magneto Range: 10.42.0.100
  { ip: '10.42.0.100', name: 'Magneto (LattePanda)' },
  { ip: '10.42.0.101', name: "Magneto's Femto" },

  // Camera Companion Range: 10.42.0.111 - 10.42.0.119
  { ip: '10.42.0.111', name: 'Scope 4K Femto', ports: '1002, 1003' },
  { ip: '10.42.0.113', name: 'Monic PWM PCB', ports: '1002' },

  // Specialized Sensor Range: 10.42.0.201+
  { ip: '10.42.0.201', name: 'Argus Lidar', ports: '2368, 56300, 56400' },
  { ip: '10.42.0.202', name: 'Argus TCP2Serial/IMU', ports: '1002, 1003' },
  { ip: '10.42.0.205', name: 'Sonobotics UT Module' },
  { ip: '10.42.0.206', name: 'Thornetix UT Module', ports: '3134' },
];

// Helper to find a device by IP
export function findDeviceByIp(ip: string): KnownDevice | undefined {
  return KNOWN_DEVICES.find(device => device.ip === ip);
}

// Helper to check if an IP is a known device
export function isKnownDevice(ip: string): boolean {
  return KNOWN_DEVICES.some(device => device.ip === ip);
}
