/**
 * SOW-113: Touch-Friendly Subnet Selector Component (REQ-6)
 *
 * Custom dropdown with large touch-friendly options displayed as a modal overlay.
 */

import { useState } from 'react';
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
  const [isOpen, setIsOpen] = useState(false);
  const [showCustomInput, setShowCustomInput] = useState(false);
  const [tempCustomValue, setTempCustomValue] = useState(customSubnet);

  const selectedInfo = subnets.find(s => s.subnet === selectedSubnet);
  const displayValue = selectedSubnet === 'custom'
    ? customSubnet || 'Custom'
    : selectedInfo
      ? `${selectedInfo.subnet}.x`
      : 'Select subnet...';
  const displayInterface = selectedSubnet === 'custom'
    ? ''
    : selectedInfo?.interface || '';

  const handleSelect = (subnet: string) => {
    if (subnet === 'custom') {
      setShowCustomInput(true);
      setTempCustomValue(customSubnet);
    } else {
      onSelect(subnet);
      setIsOpen(false);
    }
  };

  const handleCustomConfirm = () => {
    onCustomChange(tempCustomValue);
    onSelect('custom');
    setShowCustomInput(false);
    setIsOpen(false);
  };

  const handleCustomCancel = () => {
    setShowCustomInput(false);
    setTempCustomValue(customSubnet);
  };

  return (
    <>
      {/* Trigger Button */}
      <button
        onClick={() => !disabled && setIsOpen(true)}
        disabled={disabled}
        className="flex items-center gap-3 bg-gray-700 border-2 border-gray-600
                   rounded-lg px-4 py-3 min-w-[220px] text-left
                   hover:bg-gray-650 active:bg-gray-600
                   disabled:opacity-50 disabled:cursor-not-allowed"
        data-testid="subnet-selector-trigger"
      >
        <span className="text-gray-400 text-base">Subnet</span>
        <span className="text-base font-mono flex-1">{displayValue}</span>
        {displayInterface && (
          <span className="text-sm text-gray-400">({displayInterface})</span>
        )}
        <span className="text-gray-400">▼</span>
      </button>

      {/* Dropdown Overlay */}
      {isOpen && (
        <div className="fixed inset-0 z-50 flex items-start justify-center pt-20">
          {/* Backdrop */}
          <div
            className="absolute inset-0 bg-black/60"
            onClick={() => { setIsOpen(false); setShowCustomInput(false); }}
          />

          {/* Dropdown Panel */}
          <div className="relative bg-gray-800 rounded-xl border-2 border-gray-600
                          w-[400px] max-h-[70vh] overflow-hidden shadow-2xl">

            {!showCustomInput ? (
              <>
                {/* Header */}
                <div className="p-4 border-b border-gray-700 text-center">
                  <h3 className="text-lg font-bold text-gray-200">SELECT SUBNET</h3>
                </div>

                {/* Options List */}
                <div className="p-3 space-y-2 max-h-[50vh] overflow-y-auto">
                  {subnets.map((s) => (
                    <button
                      key={s.subnet}
                      onClick={() => handleSelect(s.subnet)}
                      className={`
                        w-full p-4 rounded-lg text-left transition-all
                        flex items-center justify-between
                        ${selectedSubnet === s.subnet
                          ? 'bg-blue-600 ring-2 ring-blue-400'
                          : 'bg-gray-700 hover:bg-gray-600 active:bg-gray-500'}
                      `}
                      data-testid={`subnet-option-${s.subnet}`}
                    >
                      <span className="text-lg font-mono">{s.subnet}.x</span>
                      <div className="flex items-center gap-3">
                        <span className="text-sm text-gray-400">{s.interface}</span>
                        {selectedSubnet === s.subnet && (
                          <span className="text-green-400 text-xl">✓</span>
                        )}
                      </div>
                    </button>
                  ))}

                  {/* Custom Option */}
                  <button
                    onClick={() => handleSelect('custom')}
                    className={`
                      w-full p-4 rounded-lg text-left transition-all
                      flex items-center justify-between
                      ${selectedSubnet === 'custom'
                        ? 'bg-blue-600 ring-2 ring-blue-400'
                        : 'bg-gray-700 hover:bg-gray-600 active:bg-gray-500'}
                    `}
                    data-testid="subnet-option-custom"
                  >
                    <span className="text-lg">Custom...</span>
                    <span className="text-sm text-gray-400">enter manually</span>
                  </button>
                </div>

                {/* Cancel Button */}
                <div className="p-3 border-t border-gray-700">
                  <button
                    onClick={() => setIsOpen(false)}
                    className="w-full p-3 bg-gray-700 hover:bg-gray-600 rounded-lg
                               font-medium text-gray-300"
                  >
                    CANCEL
                  </button>
                </div>
              </>
            ) : (
              <>
                {/* Custom Input View */}
                <div className="p-4 border-b border-gray-700 text-center">
                  <h3 className="text-lg font-bold text-gray-200">ENTER SUBNET</h3>
                </div>

                <div className="p-6">
                  <input
                    type="text"
                    value={tempCustomValue}
                    onChange={(e) => setTempCustomValue(e.target.value)}
                    placeholder="192.168.1"
                    autoFocus
                    className="w-full p-4 bg-gray-700 border-2 border-gray-600 rounded-lg
                               text-xl font-mono text-center
                               focus:outline-none focus:border-blue-500"
                    data-testid="custom-subnet-input"
                  />
                  <p className="text-sm text-gray-500 text-center mt-2">
                    Enter first 3 octets (e.g., 192.168.1)
                  </p>
                </div>

                <div className="p-3 border-t border-gray-700 flex gap-3">
                  <button
                    onClick={handleCustomCancel}
                    className="flex-1 p-3 bg-gray-700 hover:bg-gray-600 rounded-lg
                               font-medium text-gray-300"
                  >
                    CANCEL
                  </button>
                  <button
                    onClick={handleCustomConfirm}
                    disabled={!tempCustomValue.match(/^\d+\.\d+\.\d+$/)}
                    className="flex-1 p-3 bg-blue-600 hover:bg-blue-500 rounded-lg
                               font-bold disabled:bg-gray-600 disabled:cursor-not-allowed"
                  >
                    OK
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </>
  );
}
