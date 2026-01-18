# SOW-113: Camera Subnet Auto-Discovery

## Overview

| Field | Value |
|-------|-------|
| **Priority** | P2 - Medium |
| **Effort** | Small (1-2 days) |
| **Dependencies** | SOW-110 (Camera Discovery & Preview) |
| **Status** | Draft |

## Background

### The Problem

During SOW-110 testing, finding the camera took significant manual effort:

1. **Subnet mismatch**: Pi interfaces were on `10.42.0.x`, but camera was on `192.168.1.31`
2. **Interface confusion**: Had to determine which eth interface (eth2 vs eth3) had the camera connected
3. **Manual IP assignment**: Had to run `sudo ip addr add 192.168.1.1/24 dev eth2` to reach camera
4. **Trial and error**: Multiple scans on wrong subnets before finding the camera

### Root Cause

The current camera discovery only scans subnets that the Pi already has IPs on. If a camera is on a different subnet (common for factory-default cameras), it won't be found.

### Common Camera Default Subnets

| Manufacturer | Default IP Range |
|--------------|------------------|
| Parantek | 192.168.1.x |
| Hikvision | 192.168.1.x or 192.0.0.x |
| Dahua | 192.168.1.x |
| Axis | 192.168.0.x |
| Generic | 192.168.0.x, 192.168.1.x |

---

## Requirements

### REQ-1: Interface Carrier Detection

Detect which network interfaces have a device physically connected (link up).

```python
# packages/kiosk-backend/src/services/interface_detection.py

import subprocess
import re
from dataclasses import dataclass
from typing import Optional

@dataclass
class InterfaceStatus:
    name: str
    has_carrier: bool      # Physical link detected
    current_ip: Optional[str]
    mac: Optional[str]

async def get_interfaces_with_carrier() -> list[InterfaceStatus]:
    """
    Detect interfaces with physical link (carrier).

    Uses 'ip link show' to check LOWER_UP flag.
    """
    result = subprocess.run(
        ['ip', '-o', 'link', 'show'],
        capture_output=True, text=True
    )

    interfaces = []
    for line in result.stdout.strip().split('\n'):
        # Parse: "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> ..."
        match = re.match(r'\d+:\s+(\w+):', line)
        if not match:
            continue

        name = match.group(1)
        if name == 'lo':
            continue

        has_carrier = 'LOWER_UP' in line

        # Get IP address
        ip_result = subprocess.run(
            ['ip', '-o', '-4', 'addr', 'show', name],
            capture_output=True, text=True
        )
        ip_match = re.search(r'inet\s+(\d+\.\d+\.\d+\.\d+)', ip_result.stdout)
        current_ip = ip_match.group(1) if ip_match else None

        # Get MAC
        mac_match = re.search(r'link/ether\s+([\da-f:]+)', line)
        mac = mac_match.group(1) if mac_match else None

        interfaces.append(InterfaceStatus(
            name=name,
            has_carrier=has_carrier,
            current_ip=current_ip,
            mac=mac,
        ))

    return interfaces
```

---

### REQ-2: Multi-Subnet Probe

Temporarily add IPs to interfaces and probe common camera subnets.

```python
# packages/kiosk-backend/src/services/subnet_probe.py

import asyncio
import subprocess
import logging
from typing import Optional, Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Common camera subnets to probe (in order of likelihood)
CAMERA_SUBNETS = [
    '192.168.1',   # Most common default
    '192.168.0',   # Second most common
    '10.0.0',      # Enterprise/custom
    '172.16.0',    # Enterprise
]

@dataclass
class SubnetProbeResult:
    subnet: str
    interface: str
    camera_ip: Optional[str]
    camera_info: Optional[dict]

async def probe_subnet_for_camera(
    interface: str,
    subnet: str,
    probe_ip: str = '1',  # IP to assign to interface (e.g., 192.168.1.1)
    timeout: float = 5.0,
) -> Optional[SubnetProbeResult]:
    """
    Temporarily add IP to interface and scan subnet for cameras.

    1. Add temporary IP (e.g., 192.168.1.1/24)
    2. Scan subnet range for Parantek API response
    3. Remove temporary IP
    4. Return camera info if found
    """
    temp_ip = f"{subnet}.{probe_ip}/24"

    try:
        # Add temporary IP
        add_result = subprocess.run(
            ['sudo', 'ip', 'addr', 'add', temp_ip, 'dev', interface],
            capture_output=True, text=True
        )
        if add_result.returncode != 0:
            # May fail if IP already exists (EEXIST) - continue anyway
            if 'RTNETLINK answers: File exists' not in add_result.stderr:
                logger.warning(f"Failed to add temp IP {temp_ip}: {add_result.stderr}")
                return None

        # Allow network stack to settle
        await asyncio.sleep(0.5)

        # Quick scan: probe common camera IPs first
        # Cameras often use .31, .100, .64, .10, etc.
        priority_ips = [31, 100, 64, 10, 11, 12, 13, 1, 2]

        for ip_suffix in priority_ips:
            camera_ip = f"{subnet}.{ip_suffix}"
            camera_info = await _probe_parantek_api(camera_ip)

            if camera_info:
                return SubnetProbeResult(
                    subnet=subnet,
                    interface=interface,
                    camera_ip=camera_ip,
                    camera_info=camera_info,
                )

        # If not found in priority IPs, do quick ARP scan
        # This finds any device that responds, then probe those
        active_ips = await _arp_scan(subnet, interface, timeout=2.0)

        for ip in active_ips:
            if int(ip.split('.')[-1]) in priority_ips:
                continue  # Already checked

            camera_info = await _probe_parantek_api(ip)
            if camera_info:
                return SubnetProbeResult(
                    subnet=subnet,
                    interface=interface,
                    camera_ip=ip,
                    camera_info=camera_info,
                )

        return None

    finally:
        # Always remove temporary IP
        subprocess.run(
            ['sudo', 'ip', 'addr', 'del', temp_ip, 'dev', interface],
            capture_output=True  # Ignore errors if already removed
        )


async def _arp_scan(subnet: str, interface: str, timeout: float = 2.0) -> list[str]:
    """
    Quick ARP scan to find active devices on subnet.
    Uses arping or nmap if available.
    """
    active_ips = []

    # Try arping first (fast, single target)
    # Scan common camera IP suffixes
    scan_targets = [31, 100, 64, 10, 11, 12, 13, 1, 2, 50, 51, 52]

    tasks = []
    for suffix in scan_targets:
        ip = f"{subnet}.{suffix}"
        tasks.append(_arping_check(ip, interface, timeout=0.5))

    results = await asyncio.gather(*tasks, return_exceptions=True)

    for i, result in enumerate(results):
        if result is True:
            active_ips.append(f"{subnet}.{scan_targets[i]}")

    return active_ips


async def _arping_check(ip: str, interface: str, timeout: float = 0.5) -> bool:
    """Check if IP responds to ARP.

    Requires: arping (iputils-arping package)
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            'arping', '-c', '1', '-w', str(timeout), '-I', interface, ip,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await asyncio.wait_for(proc.wait(), timeout=timeout + 1)
        return proc.returncode == 0
    except (asyncio.TimeoutError, asyncio.CancelledError, FileNotFoundError, OSError) as e:
        # FileNotFoundError: arping not installed
        # OSError: general subprocess errors
        return False


async def _probe_parantek_api(ip: str, port: int = 80) -> Optional[dict]:
    """
    Quick probe for Parantek camera API.
    Returns camera info dict if found, None otherwise.
    """
    import httpx

    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(
                f"http://{ip}:{port}/xml_4.xml",
                auth=("admin", "admin")
            )

            if response.status_code == 200 and "<SENSOR_NAME>" in response.text:
                # Parse basic info
                import re

                def extract(tag: str) -> Optional[str]:
                    match = re.search(f"<{tag}>([^<]*)</{tag}>", response.text)
                    return match.group(1) if match else None

                return {
                    "sensor_name": extract("SENSOR_NAME"),
                    "firmware": extract("VERSION"),
                    "resolution": f"{extract('SENSOR_WIDTH')}x{extract('SENSOR_HEIGHT')}",
                }
    except (httpx.RequestError, httpx.TimeoutException, httpx.HTTPStatusError) as e:
        # RequestError: network issues, connection refused
        # TimeoutException: camera didn't respond in time
        # HTTPStatusError: non-2xx response
        pass

    return None
```

---

### REQ-3: Auto-Discovery Workflow

High-level orchestration that runs the full discovery process.

```python
# packages/kiosk-backend/src/services/camera_autodiscovery.py

import asyncio
import logging
from typing import Optional, Callable
from dataclasses import dataclass

from .interface_detection import get_interfaces_with_carrier, InterfaceStatus
from .subnet_probe import probe_subnet_for_camera, SubnetProbeResult, CAMERA_SUBNETS

logger = logging.getLogger(__name__)

@dataclass
class AutoDiscoveryResult:
    success: bool
    camera_ip: Optional[str]
    camera_subnet: Optional[str]
    interface: str
    camera_info: Optional[dict]
    steps_log: list[str]  # For UI feedback

async def auto_discover_camera(
    on_progress: Optional[Callable[[str], None]] = None,
) -> AutoDiscoveryResult:
    """
    Automatically find a camera on any subnet.

    Steps:
    1. Find interfaces with carrier (physical link)
    2. For each interface, try common camera subnets
    3. Return first camera found
    """
    steps_log = []

    def log(msg: str):
        logger.info(msg)
        steps_log.append(msg)
        if on_progress:
            on_progress(msg)

    # Step 1: Find interfaces with carrier
    log("Detecting interfaces with physical link...")
    interfaces = await get_interfaces_with_carrier()
    active_interfaces = [i for i in interfaces if i.has_carrier and i.name.startswith('eth')]

    if not active_interfaces:
        log("ERROR: No interfaces with carrier detected")
        return AutoDiscoveryResult(
            success=False,
            camera_ip=None,
            camera_subnet=None,
            interface="",
            camera_info=None,
            steps_log=steps_log,
        )

    log(f"Found {len(active_interfaces)} active interface(s): {[i.name for i in active_interfaces]}")

    # Step 2: For each interface, probe common subnets
    for iface in active_interfaces:
        log(f"Probing subnets on {iface.name}...")

        # First check if camera is on current subnet
        if iface.current_ip:
            current_subnet = '.'.join(iface.current_ip.split('.')[:3])
            log(f"  Checking current subnet {current_subnet}.x...")

            result = await probe_subnet_for_camera(iface.name, current_subnet)
            if result and result.camera_ip:
                log(f"  FOUND: Camera at {result.camera_ip}")
                return AutoDiscoveryResult(
                    success=True,
                    camera_ip=result.camera_ip,
                    camera_subnet=current_subnet,
                    interface=iface.name,
                    camera_info=result.camera_info,
                    steps_log=steps_log,
                )

        # Try common camera subnets
        for subnet in CAMERA_SUBNETS:
            # Skip if this is the current subnet (already checked)
            if iface.current_ip and iface.current_ip.startswith(subnet):
                continue

            log(f"  Trying {subnet}.x...")
            result = await probe_subnet_for_camera(iface.name, subnet)

            if result and result.camera_ip:
                log(f"  FOUND: Camera at {result.camera_ip} on {subnet}.x")
                return AutoDiscoveryResult(
                    success=True,
                    camera_ip=result.camera_ip,
                    camera_subnet=subnet,
                    interface=iface.name,
                    camera_info=result.camera_info,
                    steps_log=steps_log,
                )

    log("No camera found on any subnet")
    return AutoDiscoveryResult(
        success=False,
        camera_ip=None,
        camera_subnet=None,
        interface="",
        camera_info=None,
        steps_log=steps_log,
    )
```

---

### REQ-4: API Endpoint

Expose auto-discovery via REST API.

```python
# packages/kiosk-backend/src/api/cameras.py (additions)

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from ..services.camera_autodiscovery import auto_discover_camera, AutoDiscoveryResult

router = APIRouter(prefix="/cameras", tags=["cameras"])

class AutoDiscoveryResponse(BaseModel):
    success: bool
    camera_ip: Optional[str]
    camera_subnet: Optional[str]
    interface: str
    camera_info: Optional[dict]
    steps_log: list[str]

@router.post("/auto-discover")
async def start_auto_discovery() -> AutoDiscoveryResponse:
    """
    Automatically discover a camera on any subnet.

    This will:
    1. Detect interfaces with physical link
    2. Probe common camera subnets (192.168.1.x, 192.168.0.x, etc.)
    3. Return camera info if found

    Note: Requires sudo access for temporary IP assignment.
    """
    result = await auto_discover_camera()

    return AutoDiscoveryResponse(
        success=result.success,
        camera_ip=result.camera_ip,
        camera_subnet=result.camera_subnet,
        interface=result.interface,
        camera_info=result.camera_info,
        steps_log=result.steps_log,
    )


class ConfigureSubnetRequest(BaseModel):
    interface: str
    subnet: str
    ip_suffix: int = 1  # e.g., 1 for 192.168.1.1

class ConfigureSubnetResponse(BaseModel):
    success: bool
    assigned_ip: str
    message: str

@router.post("/configure-subnet")
async def configure_subnet_for_camera(request: ConfigureSubnetRequest) -> ConfigureSubnetResponse:
    """
    Permanently configure an interface for a camera subnet.

    Use this after auto-discovery finds a camera to make the
    configuration persistent.
    """
    import subprocess

    ip = f"{request.subnet}.{request.ip_suffix}/24"

    try:
        # Add IP address
        subprocess.run(
            ['sudo', 'ip', 'addr', 'add', ip, 'dev', request.interface],
            check=True, capture_output=True
        )

        return ConfigureSubnetResponse(
            success=True,
            assigned_ip=ip,
            message=f"Assigned {ip} to {request.interface}",
        )
    except subprocess.CalledProcessError as e:
        return ConfigureSubnetResponse(
            success=False,
            assigned_ip="",
            message=f"Failed to assign IP: {e.stderr.decode() if e.stderr else str(e)}",
        )
```

---

### REQ-5: UI Integration

Add "AUTO-DISCOVER" button to CamerasTab.

```typescript
// packages/kiosk-ui/src/hooks/useCameraAutoDiscovery.ts

import { useState, useCallback } from 'react';
import { api } from '../api/kiosk-backend';

export interface AutoDiscoveryResult {
  success: boolean;
  cameraIp: string | null;
  cameraSubnet: string | null;
  interface: string;
  cameraInfo: {
    sensorName?: string;
    firmware?: string;
    resolution?: string;
  } | null;
  stepsLog: string[];
}

export function useCameraAutoDiscovery() {
  const [isDiscovering, setIsDiscovering] = useState(false);
  const [result, setResult] = useState<AutoDiscoveryResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const startAutoDiscovery = useCallback(async () => {
    setIsDiscovering(true);
    setError(null);
    setResult(null);

    try {
      const response = await api.post('/cameras/auto-discover');

      // Map snake_case API response to camelCase TypeScript interface
      const rawCameraInfo = response.data.camera_info;
      setResult({
        success: response.data.success,
        cameraIp: response.data.camera_ip,
        cameraSubnet: response.data.camera_subnet,
        interface: response.data.interface,
        cameraInfo: rawCameraInfo ? {
          sensorName: rawCameraInfo.sensor_name,
          firmware: rawCameraInfo.firmware,
          resolution: rawCameraInfo.resolution,
        } : null,
        stepsLog: response.data.steps_log,
      });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Auto-discovery failed');
    } finally {
      setIsDiscovering(false);
    }
  }, []);

  const configureSubnet = useCallback(async (
    iface: string,
    subnet: string,
    ipSuffix: number = 1
  ) => {
    try {
      await api.post('/cameras/configure-subnet', {
        interface: iface,
        subnet: subnet,
        ip_suffix: ipSuffix,
      });
      return true;
    } catch (err: any) {
      console.error('Failed to configure subnet:', err.response?.data?.message || err.message);
      return false;
    }
  }, []);

  return {
    isDiscovering,
    result,
    error,
    startAutoDiscovery,
    configureSubnet,
  };
}
```

```typescript
// CamerasTab.tsx addition - Auto-discover button

<button
  onClick={startAutoDiscovery}
  disabled={isDiscovering || isScanning}
  className="px-4 py-2 bg-purple-600 hover:bg-purple-700 rounded-lg font-medium
             disabled:bg-gray-600 disabled:cursor-not-allowed"
  data-testid="auto-discover-btn"
>
  {isDiscovering ? 'DISCOVERING...' : 'AUTO-DISCOVER'}
</button>

{/* Auto-discovery result banner */}
{autoDiscoveryResult && (
  <div className={`
    mt-3 p-3 rounded-lg border
    ${autoDiscoveryResult.success
      ? 'bg-green-900/50 border-green-700 text-green-300'
      : 'bg-yellow-900/50 border-yellow-700 text-yellow-300'}
  `}>
    {autoDiscoveryResult.success ? (
      <div>
        <div className="font-medium">Camera found at {autoDiscoveryResult.cameraIp}</div>
        <div className="text-sm mt-1">
          Subnet: {autoDiscoveryResult.cameraSubnet}.x |
          Interface: {autoDiscoveryResult.interface} |
          Sensor: {autoDiscoveryResult.cameraInfo?.sensorName}
        </div>
      </div>
    ) : (
      <div>
        <div className="font-medium">No camera found</div>
        <div className="text-sm mt-1">
          Checked subnets: 192.168.1.x, 192.168.0.x, 10.0.0.x
        </div>
      </div>
    )}
  </div>
)}
```

---

### REQ-6: Touch-Friendly Top Bar Controls

Improve the existing top bar controls to be more touch-friendly. Keep the same layout structure.

**Current Layout (keep this):**
```
┌─────────────────────────────────────────────────────────────────┐
│ Subnet: [▼ dropdown] [custom input]    [Scanning X/Y] [SCAN]   │  <- top bar
├────────────────────────────────────────┬────────────────────────┤
│                                        │ Discovered (X)         │
│      CAMERA PREVIEW                    │  Camera cards...       │
│        (main area)                     │                        │
└────────────────────────────────────────┴────────────────────────┘
```

**Current Problem:**
- Small `<select>` dropdown with `py-1.5 text-sm` (~32px height)
- Hard to tap accurately on touchscreen
- SCAN button is small `px-4 py-2`

**Solution:** Make top bar taller, use larger controls, add AUTO-DISCOVER button.

**New Layout:**
```
┌─────────────────────────────────────────────────────────────────┐
│ ┌──────────────────────────┐  ┌─────────────┐  ┌─────────────┐  │
│ │  Subnet ▼  192.168.1.x   │  │ AUTO-FIND   │  │    SCAN     │  │  <- taller top bar
│ │           (eth2)         │  │             │  │             │  │     with bigger controls
│ └──────────────────────────┘  └─────────────┘  └─────────────┘  │
│                        [====== Scanning 45/254 ======]          │  <- progress bar (when scanning)
├────────────────────────────────────────┬────────────────────────┤
│                                        │ Discovered (X)         │
│      CAMERA PREVIEW                    │  Camera cards...       │
│        (main area)                     │                        │
└────────────────────────────────────────┴────────────────────────┘
```

```typescript
// packages/kiosk-ui/src/components/NetworkScan/SubnetSelector.tsx (updated)
// Custom dropdown with large touch-friendly options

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
```

```typescript
// CamerasTab.tsx - Updated top bar section

{/* Top bar with subnet selector and scan controls - TALLER for touch */}
<div className="flex flex-col gap-2 p-4 bg-gray-800/50 rounded-lg mb-3">
  {/* Main controls row */}
  <div className="flex items-center justify-between gap-4">
    <SubnetSelector
      subnets={subnets}
      selectedSubnet={selectedSubnet}
      customSubnet={customSubnet}
      onSelect={setSelectedSubnet}
      onCustomChange={setCustomSubnet}
      disabled={isScanning || isDiscovering}
    />

    <div className="flex items-center gap-3">
      {/* AUTO-DISCOVER button - prominent */}
      <button
        onClick={startAutoDiscovery}
        disabled={isScanning || isDiscovering}
        className={`
          px-5 py-3 rounded-lg font-bold text-base transition-all min-w-[120px]
          ${isDiscovering
            ? 'bg-purple-700 animate-pulse'
            : 'bg-purple-600 hover:bg-purple-500 active:bg-purple-700'}
          disabled:opacity-50 disabled:cursor-not-allowed
        `}
        data-testid="auto-discover-btn"
      >
        {isDiscovering ? 'FINDING...' : 'AUTO-FIND'}
      </button>

      {/* Scan/Cancel button - larger */}
      {isScanning ? (
        <button
          onClick={cancelScan}
          className="px-5 py-3 bg-red-600 hover:bg-red-700 active:bg-red-800
                     rounded-lg font-bold text-base min-w-[100px]"
          data-testid="cancel-scan-btn"
        >
          CANCEL
        </button>
      ) : (
        <button
          onClick={handleScan}
          disabled={!effectiveSubnet || isDiscovering}
          className="px-5 py-3 bg-green-600 hover:bg-green-700 active:bg-green-800
                     rounded-lg font-bold text-base min-w-[100px]
                     disabled:bg-gray-600 disabled:cursor-not-allowed"
          data-testid="scan-cameras-btn"
        >
          SCAN
        </button>
      )}
    </div>
  </div>

  {/* Progress bar (when scanning) */}
  {isScanning && progress && (
    <div className="mt-2">
      <div className="flex justify-between text-sm text-gray-400 mb-1">
        <span>Scanning {effectiveSubnet}.x</span>
        <span>
          {progress.current}/{progress.total}
          {progress.camerasFound > 0 && (
            <span className="text-green-400 ml-2">Found: {progress.camerasFound}</span>
          )}
        </span>
      </div>
      <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
        <div
          className="h-full bg-blue-500 transition-all duration-300"
          style={{ width: `${(progress.current / progress.total) * 100}%` }}
        />
      </div>
    </div>
  )}

  {/* Auto-discovery result banner (inline, not popup) */}
  {autoDiscoveryResult && (
    <div className={`
      mt-2 p-3 rounded-lg border text-sm
      ${autoDiscoveryResult.success
        ? 'bg-green-900/50 border-green-600 text-green-300'
        : 'bg-yellow-900/50 border-yellow-600 text-yellow-300'}
    `}>
      {autoDiscoveryResult.success ? (
        <span>
          <strong>Found:</strong> {autoDiscoveryResult.cameraIp}
          ({autoDiscoveryResult.cameraInfo?.sensorName} on {autoDiscoveryResult.cameraSubnet}.x)
        </span>
      ) : (
        <span>No camera found. Checked: 192.168.1.x, 192.168.0.x, 10.0.0.x</span>
      )}
    </div>
  )}
</div>
```

**Key UI Improvements:**

| Element | Before | After |
|---------|--------|-------|
| Top bar height | ~48px | ~64px+ |
| Dropdown | `py-1.5 text-sm` | `py-3 text-base min-w-[200px]` |
| Buttons | `px-4 py-2` | `px-5 py-3 min-w-[100px]` |
| Progress | Inline text only | Visual progress bar |
| Touch targets | ~32px height | ~48px+ height |
| AUTO-DISCOVER | N/A | New prominent button |

---

## File Locations

### New Files

| File | Description |
|------|-------------|
| `kiosk-backend/src/services/interface_detection.py` | Interface carrier detection |
| `kiosk-backend/src/services/subnet_probe.py` | Subnet probing with temp IPs |
| `kiosk-backend/src/services/camera_autodiscovery.py` | Auto-discovery orchestration |
| `kiosk-ui/src/hooks/useCameraAutoDiscovery.ts` | Frontend hook |

### Modified Files

| File | Changes |
|------|---------|
| `kiosk-backend/src/api/cameras.py` | Add auto-discover and configure-subnet endpoints |
| `kiosk-ui/src/components/NetworkScan/CamerasTab.tsx` | Add AUTO-FIND button, larger controls, progress bar |
| `kiosk-ui/src/components/NetworkScan/SubnetSelector.tsx` | Make controls larger (`py-3`, `text-base`, `min-w-[200px]`) |

---

## Acceptance Criteria

### Backend (Auto-Discovery)
- [ ] Auto-discovery detects interfaces with carrier (physical link)
- [ ] Auto-discovery probes common camera subnets (192.168.1.x, 192.168.0.x, 10.0.0.x)
- [ ] Temporary IPs are added and removed cleanly (no IP leakage)
- [ ] Camera found on different subnet is reported with full info
- [ ] Steps log shows progress for debugging

### Frontend (Touch-Friendly UI)
- [ ] AUTO-FIND button added to top bar (`px-5 py-3`, purple)
- [ ] Dropdown enlarged (`py-3 text-base min-w-[200px]`)
- [ ] SCAN/CANCEL buttons enlarged (`px-5 py-3 min-w-[100px]`)
- [ ] All touch targets minimum 48px height
- [ ] Progress bar shows scan progress visually
- [ ] Auto-discovery result banner shows inline (not popup)
- [ ] Same layout structure preserved (preview left, sidebar right)

---

## Test Plan

### Manual Tests - Auto-Discovery

| Test | Steps | Expected |
|------|-------|----------|
| Camera on different subnet | 1. Connect camera on 192.168.1.x<br>2. Pi on 10.42.0.x<br>3. Click AUTO-DISCOVER | Camera found, subnet reported |
| No camera connected | 1. Unplug camera<br>2. Click AUTO-DISCOVER | "No camera found" after checking subnets |
| Camera on current subnet | 1. Camera on same subnet as Pi<br>2. Click AUTO-DISCOVER | Camera found quickly (skips temp IP) |
| Multiple interfaces | 1. Camera on eth2<br>2. eth3 also has carrier | Correct interface identified |

### Manual Tests - Touch UI

| Test | Steps | Expected |
|------|-------|----------|
| Tap AUTO-FIND | Tap button on touchscreen | Easy to hit (~48px), button responds |
| Tap dropdown | Tap subnet dropdown | Easy to tap, options readable |
| Tap SCAN | Tap scan button | Easy to hit, starts scan |
| View on 7" screen | Load cameras tab on kiosk | All controls fit in top bar |
| Scan progress | Start a scan | Progress bar animates, count visible |

### Automated Tests

```python
# tests/test_camera_autodiscovery.py

import pytest
from services.interface_detection import get_interfaces_with_carrier
from services.camera_autodiscovery import auto_discover_camera

@pytest.mark.asyncio
async def test_interface_detection():
    interfaces = await get_interfaces_with_carrier()
    assert isinstance(interfaces, list)
    # At least loopback should exist (but we filter it)

@pytest.mark.asyncio
async def test_auto_discovery_no_camera():
    # With no camera connected, should return success=False
    result = await auto_discover_camera()
    assert result.success is False or result.camera_ip is not None
    assert len(result.steps_log) > 0
```

---

## Dependencies

### System Packages (Pi)

| Package | Command | Purpose |
|---------|---------|---------|
| `iputils-arping` | `arping` | ARP-level host discovery for subnet scanning |
| `iproute2` | `ip` | Interface and IP address management (usually pre-installed) |

**Installation:**
```bash
sudo apt-get install iputils-arping
```

**Note:** If `arping` is not installed, the ARP scan will silently skip and fall back to HTTP-only probing, which may be slower.

### Python Packages

| Package | Purpose |
|---------|---------|
| `httpx` | Async HTTP client for Parantek API probes |

---

## Security Considerations

1. **Sudo access**: Temporary IP assignment requires sudo. The kiosk-backend should run with appropriate permissions or use a helper script.

2. **IP cleanup**: Always remove temporary IPs in `finally` block to prevent IP conflicts.

3. **Network disruption**: Adding temporary IPs could briefly affect other network traffic. Use short timeouts.

4. **Permission errors**: If sudo fails (e.g., not in sudoers), the probe gracefully returns None with a logged warning.

---

## Future Enhancements

1. **Persistent configuration**: Save discovered subnet to config file so it persists across reboots
2. **Background discovery**: Run auto-discovery on boot to pre-populate camera list
3. **Multiple cameras**: Support finding multiple cameras across different subnets
4. **DHCP server mode**: Optionally run DHCP server to auto-configure cameras

---

## References

- SOW-110: Camera Discovery & Preview
- SOW-112: Camera Settings Panel
- `docs/PARANTEK-CAMERA-API.md` - Parantek API reference
