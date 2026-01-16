// SOW-026: Shared channel constants
// SOW-087: Fixed to match backend VALID_CHANNELS (4 channels, not 5)

export const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4'] as const;

export type ChannelName = (typeof CHANNELS)[number];

export const CHANNEL_COUNT = CHANNELS.length;
