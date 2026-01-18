# SOW-112: Camera Settings Panel

## Overview

| Field | Value |
|-------|-------|
| **Priority** | P2 - Medium |
| **Effort** | Medium (3-4 days) |
| **Dependencies** | SOW-110 (Camera Discovery & Preview) |
| **Status** | Draft |

## Background

SOW-110 implemented camera discovery and live preview. Users now need the ability to view camera details and configure camera settings directly from the kiosk UI. The Parantek cameras expose an HTTP/XML API for reading and writing configuration.

**Use Cases:**
- View camera info (sensor, firmware, resolution) without external tools
- Configure camera network settings (IP, gateway, RTSP port)
- Adjust video stream settings (codec, bitrate, resolution)
- Set OSD (on-screen display) text and date format
- Troubleshoot camera issues by viewing detailed status

**Technical Context:**
- Parantek cameras use XML endpoints for config (xml_1.xml through xml_17.xml)
- Settings are written via CGI commands (cgi_fun.cgi)
- HTTP Basic auth required (default admin:admin)
- Some settings require camera reboot to take effect
- Full API reference: `docs/PARANTEK-CAMERA-API.md`

---

## Requirements

### REQ-1: Sidebar View Toggle (LIST/DETAILS)

Update the camera sidebar to support switching between camera list and camera details views.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/CameraSidebar.tsx

import { useState } from 'react';
import { type DiscoveredCamera } from '../../hooks/useCameraDiscovery';
import { CameraListView } from './CameraListView';
import { CameraDetailsView } from './CameraDetailsView';

export type SidebarView = 'list' | 'details';

export interface CameraSidebarProps {
  cameras: DiscoveredCamera[];
  selectedCamera: DiscoveredCamera | null;
  onSelectCamera: (camera: DiscoveredCamera) => void;
  onPreview: (camera: DiscoveredCamera) => void;
  isScanning: boolean;
}

export function CameraSidebar({
  cameras,
  selectedCamera,
  onSelectCamera,
  onPreview,
  isScanning,
}: CameraSidebarProps) {
  const [view, setView] = useState<SidebarView>('list');

  // Auto-switch to details when camera selected (optional behavior)
  // Or require explicit click on "DETAILS" button

  return (
    <div className="w-[320px] bg-gray-800 rounded-lg flex flex-col">
      {/* View Toggle Header */}
      <div className="p-2 border-b border-gray-700 flex gap-1">
        <button
          onClick={() => setView('list')}
          className={`
            flex-1 py-2 px-3 rounded font-medium text-sm transition-all
            ${view === 'list'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-400 hover:bg-gray-600'}
          `}
          data-testid="sidebar-view-list"
        >
          LIST ({cameras.length})
        </button>
        <button
          onClick={() => setView('details')}
          disabled={!selectedCamera}
          className={`
            flex-1 py-2 px-3 rounded font-medium text-sm transition-all
            ${view === 'details'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-400 hover:bg-gray-600'}
            ${!selectedCamera ? 'opacity-50 cursor-not-allowed' : ''}
          `}
          data-testid="sidebar-view-details"
        >
          DETAILS
        </button>
      </div>

      {/* View Content */}
      <div className="flex-1 overflow-hidden">
        {view === 'list' ? (
          <CameraListView
            cameras={cameras}
            selectedIp={selectedCamera?.ip || null}
            onSelect={onSelectCamera}
            onPreview={onPreview}
            isScanning={isScanning}
          />
        ) : (
          <CameraDetailsView
            camera={selectedCamera}
            onBack={() => setView('list')}
          />
        )}
      </div>
    </div>
  );
}
```

---

### REQ-2: Camera Details View with Tabs

Create a tabbed interface for viewing and editing camera settings.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/CameraDetailsView.tsx

import { useState } from 'react';
import { type DiscoveredCamera } from '../../hooks/useCameraDiscovery';
import { useCameraSettings } from '../../hooks/useCameraSettings';
import { CameraInfoTab } from './tabs/CameraInfoTab';
import { CameraNetworkTab } from './tabs/CameraNetworkTab';
import { CameraVideoTab } from './tabs/CameraVideoTab';
import { CameraOsdTab } from './tabs/CameraOsdTab';

export type SettingsTab = 'info' | 'network' | 'video' | 'osd';

export interface CameraDetailsViewProps {
  camera: DiscoveredCamera | null;
  onBack: () => void;
}

export function CameraDetailsView({ camera, onBack }: CameraDetailsViewProps) {
  const [activeTab, setActiveTab] = useState<SettingsTab>('info');

  const {
    settings,
    isLoading,
    error,
    refetch,
    updateSettings,
    isSaving,
  } = useCameraSettings(camera?.ip || null, camera?.httpPort || 80);

  if (!camera) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-500">
        <p>Select a camera to view details</p>
      </div>
    );
  }

  const tabs: { id: SettingsTab; label: string }[] = [
    { id: 'info', label: 'Info' },
    { id: 'network', label: 'Network' },
    { id: 'video', label: 'Video' },
    { id: 'osd', label: 'OSD' },
  ];

  return (
    <div className="flex flex-col h-full">
      {/* Camera Header */}
      <div className="p-3 border-b border-gray-700">
        <div className="flex items-center justify-between">
          <div>
            <div className="font-mono font-medium">{camera.ip}</div>
            <div className="text-sm text-gray-400">
              {camera.manufacturer || 'Unknown'} {camera.sensorName || ''}
            </div>
          </div>
          <button
            onClick={refetch}
            disabled={isLoading}
            className="p-2 hover:bg-gray-700 rounded"
            title="Refresh settings"
          >
            {isLoading ? '⏳' : '🔄'}
          </button>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex border-b border-gray-700">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`
              flex-1 py-2 text-sm font-medium transition-all
              ${activeTab === tab.id
                ? 'text-blue-400 border-b-2 border-blue-400'
                : 'text-gray-500 hover:text-gray-300'}
            `}
            data-testid={`tab-${tab.id}`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-3">
        {error && (
          <div className="mb-3 p-2 bg-red-900/50 border border-red-700 rounded text-red-300 text-sm">
            {error}
          </div>
        )}

        {isLoading && !settings ? (
          <div className="flex items-center justify-center py-8">
            <div className="animate-pulse text-gray-500">Loading settings...</div>
          </div>
        ) : (
          <>
            {activeTab === 'info' && (
              <CameraInfoTab camera={camera} settings={settings} />
            )}
            {activeTab === 'network' && (
              <CameraNetworkTab
                settings={settings}
                onUpdate={updateSettings}
                isSaving={isSaving}
              />
            )}
            {activeTab === 'video' && (
              <CameraVideoTab
                settings={settings}
                onUpdate={updateSettings}
                isSaving={isSaving}
              />
            )}
            {activeTab === 'osd' && (
              <CameraOsdTab
                settings={settings}
                onUpdate={updateSettings}
                isSaving={isSaving}
              />
            )}
          </>
        )}
      </div>
    </div>
  );
}
```

---

### REQ-3: Camera Settings Hook

Hook to fetch and update camera settings via the backend API.

```typescript
// packages/kiosk-ui/src/hooks/useCameraSettings.ts

import { useState, useEffect, useCallback } from 'react';
import { api } from '../api/kiosk-backend';

export interface CameraSettings {
  // From xml_4.xml (read-only info)
  info: {
    sensorName: string;
    sensorWidth: number;
    sensorHeight: number;
    fps: number;
    firmware: string;
  };
  // From xml_1.xml (network config)
  network: {
    ip: string;
    subnet: string;
    gateway: string;
    dns: string;
    rtspPort: number;
    httpPort: number;
    dhcp: boolean;
  };
  // From xml_2.xml (stream config)
  video: {
    stream1Url: string;
    stream2Url: string;
    stream3Url: string;
    codec: string;
    bitrate: number;
    resolution: string;
  };
  // From xml_13.xml (OSD config)
  osd: {
    cameraName: string;
    showDate: boolean;
    dateFormat: string;
    showName: boolean;
    position: string;
  };
}

export interface UseCameraSettingsReturn {
  settings: CameraSettings | null;
  isLoading: boolean;
  error: string | null;
  refetch: () => void;
  updateSettings: (section: keyof CameraSettings, values: Partial<any>) => Promise<boolean>;
  isSaving: boolean;
}

export function useCameraSettings(
  cameraIp: string | null,
  httpPort: number = 80
): UseCameraSettingsReturn {
  const [settings, setSettings] = useState<CameraSettings | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchSettings = useCallback(async () => {
    if (!cameraIp) return;

    setIsLoading(true);
    setError(null);

    try {
      const response = await api.get(`/cameras/${cameraIp}/settings`, {
        params: { port: httpPort },
      });
      setSettings(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load camera settings');
    } finally {
      setIsLoading(false);
    }
  }, [cameraIp, httpPort]);

  // Fetch on mount and when camera changes
  useEffect(() => {
    fetchSettings();
  }, [fetchSettings]);

  const updateSettings = useCallback(async (
    section: keyof CameraSettings,
    values: Partial<any>
  ): Promise<boolean> => {
    if (!cameraIp) return false;

    setIsSaving(true);
    setError(null);

    try {
      await api.put(`/cameras/${cameraIp}/settings/${section}`, values, {
        params: { port: httpPort },
      });

      // Refresh settings after update
      await fetchSettings();
      return true;
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to save settings');
      return false;
    } finally {
      setIsSaving(false);
    }
  }, [cameraIp, httpPort, fetchSettings]);

  return {
    settings,
    isLoading,
    error,
    refetch: fetchSettings,
    updateSettings,
    isSaving,
  };
}
```

---

### REQ-4: Camera Settings API Endpoints

Backend endpoints to read and write camera settings via Parantek API.

```python
# packages/kiosk-backend/src/api/camera_settings.py

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
import httpx
import re
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/cameras", tags=["camera-settings"])


class CameraInfoSettings(BaseModel):
    sensorName: str
    sensorWidth: int
    sensorHeight: int
    fps: int
    firmware: str


class CameraNetworkSettings(BaseModel):
    ip: str
    subnet: str
    gateway: str
    dns: str
    rtspPort: int
    httpPort: int
    dhcp: bool


class CameraVideoSettings(BaseModel):
    stream1Url: str
    stream2Url: str
    stream3Url: str
    codec: str
    bitrate: int
    resolution: str


class CameraOsdSettings(BaseModel):
    cameraName: str
    showDate: bool
    dateFormat: str
    showName: bool
    position: str


class CameraSettings(BaseModel):
    info: CameraInfoSettings
    network: CameraNetworkSettings
    video: CameraVideoSettings
    osd: CameraOsdSettings


def _extract_xml_value(xml_text: str, tag: str) -> Optional[str]:
    """Extract value from simple XML tag."""
    pattern = f"<{tag}>([^<]*)</{tag}>"
    match = re.search(pattern, xml_text)
    return match.group(1) if match else None


async def _fetch_xml(ip: str, port: int, endpoint: str) -> str:
    """Fetch XML from camera with default credentials."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            f"http://{ip}:{port}/{endpoint}",
            auth=("admin", "admin")
        )
        response.raise_for_status()
        return response.text


@router.get("/{camera_ip}/settings")
async def get_camera_settings(
    camera_ip: str,
    port: int = Query(80, description="HTTP port")
) -> CameraSettings:
    """
    Get all camera settings.

    Fetches xml_1.xml (network), xml_2.xml (streams),
    xml_4.xml (info), and xml_13.xml (OSD).
    """
    try:
        # Fetch all XML files in parallel
        async with httpx.AsyncClient(timeout=5.0) as client:
            auth = ("admin", "admin")

            xml1_task = client.get(f"http://{camera_ip}:{port}/xml_1.xml", auth=auth)
            xml2_task = client.get(f"http://{camera_ip}:{port}/xml_2.xml", auth=auth)
            xml4_task = client.get(f"http://{camera_ip}:{port}/xml_4.xml", auth=auth)
            xml13_task = client.get(f"http://{camera_ip}:{port}/xml_13.xml", auth=auth)

            import asyncio
            responses = await asyncio.gather(
                xml1_task, xml2_task, xml4_task, xml13_task,
                return_exceptions=True
            )

        xml1 = responses[0].text if not isinstance(responses[0], Exception) else ""
        xml2 = responses[1].text if not isinstance(responses[1], Exception) else ""
        xml4 = responses[2].text if not isinstance(responses[2], Exception) else ""
        xml13 = responses[3].text if not isinstance(responses[3], Exception) else ""

        # Parse info from xml_4.xml
        info = CameraInfoSettings(
            sensorName=_extract_xml_value(xml4, "SENSOR_NAME") or "Unknown",
            sensorWidth=int(_extract_xml_value(xml4, "SENSOR_WIDTH") or 0),
            sensorHeight=int(_extract_xml_value(xml4, "SENSOR_HEIGHT") or 0),
            fps=int(_extract_xml_value(xml4, "SENSOR_FPS") or 0),  # Fixed: was MAX_FPS
            firmware=_extract_xml_value(xml4, "VERSION") or "Unknown",
        )

        # Parse network from xml_1.xml
        # Note: Only IP, HTTPPORT, RTSPPORT, RTSPAUTH are documented in API
        # NETMASK, GATEWAY, DNS, DHCP may not be available on all models
        network = CameraNetworkSettings(
            ip=_extract_xml_value(xml1, "IP") or camera_ip,  # Fixed: was IPADDR
            subnet=_extract_xml_value(xml1, "NETMASK") or "255.255.255.0",  # May not exist
            gateway=_extract_xml_value(xml1, "GATEWAY") or "",  # May not exist
            dns=_extract_xml_value(xml1, "DNS") or "",  # May not exist
            rtspPort=int(_extract_xml_value(xml1, "RTSPPORT") or 554),
            httpPort=int(_extract_xml_value(xml1, "HTTPPORT") or 80),
            dhcp=_extract_xml_value(xml1, "DHCP") == "1",  # May not exist
        )

        # Parse video from xml_2.xml
        video = CameraVideoSettings(
            stream1Url=_extract_xml_value(xml2, "URL1") or "/stream1",
            stream2Url=_extract_xml_value(xml2, "URL2") or "/stream2",
            stream3Url=_extract_xml_value(xml2, "URL3") or "/stream3",
            codec=_extract_xml_value(xml2, "VCODEC") or "H264",
            bitrate=int(_extract_xml_value(xml2, "BITRATE") or 4000),
            resolution=f"{info.sensorWidth}x{info.sensorHeight}",
        )

        # Parse OSD from xml_13.xml
        osd = CameraOsdSettings(
            cameraName=_extract_xml_value(xml13, "OSD_CANAME") or "",
            showDate=_extract_xml_value(xml13, "OSD_DATE") == "1",
            dateFormat=_extract_xml_value(xml13, "OSD_DATEFORMAT") or "YYYY-MM-DD",
            showName=_extract_xml_value(xml13, "OSD_NAME") == "1",
            position=_extract_xml_value(xml13, "OSD_POS") or "top-left",
        )

        return CameraSettings(
            info=info,
            network=network,
            video=video,
            osd=osd,
        )

    except httpx.HTTPError as e:
        logger.error(f"Failed to fetch camera settings from {camera_ip}: {e}")
        raise HTTPException(status_code=502, detail=f"Camera communication error: {e}")


@router.put("/{camera_ip}/settings/network")
async def update_network_settings(
    camera_ip: str,
    settings: CameraNetworkSettings,
    port: int = Query(80, description="HTTP port")
):
    """
    Update camera network settings.

    Note: Changing IP will make camera unreachable at old address.
    Uses /appquery.cgi with individual parameters (per Parantek API).
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            auth = ("admin", "admin")
            base_url = f"http://{camera_ip}:{port}/appquery.cgi"

            # Parantek API uses individual CGI calls per setting
            # See docs/PARANTEK-CAMERA-API.md for parameter names
            commands = []
            if settings.ip:
                commands.append(("n_t_ip", settings.ip))
            if settings.subnet:
                commands.append(("n_t_sn", settings.subnet))
            if settings.gateway:
                commands.append(("n_t_gw", settings.gateway))
            if settings.rtspPort:
                commands.append(("n_r_port", str(settings.rtspPort)))
            # Note: HTTPPORT, DNS, DHCP CGI params not documented - may not be settable

            # Execute each command
            for param, value in commands:
                response = await client.get(
                    f"{base_url}?{param}={value}",
                    auth=auth
                )
                # CGI commands don't return acknowledgment - we ignore response

            return {"status": "success", "message": "Network settings updated. Verify via XML read."}

    except httpx.HTTPError as e:
        logger.error(f"Failed to update network settings: {e}")
        raise HTTPException(status_code=502, detail=f"Camera communication error: {e}")


@router.put("/{camera_ip}/settings/osd")
async def update_osd_settings(
    camera_ip: str,
    settings: CameraOsdSettings,
    port: int = Query(80, description="HTTP port")
):
    """
    Update camera OSD (on-screen display) settings.

    Note: OSD CGI commands are not fully documented in Parantek API.
    Camera name max length is 8 characters.
    This endpoint attempts known OSD CGI patterns - verify results via XML read.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            auth = ("admin", "admin")
            base_url = f"http://{camera_ip}:{port}/appquery.cgi"

            # OSD CGI params (based on observed behavior, not fully documented)
            # Camera name must be max 8 chars
            camera_name = settings.cameraName[:8] if settings.cameraName else ""

            commands = [
                ("o_c_name", camera_name),  # Camera name
                ("o_d_sw", "1" if settings.showDate else "0"),  # Date on/off
                ("o_n_sw", "1" if settings.showName else "0"),  # Name on/off
            ]

            for param, value in commands:
                try:
                    await client.get(f"{base_url}?{param}={value}", auth=auth)
                except httpx.HTTPError:
                    pass  # CGI may not return response

            return {"status": "success", "message": "OSD settings updated. Verify via XML read."}

    except httpx.HTTPError as e:
        logger.error(f"Failed to update OSD settings: {e}")
        raise HTTPException(status_code=502, detail=f"Camera communication error: {e}")


@router.post("/{camera_ip}/reboot")
async def reboot_camera(
    camera_ip: str,
    port: int = Query(80, description="HTTP port")
):
    """Reboot the camera. Required after some settings changes."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"http://{camera_ip}:{port}/cgi_fun.cgi",
                params={"cmd": "reboot"},
                auth=("admin", "admin")
            )
            # Camera may not respond if rebooting immediately

            return {"status": "success", "message": "Reboot command sent"}

    except httpx.HTTPError as e:
        # Might timeout if camera reboots immediately
        if "timeout" in str(e).lower():
            return {"status": "success", "message": "Reboot in progress"}
        raise HTTPException(status_code=502, detail=f"Camera communication error: {e}")
```

---

### REQ-5: Info Tab Component (Read-Only)

Display camera information from xml_4.xml.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/tabs/CameraInfoTab.tsx

import { type DiscoveredCamera } from '../../../hooks/useCameraDiscovery';
import { type CameraSettings } from '../../../hooks/useCameraSettings';

export interface CameraInfoTabProps {
  camera: DiscoveredCamera;
  settings: CameraSettings | null;
}

export function CameraInfoTab({ camera, settings }: CameraInfoTabProps) {
  const info = settings?.info;

  const rows = [
    { label: 'IP Address', value: camera.ip },
    { label: 'Manufacturer', value: camera.manufacturer || 'Unknown' },
    { label: 'Sensor', value: info?.sensorName || camera.sensorName || 'Unknown' },
    { label: 'Resolution', value: info ? `${info.sensorWidth}x${info.sensorHeight}` : camera.resolution || 'Unknown' },
    { label: 'Max FPS', value: info?.fps?.toString() || 'Unknown' },
    { label: 'Firmware', value: info?.firmware || camera.firmware || 'Unknown' },
    { label: 'RTSP Port', value: camera.rtspPort?.toString() || '554' },
    { label: 'HTTP Port', value: camera.httpPort?.toString() || '80' },
    { label: 'Verified', value: camera.isVerified ? '✓ Yes' : '✗ No' },
  ];

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-medium text-gray-400 mb-3">Camera Information</h4>

      <div className="bg-gray-900/50 rounded-lg overflow-hidden">
        {rows.map((row, idx) => (
          <div
            key={row.label}
            className={`
              flex justify-between py-2 px-3 text-sm
              ${idx % 2 === 0 ? 'bg-gray-800/30' : ''}
            `}
          >
            <span className="text-gray-400">{row.label}</span>
            <span className="text-gray-200 font-mono">{row.value}</span>
          </div>
        ))}
      </div>

      {camera.streamUrls && camera.streamUrls.length > 0 && (
        <div className="mt-4">
          <h4 className="text-sm font-medium text-gray-400 mb-2">Stream URLs</h4>
          <div className="bg-gray-900/50 rounded-lg p-3 space-y-1">
            {camera.streamUrls.map((url, idx) => (
              <div key={idx} className="text-sm font-mono text-gray-300">
                Stream {idx + 1}: {url}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
```

---

### REQ-6: Network Tab Component (Editable)

Edit camera network settings from xml_1.xml.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/tabs/CameraNetworkTab.tsx

import { useState, useEffect } from 'react';
import { type CameraSettings } from '../../../hooks/useCameraSettings';

export interface CameraNetworkTabProps {
  settings: CameraSettings | null;
  onUpdate: (section: 'network', values: Partial<CameraSettings['network']>) => Promise<boolean>;
  isSaving: boolean;
}

export function CameraNetworkTab({ settings, onUpdate, isSaving }: CameraNetworkTabProps) {
  const network = settings?.network;

  const [form, setForm] = useState({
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
      setForm({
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

  const handleChange = (field: keyof typeof form, value: string | number | boolean) => {
    setForm(prev => ({ ...prev, [field]: value }));
    setIsDirty(true);
  };

  const handleSave = async () => {
    const success = await onUpdate('network', form);
    if (success) {
      setIsDirty(false);
    }
  };

  const handleReset = () => {
    if (network) {
      setForm({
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

  if (!network) {
    return <div className="text-gray-500">Loading network settings...</div>;
  }

  return (
    <div className="space-y-4">
      <h4 className="text-sm font-medium text-gray-400">Network Configuration</h4>

      {/* DHCP Toggle */}
      <label className="flex items-center gap-3">
        <input
          type="checkbox"
          checked={form.dhcp}
          onChange={(e) => handleChange('dhcp', e.target.checked)}
          className="w-4 h-4 rounded"
        />
        <span className="text-sm">Use DHCP</span>
      </label>

      {/* IP Settings (disabled if DHCP) */}
      <div className={form.dhcp ? 'opacity-50 pointer-events-none' : ''}>
        <label className="block text-sm text-gray-400 mb-1">IP Address</label>
        <input
          type="text"
          value={form.ip}
          onChange={(e) => handleChange('ip', e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm font-mono"
          placeholder="192.168.1.31"
        />
      </div>

      <div className={form.dhcp ? 'opacity-50 pointer-events-none' : ''}>
        <label className="block text-sm text-gray-400 mb-1">Subnet Mask</label>
        <input
          type="text"
          value={form.subnet}
          onChange={(e) => handleChange('subnet', e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm font-mono"
          placeholder="255.255.255.0"
        />
      </div>

      <div className={form.dhcp ? 'opacity-50 pointer-events-none' : ''}>
        <label className="block text-sm text-gray-400 mb-1">Gateway</label>
        <input
          type="text"
          value={form.gateway}
          onChange={(e) => handleChange('gateway', e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm font-mono"
          placeholder="192.168.1.1"
        />
      </div>

      <div className={form.dhcp ? 'opacity-50 pointer-events-none' : ''}>
        <label className="block text-sm text-gray-400 mb-1">DNS Server</label>
        <input
          type="text"
          value={form.dns}
          onChange={(e) => handleChange('dns', e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm font-mono"
          placeholder="8.8.8.8"
        />
      </div>

      {/* Ports */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="block text-sm text-gray-400 mb-1">RTSP Port</label>
          <input
            type="number"
            value={form.rtspPort}
            onChange={(e) => handleChange('rtspPort', parseInt(e.target.value) || 554)}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm font-mono"
          />
        </div>
        <div>
          <label className="block text-sm text-gray-400 mb-1">HTTP Port</label>
          <input
            type="number"
            value={form.httpPort}
            onChange={(e) => handleChange('httpPort', parseInt(e.target.value) || 80)}
            className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm font-mono"
          />
        </div>
      </div>

      {/* Warning */}
      <div className="p-2 bg-yellow-900/30 border border-yellow-700/50 rounded text-yellow-300 text-xs">
        ⚠️ Changing IP address will require reconnecting to the camera.
        Some changes may require a camera reboot.
      </div>

      {/* Actions */}
      <div className="flex gap-2 pt-2">
        <button
          onClick={handleReset}
          disabled={!isDirty || isSaving}
          className="flex-1 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm disabled:opacity-50"
        >
          Reset
        </button>
        <button
          onClick={handleSave}
          disabled={!isDirty || isSaving}
          className="flex-1 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm disabled:opacity-50"
        >
          {isSaving ? 'Saving...' : 'Save'}
        </button>
      </div>
    </div>
  );
}
```

---

### REQ-7: OSD Tab Component (Editable)

Edit camera on-screen display settings from xml_13.xml.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/tabs/CameraOsdTab.tsx

import { useState, useEffect } from 'react';
import { type CameraSettings } from '../../../hooks/useCameraSettings';

export interface CameraOsdTabProps {
  settings: CameraSettings | null;
  onUpdate: (section: 'osd', values: Partial<CameraSettings['osd']>) => Promise<boolean>;
  isSaving: boolean;
}

export function CameraOsdTab({ settings, onUpdate, isSaving }: CameraOsdTabProps) {
  const osd = settings?.osd;

  const [form, setForm] = useState({
    cameraName: '',
    showDate: true,
    dateFormat: 'YYYY-MM-DD',
    showName: true,
    position: 'top-left',
  });

  const [isDirty, setIsDirty] = useState(false);

  useEffect(() => {
    if (osd) {
      setForm({
        cameraName: osd.cameraName,
        showDate: osd.showDate,
        dateFormat: osd.dateFormat,
        showName: osd.showName,
        position: osd.position,
      });
      setIsDirty(false);
    }
  }, [osd]);

  const handleChange = (field: keyof typeof form, value: string | boolean) => {
    setForm(prev => ({ ...prev, [field]: value }));
    setIsDirty(true);
  };

  const handleSave = async () => {
    const success = await onUpdate('osd', form);
    if (success) {
      setIsDirty(false);
    }
  };

  if (!osd) {
    return <div className="text-gray-500">Loading OSD settings...</div>;
  }

  const positions = [
    { value: 'top-left', label: 'Top Left' },
    { value: 'top-right', label: 'Top Right' },
    { value: 'bottom-left', label: 'Bottom Left' },
    { value: 'bottom-right', label: 'Bottom Right' },
  ];

  const dateFormats = [
    { value: 'YYYY-MM-DD', label: '2026-01-18' },
    { value: 'DD/MM/YYYY', label: '18/01/2026' },
    { value: 'MM/DD/YYYY', label: '01/18/2026' },
  ];

  return (
    <div className="space-y-4">
      <h4 className="text-sm font-medium text-gray-400">On-Screen Display</h4>

      {/* Camera Name */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">Camera Name</label>
        <input
          type="text"
          value={form.cameraName}
          onChange={(e) => handleChange('cameraName', e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm"
          placeholder="CAM1"
          maxLength={8}
        />
        <p className="text-xs text-gray-500 mt-1">Max 8 characters (Parantek API limit)</p>
      </div>

      {/* Show Name Toggle */}
      <label className="flex items-center gap-3">
        <input
          type="checkbox"
          checked={form.showName}
          onChange={(e) => handleChange('showName', e.target.checked)}
          className="w-4 h-4 rounded"
        />
        <span className="text-sm">Show camera name on video</span>
      </label>

      {/* Show Date Toggle */}
      <label className="flex items-center gap-3">
        <input
          type="checkbox"
          checked={form.showDate}
          onChange={(e) => handleChange('showDate', e.target.checked)}
          className="w-4 h-4 rounded"
        />
        <span className="text-sm">Show date/time on video</span>
      </label>

      {/* Date Format */}
      <div className={!form.showDate ? 'opacity-50 pointer-events-none' : ''}>
        <label className="block text-sm text-gray-400 mb-1">Date Format</label>
        <select
          value={form.dateFormat}
          onChange={(e) => handleChange('dateFormat', e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm"
        >
          {dateFormats.map(df => (
            <option key={df.value} value={df.value}>{df.label}</option>
          ))}
        </select>
      </div>

      {/* Position */}
      <div>
        <label className="block text-sm text-gray-400 mb-1">OSD Position</label>
        <select
          value={form.position}
          onChange={(e) => handleChange('position', e.target.value)}
          className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-sm"
        >
          {positions.map(pos => (
            <option key={pos.value} value={pos.value}>{pos.label}</option>
          ))}
        </select>
      </div>

      {/* Actions */}
      <div className="flex gap-2 pt-2">
        <button
          onClick={handleSave}
          disabled={!isDirty || isSaving}
          className="flex-1 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm disabled:opacity-50"
        >
          {isSaving ? 'Saving...' : 'Save'}
        </button>
      </div>
    </div>
  );
}
```

---

### REQ-8: Video Tab Component (Read-Only Initially)

Display video/stream settings. Writing video settings is complex and may be added later.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/tabs/CameraVideoTab.tsx

import { type CameraSettings } from '../../../hooks/useCameraSettings';

export interface CameraVideoTabProps {
  settings: CameraSettings | null;
  // Note: Video settings are read-only in this version
  // onUpdate and isSaving removed - see Future Enhancements for video editing
}

export function CameraVideoTab({ settings }: CameraVideoTabProps) {
  const video = settings?.video;

  if (!video) {
    return <div className="text-gray-500">Loading video settings...</div>;
  }

  const rows = [
    { label: 'Codec', value: video.codec },
    { label: 'Resolution', value: video.resolution },
    { label: 'Bitrate', value: `${video.bitrate} kbps` },
    { label: 'Stream 1', value: video.stream1Url },
    { label: 'Stream 2', value: video.stream2Url },
    { label: 'Stream 3', value: video.stream3Url },
  ];

  return (
    <div className="space-y-4">
      <h4 className="text-sm font-medium text-gray-400">Video Configuration</h4>

      <div className="bg-gray-900/50 rounded-lg overflow-hidden">
        {rows.map((row, idx) => (
          <div
            key={row.label}
            className={`
              flex justify-between py-2 px-3 text-sm
              ${idx % 2 === 0 ? 'bg-gray-800/30' : ''}
            `}
          >
            <span className="text-gray-400">{row.label}</span>
            <span className="text-gray-200 font-mono text-xs">{row.value}</span>
          </div>
        ))}
      </div>

      <div className="p-2 bg-blue-900/30 border border-blue-700/50 rounded text-blue-300 text-xs">
        ℹ️ Video settings are read-only in this version.
        Use the camera's web interface for advanced video configuration.
      </div>
    </div>
  );
}
```

---

## File Locations

### New Files

| File | Description |
|------|-------------|
| `kiosk-ui/src/components/NetworkScan/CameraSidebar.tsx` | Sidebar with LIST/DETAILS toggle |
| `kiosk-ui/src/components/NetworkScan/CameraListView.tsx` | Refactored camera list (from CameraListSidebar) |
| `kiosk-ui/src/components/NetworkScan/CameraDetailsView.tsx` | Tabbed details panel |
| `kiosk-ui/src/components/NetworkScan/tabs/CameraInfoTab.tsx` | Info tab (read-only) |
| `kiosk-ui/src/components/NetworkScan/tabs/CameraNetworkTab.tsx` | Network settings tab |
| `kiosk-ui/src/components/NetworkScan/tabs/CameraVideoTab.tsx` | Video settings tab |
| `kiosk-ui/src/components/NetworkScan/tabs/CameraOsdTab.tsx` | OSD settings tab |
| `kiosk-ui/src/hooks/useCameraSettings.ts` | Settings fetch/update hook |
| `kiosk-backend/src/api/camera_settings.py` | Settings API endpoints |

### Modified Files

| File | Changes |
|------|---------|
| `kiosk-ui/src/components/NetworkScan/CamerasTab.tsx` | Use CameraSidebar instead of CameraListSidebar |
| `kiosk-ui/src/components/NetworkScan/index.ts` | Export new components |
| `kiosk-backend/src/main.py` | Register camera_settings router |

---

## Acceptance Criteria

### Sidebar Toggle
- [ ] LIST/DETAILS toggle buttons visible in sidebar header
- [ ] DETAILS button disabled when no camera selected
- [ ] Clicking DETAILS shows settings tabs
- [ ] Clicking LIST returns to camera list

### Info Tab
- [ ] Displays all camera info (sensor, resolution, firmware, etc.)
- [ ] Shows stream URLs if available
- [ ] All values from discovery + API fetch

### Network Tab
- [ ] Shows current network settings
- [ ] DHCP toggle disables manual IP fields
- [ ] Save button only enabled when form is dirty
- [ ] Reset button restores original values
- [ ] Warning about IP change displayed

### OSD Tab
- [ ] Camera name editable (max 8 chars)
- [ ] Date/time toggle works
- [ ] Date format dropdown
- [ ] Position dropdown
- [ ] Save persists to camera

### Video Tab
- [ ] Shows codec, resolution, bitrate
- [ ] Shows stream URLs
- [ ] Read-only notice displayed

### API
- [ ] GET /cameras/{ip}/settings returns all settings
- [ ] PUT /cameras/{ip}/settings/network updates network
- [ ] PUT /cameras/{ip}/settings/osd updates OSD
- [ ] POST /cameras/{ip}/reboot triggers reboot

---

## Test Plan

### Manual Tests

| Test | Steps | Expected |
|------|-------|----------|
| View info | 1. Select camera<br>2. Click DETAILS<br>3. View Info tab | Camera info displayed |
| Edit OSD | 1. Go to OSD tab<br>2. Change camera name<br>3. Save | Name updated, visible in preview |
| Edit network | 1. Go to Network tab<br>2. Change RTSP port<br>3. Save<br>4. Reconnect | New port works |
| Toggle DHCP | 1. Enable DHCP<br>2. Save | IP fields disabled, camera gets DHCP |
| Reset form | 1. Edit fields<br>2. Click Reset | Original values restored |

---

## Future Enhancements

1. **Video Settings Editing** - Codec, bitrate, resolution changes
2. **Image Settings Tab** - Brightness, contrast, saturation, exposure
3. **Motion Detection Tab** - Configure motion zones and sensitivity
4. **Privacy Mask Tab** - Configure privacy masks
5. **Credentials Management** - Store/edit camera credentials
6. **Bulk Settings** - Apply settings to multiple cameras

---

## References

- SOW-110: Camera Discovery & Preview
- `docs/PARANTEK-CAMERA-API.md` - Full Parantek API reference
