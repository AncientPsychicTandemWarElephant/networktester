// SOW-023: Profile Editor Channels Tab

import { memo } from 'react';
import type { ChannelConfig } from '../../types/profiles';
import { ChannelCard } from './ChannelCard';

export interface ChannelsTabProps {
  channels: ChannelConfig[];
  onChange: (channels: ChannelConfig[]) => void;
}

export const ChannelsTab = memo(function ChannelsTab({
  channels,
  onChange,
}: ChannelsTabProps) {
  const handleChannelChange = (index: number, config: ChannelConfig) => {
    const newChannels = [...channels];
    newChannels[index] = config;
    onChange(newChannels);
  };

  return (
    <div className="space-y-4">
      {channels.map((config, index) => (
        <ChannelCard
          key={config.channel}
          config={config}
          channelIndex={index}
          onChange={(c) => handleChannelChange(index, c)}
        />
      ))}
    </div>
  );
});
