// SOW-062: Failure Analysis Panel
// Only shown when test result is FAIL

interface PortFailure {
  port_name: string;
  expected: string;
  actual: string;
  issue: string;
}

interface FailureAnalysisPanelProps {
  failures: PortFailure[];
  firstFailureTime?: number; // Seconds from test start
  possibleCauses?: string[];
}

export function FailureAnalysisPanel({
  failures,
  firstFailureTime,
  possibleCauses = [],
}: FailureAnalysisPanelProps) {
  const formatTime = (seconds?: number) => {
    if (seconds === undefined) return '—';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${String(secs).padStart(2, '0')}`;
  };

  return (
    <div
      className="bg-red-900/20 border border-red-500/50 rounded-lg p-4"
      data-testid="failure-analysis-panel"
    >
      <h3 className="font-bold text-lg text-red-400 mb-4 flex items-center gap-2">
        <span className="text-xl">✗</span>
        FAILURE ANALYSIS
      </h3>

      {/* SOW-077 REQ-9: Renamed Ports to Channels */}
      <div className="mb-4">
        <h4 className="text-sm font-bold text-gray-400 mb-2">FAILED CHANNELS</h4>
        <div className="space-y-2">
          {failures.map((f, i) => (
            <div key={i} className="bg-gray-800/50 rounded p-3">
              <div className="flex justify-between items-start">
                {/* SOW-077 REQ-9: Display as channel name */}
                <span className="font-bold text-red-400">{f.port_name.replace(/^port/i, 'CH')}</span>
                <span className="text-sm text-gray-400">{f.issue}</span>
              </div>
              <div className="flex gap-6 mt-1 text-sm">
                <span className="text-gray-400">
                  Expected: <span className="text-white">{f.expected}</span>
                </span>
                <span className="text-gray-400">
                  Actual: <span className="text-red-400">{f.actual}</span>
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Failure Timeline */}
      {firstFailureTime !== undefined && (
        <div className="mb-4">
          <h4 className="text-sm font-bold text-gray-400 mb-2">FAILURE TIMELINE</h4>
          <div className="text-sm">
            First issue detected at{' '}
            <span className="text-red-400 font-bold">{formatTime(firstFailureTime)}</span>
          </div>
        </div>
      )}

      {/* Possible Causes */}
      {possibleCauses.length > 0 && (
        <div>
          <h4 className="text-sm font-bold text-gray-400 mb-2">POSSIBLE CAUSES</h4>
          <ul className="list-disc list-inside text-sm space-y-1">
            {possibleCauses.map((cause, i) => (
              <li key={i} className="text-gray-300">
                {cause}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export type { FailureAnalysisPanelProps, PortFailure };
