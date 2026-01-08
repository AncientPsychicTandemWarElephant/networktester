export type DeviceStatus = 'online' | 'degraded' | 'offline' | 'unknown';

export interface DeviceResult {
  ip: string;
  name: string;
  type: string;
  status: DeviceStatus;
  pingMs: number | null;
  ports: { port: number; open: boolean }[];
}

export interface DeviceTableProps {
  devices: DeviceResult[];
  selectedIp: string | null;
  onSelect: (ip: string | null) => void;
  scanning?: boolean;
}

const STATUS_CONFIG: Record<DeviceStatus, { icon: string; color: string }> = {
  online: { icon: '●', color: 'text-green-500' },
  degraded: { icon: '◐', color: 'text-yellow-500' },
  offline: { icon: '○', color: 'text-red-500' },
  unknown: { icon: '⚠', color: 'text-orange-500' },
};

function formatPorts(ports: { port: number; open: boolean }[]): string {
  if (ports.length === 0) return '--';
  return ports
    .map((p) => `${p.port}${p.open ? '✓' : '✗'}`)
    .join(' ');
}

export function DeviceTable({
  devices,
  selectedIp,
  onSelect,
  scanning = false,
}: DeviceTableProps) {
  const handleRowClick = (ip: string) => {
    if (selectedIp === ip) {
      onSelect(null);
    } else {
      onSelect(ip);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent, ip: string) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      handleRowClick(ip);
    }
  };

  return (
    <div className="bg-card border border-card-border rounded-lg overflow-hidden">
      <div className="max-h-[400px] overflow-y-auto">
        <table
          className="w-full text-sm"
          role="grid"
          aria-label="Network devices"
        >
          <thead className="bg-gray-800 sticky top-0">
            <tr>
              <th className="w-[80px] px-3 py-3 text-left">STATUS</th>
              <th className="w-[150px] px-3 py-3 text-left">IP ADDRESS</th>
              <th className="w-[250px] px-3 py-3 text-left">DEVICE NAME</th>
              <th className="w-[100px] px-3 py-3 text-left">TYPE</th>
              <th className="w-[80px] px-3 py-3 text-left">PING</th>
              <th className="w-[200px] px-3 py-3 text-left">PORTS</th>
            </tr>
          </thead>
          <tbody>
            {devices.map((device) => {
              const config = STATUS_CONFIG[device.status];
              const isSelected = selectedIp === device.ip;

              return (
                <tr
                  key={device.ip}
                  onClick={() => handleRowClick(device.ip)}
                  onKeyDown={(e) => handleKeyDown(e, device.ip)}
                  tabIndex={0}
                  role="row"
                  aria-selected={isSelected}
                  aria-label={`${device.name}, ${device.ip}, ${device.status}`}
                  className={`
                    min-h-[60px] border-t border-gray-700 cursor-pointer
                    transition-colors focus-ring
                    ${isSelected ? 'bg-blue-500/20' : 'hover:bg-white/5'}
                    ${scanning && device.status === 'offline' ? 'animate-pulse' : ''}
                  `}
                >
                  <td className="px-3 py-4">
                    <span className="flex items-center gap-1">
                      {isSelected && (
                        <span className="text-blue-500 font-bold">►►</span>
                      )}
                      <span className={config.color}>{config.icon}</span>
                    </span>
                  </td>
                  <td className="px-3 py-4 font-mono">{device.ip}</td>
                  <td className="px-3 py-4">{device.name}</td>
                  <td className="px-3 py-4 text-gray-400">{device.type}</td>
                  <td className="px-3 py-4">
                    {device.pingMs !== null ? `${device.pingMs}ms` : '--'}
                  </td>
                  <td className="px-3 py-4 font-mono text-xs">
                    {formatPorts(device.ports)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
