// SOW-019: Channel Status Table with mode and level progress bars

import type { ChannelState } from './types';
import { getModeDisplay } from './types';

export interface ChannelStatusTableProps {
  channels: ChannelState[];
}

export function ChannelStatusTable({ channels }: ChannelStatusTableProps) {
  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid="channel-status-table"
    >
      <h3 className="font-bold mb-4">CHANNEL STATUS</h3>
      <div className="overflow-hidden rounded-lg border border-gray-700">
        <table className="w-full text-base" role="table" aria-label="Channel injection status">
          <thead className="bg-gray-800">
            <tr>
              <th className="w-[60px] px-4 py-2 text-left">CH</th>
              <th className="w-[80px] px-4 py-2 text-left">MODE</th>
              <th className="w-[150px] px-4 py-2 text-left">LEVEL</th>
            </tr>
          </thead>
          <tbody>
            {channels.map((ch, idx) => {
              const isActive = ch.mode !== 'idle';
              const modeDisplay = getModeDisplay(ch.mode);

              return (
                <tr
                  key={ch.channel}
                  className={`border-t border-gray-700 ${
                    isActive ? 'bg-orange-500/10' : ''
                  }`}
                  aria-label={`${ch.channel}: ${modeDisplay} at ${ch.level}%`}
                  data-testid={`channel-row-${idx + 1}`}
                >
                  <td className="px-4 py-2 font-medium">{ch.channel}</td>
                  <td className={`px-4 py-2 ${isActive ? 'text-orange-400' : 'text-gray-500'}`}>
                    {modeDisplay}
                  </td>
                  <td className="px-4 py-2">
                    <div className="flex items-center gap-2">
                      <div className="flex-1 h-3 bg-gray-700 rounded overflow-hidden">
                        <div
                          className={`h-full transition-all duration-100 ${
                            isActive ? 'bg-orange-500' : 'bg-gray-600'
                          }`}
                          style={{ width: `${ch.level}%` }}
                        />
                      </div>
                      <span className={`text-sm font-mono w-[40px] text-right ${
                        isActive ? 'text-white' : 'text-gray-500'
                      }`}>
                        {ch.level}%
                      </span>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
