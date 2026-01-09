// SOW-022: Warning Banner for Spike Alerts

import { memo } from 'react';

export interface WarningBannerProps {
  visible: boolean;
  message?: string;
}

export const WarningBanner = memo(function WarningBanner({
  visible,
  message = 'LATENCY SPIKE DETECTED',
}: WarningBannerProps) {
  if (!visible) return null;

  return (
    <span
      className="flex items-center gap-2 px-3 py-1 bg-yellow-500/20 border border-yellow-500/50 rounded-lg text-yellow-500 text-sm font-medium"
      data-testid="warning-banner"
      role="alert"
      aria-live="assertive"
    >
      <span aria-hidden="true">⚠</span>
      <span>{message}</span>
    </span>
  );
});
