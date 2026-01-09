// SOW-023: Diagnostic Verdicts Component

import { memo } from 'react';
import type { DiagnosticVerdict } from '../../types/profiles';

export interface DiagnosticVerdictsProps {
  verdicts: DiagnosticVerdict[];
}

const severityConfig = {
  critical: { bg: 'bg-red-500/20', border: 'border-red-500/50', text: 'text-red-500', icon: '✕' },
  warning: { bg: 'bg-yellow-500/20', border: 'border-yellow-500/50', text: 'text-yellow-500', icon: '⚠' },
  info: { bg: 'bg-blue-500/20', border: 'border-blue-500/50', text: 'text-blue-500', icon: 'ℹ' },
  ok: { bg: 'bg-green-500/20', border: 'border-green-500/50', text: 'text-green-500', icon: '✓' },
};

export const DiagnosticVerdicts = memo(function DiagnosticVerdicts({
  verdicts,
}: DiagnosticVerdictsProps) {
  if (verdicts.length === 0) {
    return (
      <div
        className="bg-gray-800 rounded-lg border border-gray-700 p-4 text-center text-gray-500"
        data-testid="diagnostic-verdicts"
      >
        No diagnostic verdicts available
      </div>
    );
  }

  return (
    <div
      className="space-y-3"
      data-testid="diagnostic-verdicts"
    >
      {verdicts.map((verdict, index) => {
        const config = severityConfig[verdict.severity];
        return (
          <div
            key={index}
            className={`${config.bg} ${config.border} border rounded-lg p-4`}
          >
            <div className="flex items-start gap-3">
              <span className={`text-xl ${config.text}`}>{config.icon}</span>
              <div className="flex-1">
                <div className={`font-bold ${config.text}`}>{verdict.title}</div>
                <div className="text-gray-300 text-sm mt-1">{verdict.description}</div>
                {verdict.recommendation && (
                  <div className="text-gray-400 text-sm mt-2">
                    <span className="font-medium">Recommendation:</span> {verdict.recommendation}
                  </div>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
});
