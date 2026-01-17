/**
 * SOW-107 REQ-7: Bandwidth Auto-Calculation
 *
 * Utilities for resolving bandwidth values from percentage or absolute values.
 */

import { api } from '../api/kiosk-backend';

export interface BandwidthEvent {
  bandwidthMbps?: number;      // Absolute value
  bandwidthPercent?: number;   // Percentage of link speed (1-100)
}

export interface LinkSpeedResponse {
  detected: boolean;
  linkSpeedMbps: number;
  thresholdMbps: number;
  source: 'ethtool' | 'psutil' | 'default' | 'not_configured';
}

// Default link speed if detection fails (1 Gbps)
const DEFAULT_LINK_SPEED_MBPS = 1000;

// Default bandwidth percentage if neither value is specified (80%)
const DEFAULT_BANDWIDTH_PERCENT = 80;

/**
 * Resolve bandwidth to Mbps from either absolute or percentage value.
 *
 * Priority:
 * 1. If bandwidthMbps is provided, use it directly
 * 2. If bandwidthPercent is provided, calculate from link speed
 * 3. Otherwise, use default 80% of link speed
 *
 * @param event - Traffic event with bandwidth config
 * @param linkSpeed - Detected link speed in Mbps
 * @returns Resolved bandwidth in Mbps
 */
export function resolveBandwidth(event: BandwidthEvent, linkSpeed: number): number {
  // Priority 1: Use absolute value if provided
  if (event.bandwidthMbps !== undefined && event.bandwidthMbps > 0) {
    return event.bandwidthMbps;
  }

  // Priority 2: Calculate from percentage
  if (event.bandwidthPercent !== undefined && event.bandwidthPercent > 0) {
    return (event.bandwidthPercent / 100) * linkSpeed;
  }

  // Priority 3: Default to 80% of link speed
  return (DEFAULT_BANDWIDTH_PERCENT / 100) * linkSpeed;
}

/**
 * Get link speed for a specific port from the backend.
 *
 * @param port - Port name (port1, port2, etc.)
 * @returns Link speed information
 */
export async function getLinkSpeed(port?: string): Promise<LinkSpeedResponse> {
  try {
    const params = port ? { port } : {};
    const response = await api.get<LinkSpeedResponse>('/system/link-speed', { params });
    return response.data;
  } catch (error) {
    console.error('Failed to get link speed:', error);
    return {
      detected: false,
      linkSpeedMbps: DEFAULT_LINK_SPEED_MBPS,
      thresholdMbps: Math.round(DEFAULT_LINK_SPEED_MBPS * 0.94),
      source: 'default',
    };
  }
}

/**
 * Get link speeds for all ports.
 *
 * @returns Object mapping port names to link speed info
 */
export async function getAllLinkSpeeds(): Promise<Record<string, LinkSpeedResponse>> {
  try {
    const response = await api.get<{ ports: Record<string, LinkSpeedResponse> }>('/system/link-speed/all');
    return response.data.ports;
  } catch (error) {
    console.error('Failed to get all link speeds:', error);
    return {};
  }
}

/**
 * Calculate bandwidth preview string for UI display.
 *
 * @param event - Traffic event with bandwidth config
 * @param linkSpeed - Detected link speed in Mbps
 * @returns Formatted string like "800 Mbps (80% of 1G)"
 */
export function getBandwidthPreview(event: BandwidthEvent, linkSpeed: number): string {
  const resolved = resolveBandwidth(event, linkSpeed);

  if (event.bandwidthMbps !== undefined && event.bandwidthMbps > 0) {
    return `${resolved} Mbps (absolute)`;
  }

  if (event.bandwidthPercent !== undefined && event.bandwidthPercent > 0) {
    const linkLabel = formatLinkSpeed(linkSpeed);
    return `${Math.round(resolved)} Mbps (${event.bandwidthPercent}% of ${linkLabel})`;
  }

  const linkLabel = formatLinkSpeed(linkSpeed);
  return `${Math.round(resolved)} Mbps (default 80% of ${linkLabel})`;
}

/**
 * Format link speed for display.
 *
 * @param speedMbps - Speed in Mbps
 * @returns Formatted string like "1G", "100M", "2.5G"
 */
export function formatLinkSpeed(speedMbps: number): string {
  if (speedMbps >= 1000) {
    const gbps = speedMbps / 1000;
    return gbps === Math.floor(gbps) ? `${gbps}G` : `${gbps.toFixed(1)}G`;
  }
  return `${speedMbps}M`;
}

/**
 * Validate bandwidth percentage value.
 *
 * @param percent - Percentage value to validate
 * @returns true if valid (1-100)
 */
export function isValidBandwidthPercent(percent: number): boolean {
  return percent >= 1 && percent <= 100;
}

/**
 * Convert Mbps to percentage of link speed.
 *
 * @param mbps - Bandwidth in Mbps
 * @param linkSpeed - Link speed in Mbps
 * @returns Percentage (0-100+)
 */
export function mbpsToPercent(mbps: number, linkSpeed: number): number {
  if (linkSpeed <= 0) return 0;
  return (mbps / linkSpeed) * 100;
}

/**
 * Convert percentage to Mbps.
 *
 * @param percent - Percentage (0-100)
 * @param linkSpeed - Link speed in Mbps
 * @returns Bandwidth in Mbps
 */
export function percentToMbps(percent: number, linkSpeed: number): number {
  return (percent / 100) * linkSpeed;
}
