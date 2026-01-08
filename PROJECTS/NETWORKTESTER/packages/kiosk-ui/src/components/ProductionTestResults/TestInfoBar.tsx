// SOW-021: Test Info Bar - Duration, threshold, profile

import { formatMMSS } from './types';

export interface TestInfoBarProps {
  duration: number;
  threshold: number;
  profile: string;
}

export function TestInfoBar({ duration, threshold, profile }: TestInfoBarProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4 flex justify-between items-center"
      data-testid="test-info-bar"
    >
      <div className="text-center flex-1">
        <span className="text-gray-400 mr-2">Duration:</span>
        <span className="font-bold">{formatMMSS(duration)}</span>
      </div>
      <div className="w-px h-6 bg-gray-600" />
      <div className="text-center flex-1">
        <span className="text-gray-400 mr-2">Threshold:</span>
        <span className="font-bold">{threshold} Mbps</span>
      </div>
      <div className="w-px h-6 bg-gray-600" />
      <div className="text-center flex-1">
        <span className="text-gray-400 mr-2">Profile:</span>
        <span className="font-bold">{profile}</span>
      </div>
    </div>
  );
}
