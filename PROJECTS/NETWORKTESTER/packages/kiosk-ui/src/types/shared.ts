// SOW-026: Shared types used across all test pages

/**
 * Tether connection status
 */
export type TetherStatus = 'connected' | 'disconnected' | 'active';

/**
 * Tether display configuration per status
 */
export const TETHER_CONFIG: Record<TetherStatus, { color: string; icon: string; label: string }> = {
  connected: { color: 'text-green-500', icon: '●', label: 'CONNECTED' },
  disconnected: { color: 'text-red-500', icon: '○', label: 'DISCONNECTED' },
  active: { color: 'text-orange-500', icon: '▶', label: 'ACTIVE' },
};

/**
 * Log entry for activity logs (used by LiveLog component)
 */
export interface LogEntry {
  timestamp: string;
  message: string;
  icon?: '✓' | '⚠' | '✗';  // Optional icon for feedback entries
  level?: 'info' | 'success' | 'warning' | 'error';
}

/**
 * Basic channel state (selected or not)
 */
export interface ChannelState {
  channel: string;
  isSelected: boolean;
}

/**
 * Channel display state for DiagramPanel
 */
export interface ChannelDisplayState {
  channel: string;
  isActive: boolean;
  indicator?: string;
}
