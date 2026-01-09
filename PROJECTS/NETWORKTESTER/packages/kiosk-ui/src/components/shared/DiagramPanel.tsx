// SOW-026: Unified Diagram Panel Component

import type { TetherStatus, ChannelDisplayState } from '../../types/shared';
import { TETHER_CONFIG } from '../../types/shared';

export interface DiagramPanelProps {
  channels: ChannelDisplayState[];
  tetherStatus: TetherStatus;
  onBrixClick?: () => void;
  brixClickable?: boolean;
  activeColor?: 'green' | 'orange';
  statusLabelOverride?: string;
}

export function DiagramPanel({
  channels,
  tetherStatus,
  onBrixClick,
  brixClickable = true,
  activeColor = 'green',
  statusLabelOverride,
}: DiagramPanelProps) {
  const tetherConfig = TETHER_CONFIG[tetherStatus];
  const activeCount = channels.filter((c) => c.isActive).length;

  // Color classes based on activeColor prop
  const colorClasses = {
    green: {
      border: 'border-green-500',
      bg: 'bg-green-500/10',
      hoverBg: 'hover:bg-green-500/20',
      hoverBorder: 'hover:border-green-400',
      activeBg: 'bg-green-600',
      activeBorder: 'border-green-500',
    },
    orange: {
      border: 'border-orange-500',
      bg: 'bg-orange-500/10',
      hoverBg: 'hover:bg-orange-500/20',
      hoverBorder: 'hover:border-orange-400',
      activeBg: 'bg-orange-600',
      activeBorder: 'border-orange-500',
    },
  };

  const colors = colorClasses[activeColor];
  const isActive = tetherStatus === 'active';
  const currentColors = isActive && activeColor === 'green' ? colorClasses.orange : colors;

  // Tether line color
  const tetherLineColor = isActive ? 'bg-orange-500' : 'bg-yellow-500';
  const tetherLabelBg = isActive ? 'bg-orange-500/20' : 'bg-yellow-500/20';

  // Status label (can be overridden)
  const statusLabel = statusLabelOverride || tetherConfig.label;

  // BRIX content (shared between button and div)
  const brixContent = (
    <>
      <span className="font-bold text-sm block text-center mb-2">BRIX MODULE</span>
      {brixClickable && (
        <span className="text-xs text-gray-400 block text-center mb-2">(tap to configure)</span>
      )}

      {/* Channel Indicators - 3+2 grid layout */}
      <div className="flex flex-col items-center gap-1">
        <div className="flex gap-1">
          {channels.slice(0, 3).map((ch, idx) => (
            <div
              key={ch.channel}
              className={`w-[24px] h-[24px] border rounded flex items-center justify-center text-xs
                ${
                  ch.isActive
                    ? `${currentColors.activeBg} ${currentColors.activeBorder} text-white`
                    : 'bg-gray-700 border-gray-600 text-gray-400'
                }
              `}
              aria-label={`Channel ${idx + 1}: ${ch.isActive ? 'active' : 'idle'}`}
            >
              {ch.indicator || (ch.isActive ? '●' : '○')}
            </div>
          ))}
        </div>
        <div className="flex gap-1">
          {channels.slice(3, 5).map((ch, idx) => (
            <div
              key={ch.channel}
              className={`w-[24px] h-[24px] border rounded flex items-center justify-center text-xs
                ${
                  ch.isActive
                    ? `${currentColors.activeBg} ${currentColors.activeBorder} text-white`
                    : 'bg-gray-700 border-gray-600 text-gray-400'
                }
              `}
              aria-label={`Channel ${idx + 4}: ${ch.isActive ? 'active' : 'idle'}`}
            >
              {ch.indicator || (ch.isActive ? '●' : '○')}
            </div>
          ))}
        </div>
      </div>
    </>
  );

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
        <div className="flex flex-col items-center" data-testid="tether-connection">
          <div className="flex items-center">
            <div className={`w-12 h-1 ${tetherLineColor}`} />
            <span className={`text-xs px-2 py-1 rounded font-medium ${tetherLabelBg}`}>TETHER</span>
            <div className={`w-12 h-1 ${tetherLineColor}`} />
          </div>
          <span className={`text-sm mt-1 ${tetherConfig.color}`}>
            {tetherConfig.icon} {statusLabel}
          </span>
        </div>

        {/* BRIX Module - Clickable or Display-only */}
        {brixClickable && onBrixClick ? (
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
              ${currentColors.border} ${currentColors.bg}
              ${currentColors.hoverBg} ${currentColors.hoverBorder}
              transition-all cursor-pointer focus-ring`}
            role="button"
            aria-label={`BRIX Module: ${activeCount} channels active. Tap to configure.`}
            data-testid="brix-module"
            tabIndex={0}
          >
            {brixContent}
          </button>
        ) : (
          <div
            className={`w-[150px] h-[120px] border-2 rounded-lg p-3
              ${currentColors.border} ${currentColors.bg}`}
            aria-label={`BRIX Module: ${activeCount} channels active`}
            data-testid="brix-module"
          >
            {brixContent}
          </div>
        )}
      </div>
    </div>
  );
}
