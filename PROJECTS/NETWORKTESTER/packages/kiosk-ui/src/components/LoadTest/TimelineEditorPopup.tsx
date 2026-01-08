// SOW-018: Timeline Editor Popup with event table

import { useState, useEffect, useCallback } from 'react';
import type { TimelineEvent, ChannelConfig, TrafficType } from './types';
import { CHANNELS, DURATION_OPTIONS, createDefaultChannelConfigs, getTrafficTypeShortLabel } from './types';

export interface TimelineEditorPopupProps {
  isOpen: boolean;
  duration: number;
  events: TimelineEvent[];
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

// Parse M:SS string to seconds
function parseTime(timeStr: string): number {
  const [mins, secs] = timeStr.split(':').map(Number);
  return (mins || 0) * 60 + (secs || 0);
}

export function TimelineEditorPopup({
  isOpen,
  duration,
  events,
  onUpdateDuration,
  onAddEvent,
  onUpdateEvent: _onUpdateEvent,
  onDeleteEvent,
  onClose,
}: TimelineEditorPopupProps) {
  // Note: _onUpdateEvent available for future inline editing feature
  // New event form state
  const [newEventTime, setNewEventTime] = useState('0:00');
  const [newEventName, setNewEventName] = useState('');
  const [newEventConfigs, setNewEventConfigs] = useState<ChannelConfig[]>(createDefaultChannelConfigs());
  const [selectedChannels, setSelectedChannels] = useState<Set<string>>(new Set());
  const [quickTraffic, setQuickTraffic] = useState<'tcp' | 'udp' | 'off'>('tcp');
  const [quickBandwidth, setQuickBandwidth] = useState<'max' | '500' | '250' | '100'>('max');

  // Reset form when popup opens
  useEffect(() => {
    if (isOpen) {
      setNewEventTime('0:00');
      setNewEventName('');
      setNewEventConfigs(createDefaultChannelConfigs());
      setSelectedChannels(new Set());
    }
  }, [isOpen]);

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

  // Toggle channel selection for new event
  const toggleChannel = useCallback((channel: string) => {
    setSelectedChannels(prev => {
      const next = new Set(prev);
      if (next.has(channel)) {
        next.delete(channel);
      } else {
        next.add(channel);
      }
      return next;
    });
  }, []);

  // Apply quick config to selected channels
  const applyQuickConfig = useCallback(() => {
    const trafficType: TrafficType = quickTraffic === 'off' ? 'off' : 'bulk-tcp';
    setNewEventConfigs(prev => prev.map(config => {
      if (selectedChannels.has(config.channel)) {
        return { ...config, trafficType };
      }
      return config;
    }));
  }, [selectedChannels, quickTraffic]);

  // Update configs when traffic/bandwidth changes
  useEffect(() => {
    applyQuickConfig();
  }, [quickTraffic, quickBandwidth, applyQuickConfig]);

  // Insert new event
  const handleInsertEvent = useCallback(() => {
    if (!newEventName.trim()) return;

    const event: TimelineEvent = {
      time: parseTime(newEventTime),
      name: newEventName.trim(),
      channelConfigs: [...newEventConfigs],
    };

    onAddEvent(event);

    // Reset form
    setNewEventTime('0:00');
    setNewEventName('');
    setNewEventConfigs(createDefaultChannelConfigs());
    setSelectedChannels(new Set());
  }, [newEventTime, newEventName, newEventConfigs, onAddEvent]);

  // Sort events by time for display
  const sortedEvents = [...events].sort((a, b) => a.time - b.time);

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 bg-black/80 flex items-center justify-center z-50"
      role="dialog"
      aria-modal="true"
      aria-labelledby="timeline-editor-title"
      data-testid="timeline-editor-popup"
    >
      <div className="bg-card border border-card-border rounded-xl p-6 max-w-4xl w-full mx-4 max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <h2 id="timeline-editor-title" className="text-xl font-bold">
            STRESS TEST PLAN
          </h2>
          <div className="flex items-center gap-2">
            <span className="text-sm text-gray-400">Duration:</span>
            <select
              value={duration}
              onChange={(e) => onUpdateDuration(Number(e.target.value))}
              className="h-[40px] px-3 bg-gray-800 border border-gray-600 rounded-lg text-white focus-ring"
              data-testid="duration-dropdown"
            >
              {DURATION_OPTIONS.map(opt => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Events Table */}
        <div className="overflow-x-auto rounded-lg border border-gray-700 mb-6">
          <table className="w-full text-sm" role="table" aria-label="Stress test events">
            <thead className="bg-gray-800">
              <tr>
                <th className="w-[60px] px-3 py-2 text-left">TIME</th>
                <th className="w-[100px] px-3 py-2 text-left">NAME</th>
                {CHANNELS.map(ch => (
                  <th key={ch} className="w-[80px] px-3 py-2 text-left">{ch}</th>
                ))}
                <th className="w-[40px] px-3 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {sortedEvents.map((event, idx) => (
                <tr
                  key={`${event.name}-${event.time}-${idx}`}
                  className="border-t border-gray-700"
                  data-testid={`event-row-${idx}`}
                >
                  <td className="px-3 py-2 font-mono">{formatTime(event.time)}</td>
                  <td className="px-3 py-2 font-medium">{event.name}</td>
                  {CHANNELS.map(ch => {
                    const config = event.channelConfigs.find(c => c.channel === ch);
                    const label = config ? getTrafficTypeShortLabel(config.trafficType) : 'off';
                    return (
                      <td
                        key={ch}
                        className={`px-3 py-2 text-xs ${config?.trafficType !== 'off' ? 'text-green-400' : 'text-gray-500'}`}
                      >
                        {label}
                      </td>
                    );
                  })}
                  <td className="px-3 py-2">
                    <button
                      type="button"
                      onClick={() => onDeleteEvent(events.indexOf(event))}
                      className="w-[30px] h-[30px] flex items-center justify-center
                        text-red-400 hover:text-red-300 hover:bg-red-500/20 rounded
                        transition-colors focus-ring"
                      aria-label={`Delete event ${event.name}`}
                      data-testid={`delete-event-${idx}`}
                    >
                      ✗
                    </button>
                  </td>
                </tr>
              ))}
              {sortedEvents.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-3 py-4 text-center text-gray-500">
                    No events. Add an event below.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Add Event Section */}
        <div
          className="bg-gray-800/50 rounded-lg p-4 border border-gray-700"
          data-testid="add-event-section"
        >
          <h3 className="font-bold text-sm mb-4">+ ADD EVENT</h3>

          {/* Time and Name inputs */}
          <div className="flex gap-4 mb-4">
            <div className="w-[100px]">
              <label className="block text-xs text-gray-400 mb-1">Time:</label>
              <input
                type="text"
                value={newEventTime}
                onChange={(e) => setNewEventTime(e.target.value)}
                placeholder="0:00"
                className="w-full h-[40px] px-3 bg-gray-800 border border-gray-600 rounded-lg
                  text-white font-mono focus-ring"
              />
            </div>
            <div className="flex-1">
              <label className="block text-xs text-gray-400 mb-1">Name:</label>
              <input
                type="text"
                value={newEventName}
                onChange={(e) => setNewEventName(e.target.value)}
                placeholder="Event name"
                className="w-full h-[40px] px-3 bg-gray-800 border border-gray-600 rounded-lg
                  text-white focus-ring"
              />
            </div>
          </div>

          {/* Channel buttons */}
          <div className="flex gap-2 mb-4">
            {CHANNELS.map((ch) => {
              const config = newEventConfigs.find(c => c.channel === ch);
              const isSelected = selectedChannels.has(ch);
              const isActive = config?.trafficType !== 'off';
              return (
                <button
                  key={ch}
                  type="button"
                  onClick={() => toggleChannel(ch)}
                  className={`flex-1 h-[50px] rounded-lg flex flex-col items-center justify-center
                    border transition-all focus-ring text-xs
                    ${isSelected
                      ? 'border-blue-500 bg-blue-500/20'
                      : isActive
                        ? 'border-green-500 bg-green-500/10'
                        : 'border-gray-600 bg-gray-800'
                    }
                  `}
                  aria-pressed={isSelected}
                  aria-label={`${ch}: ${getTrafficTypeShortLabel(config?.trafficType || 'off')}${isSelected ? ', selected' : ''}`}
                >
                  <span className="font-bold">{ch}</span>
                  <span className={isActive ? 'text-green-400' : 'text-gray-500'}>
                    {getTrafficTypeShortLabel(config?.trafficType || 'off')}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Quick Traffic/Bandwidth buttons */}
          <div className="flex gap-4 mb-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Traffic:</label>
              <div className="flex gap-2">
                {(['tcp', 'udp', 'off'] as const).map(t => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setQuickTraffic(t)}
                    className={`px-4 h-[36px] rounded-lg font-bold text-xs transition-all focus-ring
                      ${quickTraffic === t
                        ? 'bg-blue-600 text-white'
                        : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                      }
                    `}
                  >
                    {t.toUpperCase()}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Bandwidth:</label>
              <div className="flex gap-2">
                {(['max', '500', '250', '100'] as const).map(b => (
                  <button
                    key={b}
                    type="button"
                    onClick={() => setQuickBandwidth(b)}
                    disabled={quickTraffic === 'off'}
                    className={`px-3 h-[36px] rounded-lg font-bold text-xs transition-all focus-ring
                      ${quickBandwidth === b && quickTraffic !== 'off'
                        ? 'bg-blue-600 text-white'
                        : quickTraffic === 'off'
                          ? 'bg-gray-800 text-gray-600 cursor-not-allowed'
                          : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                      }
                    `}
                  >
                    {b === 'max' ? 'MAX' : b}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Insert Button */}
          <div className="flex justify-end">
            <button
              type="button"
              onClick={handleInsertEvent}
              disabled={!newEventName.trim()}
              className={`px-6 h-[44px] rounded-lg font-bold transition-all focus-ring
                ${!newEventName.trim()
                  ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                  : 'bg-green-600 hover:bg-green-700 text-white btn-press'
                }
              `}
              data-testid="insert-event-button"
            >
              INSERT EVENT
            </button>
          </div>
        </div>

        {/* Footer Buttons */}
        <div className="flex justify-end gap-3 mt-6 border-t border-gray-700 pt-4">
          <button
            type="button"
            onClick={onClose}
            className="min-w-[100px] h-[50px] px-6 bg-gray-700 hover:bg-gray-600
              rounded-lg font-bold transition-colors focus-ring btn-press"
            data-testid="timeline-editor-cancel"
          >
            CANCEL
          </button>
          <button
            type="button"
            onClick={onClose}
            className="min-w-[100px] h-[50px] px-6 bg-green-600 hover:bg-green-700
              rounded-lg font-bold text-white transition-colors focus-ring btn-press"
            data-testid="timeline-editor-done"
          >
            DONE
          </button>
        </div>
      </div>
    </div>
  );
}
