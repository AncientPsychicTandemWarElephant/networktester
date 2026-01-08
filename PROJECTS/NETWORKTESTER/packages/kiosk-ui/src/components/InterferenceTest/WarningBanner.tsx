export interface WarningBannerProps {
  isInjecting: boolean;
}

export function WarningBanner({ isInjecting }: WarningBannerProps) {
  return (
    <div
      className={`h-[50px] flex items-center justify-center gap-2 font-bold ${
        isInjecting ? 'bg-red-600 animate-pulse' : 'bg-yellow-600'
      }`}
      role="alert"
      aria-live="assertive"
      data-testid="warning-banner"
    >
      <span className="text-xl">⚠</span>
      <span>
        {isInjecting
          ? 'INJECTION ACTIVE - Press ESCAPE or STOP to halt immediately'
          : 'LIVE SYSTEM MODE - Robot should be operational and under operator control'}
      </span>
    </div>
  );
}
