// SOW-063: Print Header Component
// Only visible when printing - shows report title and metadata

interface PrintHeaderProps {
  assetId?: string;
  deviceType?: string;
  testType: string;
}

export function PrintHeader({ assetId, deviceType, testType }: PrintHeaderProps) {
  const generatedAt = new Date().toLocaleString();

  return (
    <div
      data-print-only
      className="print-header hidden print:block mb-4 pb-4 border-b-2 border-black"
    >
      <h1 className="text-2xl font-bold mb-2">NETWORKTESTER REPORT</h1>
      <div className="text-sm space-y-1">
        <p>Generated: {generatedAt}</p>
        <p>
          Test Type: <span className="font-bold capitalize">{testType}</span>
          {assetId && (
            <>
              {' | '}Asset: <span className="font-bold">{assetId}</span>
            </>
          )}
          {deviceType && (
            <>
              {' | '}Device: <span className="font-bold">{deviceType}</span>
            </>
          )}
        </p>
      </div>
    </div>
  );
}

export type { PrintHeaderProps };
