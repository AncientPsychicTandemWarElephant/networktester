export type PortStatus = 'pending' | 'testing' | 'pass' | 'fail' | 'skipped';

export interface PortResult {
  port: string;
  link: 'UP' | 'DOWN' | '--';
  speed: string;
  throughput: string;
  status: PortStatus;
}

export interface PortStatusTableProps {
  results: PortResult[];
}

const STATUS_CONFIG: Record<PortStatus, { icon: string; color: string; text: string }> = {
  pending: { icon: '○', color: 'text-gray-500', text: 'PENDING' },
  testing: { icon: '▶', color: 'text-blue-500', text: 'TESTING...' },
  pass: { icon: '✓', color: 'text-green-500', text: 'PASS' },
  fail: { icon: '✗', color: 'text-red-500', text: 'FAIL' },
  skipped: { icon: '⊘', color: 'text-yellow-500', text: 'SKIPPED' },
};

export function PortStatusTable({ results }: PortStatusTableProps) {
  return (
    <div className="bg-card border border-card-border rounded-lg p-4">
      <h3 className="font-bold mb-4">PORT STATUS</h3>
      <div className="overflow-hidden rounded-lg border border-gray-700">
        <table className="w-full text-sm" role="table" aria-label="Port test results">
          <thead className="bg-gray-800">
            <tr>
              <th className="w-[120px] px-4 py-2 text-left">PORT</th>
              <th className="w-[100px] px-4 py-2 text-left">LINK</th>
              <th className="w-[100px] px-4 py-2 text-left">SPEED</th>
              <th className="w-[120px] px-4 py-2 text-left">THROUGHPUT</th>
              <th className="w-[200px] px-4 py-2 text-left">STATUS</th>
            </tr>
          </thead>
          <tbody>
            {results.map((result, idx) => {
              const config = STATUS_CONFIG[result.status];
              return (
                <tr
                  key={result.port}
                  className={`border-t border-gray-700 ${
                    result.status === 'testing' ? 'bg-blue-500/10' : ''
                  }`}
                  aria-label={`${result.port}: ${config.text}`}
                >
                  <td className="px-4 py-2 font-medium">{result.port}</td>
                  <td
                    className={`px-4 py-2 ${result.link === 'UP' ? 'text-green-500' : result.link === 'DOWN' ? 'text-red-500' : 'text-gray-500'}`}
                  >
                    {result.link}
                  </td>
                  <td className="px-4 py-2">{result.speed}</td>
                  <td className="px-4 py-2">{result.throughput}</td>
                  <td className={`px-4 py-2 ${config.color}`}>
                    <span className="flex items-center gap-2">
                      <span>{config.icon}</span>
                      <span>{config.text}</span>
                    </span>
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
