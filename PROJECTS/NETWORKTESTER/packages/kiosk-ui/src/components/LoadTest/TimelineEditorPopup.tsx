// SOW-018: Timeline Editor Popup - Redesigned for touch screen
// - Touch-friendly time stepper with large +/- buttons
// - Per-channel individual traffic config with smart presets
// - Scrollable event list
// - Profile name and production toggle integrated
// - On-screen keyboard for touchscreen input

import { useState, useEffect, useCallback, useRef } from 'react';
import type { TimelineEvent, ChannelConfig, TrafficType } from './types';
import { CHANNELS, createDefaultChannelConfigs, getTrafficTypeShortLabel, TRAFFIC_TYPE_OPTIONS } from './types';

// On-screen keyboard component for touchscreen
interface TouchKeyboardProps {
  value: string;
  onChange: (value: string) => void;
  onClose: () => void;
  placeholder?: string;
}

function TouchKeyboard({ value, onChange, onClose, placeholder }: TouchKeyboardProps) {
  const [localValue, setLocalValue] = useState(value);

  const handleKey = useCallback((key: string) => {
    if (key === 'BACK') {
      setLocalValue(prev => prev.slice(0, -1));
    } else if (key === 'SPACE') {
      setLocalValue(prev => prev + ' ');
    } else if (key === 'CLEAR') {
      setLocalValue('');
    } else {
      setLocalValue(prev => prev + key);
    }
  }, []);

  const handleDone = useCallback(() => {
    onChange(localValue);
    onClose();
  }, [localValue, onChange, onClose]);

  const keys = [
    ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
    ['Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
    ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L'],
    ['Z', 'X', 'C', 'V', 'B', 'N', 'M', 'BACK'],
    ['SPACE', 'CLEAR'],
  ];

  return (
    <div
      className="fixed inset-0 bg-black/90 flex flex-col items-center justify-end z-[60] pb-6"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      {/* Input display - 100% bigger */}
      <div className="w-[95vw] max-w-[900px] mb-4">
        <div className="bg-gray-800 border border-gray-600 rounded-xl p-6 min-h-[100px] flex items-center">
          <span className={`text-4xl ${localValue ? 'text-white' : 'text-gray-500'}`}>
            {localValue || placeholder || 'Type here...'}
          </span>
          <span className="ml-1 w-1 h-12 bg-blue-500 animate-pulse" />
        </div>
      </div>

      {/* Keyboard - 100% bigger */}
      <div className="w-[95vw] max-w-[900px] bg-gray-800 rounded-xl p-3 space-y-3">
        {keys.map((row, rowIdx) => (
          <div key={rowIdx} className="flex justify-center gap-2">
            {row.map((key) => {
              const isWide = key === 'SPACE' || key === 'BACK' || key === 'CLEAR';
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => handleKey(key)}
                  className={`h-[80px] rounded-xl font-bold text-2xl transition-all
                    bg-gray-700 hover:bg-gray-600 active:bg-gray-500 text-white
                    ${isWide ? 'px-8 min-w-[160px]' : 'w-[80px]'}
                    ${key === 'SPACE' ? 'flex-1 max-w-[400px]' : ''}
                  `}
                >
                  {key === 'BACK' ? '⌫' : key === 'SPACE' ? '␣' : key === 'CLEAR' ? 'CLR' : key}
                </button>
              );
            })}
          </div>
        ))}

        {/* Done button */}
        <div className="flex justify-center pt-3">
          <button
            type="button"
            onClick={handleDone}
            className="w-full h-[80px] bg-green-600 hover:bg-green-700 rounded-xl font-bold text-3xl text-white"
          >
            DONE
          </button>
        </div>
      </div>
    </div>
  );
}

// Preset duration options (seconds)
const DURATION_PRESETS = [
  { value: 60, label: '1m' },
  { value: 120, label: '2m' },
  { value: 300, label: '5m' },
  { value: 600, label: '10m' },
  { value: 1800, label: '30m' },
];

// Smart traffic presets for quick selection
const TRAFFIC_PRESETS = [
  { value: 'off' as TrafficType, label: 'OFF', color: 'gray' },
  { value: 'bulk-tcp' as TrafficType, label: 'TCP MAX', color: 'green' },
  { value: 'bulk-udp' as TrafficType, label: 'UDP MAX', color: 'blue' },
  { value: 'video-4k30' as TrafficType, label: '4K Video', color: 'purple' },
  { value: 'video-1080p60' as TrafficType, label: '1080p', color: 'purple' },
  { value: 'lidar-vlp32' as TrafficType, label: 'Lidar', color: 'orange' },
  { value: 'rs485-standard' as TrafficType, label: 'RS485', color: 'yellow' },
];

export interface TimelineEditorPopupProps {
  isOpen: boolean;
  duration: number;
  events: TimelineEvent[];
  // Profile management - now integrated into this popup
  profileName?: string;
  isProductionProfile?: boolean;
  onUpdateProfileName?: (name: string) => void;
  onSetProductionProfile?: (isProduction: boolean) => void;
  // SOW-028: Profile actions
  onUseAsTemplate?: () => void;
  onDeleteProfile?: () => void;
  // Event management
  onUpdateDuration: (duration: number) => void;
  onAddEvent: (event: TimelineEvent) => void;
  onUpdateEvent: (index: number, event: TimelineEvent) => void;
  onDeleteEvent: (index: number) => void;
  onClose: () => void;
}

// Format seconds as M:SS
function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

export function TimelineEditorPopup({
  isOpen,
  duration,
  events,
  profileName = '',
  isProductionProfile = false,
  onUpdateProfileName,
  onSetProductionProfile,
  onUseAsTemplate,
  onDeleteProfile,
  onUpdateDuration,
  onAddEvent,
  onUpdateEvent,
  onDeleteEvent,
  onClose,
}: TimelineEditorPopupProps) {
  // Event form state (used for both new and editing)
  // editingEventIndex tracks which event we're editing (-1 = adding new)
  const [newEventTimeSeconds, setNewEventTimeSeconds] = useState(0);
  const [newEventName, setNewEventName] = useState('');
  const [newEventConfigs, setNewEventConfigs] = useState<ChannelConfig[]>(createDefaultChannelConfigs());

  // Currently selected channel for individual editing
  const [selectedChannel, setSelectedChannel] = useState<string | null>(null);

  // Local profile name for editing
  const [localProfileName, setLocalProfileName] = useState(profileName);

  // SOW-028: Delete confirmation state
  const [isDeleteConfirmOpen, setIsDeleteConfirmOpen] = useState(false);

  // On-screen keyboard state
  const [keyboardTarget, setKeyboardTarget] = useState<'profile' | 'event' | null>(null);

  // Editing state: -1 = adding new event, >= 0 = editing existing event at that index
  const [editingEventIndex, setEditingEventIndex] = useState<number>(-1);

  // Store the original duration when popup opens to avoid circular dependency
  // when extending duration as events are added
  const originalDurationRef = useRef(duration);
  const originalIncrementRef = useRef(Math.floor(duration / 4));

  // Generate next event name based on existing events
  const getNextEventName = useCallback(() => {
    // Find the highest "Event N" number
    let maxNum = 0;
    events.forEach(e => {
      const match = e.name.match(/^Event\s+(\d+)$/i);
      if (match) {
        const num = parseInt(match[1], 10);
        if (num > maxNum) maxNum = num;
      }
    });
    return `Event ${maxNum + 1}`;
  }, [events]);

  // Calculate next event time (last event time + 1/4 of ORIGINAL duration, or 0 if no events)
  // Uses original increment to avoid circular dependency when duration extends
  const getNextEventTime = useCallback(() => {
    if (events.length === 0) return 0;
    const sortedEvents = [...events].sort((a, b) => a.time - b.time);
    const lastEventTime = sortedEvents[sortedEvents.length - 1].time;
    const increment = originalIncrementRef.current;
    return lastEventTime + increment; // Don't cap - let it extend duration if needed
  }, [events]);

  // Reset form when popup opens
  useEffect(() => {
    if (isOpen) {
      // Store the original duration and increment when popup opens
      originalDurationRef.current = duration;
      originalIncrementRef.current = Math.floor(duration / 4);

      setNewEventTimeSeconds(getNextEventTime());
      setNewEventName(getNextEventName());
      setNewEventConfigs(createDefaultChannelConfigs());
      setSelectedChannel(null);
      setLocalProfileName(profileName);
      setIsDeleteConfirmOpen(false);
      setKeyboardTarget(null);
      setEditingEventIndex(-1); // Reset to "add new" mode
    }
  }, [isOpen, profileName, duration, getNextEventName, getNextEventTime]);

  // Start editing an existing event
  const handleStartEditEvent = useCallback((eventIndex: number) => {
    const event = events[eventIndex];
    if (!event) return;

    setEditingEventIndex(eventIndex);
    setNewEventTimeSeconds(event.time);
    setNewEventName(event.name);
    setNewEventConfigs([...event.channelConfigs]);
    setSelectedChannel(null);
  }, [events]);

  // Cancel editing and return to add mode
  const handleCancelEdit = useCallback(() => {
    setEditingEventIndex(-1);
    setNewEventTimeSeconds(getNextEventTime());
    setNewEventName(getNextEventName());
    setNewEventConfigs(createDefaultChannelConfigs());
    setSelectedChannel(null);
  }, [getNextEventTime, getNextEventName]);

  // Handle escape key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [isOpen, onClose]);

  // Time stepper handlers - increment/decrement by 10 seconds
  // Allow going beyond current duration - duration will be extended when event is inserted
  const incrementTime = useCallback((amount: number) => {
    setNewEventTimeSeconds(prev => Math.max(0, prev + amount));
  }, []);

  // Duration stepper handlers - increment/decrement by 1 minute
  const incrementDuration = useCallback((amount: number) => {
    const newDuration = Math.max(60, duration + amount);
    onUpdateDuration(newDuration);
  }, [duration, onUpdateDuration]);

  // Update individual channel traffic type
  const setChannelTraffic = useCallback((channel: string, trafficType: TrafficType) => {
    setNewEventConfigs(prev => prev.map(config =>
      config.channel === channel ? { ...config, trafficType } : config
    ));
  }, []);

  // Insert new event or update existing event
  const handleInsertOrUpdateEvent = useCallback(() => {
    if (!newEventName.trim()) return;

    // Use the original increment (1/4 of original duration) for consistency
    const increment = originalIncrementRef.current;

    // If the event time exceeds current duration, extend the duration first
    if (newEventTimeSeconds > duration) {
      onUpdateDuration(newEventTimeSeconds);
    }

    const event: TimelineEvent = {
      time: newEventTimeSeconds,
      name: newEventName.trim(),
      channelConfigs: [...newEventConfigs],
    };

    if (editingEventIndex >= 0) {
      // Update existing event
      onUpdateEvent(editingEventIndex, event);
      // Return to add mode after update
      setEditingEventIndex(-1);
    } else {
      // Add new event
      onAddEvent(event);
    }

    // Reset form with next auto-incremented name and time
    // Always add the same fixed increment (not based on current duration)
    const nextTime = newEventTimeSeconds + increment;
    setNewEventTimeSeconds(nextTime);

    // Calculate next name based on events
    const currentNum = newEventName.match(/^Event\s+(\d+)$/i);
    const nextNum = currentNum ? parseInt(currentNum[1], 10) + 1 : events.length + 2;
    setNewEventName(`Event ${nextNum}`);
    setNewEventConfigs(createDefaultChannelConfigs());
    setSelectedChannel(null);
  }, [newEventTimeSeconds, newEventName, newEventConfigs, onAddEvent, onUpdateEvent, editingEventIndex, events.length, duration, onUpdateDuration]);

  // Sort events by time for display
  const sortedEvents = [...events].sort((a, b) => a.time - b.time);

  // Get current channel config
  const selectedChannelConfig = selectedChannel
    ? newEventConfigs.find(c => c.channel === selectedChannel)
    : null;

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 bg-black/80 flex items-center justify-center z-50"
      role="dialog"
      aria-modal="true"
      aria-labelledby="timeline-editor-title"
      data-testid="timeline-editor-popup"
    >
      <div className="bg-card border border-card-border rounded-xl p-4 w-[95vw] max-w-[900px] h-[85vh] flex flex-col">
        {/* Header with Profile Name */}
        <div className="flex items-center justify-between mb-3 pb-3 border-b border-gray-700">
          <div className="flex items-center gap-3">
            <h2 id="timeline-editor-title" className="text-lg font-bold">
              EDIT TEST PLAN
            </h2>
            {onUpdateProfileName && (
              <button
                type="button"
                onClick={() => setKeyboardTarget('profile')}
                className="w-[200px] h-[40px] px-3 bg-gray-800 border border-gray-600 rounded-lg
                  text-left text-white hover:border-gray-500 transition-colors"
                data-testid="profile-name-input"
              >
                {localProfileName || <span className="text-gray-500">Profile name...</span>}
              </button>
            )}
          </div>
          {onSetProductionProfile && (
            <button
              type="button"
              onClick={() => onSetProductionProfile(!isProductionProfile)}
              className={`px-4 h-[40px] rounded-lg font-bold text-sm transition-all focus-ring
                ${isProductionProfile
                  ? 'bg-green-600 text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                }
              `}
              data-testid="production-toggle"
            >
              {isProductionProfile ? '★ PRODUCTION' : 'Set as Production'}
            </button>
          )}
        </div>

        {/* Duration Row */}
        <div className="flex items-center gap-3 mb-3">
          <span className="text-sm text-gray-400 w-[70px]">Duration:</span>
          <div className="flex gap-1">
            {DURATION_PRESETS.map(preset => (
              <button
                key={preset.value}
                type="button"
                onClick={() => onUpdateDuration(preset.value)}
                className={`px-3 h-[44px] rounded-lg font-bold text-sm transition-all focus-ring
                  ${duration === preset.value
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                  }
                `}
                data-testid={`duration-preset-${preset.label}`}
              >
                {preset.label}
              </button>
            ))}
          </div>
          {/* Duration stepper for custom */}
          <div className="flex items-center gap-1 ml-2">
            <button
              type="button"
              onClick={() => incrementDuration(-60)}
              className="w-[44px] h-[44px] bg-gray-700 hover:bg-gray-600 rounded-lg font-bold text-xl focus-ring btn-press"
              aria-label="Decrease duration by 1 minute"
            >
              −
            </button>
            <div className="w-[70px] h-[44px] bg-gray-800 border border-gray-600 rounded-lg
              flex items-center justify-center font-mono text-lg">
              {Math.floor(duration / 60)}m
            </div>
            <button
              type="button"
              onClick={() => incrementDuration(60)}
              className="w-[44px] h-[44px] bg-gray-700 hover:bg-gray-600 rounded-lg font-bold text-xl focus-ring btn-press"
              aria-label="Increase duration by 1 minute"
            >
              +
            </button>
          </div>
        </div>

        {/* Events Table - Scrollable */}
        <div className="flex-1 min-h-0 overflow-hidden rounded-lg border border-gray-700 mb-3">
          <div className="h-full overflow-y-auto">
            <table className="w-full text-sm" role="table" aria-label="Stress test events">
              <thead className="bg-gray-800 sticky top-0">
                <tr>
                  <th className="w-[70px] px-2 py-2 text-left text-xs">TIME</th>
                  <th className="w-[120px] px-2 py-2 text-left text-xs">NAME</th>
                  {CHANNELS.slice(0, 4).map(ch => (
                    <th key={ch} className="px-2 py-2 text-center text-xs">{ch.replace('CH ', '')}</th>
                  ))}
                  <th className="w-[50px] px-2 py-2"></th>
                </tr>
              </thead>
              <tbody>
                {sortedEvents.map((event, idx) => {
                  const originalIndex = events.indexOf(event);
                  const isBeingEdited = editingEventIndex === originalIndex;
                  return (
                    <tr
                      key={`${event.name}-${event.time}-${idx}`}
                      className={`border-t border-gray-700 cursor-pointer transition-colors
                        ${isBeingEdited
                          ? 'bg-blue-600/30 border-blue-500'
                          : 'hover:bg-gray-800/50'
                        }
                      `}
                      onClick={() => handleStartEditEvent(originalIndex)}
                      data-testid={`event-row-${idx}`}
                    >
                      <td className="px-2 py-2 font-mono text-sm">{formatTime(event.time)}</td>
                      <td className="px-2 py-2 font-medium text-sm truncate max-w-[120px]">{event.name}</td>
                      {CHANNELS.slice(0, 4).map(ch => {
                        const config = event.channelConfigs.find(c => c.channel === ch);
                        const isActive = config?.trafficType && config.trafficType !== 'off';
                        return (
                          <td
                            key={ch}
                            className={`px-2 py-1 text-center text-xs ${isActive ? 'text-green-400' : 'text-gray-600'}`}
                          >
                            {isActive ? '●' : '○'}
                          </td>
                        );
                      })}
                      <td className="px-2 py-1">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation(); // Don't trigger row click
                            onDeleteEvent(originalIndex);
                            if (isBeingEdited) handleCancelEdit();
                          }}
                          className="w-[36px] h-[36px] flex items-center justify-center
                            text-red-400 hover:text-red-300 hover:bg-red-500/20 rounded
                            transition-colors focus-ring"
                          aria-label={`Delete event ${event.name}`}
                          data-testid={`delete-event-${idx}`}
                        >
                          ✕
                        </button>
                      </td>
                    </tr>
                  );
                })}
                {sortedEvents.length === 0 && (
                  <tr>
                    <td colSpan={8} className="px-3 py-6 text-center text-gray-500">
                      No events yet. Add one below.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Add/Edit Event Section */}
        <div
          className={`rounded-lg p-3 border ${
            editingEventIndex >= 0
              ? 'bg-blue-900/30 border-blue-600'
              : 'bg-gray-800/50 border-gray-700'
          }`}
          data-testid="add-event-section"
        >
          <div className="flex items-center justify-between mb-3">
            <span className={`text-sm font-bold ${editingEventIndex >= 0 ? 'text-blue-400' : 'text-gray-300'}`}>
              {editingEventIndex >= 0 ? '✏️ EDIT EVENT' : '+ ADD EVENT'}
            </span>
            {editingEventIndex >= 0 && (
              <button
                type="button"
                onClick={handleCancelEdit}
                className="px-3 h-[32px] bg-gray-700 hover:bg-gray-600 rounded text-sm font-medium focus-ring"
              >
                Cancel Edit
              </button>
            )}
          </div>

          {/* Time and Name Row */}
          <div className="flex gap-3 mb-3">
            {/* Time Stepper */}
            <div className="flex items-center gap-1">
              <span className="text-xs text-gray-400 w-[40px]">Time:</span>
              <button
                type="button"
                onClick={() => incrementTime(-10)}
                className="w-[50px] h-[50px] bg-gray-700 hover:bg-gray-600 rounded-lg font-bold text-2xl focus-ring btn-press"
                aria-label="Decrease time by 10 seconds"
              >
                −
              </button>
              <div className="w-[80px] h-[50px] bg-gray-900 border border-gray-600 rounded-lg
                flex items-center justify-center font-mono text-xl">
                {formatTime(newEventTimeSeconds)}
              </div>
              <button
                type="button"
                onClick={() => incrementTime(10)}
                className="w-[50px] h-[50px] bg-gray-700 hover:bg-gray-600 rounded-lg font-bold text-2xl focus-ring btn-press"
                aria-label="Increase time by 10 seconds"
              >
                +
              </button>
            </div>

            {/* Event Name - doubled width */}
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-400">Name:</span>
              <button
                type="button"
                onClick={() => setKeyboardTarget('event')}
                className="w-[300px] h-[50px] px-3 bg-gray-900 border border-gray-600 rounded-lg
                  text-left text-white text-lg hover:border-gray-500 transition-colors"
                data-testid="event-name-input"
              >
                {newEventName || <span className="text-gray-500">Event name</span>}
              </button>
            </div>
          </div>

          {/* Channel Selection Row */}
          <div className="flex gap-2 mb-3">
            {CHANNELS.slice(0, 4).map((ch) => {
              const config = newEventConfigs.find(c => c.channel === ch);
              const isSelected = selectedChannel === ch;
              const isActive = config?.trafficType !== 'off';
              return (
                <button
                  key={ch}
                  type="button"
                  onClick={() => setSelectedChannel(isSelected ? null : ch)}
                  className={`flex-1 h-[60px] rounded-lg flex flex-col items-center justify-center
                    border-2 transition-all focus-ring
                    ${isSelected
                      ? 'border-blue-500 bg-blue-500/20 ring-2 ring-blue-400'
                      : isActive
                        ? 'border-green-500 bg-green-500/10'
                        : 'border-gray-600 bg-gray-800'
                    }
                  `}
                  aria-pressed={isSelected}
                  data-testid={`channel-select-${ch}`}
                >
                  <span className="font-bold text-sm">{ch}</span>
                  <span className={`text-xs ${isActive ? 'text-green-400' : 'text-gray-500'}`}>
                    {getTrafficTypeShortLabel(config?.trafficType || 'off')}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Traffic Presets - always visible */}
          <div className="bg-gray-900/50 rounded-lg p-3 mb-3">
            <div className="flex items-center gap-2 mb-2">
              <span className={`text-sm font-bold ${selectedChannel ? 'text-blue-400' : 'text-gray-500'}`}>
                {selectedChannel || 'Select a channel'}
              </span>
              <span className="text-xs text-gray-400">- Select traffic type:</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {TRAFFIC_PRESETS.map((preset) => {
                const isSelected = selectedChannelConfig?.trafficType === preset.value;
                const isDisabled = !selectedChannel;
                return (
                  <button
                    key={preset.value}
                    type="button"
                    onClick={() => selectedChannel && setChannelTraffic(selectedChannel, preset.value)}
                    disabled={isDisabled}
                    className={`px-4 h-[44px] rounded-lg font-bold text-sm transition-all focus-ring btn-press
                      ${isDisabled
                        ? 'bg-gray-800 text-gray-600 cursor-not-allowed'
                        : isSelected
                          ? preset.color === 'gray' ? 'bg-gray-600 text-white' :
                            preset.color === 'green' ? 'bg-green-600 text-white' :
                            preset.color === 'blue' ? 'bg-blue-600 text-white' :
                            preset.color === 'purple' ? 'bg-purple-600 text-white' :
                            preset.color === 'orange' ? 'bg-orange-600 text-white' :
                            preset.color === 'yellow' ? 'bg-yellow-600 text-black' :
                            'bg-blue-600 text-white'
                          : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                      }
                    `}
                    data-testid={`traffic-preset-${preset.value}`}
                  >
                    {preset.label}
                  </button>
                );
              })}
            </div>
            {/* More options dropdown for advanced traffic types */}
            <details className="mt-2">
              <summary className={`text-xs cursor-pointer ${selectedChannel ? 'text-gray-400 hover:text-gray-300' : 'text-gray-600'}`}>
                More traffic types...
              </summary>
              <div className="flex flex-wrap gap-1 mt-2">
                {TRAFFIC_TYPE_OPTIONS.filter(opt =>
                  !TRAFFIC_PRESETS.some(p => p.value === opt.value)
                ).map((opt) => (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => selectedChannel && setChannelTraffic(selectedChannel, opt.value)}
                    disabled={!selectedChannel}
                    className={`px-2 h-[32px] rounded text-xs transition-all focus-ring
                      ${!selectedChannel
                        ? 'bg-gray-800 text-gray-600 cursor-not-allowed'
                        : selectedChannelConfig?.trafficType === opt.value
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-700 text-gray-400 hover:bg-gray-600'
                      }
                    `}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </details>
          </div>

          {/* Insert/Update Button */}
          <div className="flex justify-between items-center">
            <span className="text-xs text-gray-500">
              {editingEventIndex >= 0
                ? 'Click row to edit another event, or tap UPDATE'
                : 'Tap channel to configure, then INSERT'
              }
            </span>
            <button
              type="button"
              onClick={handleInsertOrUpdateEvent}
              disabled={!newEventName.trim()}
              className={`px-6 h-[50px] rounded-lg font-bold text-lg transition-all focus-ring
                ${!newEventName.trim()
                  ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                  : editingEventIndex >= 0
                    ? 'bg-blue-600 hover:bg-blue-700 text-white btn-press'
                    : 'bg-green-600 hover:bg-green-700 text-white btn-press'
                }
              `}
              data-testid="insert-event-button"
            >
              {editingEventIndex >= 0 ? 'UPDATE EVENT' : 'INSERT EVENT'}
            </button>
          </div>
        </div>

        {/* Footer Buttons - SOW-028: Added Use as Template and Delete Profile */}
        <div className="flex justify-between gap-3 mt-3 pt-3 border-t border-gray-700">
          <div className="flex gap-3">
            {onUseAsTemplate && (
              <button
                type="button"
                onClick={() => {
                  onUseAsTemplate();
                  onClose();
                }}
                className="px-4 h-[50px] bg-gray-700 hover:bg-gray-600
                  rounded-lg font-bold text-sm transition-colors focus-ring btn-press"
                data-testid="use-as-template-button"
              >
                Use as Template
              </button>
            )}
            {onDeleteProfile && !isDeleteConfirmOpen && (
              <button
                type="button"
                onClick={() => setIsDeleteConfirmOpen(true)}
                className="px-4 h-[50px] bg-red-900/50 hover:bg-red-800
                  text-red-400 hover:text-red-300
                  rounded-lg font-bold text-sm transition-colors focus-ring btn-press"
                data-testid="delete-profile-button"
              >
                Delete Profile
              </button>
            )}
            {onDeleteProfile && isDeleteConfirmOpen && (
              <div className="flex items-center gap-2 px-3 py-2 bg-red-900/30 border border-red-600 rounded-lg">
                <span className="text-sm text-red-400">Delete this profile?</span>
                <button
                  type="button"
                  onClick={() => setIsDeleteConfirmOpen(false)}
                  className="px-3 h-[36px] bg-gray-700 hover:bg-gray-600
                    rounded font-bold text-sm transition-colors focus-ring btn-press"
                  data-testid="delete-cancel-button"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={() => {
                    onDeleteProfile();
                    onClose();
                  }}
                  className="px-3 h-[36px] bg-red-600 hover:bg-red-700
                    text-white rounded font-bold text-sm transition-colors focus-ring btn-press"
                  data-testid="delete-confirm-button"
                >
                  Delete
                </button>
              </div>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="w-[120px] h-[50px] bg-green-600 hover:bg-green-700
              rounded-lg font-bold transition-colors focus-ring btn-press"
            data-testid="timeline-editor-done"
          >
            DONE
          </button>
        </div>
      </div>

      {/* On-screen keyboard */}
      {keyboardTarget === 'profile' && (
        <TouchKeyboard
          value={localProfileName}
          onChange={(val) => {
            setLocalProfileName(val);
            if (onUpdateProfileName) {
              onUpdateProfileName(val);
            }
          }}
          onClose={() => setKeyboardTarget(null)}
          placeholder="Profile name..."
        />
      )}

      {keyboardTarget === 'event' && (
        <TouchKeyboard
          value={newEventName}
          onChange={setNewEventName}
          onClose={() => setKeyboardTarget(null)}
          placeholder="Event name"
        />
      )}
    </div>
  );
}
