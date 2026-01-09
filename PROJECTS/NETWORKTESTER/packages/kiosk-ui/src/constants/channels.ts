// SOW-026: Shared channel constants

export const CHANNELS = ['CH 1', 'CH 2', 'CH 3', 'CH 4', 'CH 5'] as const;

export type ChannelName = (typeof CHANNELS)[number];

export const CHANNEL_COUNT = CHANNELS.length;
