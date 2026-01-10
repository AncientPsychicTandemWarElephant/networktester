// SOW-028: Test Profile Panel with timeline, profile selection, and presets
// Updated: 45° event labels, 300px fixed dropdown, thicker scrollbar, 64px buttons

import { memo, useRef, useEffect, useState, useCallback } from 'react';
import type { TimelineEvent } from './types';
import type { TrafficProfile } from '../../types/profiles';
import { TEST_PRESETS, type TestPreset } from '../TestPage/PresetButtons';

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

      {/* Dropdown Menu (drops DOWN) - fixed 300px width */}
      {isOpen && !disabled && (
        <div
          className="absolute top-[68px] left-0 w-[300px] bg-gray-800 border border-gray-600 rounded-lg shadow-2xl overflow-hidden z-50"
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
}: TimelinePanelProps) {
  // Track selected preset (clears when a saved profile is selected)
  const [selectedPreset, setSelectedPreset] = useState<TestPreset | null>(null);

  // Track selected event for info popup
  const [selectedEventIndex, setSelectedEventIndex] = useState<number | null>(null);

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

  return (
    <div
      className="bg-card border border-card-border rounded-lg px-3 py-2 h-full flex flex-col relative z-10"
      data-testid="timeline-panel"
    >
      {/* Header: TEST PROFILE | Dropdown | Edit Icon | Wide Presets | Spacer | Time */}
      <div className="flex items-center justify-between mb-2 flex-shrink-0 gap-2">
        <h3 className="font-bold text-sm whitespace-nowrap">TEST PROFILE</h3>

        {/* Profile Dropdown */}
        <ProfileDropdown
          profiles={profiles}
          currentProfileId={currentProfileId}
          selectedPresetName={selectedPreset?.name || null}
          onSelectProfile={handleSelectProfile}
          onSelectPreset={handleSelectPreset}
          onCreateProfile={onCreateProfile}
          disabled={isRunning}
        />

        {/* Edit Plan Icon Button - 64px height */}
        <button
          type="button"
          onClick={onEditPlan}
          disabled={isRunning}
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

        {/* Wide Preset Buttons */}
        <WidePresetButtons
          onSelectPreset={handleSelectPreset}
          selectedPresetId={selectedPreset?.id || null}
          disabled={isRunning}
        />

        {/* Spacer */}
        <div className="flex-1" />

        {/* Time Display */}
        <span className={`text-sm whitespace-nowrap ${isRunning ? 'text-blue-400' : 'text-gray-400'}`}>
          {isRunning ? '▶' : '⏸'} {formatTime(elapsed)}/{formatTime(duration)}
        </span>
      </div>

      {/* Timeline Bar - with horizontal padding to prevent marker overflow */}
      <div className="relative h-[28px] flex-shrink-0 mx-4">
        {/* Background track */}
        <div className="absolute top-1/2 left-0 right-0 h-1 bg-gray-700 rounded -translate-y-1/2" />

        {/* Progress fill */}
        <div
          className="absolute top-1/2 left-0 h-1 bg-blue-500 rounded -translate-y-1/2 transition-all duration-1000"
          style={{ width: `${playheadPosition}%` }}
        />

        {/* Event markers - clickable */}
        {eventPositions.map((event, idx) => {
          const isSelected = selectedEventIndex === idx;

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
                  ${isSelected ? 'bg-blue-500/30' : 'hover:bg-white/10'}
                `}
                aria-label={`View event: ${event.name}`}
              >
                <div
                  className={`w-4 h-4 rounded-full border-2 transition-all ${
                    isSelected
                      ? 'bg-blue-400 border-blue-300 scale-125'
                      : elapsed >= event.time
                        ? 'bg-blue-500 border-blue-400'
                        : 'bg-gray-700 border-gray-500'
                  }`}
                />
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

        {/* Playhead */}
        <div
          className="absolute top-0 -translate-x-1/2 flex flex-col items-center pointer-events-none"
          style={{ left: `${playheadPosition}%` }}
          data-testid="timeline-playhead"
        >
          <div className="w-0 h-0 border-l-[4px] border-r-[4px] border-t-[5px] border-l-transparent border-r-transparent border-t-blue-500" />
          <div className="w-0.5 h-[22px] bg-blue-500" />
        </div>
      </div>

      {/* Event Labels - 45° angled text, same margin as timeline bar */}
      <div className="relative h-[40px] text-xs text-gray-400 flex-shrink-0 overflow-visible mx-4">
        {eventPositions.map((event) => (
          <div
            key={`label-${event.name}-${event.time}`}
            className="absolute origin-top-left truncate max-w-[80px]"
            style={{
              left: `${event.position}%`,
              transform: 'rotate(45deg) translateX(-4px)',
            }}
          >
            {event.name}
          </div>
        ))}
      </div>
    </div>
  );
});

// Default export for backwards compatibility
export { TimelinePanel as default };
