// SOW-027: Consolidated Warning Banner with variant support

export interface WarningBannerProps {
  message: string;
  visible?: boolean;
  variant?: 'warning' | 'danger' | 'info';
  onDismiss?: () => void;
}

const VARIANT_CLASSES = {
  warning: {
    bg: 'bg-yellow-600/20',
    border: 'border-yellow-600/50',
    text: 'text-yellow-400',
    icon: '\u26A0', // ⚠
  },
  danger: {
    bg: 'bg-red-600/20',
    border: 'border-red-600/50',
    text: 'text-red-400',
    icon: '\u2718', // ✘
  },
  info: {
    bg: 'bg-blue-600/20',
    border: 'border-blue-600/50',
    text: 'text-blue-400',
    icon: '\u2139', // ℹ
  },
};

export function WarningBanner({
  message,
  visible = true,
  variant = 'warning',
  onDismiss,
}: WarningBannerProps) {
  if (!visible) return null;

  const classes = VARIANT_CLASSES[variant];

  return (
    <div
      className={`${classes.bg} border-b ${classes.border} py-3 px-6 flex items-center justify-center gap-4`}
      role="alert"
      aria-live="polite"
      data-testid="warning-banner"
    >
      <span className={classes.text}>
        {classes.icon} {message}
      </span>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="text-gray-400 hover:text-white transition-colors"
          aria-label="Dismiss"
          data-testid="warning-banner-dismiss"
        >
          ✕
        </button>
      )}
    </div>
  );
}
