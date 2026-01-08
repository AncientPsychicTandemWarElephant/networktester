export interface SummaryBarProps {
  online: number;
  degraded: number;
  offline: number;
  unknown: number;
  total: number;
}

export function SummaryBar({
  online,
  degraded,
  offline,
  unknown,
  total,
}: SummaryBarProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg px-4 py-3 flex items-center justify-center gap-8"
      role="status"
      aria-label={`Summary: ${online} online, ${degraded} degraded, ${offline} offline, ${unknown} unknown, ${total} total`}
    >
      <span className="font-bold text-gray-400">SUMMARY:</span>

      <span className="flex items-center gap-2">
        <span className="text-green-500">●</span>
        <span>Online: {online}</span>
      </span>

      <span className="flex items-center gap-2">
        <span className="text-yellow-500">◐</span>
        <span>Degraded: {degraded}</span>
      </span>

      <span className="flex items-center gap-2">
        <span className="text-red-500">○</span>
        <span>Offline: {offline}</span>
      </span>

      <span className="flex items-center gap-2">
        <span className="text-orange-500">⚠</span>
        <span>Unknown: {unknown}</span>
      </span>

      <span className="font-bold">Total: {total}</span>
    </div>
  );
}
