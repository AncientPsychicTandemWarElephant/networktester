// SOW-023: Profile Editor Timeline Tab
// SOW-090: Updated with TouchNumberInput for touchscreen accessibility

import { memo, useState } from 'react';
import type { TimelineEvent, ChannelConfig, TimelineAction } from '../../types/profiles';
import { TouchNumberInput } from '../common';

export interface TimelineTabProps {
  timeline: TimelineEvent[];
  channels: ChannelConfig[];
  onChange: (timeline: TimelineEvent[]) => void;
}

function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

export const TimelineTab = memo(function TimelineTab({
  timeline,
  channels,
  onChange,
}: TimelineTabProps) {
  const [editingId, setEditingId] = useState<string | null>(null);

  const addEvent = () => {
    const lastTime = timeline.length > 0 ? Math.max(...timeline.map((e) => e.time)) : 0;
    const newEvent: TimelineEvent = {
      id: `event-${Date.now()}`,
      time: lastTime + 30,
      action: 'start',
      channels: [],
    };
    onChange([...timeline, newEvent].sort((a, b) => a.time - b.time));
    setEditingId(newEvent.id);
  };

  const updateEvent = (id: string, updates: Partial<TimelineEvent>) => {
    onChange(
      timeline
        .map((e) => (e.id === id ? { ...e, ...updates } : e))
        .sort((a, b) => a.time - b.time)
    );
  };

  const deleteEvent = (id: string) => {
    onChange(timeline.filter((e) => e.id !== id));
    if (editingId === id) setEditingId(null);
  };

  const activeChannels = channels
    .filter((c) => c.trafficType !== 'off')
    .map((c) => c.channel);

  // Get max time for visualization
  const maxTime = timeline.length > 0 ? Math.max(...timeline.map((e) => e.time), 60) : 60;

  return (
    <div className="space-y-6">
      {/* Events Table */}
      <div className="bg-gray-800 rounded-lg border border-gray-700 overflow-hidden" data-testid="timeline-events">
        <div className="px-4 py-3 flex items-center justify-between bg-gray-800/50 border-b border-gray-700">
          <span className="font-bold">TIMELINE EVENTS</span>
          <button
            type="button"
            onClick={addEvent}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg font-medium focus-ring"
            aria-label="Add timeline event"
            data-testid="add-event-button"
          >
            + ADD
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm" aria-label="Timeline events">
            <thead className="bg-gray-800/50">
              <tr>
                <th className="w-[100px] px-4 py-2 text-left">TIME</th>
                <th className="w-[120px] px-4 py-2 text-left">ACTION</th>
                <th className="px-4 py-2 text-left">CHANNELS</th>
                <th className="w-[100px] px-4 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {timeline.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-gray-500">
                    No events scheduled. Click "+ ADD" to create one.
                  </td>
                </tr>
              ) : (
                timeline.map((event) => (
                  <tr key={event.id} className="border-t border-gray-700">
                    <td className="px-4 py-3">
                      {editingId === event.id ? (
                        <TouchNumberInput
                          value={event.time}
                          onChange={(value) => updateEvent(event.id, { time: value })}
                          min={0}
                          max={86400}
                          step={5}
                          unit="s"
                          size="sm"
                        />
                      ) : (
                        <span className="font-mono">{formatTime(event.time)}</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {editingId === event.id ? (
                        <select
                          value={event.action}
                          onChange={(e) => updateEvent(event.id, { action: e.target.value as TimelineAction })}
                          className="bg-gray-700 border border-gray-600 rounded px-2 py-1 focus-ring"
                        >
                          <option value="start">START</option>
                          <option value="stop">STOP</option>
                          <option value="modify">MODIFY</option>
                        </select>
                      ) : (
                        <span className="uppercase font-medium">{event.action}</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {editingId === event.id ? (
                        <div className="flex flex-wrap gap-2">
                          {activeChannels.map((ch) => (
                            <label key={ch} className="flex items-center gap-1">
                              <input
                                type="checkbox"
                                checked={event.channels.includes(ch)}
                                onChange={(e) => {
                                  const channels = e.target.checked
                                    ? [...event.channels, ch]
                                    : event.channels.filter((c) => c !== ch);
                                  updateEvent(event.id, { channels });
                                }}
                                className="w-4 h-4"
                              />
                              <span className="text-sm">{ch}</span>
                            </label>
                          ))}
                        </div>
                      ) : (
                        <span>{event.channels.length > 0 ? event.channels.join(', ') : 'None'}</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2 justify-end">
                        {editingId === event.id ? (
                          <button
                            type="button"
                            onClick={() => setEditingId(null)}
                            className="px-3 py-1 bg-green-600 hover:bg-green-700 rounded text-sm focus-ring"
                          >
                            Done
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => setEditingId(event.id)}
                            className="px-3 py-1 bg-gray-700 hover:bg-gray-600 rounded text-sm focus-ring"
                          >
                            Edit
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => deleteEvent(event.id)}
                          className="px-3 py-1 bg-red-600 hover:bg-red-700 rounded text-sm focus-ring"
                        >
                          ✕
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Visual Timeline */}
      <div className="bg-gray-800 rounded-lg border border-gray-700 p-4" data-testid="visual-timeline">
        <h3 className="font-bold mb-4">VISUAL TIMELINE</h3>
        <div className="relative">
          {/* Time axis */}
          <div className="flex mb-2 text-xs text-gray-500 font-mono">
            {Array.from({ length: Math.ceil(maxTime / 30) + 1 }, (_, i) => (
              <span key={i} className="flex-1">
                {formatTime(i * 30)}
              </span>
            ))}
          </div>

          {/* Channel bars */}
          {channels.map((ch) => {
            const channelEvents = timeline.filter((e) => e.channels.includes(ch.channel));
            const isActive = ch.trafficType !== 'off';

            return (
              <div key={ch.channel} className="flex items-center h-8 mb-1">
                <span className="w-[60px] text-sm text-gray-400">{ch.channel}</span>
                <div className="flex-1 h-6 bg-gray-900 rounded relative overflow-hidden">
                  {isActive && channelEvents.length > 0 && (
                    // Simplified visualization - show active periods
                    <div
                      className="absolute top-0 left-0 h-full bg-blue-600/60"
                      style={{
                        left: '0%',
                        width: `${(Math.min(maxTime, 90) / maxTime) * 100}%`,
                      }}
                    />
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
});
