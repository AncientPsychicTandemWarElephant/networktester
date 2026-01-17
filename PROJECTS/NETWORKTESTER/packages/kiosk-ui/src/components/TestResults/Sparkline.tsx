// SOW-082: Lightweight SVG sparkline component for inline plots

export interface SparklineProps {
  data: number[];              // Values to plot
  width?: number;              // Default 300
  height?: number;             // Default 40
  color?: string;              // Default "rgb(59, 130, 246)" (blue-500)
  highlightMax?: boolean;      // Show max point in red
  className?: string;
}

export function Sparkline({
  data,
  width = 300,
  height = 40,
  color = 'rgb(59, 130, 246)',
  highlightMax = false,
  className = '',
}: SparklineProps): JSX.Element {
  if (!data || data.length === 0) {
    return <div className={`w-full bg-gray-800 rounded ${className}`} style={{ height }} />;
  }

  const max = Math.max(...data);
  const min = Math.min(...data);
  const range = max - min || 1;

  // Generate SVG path
  const points = data.map((v, i) => {
    const x = (i / (data.length - 1)) * width;
    const y = height - ((v - min) / range) * (height - 4) - 2;
    return `${x},${y}`;
  });

  const pathD = `M ${points.join(' L ')}`;

  return (
    <svg
      width={width}
      height={height}
      className={`bg-gray-800 rounded ${className}`}
      data-testid="sparkline"
    >
      <path
        d={pathD}
        fill="none"
        stroke={color}
        strokeWidth="1.5"
      />
      {highlightMax && (
        <circle
          cx={(data.indexOf(max) / (data.length - 1)) * width}
          cy={height - ((max - min) / range) * (height - 4) - 2}
          r="3"
          fill="rgb(239, 68, 68)"
        />
      )}
    </svg>
  );
}
