/**
 * SOW-105: Fallback values used when backend config endpoint is unavailable.
 *
 * These should match the default values in config.json.
 * Use these as fallbacks when useDeploymentConfig() fails or is loading.
 */

import type { KnownDevice, SystemUnderTest, ConfigDefaults } from '../hooks/useDeploymentConfig';

/**
 * Fallback systems under test for interference test.
 * Always includes "Custom..." option for user-defined systems.
 */
export const FALLBACK_SYSTEMS: SystemUnderTest[] = [
  { id: 'front-camera', label: 'Front Camera', ip: '10.42.0.11', protocol: 'RTSP 554' },
  { id: 'rear-camera', label: 'Rear Camera', ip: '10.42.0.13', protocol: 'RTSP 554' },
  { id: 'payload-camera', label: 'Payload Camera', ip: '10.42.0.12', protocol: 'RTSP 554' },
  { id: 'robot-control', label: 'Robot Control', ip: '10.42.0.1', protocol: 'TCP' },
  { id: 'lidar', label: 'Argus Lidar', ip: '10.42.0.201', protocol: 'UDP' },
  { id: 'custom', label: 'Custom...', ip: '', protocol: '' },
];

/**
 * Fallback known devices for network scan.
 */
export const FALLBACK_KNOWN_DEVICES: KnownDevice[] = [
  { name: 'Agent', ip: '10.42.0.51', type: 'agent', ports: '8080, 5201' },
  { name: 'Controller CH1', ip: '10.42.0.50', type: 'controller' },
  { name: 'Front Camera', ip: '10.42.0.11', type: 'camera', protocol: 'RTSP', ports: '554, 1000, 1002' },
  { name: 'Rear Camera', ip: '10.42.0.13', type: 'camera', protocol: 'RTSP', ports: '554' },
  { name: 'Payload Camera', ip: '10.42.0.12', type: 'camera', protocol: 'RTSP', ports: '554' },
  { name: 'Robot Control', ip: '10.42.0.1', type: 'plc', protocol: 'TCP' },
  { name: 'Argus Lidar', ip: '10.42.0.201', type: 'lidar', protocol: 'UDP', ports: '2368, 56300, 56400' },
  { name: 'TCP-RS485 Bridge', ip: '10.42.0.10', type: 'serial', protocol: 'TCP', ports: '1002, 1003' },
];

/**
 * Fallback default values.
 */
export const FALLBACK_DEFAULTS: ConfigDefaults = {
  linkSpeedMbps: 1000,
  testDurationSeconds: 300,
  throughputThresholdMbps: 900,
};
