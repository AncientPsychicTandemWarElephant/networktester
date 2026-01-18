/**
 * SOW-112: Camera Network Tab Component (REQ-6)
 *
 * Edit camera network settings from xml_1.xml.
 */

import { useState, useEffect } from 'react';
import { type CameraSettings } from '../../../hooks/useCameraSettings';

export interface CameraNetworkTabProps {
  settings: CameraSettings | null;
  onUpdate: (section: 'network', values: Partial<CameraSettings['network']>) => Promise<boolean>;
  isSaving: boolean;
}

export function CameraNetworkTab({ settings, onUpdate, isSaving }: CameraNetworkTabProps) {
  const network = settings?.network;

  const [formData, setFormData] = useState({
    ip: '',
    subnet: '',
    gateway: '',
    dns: '',
    rtspPort: 554,
    httpPort: 80,
    dhcp: false,
  });

  const [isDirty, setIsDirty] = useState(false);

  // Initialize form when settings load
  useEffect(() => {
    if (network) {
      setFormData({
        ip: network.ip,
        subnet: network.subnet,
        gateway: network.gateway,
        dns: network.dns,
        rtspPort: network.rtspPort,
        httpPort: network.httpPort,
        dhcp: network.dhcp,
      });
      setIsDirty(false);
    }
  }, [network]);

  const handleChange = (field: string, value: string | number | boolean) => {
    setFormData(prev => ({ ...prev, [field]: value }));
    setIsDirty(true);
  };

  const handleSave = async () => {
    const success = await onUpdate('network', {
      ip: formData.ip,
      subnet: formData.subnet,
      gateway: formData.gateway,
      dns: formData.dns,
      rtspPort: formData.rtspPort,
      httpPort: formData.httpPort,
      dhcp: formData.dhcp,
    });

    if (success) {
      setIsDirty(false);
    }
  };

  const handleReset = () => {
    if (network) {
      setFormData({
        ip: network.ip,
        subnet: network.subnet,
        gateway: network.gateway,
        dns: network.dns,
        rtspPort: network.rtspPort,
        httpPort: network.httpPort,
        dhcp: network.dhcp,
      });
      setIsDirty(false);
    }
  };

  if (!settings) {
    return <div className="text-gray-500 text-sm">Loading settings...</div>;
  }

  return (
    <div className="space-y-4">
      <h4 className="text-sm font-medium text-gray-400">Network Settings</h4>

      {/* DHCP Toggle */}
      <div className="flex items-center justify-between py-2">
        <span className="text-sm text-gray-300">DHCP</span>
        <button
          onClick={() => handleChange('dhcp', !formData.dhcp)}
          className={`
            w-12 h-6 rounded-full transition-all relative
            ${formData.dhcp ? 'bg-blue-600' : 'bg-gray-600'}
          `}
        >
          <span
            className={`
              absolute top-1 w-4 h-4 bg-white rounded-full transition-all
              ${formData.dhcp ? 'left-7' : 'left-1'}
            `}
          />
        </button>
      </div>

      {/* IP Address */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">IP Address</label>
        <input
          type="text"
          value={formData.ip}
          onChange={(e) => handleChange('ip', e.target.value)}
          disabled={formData.dhcp}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                     focus:outline-none focus:ring-2 focus:ring-blue-500
                     disabled:opacity-50 disabled:cursor-not-allowed"
          placeholder="192.168.1.100"
        />
      </div>

      {/* Subnet Mask */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Subnet Mask</label>
        <input
          type="text"
          value={formData.subnet}
          onChange={(e) => handleChange('subnet', e.target.value)}
          disabled={formData.dhcp}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                     focus:outline-none focus:ring-2 focus:ring-blue-500
                     disabled:opacity-50 disabled:cursor-not-allowed"
          placeholder="255.255.255.0"
        />
      </div>

      {/* Gateway */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Gateway</label>
        <input
          type="text"
          value={formData.gateway}
          onChange={(e) => handleChange('gateway', e.target.value)}
          disabled={formData.dhcp}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                     focus:outline-none focus:ring-2 focus:ring-blue-500
                     disabled:opacity-50 disabled:cursor-not-allowed"
          placeholder="192.168.1.1"
        />
      </div>

      {/* DNS Server */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">DNS Server</label>
        <input
          type="text"
          value={formData.dns}
          onChange={(e) => handleChange('dns', e.target.value)}
          disabled={formData.dhcp}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                     focus:outline-none focus:ring-2 focus:ring-blue-500
                     disabled:opacity-50 disabled:cursor-not-allowed"
          placeholder="8.8.8.8"
        />
      </div>

      {/* Ports */}
      <div className="grid grid-cols-2 gap-3">
        {/* RTSP Port */}
        <div>
          <label className="block text-sm text-gray-400 mb-1">RTSP Port</label>
          <input
            type="number"
            value={formData.rtspPort}
            onChange={(e) => handleChange('rtspPort', parseInt(e.target.value) || 554)}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                       focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="554"
          />
        </div>
        {/* HTTP Port */}
        <div>
          <label className="block text-sm text-gray-400 mb-1">HTTP Port</label>
          <input
            type="number"
            value={formData.httpPort}
            onChange={(e) => handleChange('httpPort', parseInt(e.target.value) || 80)}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm
                       focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="80"
          />
        </div>
      </div>

      {/* Warning */}
      {isDirty && formData.ip !== network?.ip && (
        <div className="p-2 bg-yellow-900/50 border border-yellow-700 rounded text-sm text-yellow-300">
          Changing IP address will make camera unreachable at current address.
        </div>
      )}

      {/* Action Buttons */}
      <div className="flex gap-2 pt-2">
        <button
          onClick={handleReset}
          disabled={!isDirty || isSaving}
          className="flex-1 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm font-medium
                     disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Reset
        </button>
        <button
          onClick={handleSave}
          disabled={!isDirty || isSaving}
          className="flex-1 py-2 bg-blue-600 hover:bg-blue-500 rounded text-sm font-medium
                     disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isSaving ? 'Saving...' : 'Save'}
        </button>
      </div>
    </div>
  );
}
