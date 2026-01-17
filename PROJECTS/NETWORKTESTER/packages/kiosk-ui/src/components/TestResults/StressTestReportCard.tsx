/**
 * SOW-107 REQ-4: Stress Test Report Card
 *
 * Displays report summary with verdict, metrics, anomalies, and export options.
 */

import { useState } from 'react';
import type { StressTestReport, Anomaly } from '../../types/reporting';

export interface StressTestReportCardProps {
  report: StressTestReport;
  onExport?: (format: 'json' | 'markdown' | 'csv') => void;
  className?: string;
}

/**
 * Stress Test Report Card Component
 *
 * Shows report summary, metrics, anomalies, and export buttons.
 */
export function StressTestReportCard({
  report,
  onExport,
  className = '',
}: StressTestReportCardProps) {
  const [showAnomalies, setShowAnomalies] = useState(false);
  const [showRecommendations, setShowRecommendations] = useState(false);

  const verdictConfig = {
    PASS: {
      bg: 'bg-green-600',
      text: 'text-green-400',
      border: 'border-green-500',
      icon: '✓',
    },
    FAIL: {
      bg: 'bg-red-600',
      text: 'text-red-400',
      border: 'border-red-500',
      icon: '✗',
    },
    WARN: {
      bg: 'bg-amber-600',
      text: 'text-amber-400',
      border: 'border-amber-500',
      icon: '⚠',
    },
  };

  const vc = verdictConfig[report.verdict];

  const formatNumber = (n: number, decimals = 1) => {
    return n.toFixed(decimals);
  };

  return (
    <div
      className={`bg-gray-800 rounded-lg border ${vc.border} ${className}`}
      data-testid="stress-test-report-card"
    >
      {/* Header with Verdict */}
      <div className="p-4 border-b border-gray-700">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-medium text-white">{report.profileName}</h3>
            <p className="text-sm text-gray-400">
              {new Date(report.timestamp).toLocaleString()} • {report.duration}s duration
            </p>
          </div>
          <div className={`flex items-center gap-2 px-4 py-2 rounded-lg ${vc.bg}`}>
            <span className="text-2xl text-white">{vc.icon}</span>
            <span className="text-white font-bold text-lg">{report.verdict}</span>
          </div>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="p-4 grid grid-cols-4 gap-4 border-b border-gray-700">
        <div>
          <p className="text-sm text-gray-400">Total Events</p>
          <p className="text-xl font-bold text-white">{report.summary.totalEvents}</p>
        </div>
        <div>
          <p className="text-sm text-gray-400">Completed</p>
          <p className="text-xl font-bold text-green-400">{report.summary.completedEvents}</p>
        </div>
        <div>
          <p className="text-sm text-gray-400">Failed</p>
          <p className="text-xl font-bold text-red-400">{report.summary.failedEvents}</p>
        </div>
        <div>
          <p className="text-sm text-gray-400">Pass Rate</p>
          <p className="text-xl font-bold text-white">{formatNumber(report.summary.passRate)}%</p>
        </div>
      </div>

      {/* Performance Metrics */}
      <div className="p-4 border-b border-gray-700">
        <h4 className="text-sm font-medium text-gray-300 mb-3">Performance Metrics</h4>
        <div className="grid grid-cols-3 gap-4">
          <div>
            <p className="text-xs text-gray-400">Avg Throughput</p>
            <p className="text-lg font-bold text-white">{formatNumber(report.metrics.avgThroughput)} Mbps</p>
          </div>
          <div>
            <p className="text-xs text-gray-400">Min / Max</p>
            <p className="text-lg font-bold text-white">
              {formatNumber(report.metrics.minThroughput)} / {formatNumber(report.metrics.maxThroughput)}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-400">Avg Latency</p>
            <p className="text-lg font-bold text-white">{formatNumber(report.metrics.avgLatency)} ms</p>
          </div>
          <div>
            <p className="text-xs text-gray-400">Max Latency</p>
            <p className="text-lg font-bold text-white">{formatNumber(report.metrics.maxLatency)} ms</p>
          </div>
          <div>
            <p className="text-xs text-gray-400">Packet Loss</p>
            <p className="text-lg font-bold text-white">{formatNumber(report.metrics.totalPacketLoss, 2)}%</p>
          </div>
        </div>
      </div>

      {/* Channel Results */}
      {report.channels.length > 0 && (
        <div className="p-4 border-b border-gray-700">
          <h4 className="text-sm font-medium text-gray-300 mb-3">Channel Results</h4>
          <div className="space-y-2">
            {report.channels.map((ch, i) => (
              <div key={i} className="flex items-center justify-between py-2 px-3 bg-gray-700 rounded">
                <span className="text-white font-medium">{ch.channel}</span>
                <span className="text-gray-400">{ch.trafficType}</span>
                <span className="text-white">{formatNumber(ch.avgThroughput)} Mbps</span>
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${
                  ch.status === 'pass' ? 'bg-green-600 text-white' :
                  ch.status === 'warn' ? 'bg-amber-600 text-white' :
                  'bg-red-600 text-white'
                }`}>
                  {ch.status.toUpperCase()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Anomalies (Expandable) */}
      <div className="p-4 border-b border-gray-700">
        <button
          onClick={() => setShowAnomalies(!showAnomalies)}
          className="flex items-center justify-between w-full text-left"
          data-testid="toggle-anomalies"
          aria-expanded={showAnomalies}
          aria-controls="anomalies-content"
        >
          <div className="flex items-center gap-2">
            <h4 className="text-sm font-medium text-gray-300">Anomalies</h4>
            <span className={`px-2 py-0.5 rounded text-xs ${
              report.anomalies.length === 0 ? 'bg-gray-600 text-gray-300' : 'bg-red-600 text-white'
            }`}>
              {report.anomalies.length}
            </span>
          </div>
          <span className="text-gray-400">{showAnomalies ? '▲' : '▼'}</span>
        </button>
        {showAnomalies && (
          <div id="anomalies-content" className="mt-3 space-y-2">
            {report.anomalies.length === 0 ? (
              <p className="text-sm text-gray-400 italic">No anomalies detected</p>
            ) : (
              report.anomalies.map((anomaly, i) => (
                <AnomalyItem key={i} anomaly={anomaly} />
              ))
            )}
          </div>
        )}
      </div>

      {/* Recommendations (Expandable) */}
      <div className="p-4 border-b border-gray-700">
        <button
          onClick={() => setShowRecommendations(!showRecommendations)}
          className="flex items-center justify-between w-full text-left"
          data-testid="toggle-recommendations"
          aria-expanded={showRecommendations}
          aria-controls="recommendations-content"
        >
          <h4 className="text-sm font-medium text-gray-300">Recommendations</h4>
          <span className="text-gray-400">{showRecommendations ? '▲' : '▼'}</span>
        </button>
        {showRecommendations && (
          <div id="recommendations-content" className="mt-3 space-y-2">
            {report.recommendations.map((rec, i) => (
              <p key={i} className="text-sm text-gray-300 flex items-start gap-2">
                <span className="text-blue-400">•</span>
                {rec}
              </p>
            ))}
          </div>
        )}
      </div>

      {/* Export Buttons */}
      {onExport && (
        <div className="p-4 flex items-center justify-end gap-3">
          <button
            onClick={() => onExport('json')}
            className="flex items-center gap-2 px-3 py-1.5 bg-gray-700 hover:bg-gray-600 text-white rounded text-sm"
            data-testid="export-json"
          >
            ↓ JSON
          </button>
          <button
            onClick={() => onExport('markdown')}
            className="flex items-center gap-2 px-3 py-1.5 bg-gray-700 hover:bg-gray-600 text-white rounded text-sm"
            data-testid="export-markdown"
          >
            ↓ Markdown
          </button>
          <button
            onClick={() => onExport('csv')}
            className="flex items-center gap-2 px-3 py-1.5 bg-gray-700 hover:bg-gray-600 text-white rounded text-sm"
            data-testid="export-csv"
          >
            ↓ CSV
          </button>
        </div>
      )}

      {/* Footer */}
      <div className="px-4 pb-4 text-xs text-gray-500">
        Report ID: {report.id} • Session: {report.sessionId} • Schema v{report.schemaVersion}
      </div>
    </div>
  );
}

function AnomalyItem({ anomaly }: { anomaly: Anomaly }) {
  const typeLabels: Record<string, string> = {
    throughput_low: 'Low Throughput',
    latency_high: 'High Latency',
    packet_loss: 'Packet Loss',
    timeout: 'Timeout',
    error: 'Error',
  };

  return (
    <div className="p-3 bg-red-900/20 rounded border border-red-800">
      <div className="flex items-center justify-between">
        <span className="text-red-300 font-medium">{typeLabels[anomaly.type] || anomaly.type}</span>
        {anomaly.channel && <span className="text-gray-400 text-sm">{anomaly.channel}</span>}
      </div>
      <p className="text-sm text-gray-300 mt-1">
        <span className="text-gray-400">Event:</span> {anomaly.eventName}
      </p>
      <p className="text-sm text-gray-300">
        <span className="text-gray-400">Expected:</span> {anomaly.expected.toFixed(1)} •
        <span className="text-gray-400"> Actual:</span> {anomaly.actual.toFixed(1)} •
        <span className="text-gray-400"> Deviation:</span> {anomaly.deviation.toFixed(1)}%
      </p>
    </div>
  );
}

export default StressTestReportCard;
