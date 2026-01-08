export type PortStatus = 'pending' | 'testing' | 'pass' | 'fail' | 'skipped';

export interface DiagramPanelProps {
  tetherStatus: PortStatus;
  portStatuses: PortStatus[];
}

const STATUS_ICONS: Record<PortStatus, { icon: string; color: string }> = {
  pending: { icon: '○', color: 'text-gray-500' },
  testing: { icon: '▶', color: 'text-blue-500' },
  pass: { icon: '✓', color: 'text-green-500' },
  fail: { icon: '✗', color: 'text-red-500' },
  skipped: { icon: '⊘', color: 'text-yellow-500' },
};

export function DiagramPanel({ tetherStatus, portStatuses }: DiagramPanelProps) {
  const tetherConfig = STATUS_ICONS[tetherStatus];

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-6"
      aria-label="Test setup diagram"
      role="img"
    >
      <h2 className="text-center text-xl font-bold mb-6">TETHER & BRIX MODULE TEST</h2>

      <div className="flex items-center justify-center gap-4">
        {/* Tester Box */}
        <div className="w-24 h-20 border-2 border-blue-500 rounded-lg flex items-center justify-center bg-blue-500/10">
          <span className="font-bold text-sm">TESTER</span>
        </div>

        {/* Fiber Tether Connection */}
        <div className="flex flex-col items-center">
          <div className="flex items-center gap-1">
            <div className="w-16 h-1 bg-yellow-500" />
            <span className="text-xs px-2 py-1 bg-yellow-500/20 rounded">FIBER TETHER</span>
            <div className="w-16 h-1 bg-yellow-500" />
          </div>
          <span className={`text-sm mt-1 ${tetherConfig.color}`}>
            {tetherConfig.icon} {tetherStatus === 'pass' ? 'OK' : tetherStatus.toUpperCase()}
          </span>
        </div>

        {/* Brix Module Box */}
        <div className="border-2 border-green-500 rounded-lg p-4 bg-green-500/10">
          <span className="font-bold text-sm block text-center mb-2">BRIX MODULE</span>
          <div className="flex gap-2">
            {portStatuses.map((status, idx) => {
              const config = STATUS_ICONS[status];
              return (
                <div
                  key={idx}
                  className={`w-[60px] h-[60px] border border-gray-600 rounded flex flex-col items-center justify-center ${
                    status === 'testing' ? 'bg-blue-500/20' : ''
                  }`}
                  aria-label={`Port ${idx + 1}: ${status}`}
                >
                  <span className="text-xs text-gray-400">P{idx + 1}</span>
                  <span className={`text-lg ${config.color}`}>{config.icon}</span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
