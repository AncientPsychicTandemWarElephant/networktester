# SOW-042: Deferred Analysis UI Enhancements

## Overview

This specification extends SOW-041 (Deferred Video Analysis) with UI enhancements based on stress test findings. The changes integrate storage status, analysis time estimates, and buffering progress into the existing TimelinePanel using the time display area, with detailed information in the log panel.

## Background

SOW-041 stress tests on Raspberry Pi 4 with 64GB SD card revealed:

| Parameter | Measured Value |
|-----------|----------------|
| video-hd decode speed | 4.8x realtime |
| video-4k30 decode speed | 2.7x realtime |
| video-4k60 decode speed | 1.4x realtime |
| Max event duration | 300s tested (240s recommended) |
| Max concurrent 4K streams | 4 |
| Buffer efficiency | 78.6% of theoretical |
| SD card write speed | ~12 Mbps |

These findings require updates to existing constants and new UI elements to inform users about storage requirements and analysis timing.

---

## Part 1: Updated Constants

### 1.1 Video Decode Speed Constants

Add decode speed constants based on stress test measurements:

```typescript
// File: packages/kiosk-ui/src/components/LoadTest/types.ts

// SOW-042: Actual decode speeds from stress testing (Pi4 with 64GB SD)
export const VIDEO_DECODE_SPEED: Record<string, number> = {
  'video-hd': 4.8,        // 4.8x realtime
  'video-4k30': 2.7,      // 2.7x realtime
  'video-4k60': 1.4,      // 1.4x realtime
  'video-1080p30': 4.8,   // Same as video-hd
  'video-1080p60': 2.4,   // Estimated: half of 1080p30
  'video-720p30': 6.0,    // Estimated: faster than 1080p
};
```

### 1.2 Deferred Analysis Limits

Add constants for validated limits:

```typescript
// File: packages/kiosk-ui/src/components/LoadTest/types.ts

// SOW-042: Stress test validated limits
export const DEFERRED_ANALYSIS_LIMITS = {
  maxEventDurationSeconds: 240,     // 300s tested, 80% safety margin
  maxConcurrent4KStreams: 4,        // Tested and passed
  minStoragePerStreamMB: 2048,      // 2GB for 300s of 4K30
  recommendedSDCardGB: 64,          // Minimum 32GB
  storageWarningMultiplier: 2.0,    // Warn if storage < 2x buffer size
  bufferEfficiency: 0.786,          // Actual size is 78.6% of theoretical
};
```

### 1.3 Video Bitrate Constants

Add bitrate constants for buffer size calculation (values match TRAFFIC_TYPE_OPTIONS):

```typescript
// File: packages/kiosk-ui/src/components/LoadTest/types.ts

// SOW-042: Video bitrates in Mbps for buffer size calculation
// Values match TRAFFIC_TYPE_OPTIONS definitions
export const VIDEO_BITRATE_MBPS: Record<string, number> = {
  'video-hd': 25,
  'video-4k30': 25,
  'video-4k60': 50,
  'video-1080p30': 8,
  'video-1080p60': 12,
  'video-720p30': 5,
};
```

---

## Part 2: Calculation Functions

### 2.1 Analysis Time Estimation

```typescript
// File: packages/kiosk-ui/src/components/LoadTest/types.ts

/**
 * Estimate total analysis time for an event's video streams.
 * Analysis is sequential (one stream at a time).
 *
 * @param event - The timeline event
 * @param durationSeconds - Event duration in seconds
 * @returns Estimated analysis time in seconds
 */
export function estimateAnalysisTime(
  event: TimelineEvent,
  durationSeconds: number
): number {
  const videoConfigs = event.channelConfigs.filter(c => isVideoProfile(c.trafficType));

  return videoConfigs.reduce((total, config) => {
    const decodeSpeed = VIDEO_DECODE_SPEED[config.trafficType] || 1.0;
    return total + Math.ceil(durationSeconds / decodeSpeed);
  }, 0);
}
```

### 2.2 Buffer Size Estimation

```typescript
// File: packages/kiosk-ui/src/components/LoadTest/types.ts

/**
 * Estimate buffer size required for an event's video streams.
 *
 * @param event - The timeline event
 * @param durationSeconds - Event duration in seconds
 * @returns Estimated buffer size in MB
 */
export function estimateBufferSizeMB(
  event: TimelineEvent,
  durationSeconds: number
): number {
  const videoConfigs = event.channelConfigs.filter(c => isVideoProfile(c.trafficType));

  const theoreticalMB = videoConfigs.reduce((total, config) => {
    const bitrateMbps = VIDEO_BITRATE_MBPS[config.trafficType] || 25;
    // MB = duration * bitrate / 8
    return total + (durationSeconds * bitrateMbps / 8);
  }, 0);

  // Apply efficiency factor from stress tests
  return Math.ceil(theoreticalMB * DEFERRED_ANALYSIS_LIMITS.bufferEfficiency);
}
```

### 2.3 Total Analysis Time for Plan

```typescript
// File: packages/kiosk-ui/src/components/LoadTest/types.ts

/**
 * Calculate total additional analysis time for entire test plan.
 * Only includes events that require deferred analysis.
 *
 * @param events - Array of timeline events
 * @param planDuration - Total plan duration in seconds
 * @returns Total analysis time in seconds
 */
export function calculatePlanAnalysisTime(
  events: TimelineEvent[],
  planDuration: number
): number {
  let totalAnalysisTime = 0;

  for (let i = 0; i < events.length; i++) {
    const event = events[i];
    if (!eventRequiresDeferredAnalysis(event)) continue;

    // Calculate event duration (time until next event or end)
    const nextEventTime = events[i + 1]?.time ?? planDuration;
    const eventDuration = nextEventTime - event.time;

    totalAnalysisTime += estimateAnalysisTime(event, eventDuration);
  }

  return totalAnalysisTime;
}
```

---

## Part 3: TimelinePanel UI Changes

### 3.1 New Props

Add props for storage and buffering status:

```typescript
// File: packages/kiosk-ui/src/components/LoadTest/TimelinePanel.tsx

export interface TimelinePanelProps {
  // ... existing props ...

  // SOW-042: Storage and buffering props
  agentStorageGB?: number;           // Available storage on agent in GB
  bufferingProgress?: {              // Current buffering status
    currentMB: number;
    totalMB: number;
  };
  planAnalysisTimeSeconds?: number;  // Pre-calculated analysis time for plan
}
```

### 3.2 Time Display Area States

The time display area (right side of controls row) shows different content based on test state:

| State | Condition | Display |
|-------|-----------|---------|
| Idle (no deferred) | `!isRunning && planAnalysisTime === 0` | `⏸ 0:00/5:00` |
| Idle (with deferred) | `!isRunning && planAnalysisTime > 0` | `💾 48GB \| ⏱️ +22s` |
| Running (streaming) | `isRunning && !isBuffering && !isAnalyzing` | `▶ 0:45/5:00` |
| Buffering | `isRunning && isBuffering` | `📼 147/295 MB` |
| Analyzing | `isRunning && isAnalyzing` | `🔍 45% (135/300)` |
| Complete | `testState === 'completed'` | `✅ 5:00/5:00` |

### 3.3 Implementation

```tsx
// File: packages/kiosk-ui/src/components/LoadTest/TimelinePanel.tsx

// Inside TimelinePanel component, replace time display section:

// Determine what to show in time display area
const isBuffering = bufferingProgress && bufferingProgress.currentMB < bufferingProgress.totalMB;
const hasAnalysisTime = (planAnalysisTimeSeconds ?? 0) > 0;

// Time display content
let timeDisplayContent: React.ReactNode;

if (analysisProgress?.isAnalyzing) {
  // Analyzing state (existing)
  timeDisplayContent = (
    <span className="text-sm whitespace-nowrap text-blue-400">
      🔍 Analyzing: {analysisProgress.percent}% ({analysisProgress.framesProcessed}/{analysisProgress.framesTotal})
    </span>
  );
} else if (isBuffering) {
  // Buffering state (new)
  timeDisplayContent = (
    <span className="text-sm whitespace-nowrap text-yellow-400">
      📼 {bufferingProgress.currentMB}/{bufferingProgress.totalMB} MB
    </span>
  );
} else if (!isRunning && hasAnalysisTime && agentStorageGB !== undefined) {
  // Idle with deferred analysis info (new)
  timeDisplayContent = (
    <span className="text-sm whitespace-nowrap text-gray-400">
      💾 {agentStorageGB.toFixed(1)}GB | ⏱️ +{formatTime(planAnalysisTimeSeconds!)}
    </span>
  );
} else if (testState === 'completed') {
  // Complete state
  timeDisplayContent = (
    <span className="text-sm whitespace-nowrap text-green-400">
      ✅ {formatTime(duration)}/{formatTime(duration)}
    </span>
  );
} else {
  // Default: elapsed/duration
  timeDisplayContent = (
    <span className={`text-sm whitespace-nowrap ${isRunning ? 'text-blue-400' : 'text-gray-400'}`}>
      {isRunning ? '▶' : '⏸'} {formatTime(elapsed)}/{formatTime(duration)}
    </span>
  );
}
```

---

## Part 4: Log Panel Integration

### 4.1 New Log Entry Types

Extend the LogEntry type to support deferred analysis messages:

```typescript
// File: packages/kiosk-ui/src/components/ProductionTest/types.ts

export interface LogEntry {
  timestamp: Date;
  level: 'info' | 'warn' | 'error' | 'success' | 'debug';
  message: string;
  // SOW-042: Optional metadata for structured log entries
  metadata?: {
    type?: 'storage' | 'analysis' | 'buffering' | 'event';
    eventName?: string;
    values?: Record<string, number | string>;
  };
}
```

### 4.2 Log Messages

The orchestration layer emits these log entries at appropriate times:

**Pre-Test (when plan has deferred analysis):**
```
[INFO] Storage check: {agentStorageGB} GB available on agent
[INFO] Plan requires deferred video analysis
[INFO]   → Total analysis time: ~{planAnalysisTime}s
[INFO]   → Max buffer size: {maxBufferMB} MB
[WARN] Storage warning: {eventName} requires {requiredMB} MB but only {availableMB} MB available
```

**Per Event (when event has video):**
```
[INFO] Event "{eventName}" requires deferred analysis
[INFO]   → Video load: {videoLoad} ({streamDescription})
[INFO]   → Estimated buffer: {bufferMB} MB
[INFO]   → Estimated analysis: ~{analysisTime}s ({decodeSpeed}x realtime)
```

**During Buffering:**
```
[INFO] Buffering video to disk...
[INFO] Buffer progress: {currentMB}/{totalMB} MB ({percent}%)
[INFO] Buffer complete: {totalMB} MB written in {durationSeconds}s
```

**During Analysis:**
```
[INFO] Starting deferred analysis...
[INFO] Analyzing {profile} at {decodeSpeed}x realtime
[INFO] Analysis progress: {percent}% ({framesProcessed}/{framesTotal} frames)
[SUCCESS] Analysis complete: {framesTotal} frames, {errors} errors, {durationSeconds}s
[ERROR] Analysis failed: {errorMessage}
```

### 4.3 Log Helper Functions

```typescript
// File: packages/kiosk-ui/src/utils/deferredAnalysisLogs.ts

import type { LogEntry } from '../components/ProductionTest/types';
import {
  estimateAnalysisTime,
  estimateBufferSizeMB,
  VIDEO_DECODE_SPEED,
  DEFERRED_ANALYSIS_LIMITS
} from '../components/LoadTest/types';

export function createStorageCheckLog(storageGB: number): LogEntry {
  return {
    timestamp: new Date(),
    level: 'info',
    message: `Storage check: ${storageGB.toFixed(1)} GB available on agent`,
    metadata: { type: 'storage', values: { storageGB } },
  };
}

export function createEventAnalysisLog(
  eventName: string,
  videoLoad: number,
  bufferMB: number,
  analysisTime: number,
  decodeSpeed: number
): LogEntry {
  return {
    timestamp: new Date(),
    level: 'info',
    message: `Event "${eventName}" requires deferred analysis → Buffer: ${bufferMB} MB, Analysis: ~${analysisTime}s`,
    metadata: {
      type: 'analysis',
      eventName,
      values: { videoLoad, bufferMB, analysisTime, decodeSpeed },
    },
  };
}

export function createBufferingProgressLog(currentMB: number, totalMB: number): LogEntry {
  const percent = Math.round((currentMB / totalMB) * 100);
  return {
    timestamp: new Date(),
    level: 'info',
    message: `Buffering: ${currentMB}/${totalMB} MB (${percent}%)`,
    metadata: { type: 'buffering', values: { currentMB, totalMB, percent } },
  };
}

export function createAnalysisCompleteLog(
  framesTotal: number,
  errors: number,
  durationSeconds: number
): LogEntry {
  return {
    timestamp: new Date(),
    level: errors === 0 ? 'success' : 'warn',
    message: `Analysis complete: ${framesTotal} frames, ${errors} errors, ${durationSeconds.toFixed(1)}s`,
    metadata: { type: 'analysis', values: { framesTotal, errors, durationSeconds } },
  };
}

export function createStorageWarningLog(
  eventName: string,
  requiredMB: number,
  availableMB: number
): LogEntry {
  return {
    timestamp: new Date(),
    level: 'warn',
    message: `Storage warning: "${eventName}" requires ${requiredMB} MB but only ${availableMB} MB available`,
    metadata: { type: 'storage', eventName, values: { requiredMB, availableMB } },
  };
}
```

---

## Part 5: Test Specifications

### DAUI-1: Idle State Shows Analysis Info
```
Setup: Plan with 1x video-4k30 event (30s duration)
       Agent storage: 48 GB
Expected: Time display shows "💾 48.0GB | ⏱️ +0:11"
Verify:
  - Storage value matches agentStorageGB prop
  - Analysis time = 30s / 2.7 = 11s
```

### DAUI-2: Buffering Progress Display
```
Setup: Start test with deferred analysis event
       Buffering in progress: 147 MB of 295 MB
Expected: Time display shows "📼 147/295 MB"
Verify:
  - Yellow color (text-yellow-400)
  - Values update as buffering progresses
```

### DAUI-3: Analyzing Progress Display
```
Setup: Buffering complete, analysis in progress
       Progress: 135/300 frames (45%)
Expected: Time display shows "🔍 Analyzing: 45% (135/300)"
Verify:
  - Blue color (text-blue-400)
  - Existing behavior preserved
```

### DAUI-4: Log Shows Storage Check
```
Setup: Plan with deferred analysis, agent storage queried
Expected: Log entry "Storage check: X GB available on agent"
Verify: Log entry has level 'info' and metadata.type === 'storage'
```

### DAUI-5: Log Shows Event Analysis Estimate
```
Setup: Event with 2x video-4k30 (60s duration)
Expected: Log entries:
  - "Event 'X' requires deferred analysis"
  - Buffer estimate ~295 MB (60s × 50Mbps / 8 × 0.786) [2 streams × 25Mbps]
  - Analysis estimate ~44s (60s / 2.7 × 2 streams)
```

### DAUI-6: Log Shows Storage Warning
```
Setup: Event requires 500 MB, agent has 400 MB
Expected: Log entry with level 'warn' about insufficient storage
```

### DAUI-7: Complete State Shows Checkmark
```
Setup: Test completed successfully
Expected: Time display shows "✅ 5:00/5:00"
Verify: Green color (text-green-400)
```

### DAUI-8: Calculation Functions Accuracy
```
Setup: Event with 1x video-4k30, 60s duration
Expected:
  - estimateAnalysisTime() returns 23 (ceil(60 / 2.7) = ceil(22.2))
  - estimateBufferSizeMB() returns 148 (ceil(60 × 25 / 8 × 0.786) = ceil(147.4))
```

### DAUI-9: Plan Analysis Time Calculation
```
Setup: Plan with 3 events:
  - Event 1 (0s): 2x video-4k30, 60s duration
  - Event 2 (60s): 1x video-hd, 30s duration
  - Event 3 (90s): no video, 30s duration
Expected: calculatePlanAnalysisTime() returns 50s
  - Event 1: 60/2.7 × 2 = 44s
  - Event 2: 30/4.8 = 6s
  - Event 3: 0s (no video)
```

### DAUI-10: Idle Without Deferred Shows Default
```
Setup: Plan with no video events (no deferred analysis)
Expected: Time display shows "⏸ 0:00/5:00" (default format)
```

---

## Part 6: File Changes Summary

| File | Changes |
|------|---------|
| `packages/kiosk-ui/src/components/LoadTest/types.ts` | Add VIDEO_DECODE_SPEED, VIDEO_BITRATE_MBPS, DEFERRED_ANALYSIS_LIMITS constants; Add estimateAnalysisTime(), estimateBufferSizeMB(), calculatePlanAnalysisTime() functions |
| `packages/kiosk-ui/src/components/LoadTest/TimelinePanel.tsx` | Add agentStorageGB, bufferingProgress, planAnalysisTimeSeconds props; Update time display area with state-based content |
| `packages/kiosk-ui/src/components/ProductionTest/types.ts` | Add optional metadata field to LogEntry interface |
| `packages/kiosk-ui/src/utils/deferredAnalysisLogs.ts` | New file with log helper functions |

---

## Acceptance Criteria

### Must Pass
1. [ ] VIDEO_DECODE_SPEED constants match stress test findings (4.8x, 2.7x, 1.4x)
2. [ ] DEFERRED_ANALYSIS_LIMITS constants present with correct values
3. [ ] estimateAnalysisTime() calculates correctly for single and multiple streams
4. [ ] estimateBufferSizeMB() applies 0.786 efficiency factor
5. [ ] Time display shows "💾 XGB | ⏱️ +M:SS" when idle with deferred analysis
6. [ ] Time display shows "📼 X/Y MB" during buffering
7. [ ] Time display shows "✅ M:SS/M:SS" when complete
8. [ ] Log helper functions create correctly formatted entries

### Should Pass
1. [ ] calculatePlanAnalysisTime() handles edge cases (no events, no video)
2. [ ] Storage warning log created when storage insufficient
3. [ ] All test IDs present for new elements

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-11 | Claude | Initial specification based on SOW-041 stress test findings |
| 1.1 | 2026-01-12 | Claude | Updated VIDEO_BITRATE_MBPS to match TRAFFIC_TYPE_OPTIONS (25/50 Mbps for 4k30/4k60); Fixed test case calculations |
