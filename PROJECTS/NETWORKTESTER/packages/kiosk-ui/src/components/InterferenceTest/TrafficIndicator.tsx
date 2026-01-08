import { memo } from 'react';

export interface TrafficIndicatorProps {
  level: number;
  isActive: boolean;
  linkSpeedMbps: number;
}

export const TrafficIndicator = memo(function TrafficIndicator({
  level,
  isActive,
  linkSpeedMbps,
}: TrafficIndicatorProps) {
  const bandwidthMbps = Math.round((level / 100) * linkSpeedMbps);

  return (
    <div className="bg-card border border-card-border rounded-lg p-3">
      <div className="flex items-center justify-between mb-2">
        <h3 className="font-bold text-sm text-gray-400">TRAFFIC STATUS</h3>
        <span className={`flex items-center gap-2 text-sm font-bold ${isActive ? 'text-green-400' : 'text-gray-500'}`}>
          <span className={`w-3 h-3 rounded-full ${isActive ? 'bg-green-500 animate-pulse' : 'bg-gray-600'}`} />
          {isActive ? 'INJECTING' : 'IDLE'}
        </span>
      </div>

      {/* Traffic visualization */}
      <div className="relative h-8 bg-gray-800 rounded-lg overflow-hidden">
        {/* Base throughput bar */}
        <div
          className={`absolute inset-y-0 left-0 transition-all duration-300 ${
            isActive ? 'bg-blue-600' : 'bg-gray-700'
          }`}
          style={{ width: `${level}%` }}
        />

        {/* Animated packets when active */}
        {isActive && level > 0 && (
          <>
            <div
              className="absolute inset-y-1 w-4 bg-blue-400 rounded animate-traffic-flow opacity-80"
              style={{ animationDuration: `${Math.max(0.3, 2 - level / 50)}s` }}
            />
            <div
              className="absolute inset-y-1 w-4 bg-blue-400 rounded animate-traffic-flow opacity-60"
              style={{ animationDuration: `${Math.max(0.3, 2 - level / 50)}s`, animationDelay: '0.3s' }}
            />
            <div
              className="absolute inset-y-1 w-4 bg-blue-400 rounded animate-traffic-flow opacity-40"
              style={{ animationDuration: `${Math.max(0.3, 2 - level / 50)}s`, animationDelay: '0.6s' }}
            />
          </>
        )}

        {/* Throughput text overlay */}
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="font-mono font-bold text-white drop-shadow-lg">
            {isActive ? `${bandwidthMbps} Mbps` : '0 Mbps'}
          </span>
        </div>
      </div>

      {/* Scale markers */}
      <div className="flex justify-between text-xs text-gray-500 mt-1 px-1">
        <span>0</span>
        <span>{Math.round(linkSpeedMbps / 4)}</span>
        <span>{Math.round(linkSpeedMbps / 2)}</span>
        <span>{Math.round((linkSpeedMbps * 3) / 4)}</span>
        <span>{linkSpeedMbps} Mbps</span>
      </div>
    </div>
  );
});
