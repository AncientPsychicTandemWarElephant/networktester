// SOW-021: Production Test Results Types
// SOW-026: Renamed Port -> Channel

export interface ChannelTestResult {
  channel: string;                      // "CH 1", "CH 2", etc.
  status: 'pass' | 'fail' | 'skipped';
  speedMbps?: number;                   // Measured speed
  thresholdPercent?: number;            // speed/threshold * 100
}

export interface ProductionTestResult {
  timestamp: string;                    // ISO timestamp
  duration: number;                     // Seconds
  threshold: number;                    // Mbps
  profile: string;                      // "TCP MAX"
  channels: ChannelTestResult[];
  summary: {
    totalChannels: number;
    passedChannels: number;
    failedChannels: number;
    skippedChannels: number;
    allPassed: boolean;
  };
}

// Legacy alias for backward compatibility
export type PortTestResult = ChannelTestResult;

// Format duration as M:SS
export function formatMMSS(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

// Status display config
export const STATUS_CONFIG: Record<string, { icon: string; label: string; colorClass: string }> = {
  pass: { icon: '●', label: 'PASS', colorClass: 'text-green-400' },
  fail: { icon: '✗', label: 'FAIL', colorClass: 'text-red-400' },
  skipped: { icon: '-', label: 'SKIPPED', colorClass: 'text-gray-500' },
};
