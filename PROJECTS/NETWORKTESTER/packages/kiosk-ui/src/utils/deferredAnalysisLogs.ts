// SOW-042: Log helper functions for deferred video analysis

import type { LogEntry } from '../types/shared';

/**
 * Create a storage check log entry
 */
export function createStorageCheckLog(storageGB: number): LogEntry {
  return {
    timestamp: new Date().toISOString(),
    message: `Storage check: ${storageGB.toFixed(1)} GB available on agent`,
    icon: 'ℹ',
    level: 'info',
    details: {
      deferredAnalysis: {
        type: 'storage',
        values: { storageGB },
      },
    },
  };
}

/**
 * Create a log entry for an event requiring deferred analysis
 */
export function createEventAnalysisLog(
  eventName: string,
  videoLoad: number,
  bufferMB: number,
  analysisTime: number,
  decodeSpeed: number
): LogEntry {
  return {
    timestamp: new Date().toISOString(),
    message: `Event "${eventName}" requires deferred analysis → Buffer: ${bufferMB} MB, Analysis: ~${analysisTime}s`,
    icon: 'ℹ',
    level: 'info',
    details: {
      eventName,
      deferredAnalysis: {
        type: 'analysis',
        values: { videoLoad, bufferMB, analysisTime, decodeSpeed },
      },
    },
  };
}

/**
 * Create a buffering progress log entry
 */
export function createBufferingProgressLog(currentMB: number, totalMB: number): LogEntry {
  const percent = Math.round((currentMB / totalMB) * 100);
  return {
    timestamp: new Date().toISOString(),
    message: `Buffering: ${currentMB}/${totalMB} MB (${percent}%)`,
    icon: 'ℹ',
    level: 'info',
    details: {
      deferredAnalysis: {
        type: 'buffering',
        values: { currentMB, totalMB, percent },
      },
    },
  };
}

/**
 * Create a buffering complete log entry
 */
export function createBufferingCompleteLog(totalMB: number, durationSeconds: number): LogEntry {
  return {
    timestamp: new Date().toISOString(),
    message: `Buffer complete: ${totalMB} MB written in ${durationSeconds.toFixed(1)}s`,
    icon: '✓',
    level: 'success',
    details: {
      deferredAnalysis: {
        type: 'buffering',
        values: { totalMB, durationSeconds },
      },
    },
  };
}

/**
 * Create an analysis started log entry
 */
export function createAnalysisStartedLog(profile: string, decodeSpeed: number): LogEntry {
  return {
    timestamp: new Date().toISOString(),
    message: `Starting analysis: ${profile} at ${decodeSpeed}x realtime`,
    icon: '▶',
    level: 'info',
    details: {
      deferredAnalysis: {
        type: 'analysis',
        values: { profile, decodeSpeed },
      },
    },
  };
}

/**
 * Create an analysis complete log entry
 */
export function createAnalysisCompleteLog(
  framesTotal: number,
  errors: number,
  durationSeconds: number
): LogEntry {
  return {
    timestamp: new Date().toISOString(),
    message: `Analysis complete: ${framesTotal} frames, ${errors} errors, ${durationSeconds.toFixed(1)}s`,
    icon: errors === 0 ? '✓' : '⚠',
    level: errors === 0 ? 'success' : 'warning',
    details: {
      deferredAnalysis: {
        type: 'analysis',
        values: { framesTotal, errors, durationSeconds },
      },
    },
  };
}

/**
 * Create an analysis failed log entry
 */
export function createAnalysisFailedLog(errorMessage: string): LogEntry {
  return {
    timestamp: new Date().toISOString(),
    message: `Analysis failed: ${errorMessage}`,
    icon: '✗',
    level: 'error',
    details: {
      deferredAnalysis: {
        type: 'analysis',
        values: { error: errorMessage },
      },
    },
  };
}

/**
 * Create a storage warning log entry
 */
export function createStorageWarningLog(
  eventName: string,
  requiredMB: number,
  availableMB: number
): LogEntry {
  return {
    timestamp: new Date().toISOString(),
    message: `Storage warning: "${eventName}" requires ${requiredMB} MB but only ${availableMB} MB available`,
    icon: '⚠',
    level: 'warning',
    details: {
      eventName,
      deferredAnalysis: {
        type: 'storage',
        values: { requiredMB, availableMB },
      },
    },
  };
}

/**
 * Create a plan analysis summary log entry
 */
export function createPlanAnalysisSummaryLog(
  totalAnalysisTime: number,
  maxBufferMB: number
): LogEntry {
  return {
    timestamp: new Date().toISOString(),
    message: `Plan requires deferred analysis → Total: ~${totalAnalysisTime}s, Max buffer: ${maxBufferMB} MB`,
    icon: 'ℹ',
    level: 'info',
    details: {
      deferredAnalysis: {
        type: 'analysis',
        values: { totalAnalysisTime, maxBufferMB },
      },
    },
  };
}
