export type TrafficType = 'tcp' | 'udp' | 'bidirectional';
export type BandwidthMode = 'maximum' | 'fixed' | 'percentage';
export type TrafficPattern = 'constant' | 'ramp' | 'burst';

export interface LoadTestConfig {
  trafficType: TrafficType;
  durationSeconds: number;
  bandwidthMode: BandwidthMode;
  bandwidthValue: number;
  parallelStreams: number;
  ports: string[];
  trafficPattern: TrafficPattern;
}

export interface ConfigPanelProps {
  config: LoadTestConfig;
  onChange: (config: LoadTestConfig) => void;
  disabled?: boolean;
}

const PORTS = ['Tether', 'Port 1', 'Port 2', 'Port 3', 'Port 4', 'Port 5'];
const DURATIONS = [
  { label: '10s', value: 10 },
  { label: '2min', value: 120 },
  { label: '5min', value: 300 },
  { label: '10min', value: 600 },
  { label: '1hr', value: 3600 },
  { label: '2hr', value: 7200 },
];

export function ConfigPanel({ config, onChange, disabled = false }: ConfigPanelProps) {
  const updateConfig = (updates: Partial<LoadTestConfig>) => {
    onChange({ ...config, ...updates });
  };

  const togglePort = (port: string) => {
    const newPorts = config.ports.includes(port)
      ? config.ports.filter((p) => p !== port)
      : [...config.ports, port];
    updateConfig({ ports: newPorts });
  };

  return (
    <div className="grid grid-cols-2 gap-4">
      {/* Traffic Type */}
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">TRAFFIC TYPE</h3>
        <div className="space-y-2">
          {(['tcp', 'udp', 'bidirectional'] as TrafficType[]).map((type) => (
            <label
              key={type}
              className={`flex items-center gap-3 p-2 rounded cursor-pointer min-h-[44px] ${!disabled ? 'hover:bg-white/5' : ''}`}
            >
              <input
                type="radio"
                name="trafficType"
                value={type}
                checked={config.trafficType === type}
                onChange={() => updateConfig({ trafficType: type })}
                disabled={disabled}
                className="w-5 h-5 accent-blue-500"
              />
              <span className="capitalize">{type === 'tcp' ? 'TCP (reliable)' : type === 'udp' ? 'UDP (real-time)' : 'Bidirectional'}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Duration */}
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">TEST DURATION</h3>
        <div className="grid grid-cols-3 gap-2">
          {DURATIONS.map(({ label, value }) => (
            <button
              key={value}
              type="button"
              onClick={() => updateConfig({ durationSeconds: value })}
              disabled={disabled}
              className={`
                min-h-[44px] px-3 py-2 rounded-lg font-medium
                transition-colors focus-ring
                ${config.durationSeconds === value ? 'bg-blue-600 text-white' : 'bg-gray-700 hover:bg-gray-600'}
                ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
              `}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Bandwidth Target */}
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">BANDWIDTH TARGET</h3>
        <div className="space-y-2">
          {(['maximum', 'fixed', 'percentage'] as BandwidthMode[]).map((mode) => (
            <label
              key={mode}
              className={`flex items-center gap-3 p-2 rounded cursor-pointer min-h-[44px] ${!disabled ? 'hover:bg-white/5' : ''}`}
            >
              <input
                type="radio"
                name="bandwidthMode"
                value={mode}
                checked={config.bandwidthMode === mode}
                onChange={() => updateConfig({ bandwidthMode: mode })}
                disabled={disabled}
                className="w-5 h-5 accent-blue-500"
              />
              <span className="capitalize">
                {mode === 'maximum' ? 'Maximum (saturate)' : mode === 'fixed' ? 'Fixed rate' : 'Percentage'}
              </span>
            </label>
          ))}
        </div>
      </div>

      {/* Streams */}
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">PARALLEL STREAMS</h3>
        <div className="flex items-center justify-center gap-4 py-4">
          <button
            type="button"
            onClick={() => updateConfig({ parallelStreams: Math.max(1, config.parallelStreams - 1) })}
            disabled={disabled || config.parallelStreams <= 1}
            className="w-12 h-12 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold text-xl focus-ring disabled:opacity-50"
            aria-label="Decrease streams"
          >
            ◄
          </button>
          <span className="text-3xl font-bold w-16 text-center">{config.parallelStreams}</span>
          <button
            type="button"
            onClick={() => updateConfig({ parallelStreams: Math.min(8, config.parallelStreams + 1) })}
            disabled={disabled || config.parallelStreams >= 8}
            className="w-12 h-12 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold text-xl focus-ring disabled:opacity-50"
            aria-label="Increase streams"
          >
            ►
          </button>
        </div>
        <p className="text-sm text-gray-400 text-center">Per port (more = better saturation)</p>
      </div>

      {/* Ports */}
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">PORTS TO TEST</h3>
        <div className="grid grid-cols-3 gap-2">
          {PORTS.map((port) => (
            <label
              key={port}
              className={`flex items-center gap-2 p-2 rounded cursor-pointer min-h-[44px] ${!disabled ? 'hover:bg-white/5' : ''}`}
            >
              <input
                type="checkbox"
                checked={config.ports.includes(port)}
                onChange={() => togglePort(port)}
                disabled={disabled}
                className="w-5 h-5 accent-blue-500"
              />
              <span>{port}</span>
            </label>
          ))}
        </div>
        <div className="flex gap-2 mt-2">
          <button
            type="button"
            onClick={() => updateConfig({ ports: [...PORTS] })}
            disabled={disabled}
            className="flex-1 py-2 text-sm bg-gray-700 rounded hover:bg-gray-600 focus-ring"
          >
            Select All
          </button>
          <button
            type="button"
            onClick={() => updateConfig({ ports: [] })}
            disabled={disabled}
            className="flex-1 py-2 text-sm bg-gray-700 rounded hover:bg-gray-600 focus-ring"
          >
            Clear All
          </button>
        </div>
      </div>

      {/* Traffic Pattern */}
      <div className="bg-card border border-card-border rounded-lg p-4">
        <h3 className="font-bold mb-3 border-b border-gray-700 pb-2">TRAFFIC PATTERN</h3>
        <div className="space-y-2">
          {(['constant', 'ramp', 'burst'] as TrafficPattern[]).map((pattern) => (
            <label
              key={pattern}
              className={`flex items-center gap-3 p-2 rounded cursor-pointer min-h-[44px] ${!disabled ? 'hover:bg-white/5' : ''}`}
            >
              <input
                type="radio"
                name="trafficPattern"
                value={pattern}
                checked={config.trafficPattern === pattern}
                onChange={() => updateConfig({ trafficPattern: pattern })}
                disabled={disabled}
                className="w-5 h-5 accent-blue-500"
              />
              <span className="capitalize">
                {pattern === 'constant' ? 'Constant (steady)' : pattern === 'ramp' ? 'Ramp up (0→100%)' : 'Burst (spike every 5s)'}
              </span>
            </label>
          ))}
        </div>
      </div>
    </div>
  );
}
