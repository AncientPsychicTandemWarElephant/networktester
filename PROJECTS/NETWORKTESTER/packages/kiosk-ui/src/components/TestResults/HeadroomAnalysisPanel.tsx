// SOW-027 § 3.9: Headroom Analysis Panel
// Shows safe operating margin based on interference test results

import type { TestSummary } from './types';

export interface HeadroomAnalysisPanelProps {
  summary: TestSummary;
}

export function HeadroomAnalysisPanel({ summary }: HeadroomAnalysisPanelProps) {
  const {
    maxLevelReached = 0,
    firstWarningLevel,
    firstCriticalLevel,
    headroomPercent = 0,
  } = summary;

  // Determine overall verdict
  const getVerdict = () => {
    if (firstCriticalLevel !== null && firstCriticalLevel !== undefined) {
      return {
        status: 'critical',
        color: 'text-red-400',
        bgColor: 'bg-red-500/20',
        borderColor: 'border-red-500/50',
        icon: '!',
        message: 'Critical issues detected',
      };
    }
    if (firstWarningLevel !== null && firstWarningLevel !== undefined) {
      return {
        status: 'warning',
        color: 'text-yellow-400',
        bgColor: 'bg-yellow-500/20',
        borderColor: 'border-yellow-500/50',
        icon: '!',
        message: 'Warnings detected',
      };
    }
    return {
      status: 'ok',
      color: 'text-green-400',
      bgColor: 'bg-green-500/20',
      borderColor: 'border-green-500/50',
      icon: '!',
      message: 'No issues detected',
    };
  };

  const verdict = getVerdict();

  // Calculate bar segments
  const headroomWidth = Math.min(headroomPercent, 100);
  const warningWidth = firstWarningLevel
    ? Math.min(firstWarningLevel - headroomPercent, 100 - headroomWidth)
    : 0;
  const criticalWidth = firstCriticalLevel
    ? Math.min(100 - headroomWidth - warningWidth, 100)
    : 0;

  return (
    <div
      className={`bg-card border rounded-lg p-4 ${verdict.borderColor}`}
      data-testid="headroom-analysis-panel"
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-bold text-lg">HEADROOM ANALYSIS</h3>
        <span className={`px-3 py-1 rounded-full text-sm font-bold ${verdict.bgColor} ${verdict.color}`}>
          {verdict.message.toUpperCase()}
        </span>
      </div>

      {/* Visual headroom bar */}
      <div className="mb-4">
        <div className="flex items-center gap-2 mb-2">
          <span className="text-sm text-gray-400">Safe Margin:</span>
          <span className={`text-xl font-bold ${verdict.color}`}>
            {headroomPercent}%
          </span>
        </div>

        {/* Segmented progress bar */}
        <div className="h-6 bg-gray-700 rounded-lg overflow-hidden flex">
          {/* Safe headroom (green) */}
          <div
            className="h-full bg-green-500 transition-all duration-300"
            style={{ width: `${headroomWidth}%` }}
            title={`Safe headroom: ${headroomPercent}%`}
          />
          {/* Warning zone (yellow) */}
          {warningWidth > 0 && (
            <div
              className="h-full bg-yellow-500 transition-all duration-300"
              style={{ width: `${warningWidth}%` }}
              title={`Warning zone: ${firstWarningLevel}%`}
            />
          )}
          {/* Critical zone (red) */}
          {criticalWidth > 0 && (
            <div
              className="h-full bg-red-500 transition-all duration-300"
              style={{ width: `${criticalWidth}%` }}
              title={`Critical zone: ${firstCriticalLevel}%`}
            />
          )}
        </div>

        {/* Legend */}
        <div className="flex items-center gap-4 mt-2 text-xs text-gray-400">
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded bg-green-500" />
            Safe
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded bg-yellow-500" />
            Warning
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded bg-red-500" />
            Critical
          </span>
        </div>
      </div>

      {/* Details grid */}
      <div className="grid grid-cols-3 gap-4 text-center">
        <div className="bg-gray-800 rounded-lg p-3">
          <div className="text-xs text-gray-400 mb-1">Max Level Tested</div>
          <div className="text-lg font-bold text-white">
            {maxLevelReached}%
          </div>
        </div>

        <div className="bg-gray-800 rounded-lg p-3">
          <div className="text-xs text-gray-400 mb-1">First Warning At</div>
          <div className={`text-lg font-bold ${firstWarningLevel != null ? 'text-yellow-400' : 'text-gray-500'}`}>
            {firstWarningLevel != null ? `${firstWarningLevel}%` : 'N/A'}
          </div>
        </div>

        <div className="bg-gray-800 rounded-lg p-3">
          <div className="text-xs text-gray-400 mb-1">First Critical At</div>
          <div className={`text-lg font-bold ${firstCriticalLevel != null ? 'text-red-400' : 'text-gray-500'}`}>
            {firstCriticalLevel != null ? `${firstCriticalLevel}%` : 'N/A'}
          </div>
        </div>
      </div>

      {/* Recommendation */}
      <div className="mt-4 p-3 bg-gray-800 rounded-lg">
        <p className="text-sm text-gray-300">
          {headroomPercent > 0 ? (
            <>
              System can handle up to <span className="font-bold text-green-400">{headroomPercent}%</span> additional
              network load before experiencing issues.
              {firstWarningLevel != null && (
                <span className="text-yellow-400">
                  {' '}Performance degrades at {firstWarningLevel}% interference.
                </span>
              )}
            </>
          ) : (
            <span className="text-yellow-400">
              Issues detected immediately. Check network configuration or reduce traffic load.
            </span>
          )}
        </p>
      </div>
    </div>
  );
}
