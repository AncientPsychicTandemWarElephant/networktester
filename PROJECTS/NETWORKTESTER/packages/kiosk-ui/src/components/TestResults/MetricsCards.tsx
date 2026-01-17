// SOW-062: Key Metrics Cards Component
// SOW-079 REQ-M1-M7: Removed broken Aggregate/Packet Loss, added Min/Avg/Max, fixed Duration

interface MetricCard {
  label: string;
  value: string | number;
  subValue?: string;  // SOW-079 REQ-M6: Support for secondary value (e.g., Planned duration)
  unit?: string;
  highlight?: boolean;
}

interface MetricsCardsProps {
  testType: 'load' | 'interference';
  // SOW-079 REQ-M4: Min/Max/Avg throughput (replaced aggregateMbps, packetLossPercent)
  minMbps?: number;
  avgMbps?: number;
  maxMbps?: number;
  // SOW-079 REQ-M3: Planned vs Actual duration
  actualDuration?: number;
  plannedDuration?: number | null;
  // Legacy: keep duration for backwards compatibility
  duration?: number;
  // Interference test metrics
  headroomPercent?: number;
  breakingPoint?: number | null;
  feedbackCount?: number;
}

export function MetricsCards({
  testType,
  minMbps = 0,
  avgMbps = 0,
  maxMbps = 0,
  actualDuration,
  plannedDuration,
  duration = 0,
  headroomPercent,
  breakingPoint,
  feedbackCount = 0,
}: MetricsCardsProps) {
  // SOW-079 REQ-M7: Duration format for long tests (hours support)
  const formatDuration = (seconds: number): string => {
    const hours = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);

    if (hours > 0) {
      return `${hours}h ${mins}m`;
    } else if (mins > 0) {
      return `${mins}m ${secs}s`;
    } else {
      return `${secs}s`;
    }
  };

  // Use actualDuration if provided, otherwise fall back to duration
  const effectiveActualDuration = actualDuration ?? duration;

  // SOW-079 REQ-M6: Build duration card with planned/actual
  const buildDurationCard = (): MetricCard => {
    if (plannedDuration !== null && plannedDuration !== undefined && plannedDuration > 0) {
      // Show both planned and actual
      const endedEarly = effectiveActualDuration < plannedDuration * 0.95; // Allow 5% tolerance
      return {
        label: 'Duration',
        value: formatDuration(effectiveActualDuration),
        subValue: `Planned: ${formatDuration(plannedDuration)}${endedEarly ? ' (ended early)' : ''}`,
      };
    }
    // Only actual duration available
    return {
      label: 'Duration',
      value: formatDuration(effectiveActualDuration),
    };
  };

  // SOW-079 REQ-M5/M6: New metrics card layout
  const cards: MetricCard[] =
    testType === 'load'
      ? [
          {
            label: 'Min',
            value: minMbps.toFixed(1),
            unit: 'Mbps',
          },
          {
            label: 'Avg',
            value: avgMbps.toFixed(1),
            unit: 'Mbps',
          },
          {
            label: 'Max',
            value: maxMbps.toFixed(1),
            unit: 'Mbps',
          },
          buildDurationCard(),
        ]
      : [
          {
            label: 'Headroom',
            value: headroomPercent !== undefined ? headroomPercent.toFixed(0) : '—',
            unit: '%',
          },
          {
            label: 'Breaking Point',
            value: breakingPoint !== null && breakingPoint !== undefined ? breakingPoint : '—',
            unit: breakingPoint !== null && breakingPoint !== undefined ? '%' : undefined,
          },
          {
            label: 'Feedback',
            value: feedbackCount,
            unit: 'responses',
          },
          buildDurationCard(),
        ];

  return (
    <div className="grid grid-cols-4 gap-4" data-testid="metrics-cards">
      {cards.map((card, index) => (
        <div
          key={index}
          className={`
            bg-card border border-card-border rounded-lg p-4 text-center
            ${card.highlight ? 'border-red-500' : ''}
          `}
          data-testid={`metric-card-${index}`}
        >
          <div className="text-2xl font-bold">
            {card.value}
            {card.unit && <span className="text-sm text-gray-400 ml-1">{card.unit}</span>}
          </div>
          <div className="text-sm text-gray-400">{card.label}</div>
          {/* SOW-079 REQ-M6: Secondary value (planned duration) */}
          {card.subValue && (
            <div className="text-xs text-gray-500 mt-1">{card.subValue}</div>
          )}
        </div>
      ))}
    </div>
  );
}

export type { MetricsCardsProps };
