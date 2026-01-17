/**
 * SOW-110: Subnet Selector Component (REQ-10)
 *
 * Dropdown for selecting network subnet to scan for cameras.
 */

import { type Subnet } from '../../hooks/useCameraDiscovery';

export interface SubnetSelectorProps {
  subnets: Subnet[];
  selectedSubnet: string | null;
  customSubnet: string;
  onSelect: (subnet: string) => void;
  onCustomChange: (value: string) => void;
  disabled?: boolean;
}

export function SubnetSelector({
  subnets,
  selectedSubnet,
  customSubnet,
  onSelect,
  onCustomChange,
  disabled = false,
}: SubnetSelectorProps) {
  const isCustom = selectedSubnet === 'custom';

  return (
    <div className="flex items-center gap-2">
      <label className="text-gray-400 text-sm">Subnet:</label>

      <select
        value={selectedSubnet || ''}
        onChange={(e) => onSelect(e.target.value)}
        disabled={disabled}
        className="bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm
                   focus:outline-none focus:ring-2 focus:ring-blue-500
                   disabled:opacity-50 disabled:cursor-not-allowed"
        data-testid="subnet-select"
      >
        <option value="">Select network...</option>
        {subnets.map((s) => (
          <option key={s.subnet} value={s.subnet}>
            {s.subnet}.x ({s.interface})
          </option>
        ))}
        <option value="custom">Custom...</option>
      </select>

      {isCustom && (
        <input
          type="text"
          value={customSubnet}
          onChange={(e) => onCustomChange(e.target.value)}
          placeholder="192.168.1"
          disabled={disabled}
          className="w-32 bg-gray-700 border border-gray-600 rounded px-3 py-1.5 text-sm
                     focus:outline-none focus:ring-2 focus:ring-blue-500
                     disabled:opacity-50"
          data-testid="custom-subnet-input"
        />
      )}
    </div>
  );
}
