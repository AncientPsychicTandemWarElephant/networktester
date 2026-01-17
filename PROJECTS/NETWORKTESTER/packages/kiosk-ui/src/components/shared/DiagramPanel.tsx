// SOW-028: Unified Diagram Panel Component - Redesigned with Agent visualization
// Updated: Arrow-based channel count control (replaces popup)
// Updated: Max channels reduced to 4, Network Tester box redesigned

import type { TetherStatus, ChannelDisplayState } from '../../types/shared';
import { TETHER_CONFIG } from '../../types/shared';

export interface DiagramPanelProps {
  channels: ChannelDisplayState[];
  tetherStatus: TetherStatus;
  activeColor?: 'green' | 'orange';
  statusLabelOverride?: string;
  // Tester visualization (the device being tested)
  showTester?: boolean;
  testerConnected?: boolean;
  // Channel count control (arrow-based)
  channelCount?: number;
  maxChannels?: number;
  onIncrementChannels?: () => void;
  onDecrementChannels?: () => void;
  canEditChannels?: boolean;
  // Auto-detect channels
  onAutoDetect?: () => void;
  isAutoDetecting?: boolean;
}

// Max channels constant
const MAX_CHANNELS = 4;

// Arrow button component - defined outside to prevent recreation on every render
function ArrowButton({
  direction,
  onClick,
  disabled
}: {
  direction: 'left' | 'right';
  onClick?: () => void;
  disabled: boolean;
}) {
  return (
    <button
      type="button"
      onClick={(e) => {
        e.stopPropagation();
        if (!disabled && onClick) {
          onClick();
        }
      }}
      disabled={disabled}
      className={`w-12 h-12 rounded-lg text-2xl font-bold transition-all focus-ring
        flex items-center justify-center
        ${disabled
          ? 'bg-gray-700/50 text-gray-600 cursor-not-allowed'
          : 'bg-blue-600 hover:bg-blue-500 text-white active:scale-95'
        }
      `}
      aria-label={direction === 'left' ? 'Decrease channel count' : 'Increase channel count'}
      data-testid={`channel-${direction === 'left' ? 'decrease' : 'increase'}-btn`}
    >
      {direction === 'left' ? '◀' : '▶'}
    </button>
  );
}

// Channel indicator component - reusable for BRIX and Agent
function ChannelIndicator({
  channel,
  isActive,
  colors,
  level,
  mode,
  indicator,
  index,
}: {
  channel: string;
  isActive: boolean;
  colors: {
    activeBg: string;
    activeBorder: string;
  };
  level?: number;
  mode?: string;
  indicator?: string;
  index: number;
}) {
  const fillHeight = level !== undefined ? `${level}%` : '0%';
  const showLevel = level !== undefined && level > 0;

  return (
    <div
      className={`w-[24px] h-[24px] border rounded flex items-center justify-center text-xs relative overflow-hidden
        ${isActive ? `${colors.activeBorder} text-white` : 'bg-gray-700 border-gray-600 text-gray-400'}
      `}
      aria-label={`Channel ${index + 1}: ${isActive ? 'active' : 'idle'}${level !== undefined ? ` at ${level}%` : ''}`}
      title={mode ? `${mode} ${level || 0}%` : undefined}
      data-testid={`channel-indicator-${channel}`}
    >
      {showLevel && (
        <div
          className={`absolute bottom-0 left-0 right-0 ${colors.activeBg} opacity-70`}
          style={{ height: fillHeight }}
        />
      )}
      <span className="relative z-10">{indicator || (isActive ? '●' : '○')}</span>
    </div>
  );
}

export function DiagramPanel({
  channels,
  tetherStatus,
  activeColor = 'green',
  statusLabelOverride,
  showTester = true,
  testerConnected = true,
  channelCount = MAX_CHANNELS,
  maxChannels = MAX_CHANNELS,
  onIncrementChannels,
  onDecrementChannels,
  canEditChannels = true,
  onAutoDetect,
  isAutoDetecting = false,
}: DiagramPanelProps) {
  const tetherConfig = TETHER_CONFIG[tetherStatus];
  const activeCount = channels.filter((c) => c.isActive).length;

  // Ensure maxChannels doesn't exceed MAX_CHANNELS
  const effectiveMaxChannels = Math.min(maxChannels, MAX_CHANNELS);

  // Channel control state
  const canIncrement = canEditChannels && channelCount < effectiveMaxChannels;
  const canDecrement = canEditChannels && channelCount > 1;

  // Color classes based on activeColor prop
  const colorClasses = {
    green: {
      border: 'border-green-500',
      bg: 'bg-green-500/10',
      hoverBg: 'hover:bg-green-500/20',
      hoverBorder: 'hover:border-green-400',
      activeBg: 'bg-green-600',
      activeBorder: 'border-green-500',
      lineBg: 'bg-green-500',
    },
    orange: {
      border: 'border-orange-500',
      bg: 'bg-orange-500/10',
      hoverBg: 'hover:bg-orange-500/20',
      hoverBorder: 'hover:border-orange-400',
      activeBg: 'bg-orange-600',
      activeBorder: 'border-orange-500',
      lineBg: 'bg-orange-500',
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

  // Channel grid component for both BRIX and Agent - single row of 4
  const renderChannelGrid = (prefix: string) => (
    <div className="flex gap-1.5 justify-center">
      {channels.slice(0, MAX_CHANNELS).map((ch, idx) => (
        <ChannelIndicator
          key={`${prefix}-${ch.channel}`}
          channel={`${prefix}-${ch.channel}`}
          isActive={ch.isActive}
          colors={currentColors}
          level={ch.level}
          mode={ch.mode}
          indicator={ch.indicator}
          index={idx}
        />
      ))}
    </div>
  );

  // BRIX content (no longer clickable - uses arrow buttons instead)
  const brixContent = (
    <div className="flex flex-col items-center justify-center h-full">
      <span className="font-bold text-sm text-center leading-tight">BRIX MODULE</span>
      <span className="text-[10px] text-gray-400 text-center whitespace-nowrap">{channelCount} of {effectiveMaxChannels} channels</span>
      <div className="mt-1">{renderChannelGrid('brix')}</div>
    </div>
  );

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-2 h-full"
      aria-label="Test setup diagram"
      data-testid="diagram-panel"
    >
      {/* Horizontal layout: Network Tester - Tether - BRIX/Agent stack */}
      <div className="flex items-start justify-center gap-4 h-full">
        {/* Agent Box (Kiosk/Pi that runs tests) */}
        <div className="w-[100px] h-[90px] border-2 border-blue-500 rounded-lg flex flex-col items-center justify-center bg-blue-500/10 flex-shrink-0 mt-1">
          <span className="text-xl mb-0.5">🖥️</span>
          <span className="font-bold text-xs text-center leading-tight">AGENT</span>
        </div>

        {/* Tether Connection Line */}
        <div className="flex flex-col items-center flex-shrink-0 mt-6" data-testid="tether-connection">
          <div className="flex items-center">
            <div className={`w-10 h-1 ${tetherLineColor}`} />
            <span className={`text-xs px-2 py-1 rounded font-medium ${tetherLabelBg}`}>TETHER</span>
            <div className={`w-10 h-1 ${tetherLineColor}`} />
          </div>
          <span className={`text-sm mt-1 ${tetherConfig.color}`}>
            {tetherConfig.icon} {statusLabel}
          </span>
        </div>

        {/* Right side: BRIX + Connection Lines + Tester (vertical stack) */}
        <div className="flex flex-col items-center mt-1">
          {/* BRIX Module with Arrow Controls */}
          <div className="flex items-center gap-2">
            {/* Left Arrow - Decrease Channels */}
            <ArrowButton
              direction="left"
              onClick={onDecrementChannels}
              disabled={!canDecrement}
            />

            {/* BRIX Box */}
            <div
              className={`w-[200px] h-[80px] border-2 rounded-lg p-1.5 ${currentColors.border} ${currentColors.bg}`}
              aria-label={`BRIX Module: ${activeCount} channels active`}
              data-testid="brix-module"
            >
              {brixContent}
            </div>

            {/* Right Arrow - Increase Channels */}
            <ArrowButton
              direction="right"
              onClick={onIncrementChannels}
              disabled={!canIncrement}
            />
          </div>

          {/* Auto-detect Button */}
          {canEditChannels && onAutoDetect && (
            <button
              type="button"
              onClick={onAutoDetect}
              disabled={isAutoDetecting}
              className={`mt-0.5 px-2 py-1 rounded text-[11px] font-medium transition-all focus-ring
                flex items-center gap-1 mx-auto
                ${isAutoDetecting
                  ? 'bg-gray-700/50 text-gray-400 cursor-wait'
                  : 'bg-purple-600/80 hover:bg-purple-500 text-white active:scale-95'
                }
              `}
              aria-label="Auto-detect connected channels"
              data-testid="auto-detect-btn"
            >
              <span className="text-xs">{isAutoDetecting ? '⏳' : '🔍'}</span>
              <span>{isAutoDetecting ? 'Detecting...' : 'Auto-detect'}</span>
            </button>
          )}

          {/* Connection Lines between BRIX and Tester - uses flex to align with channel icons */}
          {showTester && (
            <div className="flex gap-1.5 justify-center h-[20px]" data-testid="connection-lines">
              {channels.slice(0, MAX_CHANNELS).map((ch, idx) => (
                <div
                  key={`line-${ch.channel}`}
                  className="w-[24px] h-full flex justify-center"
                >
                  <div
                    className={`w-[3px] h-full rounded-full ${ch.isActive ? currentColors.lineBg : 'bg-gray-600'}`}
                    aria-hidden="true"
                    data-testid={`connection-line-${idx + 1}`}
                  />
                </div>
              ))}
            </div>
          )}

          {/* Tester Box (device under test) */}
          {showTester && (
            <div
              className="w-[200px] h-[60px] border-2 border-gray-500 rounded-lg p-1 bg-gray-500/10 flex flex-col items-center justify-center"
              aria-label={`Tester: ${testerConnected ? 'connected' : 'offline'}`}
              data-testid="tester-box"
            >
              <span className="font-bold text-xs block text-center mb-0.5 whitespace-nowrap">
                TESTER{!testerConnected && ' (OFFLINE)'}
              </span>
              {renderChannelGrid('tester')}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
