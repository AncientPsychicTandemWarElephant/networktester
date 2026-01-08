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
}: SummaryBarProps) {
  const detected = online + degraded;

  return (
    <div
      className="bg-card border border-card-border rounded-lg px-4 py-3 flex items-center justify-center gap-6"
      role="status"
      aria-live="polite"
      aria-label={`${detected} devices detected`}
    >
      {detected === 0 ? (
        <span className="text-gray-400 font-bold">No devices detected</span>
      ) : (
        <>
          <span className="font-bold text-lg">
            {detected} device{detected !== 1 ? 's' : ''} detected
          </span>
          {online > 0 && (
            <span className="flex items-center gap-2 text-green-400">
              <span>●</span>
              <span>{online} online</span>
            </span>
          )}
          {degraded > 0 && (
            <span className="flex items-center gap-2 text-yellow-400">
              <span>◐</span>
              <span>{degraded} degraded</span>
            </span>
          )}
        </>
      )}
    </div>
  );
}
