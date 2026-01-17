// SOW-026: Constants barrel export
// SOW-043: Added network and known-devices exports
// SOW-105: Added fallback exports for deployment config

export { CHANNELS, CHANNEL_COUNT, type ChannelName } from './channels';
export { NETWORK_CONFIG, type NetworkChannelName, getInterfaceForChannel, getIpForChannel } from './network';
export { FALLBACK_SYSTEMS, FALLBACK_KNOWN_DEVICES, FALLBACK_DEFAULTS } from './fallbacks';

// Deprecated: Use FALLBACK_KNOWN_DEVICES with useDeploymentConfig() instead
export { KNOWN_DEVICES, type KnownDevice, findDeviceByIp, isKnownDevice } from './known-devices';
