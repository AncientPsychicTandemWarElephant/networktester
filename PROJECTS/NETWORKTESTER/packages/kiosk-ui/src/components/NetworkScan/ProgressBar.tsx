export interface ProgressBarProps {
  scanning: boolean;
  current: number;
  total: number;
  lastScanTime: string | null;
}

export function ProgressBar({
  scanning,
  current,
  total,
  lastScanTime,
}: ProgressBarProps) {
  const progress = total > 0 ? (current / total) * 100 : 0;

  return (
    <div
      className="bg-card border border-card-border rounded-lg px-4 py-3 flex items-center gap-4"
      role="status"
      aria-live="polite"
      aria-label={scanning ? `Scanning ${current} of ${total} devices` : 'Scan idle'}
    >
      <span className="text-base whitespace-nowrap">
        {scanning ? 'Scanning 10.42.0.x' : 'Network 10.42.0.x'}
      </span>

      <div className="flex-1 h-3 bg-gray-700 rounded-full overflow-hidden">
        <div
          className={`h-full transition-all duration-300 ${
            scanning ? 'bg-blue-500' : 'bg-green-500'
          }`}
          style={{ width: `${scanning ? progress : 100}%` }}
        />
      </div>

      <span className="text-base whitespace-nowrap font-mono">
        {current}/{total} devices
      </span>

      {lastScanTime && (
        <span className="text-base text-gray-400 whitespace-nowrap">
          Last scan: {lastScanTime}
        </span>
      )}
    </div>
  );
}
