export interface WatchStatusProps {
  visible: boolean;
  deviceIp: string | null;
  deviceName: string | null;
  pollCount: number;
  lastResult: 'online' | 'offline' | 'degraded' | null;
  secondsAgo: number;
}

export function WatchStatus({
  visible,
  deviceIp,
  deviceName,
  pollCount,
  lastResult,
  secondsAgo,
}: WatchStatusProps) {
  if (!visible || !deviceIp) return null;

  const resultColor =
    lastResult === 'online'
      ? 'text-green-500'
      : lastResult === 'offline'
        ? 'text-red-500'
        : 'text-yellow-500';

  const resultText = lastResult?.toUpperCase() || '--';

  return (
    <div
      className="bg-blue-500/20 border border-blue-500/50 rounded-lg px-4 py-3 flex items-center gap-4"
      role="status"
      aria-live="polite"
      aria-label={`Watching ${deviceName}, poll count ${pollCount}, last result ${resultText}`}
    >
      <span className="text-blue-400 font-bold">►►</span>
      <span className="font-medium">
        WATCHING: {deviceIp} ({deviceName})
      </span>
      <span className="text-gray-400">Polls: {pollCount}</span>
      <span className={resultColor}>Last: {resultText}</span>
      <span className="text-gray-400">{secondsAgo.toFixed(1)}s ago</span>
    </div>
  );
}
