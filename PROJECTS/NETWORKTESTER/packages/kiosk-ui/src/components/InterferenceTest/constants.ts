// SOW-075: Interference Test Constants
//
// @deprecated SOW-105: SYSTEMS_UNDER_TEST is deprecated.
// Use useDeploymentConfig() hook with FALLBACK_SYSTEMS from constants/fallbacks instead.
// This constant is kept for backwards compatibility but may be removed.

import type { SystemUnderTest } from './types';

// @deprecated Use FALLBACK_SYSTEMS from constants/fallbacks with useDeploymentConfig()
export const SYSTEMS_UNDER_TEST: SystemUnderTest[] = [
  { id: 'front-camera', label: 'Front Camera', ip: '10.42.0.11', protocol: 'RTSP 554' },
  { id: 'rear-camera', label: 'Rear Camera', ip: '10.42.0.13', protocol: 'RTSP 554' },
  { id: 'payload-camera', label: 'Payload Camera', ip: '10.42.0.12', protocol: 'RTSP 554' },
  { id: 'robot-control', label: 'Robot Control', ip: '10.42.0.1', protocol: 'TCP' },
  { id: 'lidar', label: 'Argus Lidar', ip: '10.42.0.201', protocol: 'UDP' },
  { id: 'custom', label: 'Custom...', ip: '', protocol: '' },
];

// Feedback severity colors
export const FEEDBACK_SEVERITY_COLORS: Record<string, string> = {
  info: '#22c55e',      // green
  warning: '#eab308',   // yellow
  critical: '#ef4444',  // red
};
