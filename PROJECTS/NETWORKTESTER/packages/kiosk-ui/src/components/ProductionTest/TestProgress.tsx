export interface CurrentTestProps {
  port: string | null;
  throughputMbps: number | null;
  elapsedSeconds: number;
  totalSeconds: number;
}

export interface OverallProgressProps {
  completed: number;
  total: number;
  passed: number;
  failed: number;
  pending: number;
}

export function CurrentTestPanel({
  port,
  throughputMbps,
  elapsedSeconds,
  totalSeconds,
}: CurrentTestProps) {
  const progress = totalSeconds > 0 ? (elapsedSeconds / totalSeconds) * 100 : 0;

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4 flex-1"
      aria-live="polite"
      aria-label="Current test progress"
    >
      <h3 className="font-bold mb-2">
        CURRENT TEST: {port || 'None'}
      </h3>
      {port ? (
        <>
          <div className="h-2 bg-gray-700 rounded-full mb-2 overflow-hidden">
            <div
              className="h-full bg-blue-500 transition-all duration-500"
              style={{ width: `${Math.min(progress, 100)}%` }}
            />
          </div>
          <p className="text-lg">
            Throughput:{' '}
            <span className="font-mono text-blue-400">
              {throughputMbps !== null ? `${throughputMbps} Mbps` : '---'}
            </span>
          </p>
          <p className="text-gray-400">
            Elapsed: {elapsedSeconds.toFixed(1)}s / {totalSeconds}s
          </p>
        </>
      ) : (
        <p className="text-gray-500">No test running</p>
      )}
    </div>
  );
}

export function OverallProgressPanel({
  completed,
  total,
  passed,
  failed,
  pending,
}: OverallProgressProps) {
  const progress = total > 0 ? (completed / total) * 100 : 0;

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4 flex-1"
      aria-label="Overall test progress"
      aria-live="polite"
    >
      <h3 className="font-bold mb-2">OVERALL PROGRESS</h3>
      <div className="h-4 bg-gray-700 rounded-full mb-2 overflow-hidden flex">
        {passed > 0 && (
          <div
            className="h-full bg-green-500"
            style={{ width: `${(passed / total) * 100}%` }}
          />
        )}
        {failed > 0 && (
          <div
            className="h-full bg-red-500"
            style={{ width: `${(failed / total) * 100}%` }}
          />
        )}
      </div>
      <p className="text-lg font-mono">
        {completed}/{total} ports
      </p>
      <p className="text-sm mt-2">
        <span className="text-green-500">Passed: {passed}</span>
        {'   '}
        <span className="text-red-500">Failed: {failed}</span>
        {'   '}
        <span className="text-gray-500">Pending: {pending}</span>
      </p>
    </div>
  );
}
