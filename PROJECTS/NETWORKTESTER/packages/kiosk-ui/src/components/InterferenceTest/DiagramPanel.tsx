// SOW-019: Diagram Panel with clickable BRIX module for Interference Test

import type { ChannelState } from './types';
import { getModeDisplay } from './types';

export interface DiagramPanelProps {
  channels: ChannelState[];
  onBrixClick: () => void;
  tetherStatus: 'connected' | 'disconnected' | 'active';
}

const TETHER_CONFIG = {
  connected: { color: 'text-green-500', icon: '●', label: 'CONNECTED' },
  disconnected: { color: 'text-red-500', icon: '○', label: 'DISCONNECTED' },
  active: { color: 'text-orange-500', icon: '▶', label: 'INJECTING' },
};

export function DiagramPanel({ channels, onBrixClick, tetherStatus }: DiagramPanelProps) {
  const tetherConfig = TETHER_CONFIG[tetherStatus];
  const activeCount = channels.filter(c => c.mode !== 'idle').length;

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
            <div className={`w-12 h-1 ${tetherStatus === 'active' ? 'bg-orange-500' : 'bg-yellow-500'}`} />
            <span className={`text-xs px-2 py-1 rounded font-medium ${
              tetherStatus === 'active' ? 'bg-orange-500/20' : 'bg-yellow-500/20'
            }`}>
              TETHER
            </span>
            <div className={`w-12 h-1 ${tetherStatus === 'active' ? 'bg-orange-500' : 'bg-yellow-500'}`} />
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
          className={`w-[150px] h-[120px] border-2 rounded-lg p-3
            hover:bg-green-500/20 hover:border-green-400
            transition-all cursor-pointer focus-ring
            ${tetherStatus === 'active' ? 'border-orange-500 bg-orange-500/10' : 'border-green-500 bg-green-500/10'}
          `}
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

          {/* Channel Indicators - 3+2 grid layout with mode icons */}
          <div className="flex flex-col items-center gap-1">
            <div className="flex gap-1">
              {channels.slice(0, 3).map((ch, idx) => {
                const isActive = ch.mode !== 'idle';
                return (
                  <div
                    key={ch.channel}
                    className={`w-[24px] h-[24px] border rounded flex items-center justify-center text-xs
                      ${
                        isActive
                          ? 'bg-orange-600 border-orange-500 text-white'
                          : 'bg-gray-700 border-gray-600 text-gray-400'
                      }
                    `}
                    aria-label={`Channel ${idx + 1}: ${isActive ? getModeDisplay(ch.mode) : 'idle'}`}
                  >
                    {isActive ? '▲' : '○'}
                  </div>
                );
              })}
            </div>
            <div className="flex gap-1">
              {channels.slice(3, 5).map((ch, idx) => {
                const isActive = ch.mode !== 'idle';
                return (
                  <div
                    key={ch.channel}
                    className={`w-[24px] h-[24px] border rounded flex items-center justify-center text-xs
                      ${
                        isActive
                          ? 'bg-orange-600 border-orange-500 text-white'
                          : 'bg-gray-700 border-gray-600 text-gray-400'
                      }
                    `}
                    aria-label={`Channel ${idx + 4}: ${isActive ? getModeDisplay(ch.mode) : 'idle'}`}
                  >
                    {isActive ? '▲' : '○'}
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
