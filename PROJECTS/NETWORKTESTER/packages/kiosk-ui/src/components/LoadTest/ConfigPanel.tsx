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
    <div className="h-full flex gap-4">
      {/* Left Column - Config Options */}
      <div className="w-1/2 flex flex-col gap-3">
        {/* Traffic Type & Pattern Row */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-card border border-card-border rounded-lg p-3">
            <label className="block font-bold text-sm text-gray-400 mb-2">TRAFFIC TYPE</label>
            <select
              value={config.trafficType}
              onChange={(e) => updateConfig({ trafficType: e.target.value as TrafficType })}
              disabled={disabled}
              className="w-full h-[44px] px-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="tcp">TCP (reliable)</option>
              <option value="udp">UDP (real-time)</option>
              <option value="bidirectional">Bidirectional</option>
            </select>
          </div>

          <div className="bg-card border border-card-border rounded-lg p-3">
            <label className="block font-bold text-sm text-gray-400 mb-2">PATTERN</label>
            <select
              value={config.trafficPattern}
              onChange={(e) => updateConfig({ trafficPattern: e.target.value as TrafficPattern })}
              disabled={disabled}
              className="w-full h-[44px] px-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="constant">Constant (steady)</option>
              <option value="ramp">Ramp up (0-100%)</option>
              <option value="burst">Burst (spike every 5s)</option>
            </select>
          </div>
        </div>

        {/* Bandwidth */}
        <div className="bg-card border border-card-border rounded-lg p-3">
          <label className="block font-bold text-sm text-gray-400 mb-2">BANDWIDTH TARGET</label>
          <div className="flex gap-3 items-center">
            <select
              value={config.bandwidthMode}
              onChange={(e) => updateConfig({ bandwidthMode: e.target.value as BandwidthMode })}
              disabled={disabled}
              className="flex-1 h-[44px] px-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="maximum">Maximum (saturate)</option>
              <option value="fixed">Fixed Mbps</option>
              <option value="percentage">% of link</option>
            </select>
            {config.bandwidthMode !== 'maximum' && (
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  min="1"
                  max={config.bandwidthMode === 'percentage' ? 100 : 10000}
                  value={config.bandwidthValue}
                  onChange={(e) => updateConfig({ bandwidthValue: Math.max(1, parseInt(e.target.value, 10) || 100) })}
                  disabled={disabled}
                  className="w-24 h-[44px] px-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <span className="text-gray-400 text-sm w-12">{config.bandwidthMode === 'percentage' ? '%' : 'Mbps'}</span>
              </div>
            )}
          </div>
        </div>

        {/* Duration */}
        <div className="bg-card border border-card-border rounded-lg p-3">
          <label className="block font-bold text-sm text-gray-400 mb-2">DURATION</label>
          <div className="grid grid-cols-6 gap-2">
            {DURATIONS.map(({ label, value }) => (
              <button
                key={value}
                type="button"
                onClick={() => updateConfig({ durationSeconds: value })}
                disabled={disabled}
                className={`
                  h-[44px] px-2 rounded-lg font-medium text-sm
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

        {/* Parallel Streams */}
        <div className="bg-card border border-card-border rounded-lg p-3">
          <label className="block font-bold text-sm text-gray-400 mb-2">PARALLEL STREAMS (per port)</label>
          <div className="flex items-center justify-center gap-4">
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
        </div>
      </div>

      {/* Right Column - Port Selection */}
      <div className="w-1/2 bg-card border border-card-border rounded-lg p-4 flex flex-col">
        <label className="block font-bold text-sm text-gray-400 mb-3">PORTS TO TEST</label>
        <div className="flex-1 grid grid-cols-2 gap-2 content-start">
          {PORTS.map((port) => (
            <label
              key={port}
              className={`
                flex items-center gap-3 p-3 rounded-lg cursor-pointer text-base
                border transition-colors
                ${config.ports.includes(port)
                  ? 'border-blue-500 bg-blue-500/10'
                  : 'border-gray-700 hover:bg-white/5'
                }
                ${disabled ? 'opacity-50 cursor-not-allowed' : ''}
              `}
            >
              <input
                type="checkbox"
                checked={config.ports.includes(port)}
                onChange={() => togglePort(port)}
                disabled={disabled}
                className="w-5 h-5 accent-blue-500"
              />
              <span className="font-medium">{port}</span>
            </label>
          ))}
        </div>
        <div className="flex gap-2 mt-3 pt-3 border-t border-gray-700">
          <button
            type="button"
            onClick={() => updateConfig({ ports: [...PORTS] })}
            disabled={disabled}
            className="flex-1 py-2 text-sm bg-gray-700 rounded-lg hover:bg-gray-600 focus-ring font-medium"
          >
            SELECT ALL
          </button>
          <button
            type="button"
            onClick={() => updateConfig({ ports: [] })}
            disabled={disabled}
            className="flex-1 py-2 text-sm bg-gray-700 rounded-lg hover:bg-gray-600 focus-ring font-medium"
          >
            CLEAR ALL
          </button>
        </div>

        {/* Config Summary */}
        <div className="mt-3 pt-3 border-t border-gray-700 text-sm text-gray-400">
          <p><strong>{config.ports.length}</strong> port{config.ports.length !== 1 ? 's' : ''} selected</p>
          <p className="mt-1">
            {config.trafficType.toUpperCase()} • {config.trafficPattern} •{' '}
            {config.bandwidthMode === 'maximum' ? 'Max bandwidth' : `${config.bandwidthValue} ${config.bandwidthMode === 'percentage' ? '%' : 'Mbps'}`}
          </p>
        </div>
      </div>
    </div>
  );
}
