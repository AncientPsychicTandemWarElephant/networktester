// SOW-028: Test Profile Panel with timeline, profile selection, and presets
// Updated: Color-coded events (grey/yellow/orange/red by load), start/finish flags, no text labels
// SOW-069: Added scrollable timeline for many events and status colors during test execution

import { memo, useRef, useEffect, useState, useCallback, useMemo } from 'react';
import {
  EVENT_STATUS_COLORS,
  type EventStatus,
} from './constants';
import type { TimelineEvent, AnalysisProgress } from './types';
import { eventRequiresDeferredAnalysis } from './types';
import type { TrafficProfile } from '../../types/profiles';
import { TEST_PRESETS, type TestPreset } from '../TestPage/PresetButtons';

// Traffic type to load level mapping (based on bandwidth)
// High: bulk-tcp/udp (max bandwidth), video-4k, lidar-os1-64, lidar-mid360
// Medium: video-1080p, lidar-vlp16/32
// Low: video-720p, rs485-*, custom
// Off: off
function getTrafficLoadLevel(trafficType: string): 'off' | 'low' | 'medium' | 'high' {
  if (trafficType === 'off') return 'off';

  // High bandwidth (red)
  if (
    trafficType.startsWith('bulk-') ||
    trafficType === 'video-4k30' ||
    trafficType === 'video-4k60' ||
    trafficType === 'lidar-os1-64' ||
    trafficType === 'lidar-mid360'
  ) {
    return 'high';
  }

  // Medium bandwidth (orange)
  if (
    trafficType === 'video-1080p30' ||
    trafficType === 'video-1080p60' ||
    trafficType === 'lidar-vlp16' ||
    trafficType === 'lidar-vlp32'
  ) {
    return 'medium';
  }

  // Low bandwidth (yellow) - video-720p, rs485, custom
  return 'low';
}

// Get color for event marker based on max traffic level across all channels
function getEventColor(event: TimelineEvent): { bg: string; border: string } {
  const configs = event.channelConfigs || [];

  // Find the highest load level among all channels
  let hasHigh = false;
  let hasMedium = false;
  let hasLow = false;

  for (const cfg of configs) {
    const level = getTrafficLoadLevel(cfg.trafficType);
    if (level === 'high') hasHigh = true;
    else if (level === 'medium') hasMedium = true;
    else if (level === 'low') hasLow = true;
  }

  if (hasHigh) {
    return { bg: 'bg-red-500', border: 'border-red-400' };
  } else if (hasMedium) {
    return { bg: 'bg-orange-500', border: 'border-orange-400' };
  } else if (hasLow) {
    return { bg: 'bg-yellow-500', border: 'border-yellow-400' };
  }
  return { bg: 'bg-gray-500', border: 'border-gray-400' };
}

// SOW-069: Get event status based on current test progress
// Status is computed at render time, NOT stored on the event object
function getEventStatus(
  eventTime: number,
  currentSegmentStart: number
): EventStatus {
  if (eventTime < currentSegmentStart) {
    return 'completed';
  }
  if (eventTime === currentSegmentStart) {
    return 'active';
  }
  return 'pending';
}

// NOTE: SOW-069 gesture detection (useGestureDetection) deferred to future implementation
// when horizontal scrolling is added. Current click handling works well for touch.

// SOW-032: Test state type for action buttons
// SOW-055: Import TestState from TestPage/types to include 'cooldown' state
import type { TestState } from '../TestPage/types';
export type { TestState };

export interface TimelinePanelProps {
  duration: number;               // Total duration in seconds
  elapsed: number;                // Current elapsed time in seconds
  events: TimelineEvent[];        // Scheduled events
  isRunning: boolean;
  onEditPlan: () => void;
  // Profile props
  profiles?: TrafficProfile[];
  currentProfileId?: string | null;
  onSelectProfile?: (id: string) => void;
  onSelectPreset?: (preset: TestPreset) => void;
  onCreateProfile?: () => void;
  // SOW-107 REQ-15: Test Suites panel opener
  onOpenTestSuites?: () => void;
  // SOW-032: Action button props (integrated footer)
  testState: TestState;
  canStartTest: boolean;
  onStartTest: () => void;
  onStopTest: () => void;
  onNewTest?: () => void;
  onViewResults?: () => void;
  actionButtonLabel?: string;     // Default: "RUN PLAN"
  resultsButtonLabel?: string;    // Default: "VIEW RESULTS"
  // SOW-041: Deferred analysis props (optional)
  analysisProgress?: AnalysisProgress;
  // SOW-042: Storage and buffering props
  agentStorageGB?: number;           // Available storage on agent in GB
  bufferingProgress?: {              // Current buffering status
    currentMB: number;
    totalMB: number;
  };
  planAnalysisTimeSeconds?: number;  // Pre-calculated analysis time for plan
  // System reset props (moved from DiagramPanel)
  onSystemReset?: () => void;
  isResetting?: boolean;
  resetResult?: 'success' | 'error' | null;
}

// Format seconds as M:SS
function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

// Compact Profile Dropdown
const ProfileDropdown = memo(function ProfileDropdown({
  profiles = [],
  currentProfileId,
  selectedPresetName,
  onSelectProfile,
  onSelectPreset,
  onCreateProfile,
  disabled = false,
}: {
  profiles: TrafficProfile[];
  currentProfileId: string | null | undefined;
  selectedPresetName: string | null;
  onSelectProfile?: (id: string) => void;
  onSelectPreset?: (preset: TestPreset) => void;
  onCreateProfile?: () => void;
  disabled?: boolean;
}) {
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  const handleToggle = useCallback(() => {
    if (!disabled) setIsOpen((prev) => !prev);
  }, [disabled]);

  // Handle click outside to close
  useEffect(() => {
    if (!isOpen) return;

    const handleClickOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [isOpen]);

  // Handle escape key
  useEffect(() => {
    if (!isOpen) return;

    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setIsOpen(false);
      }
    };

    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [isOpen]);

  const currentProfile = profiles.find((p) => p.id === currentProfileId);

  // Determine display name - preset takes priority if selected
  const displayName = selectedPresetName || (currentProfile ? currentProfile.name : 'Select Profile');
  const showStar = !selectedPresetName && currentProfile?.isProductionProfile;

  return (
    <div className="relative" ref={menuRef}>
      {/* Trigger Button - fixed 300px width */}
      <button
        type="button"
        onClick={handleToggle}
        disabled={disabled}
        className={`h-[64px] px-4 rounded-lg font-medium text-base
          transition-all focus-ring
          flex items-center gap-2 w-[300px]
          ${disabled
            ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
            : 'bg-gray-700 hover:bg-gray-600 text-white'
          }`}
        aria-expanded={isOpen}
        aria-haspopup="listbox"
        aria-label="Select profile or preset"
        data-testid="profile-dropdown-button"
      >
        <span className="truncate flex-1 text-left">
          {showStar && <span className="text-yellow-400 mr-1">★</span>}
          {displayName}
        </span>
        <span className="text-sm">{isOpen ? '▲' : '▼'}</span>
      </button>

      {/* Dropup Menu (opens UP) - SOW-032 - fixed 300px width */}
      {isOpen && !disabled && (
        <div
          className="absolute bottom-[68px] left-0 w-[300px] bg-gray-800 border border-gray-600 rounded-lg shadow-2xl overflow-hidden z-50"
          role="listbox"
          aria-label="Available profiles and presets"
          data-testid="profile-dropdown-menu"
        >
          {/* Quick Presets Section */}
          <div className="border-b border-gray-700">
            <div className="px-3 py-2 text-xs text-gray-500 uppercase">Quick Presets</div>
            {TEST_PRESETS.map((preset) => {
              const isSelected = selectedPresetName === preset.name;
              return (
                <button
                  key={preset.id}
                  type="button"
                  onClick={() => {
                    onSelectPreset?.(preset);
                    setIsOpen(false);
                  }}
                  className={`w-full px-3 py-2 flex items-center justify-between text-left text-sm
                    transition-colors hover:bg-gray-700 focus-ring
                    ${isSelected ? 'bg-blue-600/20 border-l-2 border-blue-500' : 'border-l-2 border-transparent'}
                  `}
                  data-testid={`preset-option-${preset.id}`}
                >
                  <span className="flex items-center gap-2">
                    <span>{preset.icon}</span>
                    <span>{preset.name}</span>
                    <span className="text-gray-500 text-xs">({Math.floor(preset.duration / 60)} min)</span>
                  </span>
                  {isSelected && <span className="text-blue-400 text-xs">✓</span>}
                </button>
              );
            })}
          </div>

          {/* Saved Profiles Section - thicker scrollbar for touch */}
          <div className="max-h-[200px] touch-scroll">
            <div className="px-3 py-2 text-xs text-gray-500 uppercase">Saved Profiles</div>
            {profiles.length === 0 ? (
              <div className="px-3 py-2 text-gray-400 text-sm">
                No profiles saved
              </div>
            ) : (
              profiles.map((profile) => {
                const isSelected = profile.id === currentProfileId && !selectedPresetName;
                return (
                  <button
                    key={profile.id}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    onClick={() => {
                      onSelectProfile?.(profile.id);
                      setIsOpen(false);
                    }}
                    className={`w-full px-3 py-2 flex items-center justify-between text-left text-sm
                      transition-colors hover:bg-gray-700 focus-ring
                      ${isSelected ? 'bg-blue-600/20 border-l-2 border-blue-500' : 'border-l-2 border-transparent'}
                    `}
                    data-testid={`profile-option-${profile.id}`}
                  >
                    <span className="flex items-center gap-2 truncate">
                      {profile.isProductionProfile && (
                        <span className="text-yellow-400">★</span>
                      )}
                      <span className="truncate">{profile.name}</span>
                    </span>
                    {isSelected && (
                      <span className="text-blue-400 text-xs">✓</span>
                    )}
                  </button>
                );
              })
            )}
          </div>

          {/* Create New */}
          {onCreateProfile && (
            <button
              type="button"
              onClick={() => {
                onCreateProfile();
                setIsOpen(false);
              }}
              className="w-full px-3 py-2 flex items-center gap-2 text-sm
                border-t border-gray-600
                text-blue-400 hover:bg-gray-700 transition-colors focus-ring"
              data-testid="create-new-profile-option"
            >
              <span>+</span>
              <span>Create New Profile</span>
            </button>
          )}
        </div>
      )}
    </div>
  );
});

// Wide Preset Buttons - 64px height (visible beside dropdown with text labels)
const WidePresetButtons = memo(function WidePresetButtons({
  onSelectPreset,
  selectedPresetId,
  disabled = false,
}: {
  onSelectPreset?: (preset: TestPreset) => void;
  selectedPresetId: string | null;
  disabled?: boolean;
}) {
  return (
    <div className="flex gap-2" data-testid="wide-preset-buttons">
      {TEST_PRESETS.map((preset) => {
        const isSelected = selectedPresetId === preset.id;
        const shortLabel = `${preset.icon} ${Math.floor(preset.duration / 60)}m`;
        const testIdSuffix = preset.id.replace('preset-', '');
        return (
          <button
            key={preset.id}
            type="button"
            onClick={() => onSelectPreset?.(preset)}
            disabled={disabled}
            className={`min-w-[90px] h-[64px] px-3 rounded-lg text-base font-medium transition-all focus-ring
              flex items-center justify-center gap-2
              ${disabled
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : isSelected
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-700 hover:bg-gray-600 text-white'
              }
            `}
            aria-label={`Load ${preset.name} preset`}
            title={preset.name}
            data-testid={`preset-btn-${testIdSuffix}`}
          >
            {shortLabel}
          </button>
        );
      })}
    </div>
  );
});

// Event info popup component - shows when tapping on a timeline event
// Uses smart positioning to avoid clipping off screen edges
const EventInfoPopup = memo(function EventInfoPopup({
  event,
  position,
  onClose,
}: {
  event: TimelineEvent;
  position: { left: number };
  onClose: () => void;
}) {
  const activeChannels = event.channelConfigs.filter(c => c.trafficType !== 'off');

  // Determine horizontal positioning to avoid clipping
  // left < 15%: align left edge to marker
  // left > 85%: align right edge to marker
  // otherwise: center on marker
  const isNearLeftEdge = position.left < 15;
  const isNearRightEdge = position.left > 85;

  const getPositionStyles = (): React.CSSProperties => {
    if (isNearLeftEdge) {
      // Near left edge: position popup to the right of marker
      return { left: 0, transform: 'translateX(0)' };
    } else if (isNearRightEdge) {
      // Near right edge: position popup to the left of marker
      return { right: 0, transform: 'translateX(0)' };
    } else {
      // Center: center popup on marker
      return { left: '50%', transform: 'translateX(-50%)' };
    }
  };

  // Arrow position to point at the marker
  const getArrowStyles = (): string => {
    if (isNearLeftEdge) {
      return 'left-4'; // Arrow on left side
    } else if (isNearRightEdge) {
      return 'right-4'; // Arrow on right side
    } else {
      return 'left-1/2 -translate-x-1/2'; // Arrow centered
    }
  };

  return (
    <div
      className="absolute z-50 bg-gray-800 border border-gray-600 rounded-lg shadow-2xl p-3 min-w-[200px] max-w-[280px]"
      style={{
        bottom: '100%',
        marginBottom: '8px',
        ...getPositionStyles(),
      }}
      onClick={(e) => {
        e.stopPropagation();
        onClose();
      }}
      data-testid="event-info-popup"
    >
      {/* Arrow pointing down - positioned based on edge proximity */}
      <div
        className={`absolute top-full ${getArrowStyles()} w-0 h-0
          border-l-8 border-r-8 border-t-8
          border-l-transparent border-r-transparent border-t-gray-600`}
      />

      <div className="font-bold text-sm mb-1">{event.name}</div>
      <div className="text-xs text-gray-400 mb-2">
        @ {Math.floor(event.time / 60)}:{(event.time % 60).toString().padStart(2, '0')}
      </div>

      {activeChannels.length > 0 ? (
        <div className="space-y-1">
          {activeChannels.map(ch => (
            <div key={ch.channel} className="flex justify-between text-xs">
              <span className="text-gray-300">{ch.channel}</span>
              <span className="text-green-400">{ch.trafficType}</span>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-xs text-gray-500">All channels off</div>
      )}

      <div className="text-xs text-gray-500 mt-2 text-center">Tap to close</div>
    </div>
  );
});

export const TimelinePanel = memo(function TimelinePanel({
  duration,
  elapsed,
  events,
  isRunning,
  onEditPlan,
  profiles = [],
  currentProfileId,
  onSelectProfile,
  onSelectPreset,
  onCreateProfile,
  onOpenTestSuites,
  // SOW-032: Action button props
  testState,
  canStartTest,
  onStartTest,
  onStopTest,
  onNewTest,
  onViewResults,
  actionButtonLabel = 'RUN PLAN',
  resultsButtonLabel = 'VIEW RESULTS',
  // SOW-041: Deferred analysis
  analysisProgress,
  // SOW-042: Storage and buffering
  agentStorageGB,
  bufferingProgress,
  planAnalysisTimeSeconds,
  // System reset props
  onSystemReset,
  isResetting = false,
  resetResult = null,
}: TimelinePanelProps) {
  // Track selected preset (clears when a saved profile is selected)
  const [selectedPreset, setSelectedPreset] = useState<TestPreset | null>(null);

  // Track selected event for info popup
  const [selectedEventIndex, setSelectedEventIndex] = useState<number | null>(null);

  // SOW-069: Calculate currentSegmentStart from elapsed time
  // This is the start time of the currently active segment (for status determination)
  const currentSegmentStart = useMemo(() => {
    if (events.length === 0) return 0;
    // Find the latest event that has started (time <= elapsed)
    const startedEvents = events.filter(e => e.time <= elapsed);
    if (startedEvents.length === 0) return events[0]?.time ?? 0;
    return startedEvents[startedEvents.length - 1].time;
  }, [events, elapsed]);

  // Handle preset selection - update local state and call parent
  const handleSelectPreset = useCallback((preset: TestPreset) => {
    setSelectedPreset(preset);
    onSelectPreset?.(preset);
  }, [onSelectPreset]);

  // Handle profile selection - clear preset and call parent
  const handleSelectProfile = useCallback((id: string) => {
    setSelectedPreset(null);
    onSelectProfile?.(id);
  }, [onSelectProfile]);

  // Calculate playhead position (0-100%)
  const playheadPosition = duration > 0 ? (elapsed / duration) * 100 : 0;

  // Calculate event marker positions
  const eventPositions = events.map(event => ({
    ...event,
    position: duration > 0 ? (event.time / duration) * 100 : 0,
  }));

  // SOW-104 REQ-2.1: Calculate stretch factor for many events
  // If minimum spacing between adjacent events < 24px at 100% width, stretch canvas
  const containerRef = useRef<HTMLDivElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const [containerWidth, setContainerWidth] = useState(800); // Default width

  // Measure container width on mount and resize
  useEffect(() => {
    const updateWidth = () => {
      if (containerRef.current) {
        setContainerWidth(containerRef.current.clientWidth);
      }
    };
    updateWidth();
    window.addEventListener('resize', updateWidth);
    return () => window.removeEventListener('resize', updateWidth);
  }, []);

  // Calculate stretch factor based on minimum event spacing
  const stretchFactor = useMemo(() => {
    if (events.length < 2) return 1;

    const sortedEvents = [...events].sort((a, b) => a.time - b.time);
    let minSpacingPx = Infinity;

    for (let i = 1; i < sortedEvents.length; i++) {
      const timeDelta = sortedEvents[i].time - sortedEvents[i - 1].time;
      const percentDelta = (timeDelta / duration) * 100;
      const pxSpacing = (percentDelta / 100) * containerWidth;
      minSpacingPx = Math.min(minSpacingPx, pxSpacing);
    }

    // If minimum spacing < 24px, stretch to achieve 24px spacing
    const MIN_SPACING_PX = 24;
    if (minSpacingPx < MIN_SPACING_PX) {
      return MIN_SPACING_PX / minSpacingPx;
    }
    return 1;
  }, [events, duration, containerWidth]);

  const canvasWidth = containerWidth * stretchFactor;
  const needsScroll = stretchFactor > 1;

  // SOW-104 REQ-2.3: Auto-scroll to active event during test execution
  const lastAutoScrollTime = useRef<number>(0);
  const userScrolledRef = useRef(false);

  // Detect user scroll to temporarily disable auto-scroll
  useEffect(() => {
    const scrollContainer = scrollContainerRef.current;
    if (!scrollContainer) return;

    const handleScroll = () => {
      userScrolledRef.current = true;
      // Re-enable auto-scroll after 3 seconds of no user interaction
      setTimeout(() => {
        userScrolledRef.current = false;
      }, 3000);
    };

    scrollContainer.addEventListener('scroll', handleScroll);
    return () => scrollContainer.removeEventListener('scroll', handleScroll);
  }, []);

  // Auto-scroll to current playhead position during test
  useEffect(() => {
    if (!needsScroll || !isRunning || userScrolledRef.current) return;

    const scrollContainer = scrollContainerRef.current;
    if (!scrollContainer) return;

    // Only auto-scroll every second max to avoid jittering
    const now = Date.now();
    if (now - lastAutoScrollTime.current < 1000) return;
    lastAutoScrollTime.current = now;

    // Calculate scroll position to center playhead
    const playheadPx = (playheadPosition / 100) * canvasWidth;
    const viewportWidth = scrollContainer.clientWidth;
    const targetScroll = playheadPx - viewportWidth / 2;

    scrollContainer.scrollTo({
      left: Math.max(0, targetScroll),
      behavior: 'smooth',
    });
  }, [needsScroll, isRunning, playheadPosition, canvasWidth]);

  // SOW-032: Determine button states
  const isIdle = testState === 'idle';
  const isTestRunning = testState === 'running';
  // SOW-055: Include cooldown state as "running" for UI purposes (show STOP button)
  const isCooldown = testState === 'cooldown';
  const isTestActive = isTestRunning || isCooldown;
  const isPaused = testState === 'paused';
  const isCompleted = testState === 'completed';

  return (
    <div
      ref={containerRef}
      className="bg-card border border-card-border rounded-lg px-3 py-2 h-full flex flex-col relative z-10"
      data-testid="timeline-panel"
    >
      {/* SOW-104 REQ-2.2: Scrollable container for timeline with many events */}
      <div
        ref={scrollContainerRef}
        className="relative h-[28px] flex-shrink-0 mx-4 overflow-x-auto overflow-y-hidden"
        style={{ touchAction: 'pan-x' }}
        data-testid="timeline-scroll-container"
      >
        {/* Inner canvas that stretches when many events */}
        <div
          className="relative h-full"
          style={{ width: needsScroll ? `${canvasWidth}px` : '100%' }}
        >
          {/* Background track */}
          <div className="absolute top-1/2 left-0 right-0 h-1 bg-gray-700 rounded -translate-y-1/2" />

        {/* SOW-069: Empty events placeholder */}
        {events.length === 0 && (
          <div
            className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 text-gray-500 text-sm"
            data-testid="timeline-empty"
          >
            No events
          </div>
        )}

        {/* Progress fill */}
        <div
          className="absolute top-1/2 left-0 h-1 bg-blue-500 rounded -translate-y-1/2 transition-all duration-1000"
          style={{ width: `${playheadPosition}%` }}
        />

        {/* Start flag (left) - clickable if there's an event at start */}
        {(() => {
          const startEventIdx = eventPositions.findIndex(e => e.position <= 1);
          const hasStartEvent = startEventIdx >= 0;
          const isStartSelected = hasStartEvent && selectedEventIndex === startEventIdx;

          return (
            <div
              className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2"
              style={{ left: '0%' }}
              data-testid="timeline-start-flag"
            >
              {hasStartEvent ? (
                <>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedEventIndex(isStartSelected ? null : startEventIdx);
                    }}
                    className={`w-8 h-8 -m-2.5 flex items-center justify-center
                      rounded-full transition-all focus-ring
                      ${isStartSelected ? 'bg-white/20' : 'hover:bg-white/10'}
                    `}
                    aria-label={`View start event: ${eventPositions[startEventIdx].name}`}
                    title={eventPositions[startEventIdx].name}
                  >
                    <span className={`text-lg ${isStartSelected ? 'scale-125' : ''} transition-transform`}>🏁</span>
                  </button>
                  {isStartSelected && (
                    <EventInfoPopup
                      event={eventPositions[startEventIdx]}
                      position={{ left: 0 }}
                      onClose={() => setSelectedEventIndex(null)}
                    />
                  )}
                </>
              ) : (
                <span className="text-lg text-green-500" title="Start">🏁</span>
              )}
            </div>
          );
        })()}

        {/* Finish flag (right) - clickable if there's an event at end */}
        {(() => {
          const endEventIdx = eventPositions.findIndex(e => e.position >= 99);
          const hasEndEvent = endEventIdx >= 0;
          const isEndSelected = hasEndEvent && selectedEventIndex === endEventIdx;

          return (
            <div
              className="absolute top-1/2 -translate-y-1/2 translate-x-[-50%]"
              style={{ left: '100%' }}
              data-testid="timeline-finish-flag"
            >
              {hasEndEvent ? (
                <>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedEventIndex(isEndSelected ? null : endEventIdx);
                    }}
                    className={`w-8 h-8 -m-2.5 flex items-center justify-center
                      rounded-full transition-all focus-ring
                      ${isEndSelected ? 'bg-white/20' : 'hover:bg-white/10'}
                    `}
                    aria-label={`View end event: ${eventPositions[endEventIdx].name}`}
                    title={eventPositions[endEventIdx].name}
                  >
                    <span className={`text-lg ${isEndSelected ? 'scale-125' : ''} transition-transform`}>🏆</span>
                  </button>
                  {isEndSelected && (
                    <EventInfoPopup
                      event={eventPositions[endEventIdx]}
                      position={{ left: 100 }}
                      onClose={() => setSelectedEventIndex(null)}
                    />
                  )}
                </>
              ) : (
                <span className="text-lg" title="Finish">🏆</span>
              )}
            </div>
          );
        })()}

        {/* Event markers - clickable, color-coded by load level or status (skip events at start/end as they use flags) */}
        {/* SOW-069: During test execution, use status colors (completed=green, active=blue, pending=gray) */}
        {eventPositions.map((event, idx) => {
          // Skip events that are at start (<=1%) or end (>=99%) - they're shown as flags
          if (event.position <= 1 || event.position >= 99) return null;

          const isSelected = selectedEventIndex === idx;

          // SOW-069: Use status colors during test, load-level colors otherwise
          const status = isRunning ? getEventStatus(event.time, currentSegmentStart) : null;
          const isActive = status === 'active';

          // Get colors - status colors during test, load colors in config mode
          const loadColors = getEventColor(event);
          const statusColors = status ? EVENT_STATUS_COLORS[status] : null;

          return (
            <div
              key={`${event.name}-${event.time}`}
              className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2"
              style={{ left: `${event.position}%` }}
              data-testid={`timeline-event-${idx}`}
            >
              {/* Clickable marker with larger touch target */}
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  setSelectedEventIndex(isSelected ? null : idx);
                }}
                className={`w-8 h-8 -m-2.5 flex items-center justify-center
                  rounded-full transition-all focus-ring
                  ${isSelected ? 'bg-white/20' : 'hover:bg-white/10'}
                `}
                aria-label={`View event: ${event.name}`}
              >
                {/* SOW-069: Use inline styles for status colors, Tailwind for load colors */}
                {statusColors ? (
                  <div
                    className={`w-4 h-4 rounded-full border-2 transition-all ${
                      isSelected ? 'scale-125' : ''
                    } ${isActive ? 'animate-pulse-active' : ''}`}
                    style={{
                      backgroundColor: statusColors.bg,
                      borderColor: statusColors.border,
                    }}
                  />
                ) : (
                  <div
                    className={`w-4 h-4 rounded-full border-2 transition-all ${
                      isSelected
                        ? `${loadColors.bg} ${loadColors.border} scale-125`
                        : `${loadColors.bg} ${loadColors.border}`
                    }`}
                  />
                )}
              </button>

              {/* Event info popup */}
              {isSelected && (
                <EventInfoPopup
                  event={event}
                  position={{ left: event.position }}
                  onClose={() => setSelectedEventIndex(null)}
                />
              )}
            </div>
          );
        })}

        {/* SOW-041: Analysis markers at SEGMENT END positions (between events) */}
        {eventPositions.map((event, idx) => {
          // Check if this event's segment requires deferred analysis
          if (!eventRequiresDeferredAnalysis(event)) return null;

          // Calculate segment end position (next event's position, or 100% if last event)
          const nextEventPosition = eventPositions[idx + 1]?.position ?? 100;
          // Position the marker slightly before the next event
          const analysisPosition = nextEventPosition <= 1 ? 1 : (nextEventPosition >= 99 ? 99 : nextEventPosition);

          return (
            <div
              key={`analysis-${event.name}-${event.time}`}
              className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2"
              style={{ left: `${analysisPosition}%` }}
              data-testid={`analysis-marker-${idx}`}
            >
              <span
                className="text-sm animate-pulse"
                title={`Video analysis required after "${event.name}" segment completes`}
              >
                🔍
              </span>
            </div>
          );
        })}

        {/* Playhead */}
        <div
          className="absolute top-0 -translate-x-1/2 flex flex-col items-center pointer-events-none"
          style={{ left: `${playheadPosition}%` }}
          data-testid="timeline-playhead"
        >
          <div className="w-0 h-0 border-l-[4px] border-r-[4px] border-t-[5px] border-l-transparent border-r-transparent border-t-blue-500" />
          <div className="w-0.5 h-[22px] bg-blue-500" />
        </div>
        </div>{/* End inner canvas */}
      </div>{/* End scroll container */}

      {/* SOW-104: Scroll indicator when timeline is scrollable */}
      {needsScroll && (
        <div className="flex justify-center mt-1">
          <span className="text-xs text-gray-500">← Scroll to see all {events.length} events →</span>
        </div>
      )}

      {/* SOW-032: Controls Row SECOND - Dropdown | Edit | Presets | Spacer | Time | Action Buttons */}
      <div className="flex items-center gap-2 mt-2 flex-shrink-0">
        {/* Profile Dropdown */}
        <ProfileDropdown
          profiles={profiles}
          currentProfileId={currentProfileId}
          selectedPresetName={selectedPreset?.name || null}
          onSelectProfile={handleSelectProfile}
          onSelectPreset={handleSelectPreset}
          onCreateProfile={onCreateProfile}
          disabled={isTestActive}
        />

        {/* Edit Plan Icon Button - 64px height */}
        <button
          type="button"
          onClick={onEditPlan}
          disabled={isTestActive}
          className={`w-[64px] h-[64px] rounded-lg text-2xl transition-all focus-ring
            flex items-center justify-center
            ${isRunning
              ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
              : 'bg-gray-700 hover:bg-gray-600 text-white'
            }
          `}
          aria-label="Edit test plan"
          data-testid="edit-plan-icon-button"
        >
          ✏️
        </button>

        {/* SOW-107 REQ-15: Test Suites Button */}
        {onOpenTestSuites && (
          <button
            type="button"
            onClick={onOpenTestSuites}
            disabled={isTestActive}
            className={`h-[64px] px-3 rounded-lg text-base font-medium transition-all focus-ring
              flex items-center justify-center gap-2
              ${isTestActive
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : 'bg-gray-700 hover:bg-gray-600 text-white'
              }
            `}
            aria-label="Open test suites"
            data-testid="test-suites-button"
          >
            <span>📋</span>
            <span>Suites</span>
          </button>
        )}

        {/* Wide Preset Buttons */}
        <WidePresetButtons
          onSelectPreset={handleSelectPreset}
          selectedPresetId={selectedPreset?.id || null}
          disabled={isTestActive}
        />

        {/* Spacer */}
        <div className="flex-1" />

        {/* Reset Button - moved from DiagramPanel */}
        {/* SOW-055: Hide during both running AND cooldown states */}
        {onSystemReset && !isTestActive && (
          <button
            type="button"
            onClick={onSystemReset}
            disabled={isResetting}
            className={`h-[64px] px-4 rounded-lg font-medium text-base transition-all focus-ring
              flex items-center gap-2
              ${isResetting
                ? 'bg-yellow-600/50 text-yellow-200 cursor-wait'
                : resetResult === 'success'
                  ? 'bg-green-600/50 text-green-200'
                  : resetResult === 'error'
                    ? 'bg-red-600/50 text-red-200'
                    : 'bg-gray-700 hover:bg-gray-600 text-white'
              }
            `}
            aria-label="Reset system"
            data-testid="reset-button"
          >
            {isResetting ? (
              <>
                <span className="animate-spin">⏳</span>
                <span>Resetting...</span>
              </>
            ) : resetResult === 'success' ? (
              <>
                <span>✓</span>
                <span>Ready</span>
              </>
            ) : resetResult === 'error' ? (
              <>
                <span>✗</span>
                <span>Failed</span>
              </>
            ) : (
              <>
                <span>🔄</span>
                <span>Reset</span>
              </>
            )}
          </button>
        )}

        {/* Time Display - SOW-041/042: Shows state-based content */}
        {(() => {
          // SOW-042: Determine what to show in time display area
          const isBuffering = bufferingProgress && bufferingProgress.currentMB < bufferingProgress.totalMB;
          const hasAnalysisTime = (planAnalysisTimeSeconds ?? 0) > 0;

          if (analysisProgress?.isAnalyzing) {
            // Analyzing state (SOW-041)
            return (
              <span className="text-sm whitespace-nowrap mr-2 text-blue-400" data-testid="time-display-analyzing">
                🔍 Analyzing: {analysisProgress.percent}% ({analysisProgress.framesProcessed}/{analysisProgress.framesTotal})
              </span>
            );
          } else if (isBuffering) {
            // Buffering state (SOW-042)
            return (
              <span className="text-sm whitespace-nowrap mr-2 text-yellow-400" data-testid="time-display-buffering">
                📼 {bufferingProgress!.currentMB}/{bufferingProgress!.totalMB} MB
              </span>
            );
          } else if (!isRunning && hasAnalysisTime && agentStorageGB !== undefined) {
            // Idle with deferred analysis info (SOW-042)
            return (
              <span className="text-sm whitespace-nowrap mr-2 text-gray-400" data-testid="time-display-deferred-info">
                💾 {agentStorageGB.toFixed(1)}GB | ⏱️ +{formatTime(planAnalysisTimeSeconds!)}
              </span>
            );
          } else if (testState === 'completed') {
            // Complete state (SOW-042)
            return (
              <span className="text-sm whitespace-nowrap mr-2 text-green-400" data-testid="time-display-complete">
                ✅ {formatTime(duration)}/{formatTime(duration)}
              </span>
            );
          } else {
            // Default: elapsed/duration
            // SOW-055: Include cooldown as "running" for display purposes
            return (
              <span className={`text-sm whitespace-nowrap mr-2 ${isTestActive ? 'text-blue-400' : 'text-gray-400'}`} data-testid="time-display-default">
                {isTestActive ? '▶' : '⏸'} {formatTime(elapsed)}/{formatTime(duration)}
              </span>
            );
          }
        })()}

        {/* SOW-032: Action Buttons - integrated from footer */}
        {isIdle && (
          <button
            type="button"
            onClick={onStartTest}
            disabled={!canStartTest}
            className={`h-[64px] px-6 rounded-xl font-bold text-lg transition-all focus-ring btn-press
              ${!canStartTest
                ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                : 'bg-green-600 hover:bg-green-700 text-white'
              }
            `}
            aria-label={actionButtonLabel}
            data-testid="start-button"
          >
            {actionButtonLabel}
          </button>
        )}

        {/* SOW-055: Show STOP button during running OR cooldown state */}
        {isTestActive && (
          <button
            type="button"
            onClick={onStopTest}
            className="h-[64px] px-6 rounded-xl font-bold text-lg
              bg-red-600 hover:bg-red-700 text-white
              transition-all focus-ring btn-press"
            aria-label="Stop test"
            data-testid="stop-button"
          >
            STOP
          </button>
        )}

        {isPaused && (
          <>
            <button
              type="button"
              onClick={onStartTest}
              className="h-[64px] px-4 rounded-xl font-bold text-lg
                bg-green-600 hover:bg-green-700 text-white
                transition-all focus-ring btn-press"
              aria-label="Resume test"
              data-testid="resume-button"
            >
              RESUME
            </button>
            <button
              type="button"
              onClick={onStopTest}
              className="h-[64px] px-4 rounded-xl font-bold text-lg
                bg-red-600 hover:bg-red-700 text-white
                transition-all focus-ring btn-press"
              aria-label="Stop test"
              data-testid="stop-button"
            >
              STOP
            </button>
          </>
        )}

        {isCompleted && (
          <>
            <button
              type="button"
              onClick={onNewTest}
              className="h-[64px] px-4 rounded-xl font-bold text-lg
                bg-gray-700 hover:bg-gray-600 text-white
                transition-all focus-ring btn-press"
              aria-label="Start new test"
              data-testid="new-test-button"
            >
              NEW TEST
            </button>
            <button
              type="button"
              onClick={onViewResults}
              className="h-[64px] px-4 rounded-xl font-bold text-lg
                bg-blue-600 hover:bg-blue-700 text-white
                transition-all focus-ring btn-press"
              aria-label={resultsButtonLabel}
              data-testid="view-results-button"
            >
              {resultsButtonLabel}
            </button>
          </>
        )}
      </div>
    </div>
  );
});

// Default export for backwards compatibility
export { TimelinePanel as default };
