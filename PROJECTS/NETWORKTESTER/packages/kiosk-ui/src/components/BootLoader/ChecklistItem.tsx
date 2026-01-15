/**
 * SOW-069: Checklist Item Component for Boot Status
 */

import type { ChecklistItemProps } from './types';

function Spinner() {
  return (
    <svg
      className="animate-spin h-5 w-5 text-yellow-500"
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle
        className="opacity-25"
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="4"
      />
      <path
        className="opacity-75"
        fill="currentColor"
        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
      />
    </svg>
  );
}

function StatusIcon({ status }: { status: ChecklistItemProps['status'] }) {
  switch (status) {
    case 'pass':
      return <span className="text-green-500 text-xl">&#10003;</span>;
    case 'fail':
      return <span className="text-red-500 text-xl">&#10007;</span>;
    case 'warn':
      return <span className="text-yellow-500 text-xl">&#9888;</span>;
    case 'skip':
      return <span className="text-gray-500 text-xl">&#8212;</span>;
    case 'checking':
      return <Spinner />;
    default:
      return <span className="text-gray-600 text-xl">&#9675;</span>;
  }
}

export function ChecklistItem({ id, name, status, message, value }: ChecklistItemProps) {
  const statusColors = {
    pending: 'text-gray-500',
    checking: 'text-yellow-500',
    pass: 'text-green-500',
    fail: 'text-red-500',
    warn: 'text-yellow-500',
    skip: 'text-gray-500',
  };

  return (
    <div
      className="flex items-center gap-3 py-2"
      data-testid={`boot-check-${id}`}
    >
      <div className="w-6 flex justify-center">
        <StatusIcon status={status} />
      </div>
      <span className="text-gray-300 flex-1">{name}</span>
      <span className="text-gray-500 text-sm">
        {'.'.repeat(20)}
      </span>
      {value !== undefined ? (
        <span className={`font-mono text-sm ${statusColors[status]}`}>
          {value}
        </span>
      ) : message ? (
        <span className={`text-sm ${statusColors[status]}`}>
          {message}
        </span>
      ) : (
        <span className={`text-sm ${statusColors[status]}`}>
          {status === 'pass' ? 'OK' : status === 'fail' ? 'FAIL' : status === 'checking' ? '...' : ''}
        </span>
      )}
    </div>
  );
}
