import type { InterfaceMapping } from './types';

export interface InterfaceTableProps {
  interfaces: InterfaceMapping[];
  onRefresh: () => void;
  isLoading?: boolean;
}

export function InterfaceTable({ interfaces, onRefresh, isLoading = false }: InterfaceTableProps) {
  return (
    <div className="space-y-3" data-testid="interface-table">
      <h4 className="font-bold">INTERFACE MAPPING</h4>
      <div className="overflow-x-auto">
        <table className="w-full text-left" role="grid" aria-label="Interface mapping">
          <thead>
            <tr className="border-b border-gray-700">
              <th className="py-3 px-2">Logical</th>
              <th className="py-3 px-2">Interface</th>
              <th className="py-3 px-2">IP</th>
              <th className="py-3 px-2">Status</th>
              <th className="py-3 px-2">Speed</th>
            </tr>
          </thead>
          <tbody>
            {interfaces.length === 0 ? (
              <tr>
                <td colSpan={5} className="py-8 text-center text-gray-500">
                  No interfaces configured
                </td>
              </tr>
            ) : (
              interfaces.map((iface) => (
                <tr
                  key={iface.logicalPort}
                  className="border-b border-gray-700/50 min-h-[56px]"
                  data-testid={`interface-row-${iface.logicalPort.toLowerCase().replace(/\s+/g, '-')}`}
                >
                  <td className="py-3 px-2 font-medium">{iface.logicalPort}</td>
                  <td className="py-3 px-2 font-mono">{iface.interfaceName}</td>
                  <td className="py-3 px-2 font-mono">{iface.ip}</td>
                  <td className="py-3 px-2">
                    <span
                      className={`inline-flex items-center gap-1 ${
                        iface.status === 'up' ? 'text-green-500' : 'text-red-500'
                      }`}
                    >
                      ● {iface.status.toUpperCase()}
                    </span>
                  </td>
                  <td className="py-3 px-2">{iface.status === 'up' ? iface.speed : '--'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
      <button
        type="button"
        onClick={onRefresh}
        disabled={isLoading}
        className="w-full min-h-[60px] px-4 py-3 rounded-lg bg-gray-700 hover:bg-gray-600 font-bold focus-ring disabled:opacity-50"
        aria-label="Refresh interfaces"
        data-testid="refresh-interfaces-button"
      >
        {isLoading ? 'REFRESHING...' : 'REFRESH INTERFACES'}
      </button>
    </div>
  );
}
