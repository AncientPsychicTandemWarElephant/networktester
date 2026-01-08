// SOW-018: Diagram Panel with clickable BRIX module for Load Test

import type { ChannelConfig } from './types';
import { getTrafficTypeShortLabel } from './types';

export interface DiagramPanelProps {
  channelConfigs: ChannelConfig[];
  onBrixClick: () => void;
  tetherStatus: 'connected' | 'disconnected' | 'testing';
}

const TETHER_CONFIG = {
  connected: { color: 'text-green-500', icon: '●', label: 'CONNECTED' },
  disconnected: { color: 'text-red-500', icon: '○', label: 'DISCONNECTED' },
  testing: { color: 'text-blue-500', icon: '▶', label: 'TESTING' },
};

export function DiagramPanel({ channelConfigs, onBrixClick, tetherStatus }: DiagramPanelProps) {
  const tetherConfig = TETHER_CONFIG[tetherStatus];
  const activeCount = channelConfigs.filter(c => c.trafficType !== 'off').length;

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-6"
      aria-label="Test setup diagram"
      data-testid="diagram-panel"
    >
      <div className="flex items-center justify-center gap-8">
        {/* Network Tester Box */}
        <div className="w-[100px] h-[80px] border-2 border-blue-500 rounded-lg flex flex-col items-center justify-center bg-blue-500/10">
          <span className="text-2xl mb-1">🖥️</span>
          <span className="font-bold text-xs">NETWORK</span>
          <span className="font-bold text-xs">TESTER</span>
        </div>

        {/* Tether Connection Line */}
        <div
          className="flex flex-col items-center"
          data-testid="tether-connection"
        >
          <div className="flex items-center">
            <div className="w-12 h-1 bg-yellow-500" />
            <span className="text-xs px-2 py-1 bg-yellow-500/20 rounded font-medium">
              TETHER
            </span>
            <div className="w-12 h-1 bg-yellow-500" />
          </div>
          <span className={`text-sm mt-1 ${tetherConfig.color}`}>
            {tetherConfig.icon} {tetherConfig.label}
          </span>
        </div>

        {/* BRIX Module - Clickable */}
        <button
          type="button"
          onClick={onBrixClick}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault();
              onBrixClick();
            }
          }}
          className="w-[150px] h-[120px] border-2 border-green-500 rounded-lg p-3 bg-green-500/10
            hover:bg-green-500/20 hover:border-green-400
            transition-all cursor-pointer focus-ring"
          role="button"
          aria-label={`BRIX Module: ${activeCount} channels active. Tap to configure.`}
          data-testid="brix-module"
          tabIndex={0}
        >
          <span className="font-bold text-sm block text-center mb-2">
            BRIX MODULE
          </span>
          <span className="text-xs text-gray-400 block text-center mb-2">
            (tap to configure)
          </span>

          {/* Channel Indicators - 3+2 grid layout */}
          <div className="flex flex-col items-center gap-1">
            <div className="flex gap-1">
              {channelConfigs.slice(0, 3).map((config, idx) => {
                const isActive = config.trafficType !== 'off';
                return (
                  <div
                    key={config.channel}
                    className={`w-[24px] h-[24px] border rounded flex items-center justify-center text-xs
                      ${
                        isActive
                          ? 'bg-green-600 border-green-500 text-white'
                          : 'bg-gray-700 border-gray-600 text-gray-400'
                      }
                    `}
                    aria-label={`Channel ${idx + 1}: ${isActive ? getTrafficTypeShortLabel(config.trafficType) : 'OFF'}`}
                  >
                    {isActive ? '●' : '○'}
                  </div>
                );
              })}
            </div>
            <div className="flex gap-1">
              {channelConfigs.slice(3, 5).map((config, idx) => {
                const isActive = config.trafficType !== 'off';
                return (
                  <div
                    key={config.channel}
                    className={`w-[24px] h-[24px] border rounded flex items-center justify-center text-xs
                      ${
                        isActive
                          ? 'bg-green-600 border-green-500 text-white'
                          : 'bg-gray-700 border-gray-600 text-gray-400'
                      }
                    `}
                    aria-label={`Channel ${idx + 4}: ${isActive ? getTrafficTypeShortLabel(config.trafficType) : 'OFF'}`}
                  >
                    {isActive ? '●' : '○'}
                  </div>
                );
              })}
            </div>
          </div>
        </button>
      </div>
    </div>
  );
}
