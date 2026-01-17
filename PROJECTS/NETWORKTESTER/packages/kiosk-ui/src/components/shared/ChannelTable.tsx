// SOW-027: Shared Channel Table Component
// Flexible table for displaying channel status across different test types

import type { ReactNode } from 'react';

// Generic row data - each test type provides its own row shape
export interface ChannelTableRow {
  channel: string;
  [key: string]: unknown;
}

// Column definition with optional custom renderer
export interface ChannelTableColumn<T extends ChannelTableRow = ChannelTableRow> {
  key: string;
  label: string;
  width?: string;
  align?: 'left' | 'center' | 'right';
  render?: (row: T, rowIndex: number) => ReactNode;
}

export interface ChannelTableProps<T extends ChannelTableRow = ChannelTableRow> {
  rows: T[];
  columns: ChannelTableColumn<T>[];
  title?: string;
  onRowClick?: (row: T, index: number) => void;
  getRowClassName?: (row: T, index: number) => string;
  footer?: ReactNode;
  emptyMessage?: string;
  testIdPrefix?: string;
}

export function ChannelTable<T extends ChannelTableRow>({
  rows,
  columns,
  title = 'CHANNEL STATUS',
  onRowClick,
  getRowClassName,
  footer,
  emptyMessage = 'No channels configured',
  testIdPrefix = 'channel',
}: ChannelTableProps<T>) {
  const alignClass = (align?: string) => {
    switch (align) {
      case 'center':
        return 'text-center';
      case 'right':
        return 'text-right';
      default:
        return 'text-left';
    }
  };

  const renderCell = (row: T, column: ChannelTableColumn<T>, rowIndex: number) => {
    if (column.render) {
      return column.render(row, rowIndex);
    }
    const value = row[column.key];
    if (value === null || value === undefined) {
      return <span className="text-gray-500">-</span>;
    }
    return String(value);
  };

  return (
    <div
      className="bg-card border border-card-border rounded-lg p-4"
      data-testid={`${testIdPrefix}-table`}
    >
      {title && <h3 className="font-bold mb-4">{title}</h3>}

      <div className="overflow-hidden rounded-lg border border-gray-700">
        <table
          className="w-full text-base"
          role="table"
          aria-label={title || 'Channel table'}
        >
          <thead className="bg-gray-800">
            <tr>
              {columns.map((col) => (
                <th
                  key={col.key}
                  className={`px-4 py-2 ${alignClass(col.align)}`}
                  style={col.width ? { width: col.width } : undefined}
                >
                  {col.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-6 text-center text-gray-500"
                >
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              rows.map((row, rowIndex) => {
                const customClass = getRowClassName?.(row, rowIndex) || '';
                const isClickable = !!onRowClick;

                return (
                  <tr
                    key={row.channel}
                    className={`border-t border-gray-700 ${customClass} ${
                      isClickable ? 'cursor-pointer hover:bg-white/5' : ''
                    }`}
                    onClick={isClickable ? () => onRowClick(row, rowIndex) : undefined}
                    role={isClickable ? 'button' : undefined}
                    tabIndex={isClickable ? 0 : undefined}
                    onKeyDown={
                      isClickable
                        ? (e) => {
                            if (e.key === 'Enter' || e.key === ' ') {
                              e.preventDefault();
                              onRowClick(row, rowIndex);
                            }
                          }
                        : undefined
                    }
                    aria-label={`${row.channel}`}
                    data-testid={`${testIdPrefix}-row-${rowIndex + 1}`}
                  >
                    {columns.map((col) => (
                      <td
                        key={col.key}
                        className={`px-4 py-2 ${alignClass(col.align)}`}
                      >
                        {renderCell(row, col, rowIndex)}
                      </td>
                    ))}
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {footer && <div className="mt-3">{footer}</div>}
    </div>
  );
}

// Pre-defined column helpers for common use cases

// Status column with icon and color
export interface StatusConfig {
  icon: string;
  color: string;
  text: string;
}

export function createStatusRenderer<T extends ChannelTableRow>(
  getStatus: (row: T) => StatusConfig
) {
  return (row: T) => {
    const config = getStatus(row);
    return (
      <span className={`flex items-center gap-2 ${config.color}`}>
        <span>{config.icon}</span>
        <span>{config.text}</span>
      </span>
    );
  };
}

// Progress bar column
export function createProgressRenderer<T extends ChannelTableRow>(
  getValue: (row: T) => number,
  getColor?: (row: T) => string,
  showLabel?: boolean
) {
  return (row: T) => {
    const value = getValue(row);
    const color = getColor?.(row) || 'bg-blue-500';

    return (
      <div className="flex items-center gap-2">
        <div className="flex-1 h-3 bg-gray-700 rounded overflow-hidden">
          <div
            className={`h-full transition-all duration-100 ${color}`}
            style={{ width: `${Math.min(value, 100)}%` }}
          />
        </div>
        {showLabel && (
          <span className="text-sm font-mono w-[40px] text-right text-white">
            {value}%
          </span>
        )}
      </div>
    );
  };
}

// Throughput column with unit
export function createThroughputRenderer<T extends ChannelTableRow>(
  getValue: (row: T) => number | null | undefined,
  getColor?: (row: T) => string
) {
  return (row: T) => {
    const value = getValue(row);
    const color = getColor?.(row) || 'text-white';

    if (value === null || value === undefined || value === 0) {
      return <span className="text-gray-500">-</span>;
    }

    return (
      <span className={`font-mono ${color}`}>
        {value >= 1000 ? `${(value / 1000).toFixed(1)}G` : `${value}M`}bps
      </span>
    );
  };
}
