export interface WarningBannerProps {
  message: string;
  visible?: boolean;
}

export function WarningBanner({ message, visible = true }: WarningBannerProps) {
  if (!visible) return null;

  return (
    <div
      className="bg-yellow-600/20 border-b border-yellow-600/50 py-3 px-6 text-center"
      role="alert"
      aria-live="polite"
      data-testid="warning-banner"
    >
      <span className="text-yellow-400">&#x26A0; {message}</span>
    </div>
  );
}
