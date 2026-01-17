# SOW-110: Camera Discovery & Live Preview

## Overview

| Field | Value |
|-------|-------|
| **Priority** | P2 - Medium |
| **Effort** | Medium-Large (5-7 days) |
| **Dependencies** | SOW-007 (Network Scan), go2rtc installation |
| **Status** | Draft |

**Note:** Effort increased from 4-5 days to 5-7 days after adding REQ-13 (ONVIF Discovery) and REQ-14 (Camera Auth UI).

## Background

The Network Scan page currently focuses on discovering and monitoring known devices on the test network (10.42.0.x). Users need the ability to discover IP cameras that may be on different subnets (e.g., 10.0.0.x) and view live video feeds directly on the kiosk display.

**Use Cases:**
- Verify camera connectivity before running video traffic tests
- Preview camera feed quality and framing
- Discover cameras on unfamiliar networks
- Troubleshoot camera issues without external tools

**Technical Context:**
- Kiosk LCD: 1920x1080 (16:9 aspect ratio)
- HD cameras typically stream 1920x1080 or 1280x720 (both 16:9)
- Browsers cannot play RTSP directly - requires transcoding proxy
- Pi has multiple network interfaces (wlan0 on 10.0.0.x, eth1-4 on 10.42.0.x)

---

## Requirements

### REQ-1: Tab Navigation Component

Add tab navigation to Network Scan page to switch between Devices and Cameras views.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/TabNavigation.tsx

import { type ReactNode } from 'react';

export type NetworkScanTab = 'devices' | 'cameras';

export interface TabNavigationProps {
  activeTab: NetworkScanTab;
  onTabChange: (tab: NetworkScanTab) => void;
  cameraCount?: number;
  hasLivePreview?: boolean;
}

export function TabNavigation({
  activeTab,
  onTabChange,
  cameraCount = 0,
  hasLivePreview = false,
}: TabNavigationProps) {
  return (
    <div
      className="flex gap-1 bg-gray-800 p-1 rounded-lg"
      role="tablist"
      aria-label="Network scan views"
    >
      <button
        role="tab"
        aria-selected={activeTab === 'devices'}
        aria-controls="devices-panel"
        onClick={() => onTabChange('devices')}
        className={`
          px-6 py-2 rounded-md font-medium transition-all
          ${activeTab === 'devices'
            ? 'bg-blue-600 text-white'
            : 'text-gray-400 hover:text-white hover:bg-gray-700'}
        `}
        data-testid="tab-devices"
      >
        DEVICES
      </button>
      <button
        role="tab"
        aria-selected={activeTab === 'cameras'}
        aria-controls="cameras-panel"
        onClick={() => onTabChange('cameras')}
        className={`
          px-6 py-2 rounded-md font-medium transition-all flex items-center gap-2
          ${activeTab === 'cameras'
            ? 'bg-blue-600 text-white'
            : 'text-gray-400 hover:text-white hover:bg-gray-700'}
        `}
        data-testid="tab-cameras"
      >
        CAMERAS
        {cameraCount > 0 && (
          <span className="bg-gray-600 px-2 py-0.5 rounded-full text-xs">
            {cameraCount}
          </span>
        )}
        {hasLivePreview && (
          <span className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />
        )}
      </button>
    </div>
  );
}
```

---

### REQ-2: Multi-Subnet Scanner Service

Backend service to scan configurable IP ranges for cameras.

```python
# packages/kiosk-backend/src/services/camera_discovery.py

import asyncio
import socket
from dataclasses import dataclass
from typing import Optional
from enum import Enum

class CameraProtocol(Enum):
    RTSP = "rtsp"
    HTTP = "http"
    ONVIF = "onvif"

@dataclass
class DiscoveredCamera:
    ip: str
    rtsp_port: Optional[int] = None      # Usually 554
    http_port: Optional[int] = None      # Usually 80 or 8080
    rtsp_path: Optional[str] = None      # e.g., "/Streaming/Channels/101"
    name: Optional[str] = None           # From HTTP probe or ONVIF
    manufacturer: Optional[str] = None
    is_reachable: bool = True

class CameraDiscoveryService:
    """Discovers IP cameras on specified subnets."""

    # Common RTSP paths to probe
    RTSP_PATHS = [
        "/",
        "/Streaming/Channels/101",       # Hikvision
        "/cam/realmonitor",              # Dahua
        "/live/ch00_0",                  # Generic
        "/stream1",                      # Generic
        "/h264Preview_01_main",          # Reolink
    ]

    CAMERA_PORTS = {
        "rtsp": [554, 8554],
        "http": [80, 8080, 8000],
    }

    def __init__(self):
        self._scan_active = False
        self._cancel_requested = False

    async def scan_subnet(
        self,
        subnet: str,              # e.g., "10.0.0"
        start: int = 1,
        end: int = 254,
        on_progress: Optional[callable] = None,
        on_found: Optional[callable] = None,
    ) -> list[DiscoveredCamera]:
        """
        Scan a subnet range for cameras.

        Args:
            subnet: First 3 octets, e.g., "10.0.0"
            start: Start of range (1-254)
            end: End of range (1-254)
            on_progress: Callback(current, total)
            on_found: Callback(camera) when camera discovered

        Returns:
            List of discovered cameras
        """
        self._scan_active = True
        self._cancel_requested = False
        cameras = []
        total = end - start + 1

        # Scan in batches of 10 for performance
        batch_size = 10

        for batch_start in range(start, end + 1, batch_size):
            if self._cancel_requested:
                break

            batch_end = min(batch_start + batch_size, end + 1)
            batch_ips = [f"{subnet}.{i}" for i in range(batch_start, batch_end)]

            # Parallel port check for batch
            tasks = [self._check_camera(ip) for ip in batch_ips]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, DiscoveredCamera) and result.rtsp_port:
                    cameras.append(result)
                    if on_found:
                        on_found(result)

            if on_progress:
                on_progress(batch_end - start, total)

        self._scan_active = False
        return cameras

    async def _check_camera(self, ip: str) -> Optional[DiscoveredCamera]:
        """Check if IP has camera ports open."""
        camera = DiscoveredCamera(ip=ip)

        # Check RTSP ports
        for port in self.CAMERA_PORTS["rtsp"]:
            if await self._is_port_open(ip, port, timeout=0.5):
                camera.rtsp_port = port
                break

        # Check HTTP ports
        for port in self.CAMERA_PORTS["http"]:
            if await self._is_port_open(ip, port, timeout=0.5):
                camera.http_port = port
                break

        # Only return if RTSP port found
        if camera.rtsp_port:
            # Try to get camera name from HTTP
            if camera.http_port:
                camera.name = await self._probe_http_name(ip, camera.http_port)
            return camera

        return None

    async def _is_port_open(self, ip: str, port: int, timeout: float = 1.0) -> bool:
        """Check if a TCP port is open."""
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=timeout
            )
            writer.close()
            await writer.wait_closed()
            return True
        except (asyncio.TimeoutError, ConnectionRefusedError, OSError):
            return False

    async def _probe_http_name(self, ip: str, port: int) -> Optional[str]:
        """Try to get camera name/model from HTTP headers."""
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=1.0
            )
            writer.write(b"GET / HTTP/1.0\r\nHost: " + ip.encode() + b"\r\n\r\n")
            await writer.drain()

            response = await asyncio.wait_for(reader.read(1024), timeout=1.0)
            writer.close()
            await writer.wait_closed()

            # Parse Server header
            for line in response.decode(errors='ignore').split('\r\n'):
                if line.lower().startswith('server:'):
                    return line.split(':', 1)[1].strip()

            return None
        except Exception:
            return None

    def cancel(self):
        """Cancel ongoing scan."""
        self._cancel_requested = True


# Singleton instance
camera_discovery = CameraDiscoveryService()
```

---

### REQ-3: Camera Discovery API Endpoints

```python
# packages/kiosk-backend/src/api/cameras.py

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from typing import Optional
from ..services.camera_discovery import camera_discovery, DiscoveredCamera

router = APIRouter(prefix="/cameras", tags=["cameras"])

class SubnetScanRequest(BaseModel):
    subnet: str           # e.g., "10.0.0"
    start: int = 1
    end: int = 254

class CameraResponse(BaseModel):
    ip: str
    rtsp_port: Optional[int]
    http_port: Optional[int]
    rtsp_path: Optional[str]
    name: Optional[str]
    is_reachable: bool

class ScanProgressResponse(BaseModel):
    current: int
    total: int
    cameras_found: int
    is_complete: bool

# In-memory state for current scan
_scan_state = {
    "cameras": [],
    "progress": {"current": 0, "total": 0},
    "is_scanning": False,
}

@router.post("/scan")
async def start_camera_scan(request: SubnetScanRequest):
    """Start scanning a subnet for cameras."""
    if _scan_state["is_scanning"]:
        return {"error": "Scan already in progress"}

    _scan_state["is_scanning"] = True
    _scan_state["cameras"] = []
    _scan_state["progress"] = {"current": 0, "total": request.end - request.start + 1}

    def on_progress(current, total):
        _scan_state["progress"] = {"current": current, "total": total}

    def on_found(camera: DiscoveredCamera):
        _scan_state["cameras"].append(camera)

    # Run scan in background
    import asyncio
    asyncio.create_task(_run_scan(request, on_progress, on_found))

    return {"status": "started", "total": request.end - request.start + 1}

async def _run_scan(request: SubnetScanRequest, on_progress, on_found):
    try:
        await camera_discovery.scan_subnet(
            request.subnet,
            request.start,
            request.end,
            on_progress,
            on_found
        )
    finally:
        _scan_state["is_scanning"] = False

@router.post("/scan/cancel")
async def cancel_camera_scan():
    """Cancel ongoing camera scan."""
    camera_discovery.cancel()
    _scan_state["is_scanning"] = False
    return {"status": "cancelled"}

@router.get("/scan/progress")
async def get_scan_progress() -> ScanProgressResponse:
    """Get current scan progress."""
    return ScanProgressResponse(
        current=_scan_state["progress"]["current"],
        total=_scan_state["progress"]["total"],
        cameras_found=len(_scan_state["cameras"]),
        is_complete=not _scan_state["is_scanning"],
    )

@router.get("/discovered")
async def get_discovered_cameras() -> list[CameraResponse]:
    """Get list of discovered cameras."""
    return [
        CameraResponse(
            ip=c.ip,
            rtsp_port=c.rtsp_port,
            http_port=c.http_port,
            rtsp_path=c.rtsp_path,
            name=c.name,
            is_reachable=c.is_reachable,
        )
        for c in _scan_state["cameras"]
    ]

@router.get("/subnets")
async def get_available_subnets():
    """Get available network subnets from Pi's interfaces."""
    import subprocess
    result = subprocess.run(
        ["ip", "-4", "-o", "addr", "show"],
        capture_output=True,
        text=True
    )

    subnets = []
    for line in result.stdout.strip().split('\n'):
        parts = line.split()
        if len(parts) >= 4:
            iface = parts[1]
            ip_cidr = parts[3]
            ip = ip_cidr.split('/')[0]
            # Get first 3 octets
            octets = ip.split('.')
            if len(octets) == 4:
                subnet = '.'.join(octets[:3])
                subnets.append({
                    "interface": iface,
                    "subnet": subnet,
                    "ip": ip,
                })

    return {"subnets": subnets}
```

---

### REQ-4: go2rtc Integration Service

Backend service to manage go2rtc for RTSP to WebRTC transcoding.

```python
# packages/kiosk-backend/src/services/rtsp_proxy.py

import asyncio
import subprocess
import httpx
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class RTSPProxyService:
    """
    Manages go2rtc for RTSP to WebRTC transcoding.

    go2rtc provides:
    - RTSP input
    - WebRTC output (browser-compatible)
    - Low latency (~500ms)
    - Automatic codec handling
    """

    GO2RTC_PORT = 1984
    GO2RTC_API = f"http://127.0.0.1:{GO2RTC_PORT}/api"
    CONFIG_PATH = Path("/tmp/go2rtc.yaml")

    def __init__(self):
        self._process: Optional[subprocess.Popen] = None
        self._streams: dict[str, str] = {}  # camera_id -> rtsp_url

    async def start(self):
        """Start go2rtc process if not running."""
        if self._process and self._process.poll() is None:
            return  # Already running

        # Write minimal config
        config = """
api:
  listen: ":1984"

webrtc:
  candidates:
    - stun:stun.l.google.com:19302

streams: {}
"""
        self.CONFIG_PATH.write_text(config)

        try:
            self._process = subprocess.Popen(
                ["go2rtc", "-config", str(self.CONFIG_PATH)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # Wait for startup
            await asyncio.sleep(1)
            logger.info("go2rtc started on port %d", self.GO2RTC_PORT)
        except FileNotFoundError:
            logger.error("go2rtc not found. Install with: sudo apt install go2rtc")
            raise RuntimeError("go2rtc not installed")

    async def stop(self):
        """Stop go2rtc process."""
        if self._process:
            self._process.terminate()
            self._process.wait(timeout=5)
            self._process = None
            self._streams.clear()

    async def add_stream(self, camera_id: str, rtsp_url: str) -> str:
        """
        Add an RTSP stream to go2rtc.

        Args:
            camera_id: Unique identifier for the camera
            rtsp_url: Full RTSP URL (e.g., rtsp://10.0.0.16:554/stream)

        Returns:
            WebRTC stream URL for frontend
        """
        await self.start()  # Ensure running

        async with httpx.AsyncClient() as client:
            # Add stream via API
            response = await client.put(
                f"{self.GO2RTC_API}/streams",
                params={"name": camera_id, "src": rtsp_url}
            )
            response.raise_for_status()

        self._streams[camera_id] = rtsp_url

        # Return WebRTC URL
        return f"http://127.0.0.1:{self.GO2RTC_PORT}/stream/{camera_id}"

    async def remove_stream(self, camera_id: str):
        """Remove a stream from go2rtc."""
        if camera_id not in self._streams:
            return

        async with httpx.AsyncClient() as client:
            await client.delete(
                f"{self.GO2RTC_API}/streams",
                params={"name": camera_id}
            )

        del self._streams[camera_id]

    async def get_webrtc_offer(self, camera_id: str) -> dict:
        """Get WebRTC offer for a stream."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.GO2RTC_API}/webrtc",
                params={"src": camera_id},
                json={"type": "offer", "sdp": ""}
            )
            return response.json()

    def get_stream_url(self, camera_id: str) -> Optional[str]:
        """Get the go2rtc stream URL for embedding."""
        if camera_id in self._streams:
            return f"http://127.0.0.1:{self.GO2RTC_PORT}/stream/{camera_id}?video"
        return None

    def is_running(self) -> bool:
        """Check if go2rtc is running."""
        return self._process is not None and self._process.poll() is None

    def list_streams(self) -> list[dict]:
        """
        List all currently active streams.

        Returns:
            List of stream info dicts with camera_id and rtsp_url
        """
        return [
            {"camera_id": camera_id, "rtsp_url": rtsp_url}
            for camera_id, rtsp_url in self._streams.items()
        ]


# Singleton instance
rtsp_proxy = RTSPProxyService()
```

---

### REQ-5: Stream Management API

```python
# packages/kiosk-backend/src/api/streams.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from ..services.rtsp_proxy import rtsp_proxy

router = APIRouter(prefix="/streams", tags=["streams"])

class StartStreamRequest(BaseModel):
    camera_id: str
    ip: str
    port: int = 554
    path: str = "/"
    username: Optional[str] = None
    password: Optional[str] = None

class StreamResponse(BaseModel):
    camera_id: str
    stream_url: str
    webrtc_url: str

@router.post("/start")
async def start_stream(request: StartStreamRequest) -> StreamResponse:
    """Start streaming from a camera via go2rtc."""
    # Build RTSP URL
    if request.username and request.password:
        rtsp_url = f"rtsp://{request.username}:{request.password}@{request.ip}:{request.port}{request.path}"
    else:
        rtsp_url = f"rtsp://{request.ip}:{request.port}{request.path}"

    try:
        stream_url = await rtsp_proxy.add_stream(request.camera_id, rtsp_url)
        return StreamResponse(
            camera_id=request.camera_id,
            stream_url=stream_url,
            webrtc_url=f"/api/streams/webrtc/{request.camera_id}",
        )
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{camera_id}")
async def stop_stream(camera_id: str):
    """Stop streaming from a camera."""
    await rtsp_proxy.remove_stream(camera_id)
    return {"status": "stopped"}

@router.get("/webrtc/{camera_id}")
async def get_webrtc_info(camera_id: str):
    """Get WebRTC connection info for a stream."""
    url = rtsp_proxy.get_stream_url(camera_id)
    if not url:
        raise HTTPException(status_code=404, detail="Stream not found")
    return {
        "iframe_url": url,
        "go2rtc_api": f"http://localhost:1984/api/webrtc?src={camera_id}",
    }

@router.get("/status")
async def get_proxy_status():
    """Get go2rtc proxy status."""
    return {
        "running": rtsp_proxy.is_running(),
        "port": rtsp_proxy.GO2RTC_PORT,
    }

@router.get("/list")
async def list_streams():
    """List all active streams."""
    streams = rtsp_proxy.list_streams()
    return {
        "streams": streams,
        "count": len(streams),
    }
```

---

### REQ-6: Camera Discovery Hook

```typescript
// packages/kiosk-ui/src/hooks/useCameraDiscovery.ts

import { useState, useCallback } from 'react';
import { api } from '../api/kiosk-backend';

export interface DiscoveredCamera {
  ip: string;
  rtspPort: number | null;
  httpPort: number | null;
  rtspPath: string | null;
  name: string | null;
  isReachable: boolean;
}

export interface Subnet {
  interface: string;
  subnet: string;
  ip: string;
}

export interface ScanProgress {
  current: number;
  total: number;
  camerasFound: number;
  isComplete: boolean;
}

export function useCameraDiscovery() {
  const [cameras, setCameras] = useState<DiscoveredCamera[]>([]);
  const [subnets, setSubnets] = useState<Subnet[]>([]);
  const [isScanning, setIsScanning] = useState(false);
  const [progress, setProgress] = useState<ScanProgress | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchSubnets = useCallback(async () => {
    try {
      const response = await api.get('/cameras/subnets');
      setSubnets(response.data.subnets);
    } catch (err) {
      setError('Failed to fetch network interfaces');
    }
  }, []);

  const startScan = useCallback(async (subnet: string, start = 1, end = 254) => {
    setIsScanning(true);
    setError(null);
    setCameras([]);

    try {
      await api.post('/cameras/scan', { subnet, start, end });

      // Poll for progress
      const pollInterval = setInterval(async () => {
        try {
          const progressRes = await api.get('/cameras/scan/progress');
          const prog = progressRes.data;

          setProgress({
            current: prog.current,
            total: prog.total,
            camerasFound: prog.cameras_found,
            isComplete: prog.is_complete,
          });

          if (prog.is_complete) {
            clearInterval(pollInterval);
            setIsScanning(false);

            // Fetch final camera list
            const camerasRes = await api.get('/cameras/discovered');
            setCameras(camerasRes.data.map((c: any) => ({
              ip: c.ip,
              rtspPort: c.rtsp_port,
              httpPort: c.http_port,
              rtspPath: c.rtsp_path,
              name: c.name,
              isReachable: c.is_reachable,
            })));
          }
        } catch {
          clearInterval(pollInterval);
          setIsScanning(false);
        }
      }, 500);

    } catch (err) {
      setError('Failed to start scan');
      setIsScanning(false);
    }
  }, []);

  const cancelScan = useCallback(async () => {
    try {
      await api.post('/cameras/scan/cancel');
      setIsScanning(false);
    } catch {
      // Ignore errors
    }
  }, []);

  return {
    cameras,
    subnets,
    isScanning,
    progress,
    error,
    fetchSubnets,
    startScan,
    cancelScan,
  };
}
```

---

### REQ-7: Camera Stream Hook

```typescript
// packages/kiosk-ui/src/hooks/useCameraStream.ts

import { useState, useCallback } from 'react';
import { api } from '../api/kiosk-backend';

export interface StreamInfo {
  cameraId: string;
  streamUrl: string;
  webrtcUrl: string;
}

export function useCameraStream() {
  const [activeStream, setActiveStream] = useState<StreamInfo | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const startStream = useCallback(async (
    cameraId: string,
    ip: string,
    port: number = 554,
    path: string = '/'
  ) => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await api.post('/streams/start', {
        camera_id: cameraId,
        ip,
        port,
        path,
      });

      setActiveStream({
        cameraId: response.data.camera_id,
        streamUrl: response.data.stream_url,
        webrtcUrl: response.data.webrtc_url,
      });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to start stream');
    } finally {
      setIsLoading(false);
    }
  }, []);

  const stopStream = useCallback(async () => {
    if (!activeStream) return;

    try {
      await api.delete(`/streams/${activeStream.cameraId}`);
    } catch {
      // Ignore errors
    }

    setActiveStream(null);
  }, [activeStream]);

  return {
    activeStream,
    isLoading,
    error,
    startStream,
    stopStream,
  };
}
```

---

### REQ-8: Camera Preview Component

```typescript
// packages/kiosk-ui/src/components/NetworkScan/CameraPreview.tsx

import { useEffect, useRef, useState } from 'react';

export interface CameraPreviewProps {
  streamUrl: string | null;
  cameraIp: string | null;
  isLoading?: boolean;
  error?: string | null;
  onClose?: () => void;
}

export function CameraPreview({
  streamUrl,
  cameraIp,
  isLoading = false,
  error = null,
  onClose,
}: CameraPreviewProps) {
  const iframeRef = useRef<HTMLIFrameElement>(null);
  const [streamError, setStreamError] = useState(false);

  // Reset error state when stream URL changes
  useEffect(() => {
    setStreamError(false);
  }, [streamUrl]);

  if (!streamUrl && !isLoading && !error) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-900 rounded-lg">
        <div className="text-center text-gray-500">
          <div className="text-6xl mb-4">📷</div>
          <p className="text-xl">Select a camera to preview</p>
          <p className="text-sm mt-2">Click PREVIEW on a discovered camera</p>
        </div>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-900 rounded-lg">
        <div className="text-center">
          <div className="animate-spin text-4xl mb-4">⏳</div>
          <p className="text-xl">Connecting to {cameraIp}...</p>
        </div>
      </div>
    );
  }

  if (error || streamError) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-900 rounded-lg">
        <div className="text-center text-red-400">
          <div className="text-6xl mb-4">⚠️</div>
          <p className="text-xl">Stream Error</p>
          <p className="text-sm mt-2">{error || 'Failed to load video stream'}</p>
          {onClose && (
            <button
              onClick={onClose}
              className="mt-4 px-4 py-2 bg-gray-700 rounded-lg hover:bg-gray-600"
            >
              Close
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 relative bg-black rounded-lg overflow-hidden">
      {/* go2rtc iframe embed */}
      <iframe
        ref={iframeRef}
        src={streamUrl!}
        className="w-full h-full border-0"
        allow="autoplay"
        onError={() => setStreamError(true)}
        data-testid="camera-preview-iframe"
      />

      {/* Overlay with camera info */}
      <div className="absolute top-4 left-4 bg-black/70 px-3 py-1 rounded text-sm">
        <span className="text-red-500 mr-2">● LIVE</span>
        <span>{cameraIp}</span>
      </div>

      {/* Close button */}
      {onClose && (
        <button
          onClick={onClose}
          className="absolute top-4 right-4 w-10 h-10 bg-black/70 rounded-full
                     flex items-center justify-center hover:bg-black/90 transition-colors"
          aria-label="Close preview"
        >
          ✕
        </button>
      )}
    </div>
  );
}
```

---

### REQ-9: Camera List Sidebar Component

```typescript
// packages/kiosk-ui/src/components/NetworkScan/CameraListSidebar.tsx

import { type DiscoveredCamera } from '../../hooks/useCameraDiscovery';

export interface CameraListSidebarProps {
  cameras: DiscoveredCamera[];
  selectedIp: string | null;
  onSelect: (ip: string) => void;
  onPreview: (camera: DiscoveredCamera) => void;
  isScanning: boolean;
}

export function CameraListSidebar({
  cameras,
  selectedIp,
  onSelect,
  onPreview,
  isScanning,
}: CameraListSidebarProps) {
  return (
    <div className="w-[280px] bg-gray-800 rounded-lg flex flex-col">
      {/* Header */}
      <div className="p-3 border-b border-gray-700">
        <h3 className="font-medium text-gray-300">
          Discovered ({cameras.length})
        </h3>
      </div>

      {/* Camera list */}
      <div className="flex-1 overflow-y-auto p-2 space-y-2">
        {cameras.length === 0 && !isScanning && (
          <div className="text-center text-gray-500 py-8">
            <p>No cameras found</p>
            <p className="text-sm mt-1">Run a scan to discover cameras</p>
          </div>
        )}

        {isScanning && cameras.length === 0 && (
          <div className="text-center text-gray-500 py-8">
            <div className="animate-pulse">Scanning...</div>
          </div>
        )}

        {cameras.map((camera) => (
          <div
            key={camera.ip}
            className={`
              p-3 rounded-lg cursor-pointer transition-all
              ${selectedIp === camera.ip
                ? 'bg-blue-600 ring-2 ring-blue-400'
                : 'bg-gray-700 hover:bg-gray-650'}
            `}
            onClick={() => onSelect(camera.ip)}
            data-testid={`camera-card-${camera.ip}`}
          >
            <div className="flex items-center justify-between mb-1">
              <span className="font-mono font-medium">{camera.ip}</span>
              <span className={`w-2 h-2 rounded-full ${
                camera.isReachable ? 'bg-green-500' : 'bg-gray-500'
              }`} />
            </div>

            <div className="text-sm text-gray-400 space-y-0.5">
              {camera.name && <div>{camera.name}</div>}
              <div>RTSP:{camera.rtspPort || '?'}</div>
              {camera.httpPort && <div>HTTP:{camera.httpPort}</div>}
            </div>

            <button
              onClick={(e) => {
                e.stopPropagation();
                onPreview(camera);
              }}
              disabled={!camera.isReachable}
              className={`
                mt-2 w-full py-1.5 rounded font-medium text-sm
                ${camera.isReachable
                  ? 'bg-green-600 hover:bg-green-700'
                  : 'bg-gray-600 cursor-not-allowed'}
              `}
              data-testid={`preview-btn-${camera.ip}`}
            >
              PREVIEW
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
```

---

### REQ-10: Subnet Selector Component

```typescript
// packages/kiosk-ui/src/components/NetworkScan/SubnetSelector.tsx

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
```

---

### REQ-11: Cameras Tab Main Component

Integrates all camera components into the Option A layout.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/CamerasTab.tsx

import { useState, useEffect } from 'react';
import { useCameraDiscovery, type DiscoveredCamera } from '../../hooks/useCameraDiscovery';
import { useCameraStream } from '../../hooks/useCameraStream';
import { CameraPreview } from './CameraPreview';
import { CameraListSidebar } from './CameraListSidebar';
import { SubnetSelector } from './SubnetSelector';

export function CamerasTab() {
  const {
    cameras,
    subnets,
    isScanning,
    progress,
    error: scanError,
    fetchSubnets,
    startScan,
    cancelScan,
  } = useCameraDiscovery();

  const {
    activeStream,
    isLoading: isStreamLoading,
    error: streamError,
    startStream,
    stopStream,
  } = useCameraStream();

  const [selectedSubnet, setSelectedSubnet] = useState<string | null>(null);
  const [customSubnet, setCustomSubnet] = useState('');
  const [selectedCameraIp, setSelectedCameraIp] = useState<string | null>(null);

  // Fetch available subnets on mount
  useEffect(() => {
    fetchSubnets();
  }, [fetchSubnets]);

  // Auto-select first subnet
  useEffect(() => {
    if (subnets.length > 0 && !selectedSubnet) {
      // Prefer 10.0.0.x if available (main network)
      const mainNet = subnets.find(s => s.subnet === '10.0.0');
      setSelectedSubnet(mainNet?.subnet || subnets[0].subnet);
    }
  }, [subnets, selectedSubnet]);

  const handleScan = () => {
    const subnet = selectedSubnet === 'custom' ? customSubnet : selectedSubnet;
    if (subnet) {
      startScan(subnet);
    }
  };

  const handlePreview = (camera: DiscoveredCamera) => {
    // Stop any existing stream
    if (activeStream) {
      stopStream();
    }

    // Start new stream
    const cameraId = `cam-${camera.ip.replace(/\./g, '-')}`;
    startStream(cameraId, camera.ip, camera.rtspPort || 554, camera.rtspPath || '/');
    setSelectedCameraIp(camera.ip);
  };

  const handleClosePreview = () => {
    stopStream();
    setSelectedCameraIp(null);
  };

  const effectiveSubnet = selectedSubnet === 'custom' ? customSubnet : selectedSubnet;

  return (
    <div className="flex-1 flex flex-col min-h-0">
      {/* Top bar with subnet selector and scan controls */}
      <div className="flex items-center justify-between p-3 bg-gray-800/50 rounded-lg mb-3">
        <SubnetSelector
          subnets={subnets}
          selectedSubnet={selectedSubnet}
          customSubnet={customSubnet}
          onSelect={setSelectedSubnet}
          onCustomChange={setCustomSubnet}
          disabled={isScanning}
        />

        <div className="flex items-center gap-4">
          {/* Progress indicator */}
          {isScanning && progress && (
            <div className="text-sm text-gray-400">
              Scanning: {progress.current}/{progress.total}
              {progress.camerasFound > 0 && (
                <span className="text-green-400 ml-2">
                  Found: {progress.camerasFound}
                </span>
              )}
            </div>
          )}

          {/* Scan/Cancel button */}
          {isScanning ? (
            <button
              onClick={cancelScan}
              className="px-4 py-2 bg-red-600 hover:bg-red-700 rounded-lg font-medium"
              data-testid="cancel-scan-btn"
            >
              CANCEL
            </button>
          ) : (
            <button
              onClick={handleScan}
              disabled={!effectiveSubnet}
              className="px-4 py-2 bg-green-600 hover:bg-green-700 rounded-lg font-medium
                         disabled:bg-gray-600 disabled:cursor-not-allowed"
              data-testid="scan-cameras-btn"
            >
              SCAN
            </button>
          )}
        </div>
      </div>

      {/* Main content: Preview + Sidebar */}
      <div className="flex-1 flex gap-3 min-h-0">
        {/* Camera Preview (main area) */}
        <CameraPreview
          streamUrl={activeStream?.streamUrl || null}
          cameraIp={selectedCameraIp}
          isLoading={isStreamLoading}
          error={streamError}
          onClose={handleClosePreview}
        />

        {/* Camera List Sidebar (right) */}
        <CameraListSidebar
          cameras={cameras}
          selectedIp={selectedCameraIp}
          onSelect={setSelectedCameraIp}
          onPreview={handlePreview}
          isScanning={isScanning}
        />
      </div>

      {/* Error banner */}
      {scanError && (
        <div className="mt-3 p-3 bg-red-900/50 border border-red-700 rounded-lg text-red-300">
          {scanError}
        </div>
      )}
    </div>
  );
}
```

---

### REQ-12: Updated Network Scan Page

Integrate tabs into the existing Network Scan page.

```typescript
// packages/kiosk-ui/src/pages/NetworkScan/index.tsx (partial update)

// Add imports
import { TabNavigation, type NetworkScanTab } from '../../components/NetworkScan/TabNavigation';
import { CamerasTab } from '../../components/NetworkScan/CamerasTab';

// Inside component, add state:
const [activeTab, setActiveTab] = useState<NetworkScanTab>('devices');

// In the header, after the title, add tabs:
<TabNavigation
  activeTab={activeTab}
  onTabChange={setActiveTab}
  cameraCount={0}  // TODO: Connect to camera discovery
  hasLivePreview={false}  // TODO: Connect to stream state
/>

// Replace main content with conditional rendering:
<main className="flex-1 min-h-0 p-4 flex flex-col">
  {activeTab === 'devices' ? (
    <>
      {/* Existing devices content */}
      <div className="flex items-center justify-between mb-3">
        <ProgressBar ... />
        <button ... >ONLINE ONLY</button>
      </div>
      <DeviceTable ... />
    </>
  ) : (
    <CamerasTab />
  )}
</main>

// Update footer to show different buttons per tab
<footer className="h-[80px] border-t border-card-border px-6 flex items-center justify-between">
  {activeTab === 'devices' ? (
    <>
      {/* Existing scan mode toggle and buttons */}
    </>
  ) : (
    <>
      {/* Camera tab footer - could be empty or have additional controls */}
      <div />
      <div className="text-gray-500 text-sm">
        go2rtc proxy on port 1984
      </div>
    </>
  )}
</footer>
```

---

## File Locations

### New Files

| File | Description |
|------|-------------|
| `kiosk-backend/src/services/camera_discovery.py` | Camera subnet scanner |
| `kiosk-backend/src/services/rtsp_proxy.py` | go2rtc integration |
| `kiosk-backend/src/api/cameras.py` | Camera discovery endpoints |
| `kiosk-backend/src/api/streams.py` | Stream management endpoints |
| `kiosk-ui/src/hooks/useCameraDiscovery.ts` | Camera discovery hook |
| `kiosk-ui/src/hooks/useCameraStream.ts` | Stream management hook |
| `kiosk-ui/src/components/NetworkScan/TabNavigation.tsx` | Tab switcher |
| `kiosk-ui/src/components/NetworkScan/CamerasTab.tsx` | Main cameras tab |
| `kiosk-ui/src/components/NetworkScan/CameraPreview.tsx` | Video preview |
| `kiosk-ui/src/components/NetworkScan/CameraListSidebar.tsx` | Camera list |
| `kiosk-ui/src/components/NetworkScan/SubnetSelector.tsx` | Subnet dropdown |

### Modified Files

| File | Changes |
|------|---------|
| `kiosk-backend/src/main.py` | Register cameras and streams routers |
| `kiosk-ui/src/pages/NetworkScan/index.tsx` | Add tab navigation, conditional content |
| `kiosk-ui/src/components/NetworkScan/index.ts` | Export new components |

---

## Dependencies

### System Requirements

```bash
# Install go2rtc on Raspberry Pi
sudo apt update
sudo apt install -y go2rtc

# Or download binary directly
wget https://github.com/AlexxIT/go2rtc/releases/latest/download/go2rtc_linux_arm64
chmod +x go2rtc_linux_arm64
sudo mv go2rtc_linux_arm64 /usr/local/bin/go2rtc
```

### Python Dependencies

```
# Add to kiosk-backend/requirements.txt
httpx>=0.24.0  # For go2rtc API calls
```

---

## Acceptance Criteria

### Camera Discovery
- [ ] Tab navigation switches between Devices and Cameras views
- [ ] Subnet dropdown shows all Pi network interfaces
- [ ] Custom subnet input accepts valid subnet format
- [ ] Scan discovers cameras with RTSP port 554 open
- [ ] Progress updates during scan
- [ ] Cancel stops scan immediately
- [ ] Discovered cameras listed in sidebar

### Live Preview
- [ ] Click PREVIEW starts video stream
- [ ] go2rtc process starts automatically
- [ ] Video displays in main preview area
- [ ] LIVE indicator shown on active stream
- [ ] Close button stops stream
- [ ] Error state shown for unreachable cameras
- [ ] Loading state shown while connecting

### Layout
- [ ] Preview area maintains 16:9 aspect ratio
- [ ] Sidebar width fixed at 280px
- [ ] Responsive to different camera counts
- [ ] No scrollbars on main preview

### Performance
- [ ] Subnet scan (254 IPs) completes in <30 seconds
- [ ] ONVIF WS-Discovery completes in <5 seconds
- [ ] Video latency <500ms (go2rtc WebRTC mode)
- [ ] Fallback: Video latency <1.5 seconds (go2rtc MSE mode)
- [ ] Smooth tab switching

---

## Test Plan

### Unit Tests
- Camera discovery service subnet parsing
- RTSP URL building with/without credentials
- Port checking timeout handling

### Integration Tests
- Full scan to discovery flow
- go2rtc stream start/stop
- API endpoint responses

### Manual Tests

| Test | Steps | Expected |
|------|-------|----------|
| Discover camera | 1. Go to Cameras tab<br>2. Select 10.0.0.x<br>3. Click SCAN | Camera at 10.0.0.16 appears in list |
| Preview camera | 1. Click PREVIEW on discovered camera | Live video shows in main area |
| Switch cameras | 1. Preview one camera<br>2. Click PREVIEW on another | Stream switches, no artifacts |
| Custom subnet | 1. Select "Custom"<br>2. Enter "192.168.1"<br>3. SCAN | Scans custom range |
| Cancel scan | 1. Start scan<br>2. Click CANCEL | Scan stops, partial results shown |
| Tab switch | 1. Preview a camera<br>2. Switch to Devices<br>3. Switch back | Preview still active |

---

## Additional Requirements (In Scope)

### REQ-13: Basic ONVIF Discovery

**NOTE:** ONVIF discovery is critical for production cameras. Moved from future enhancement to in-scope.

```python
# packages/kiosk-backend/src/services/onvif_discovery.py

import asyncio
from xml.etree import ElementTree as ET
import socket

class ONVIFDiscovery:
    """WS-Discovery for ONVIF-compliant cameras."""

    WS_DISCOVERY_PORT = 3702
    MULTICAST_IP = "239.255.255.250"

    # WS-Discovery probe message
    PROBE_MESSAGE = '''<?xml version="1.0" encoding="UTF-8"?>
    <s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"
                xmlns:a="http://schemas.xmlsoap.org/ws/2004/08/addressing"
                xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery">
      <s:Header>
        <a:Action>http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</a:Action>
        <a:MessageID>uuid:{uuid}</a:MessageID>
        <a:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</a:To>
      </s:Header>
      <s:Body>
        <d:Probe>
          <d:Types>dn:NetworkVideoTransmitter</d:Types>
        </d:Probe>
      </s:Body>
    </s:Envelope>'''

    # Default timeout matches integration example (3.0 seconds for fast discovery)
    async def discover(self, timeout: float = 3.0) -> list[dict]:
        """
        Discover ONVIF cameras on local network via WS-Discovery.

        Args:
            timeout: Discovery timeout in seconds (default 3.0 for fast scans)

        Returns:
            List of discovered cameras with ip, xaddrs, and protocol
        """
        cameras = []
        sock = None

        try:
            # Create UDP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
            sock.setblocking(False)

            # Send probe
            import uuid
            msg = self.PROBE_MESSAGE.format(uuid=uuid.uuid4())
            sock.sendto(msg.encode(), (self.MULTICAST_IP, self.WS_DISCOVERY_PORT))

            # Collect responses
            end_time = asyncio.get_event_loop().time() + timeout
            while asyncio.get_event_loop().time() < end_time:
                try:
                    data, addr = sock.recvfrom(65535)
                    camera = self._parse_probe_match(data, addr[0])
                    if camera:
                        cameras.append(camera)
                except BlockingIOError:
                    await asyncio.sleep(0.1)

        finally:
            # Always close socket, even on exception
            if sock is not None:
                sock.close()

        return cameras

    def _parse_probe_match(self, data: bytes, ip: str) -> dict | None:
        """Parse WS-Discovery ProbeMatch response."""
        try:
            root = ET.fromstring(data)
            # Extract XAddrs (service URL)
            xaddrs = root.find('.//{http://schemas.xmlsoap.org/ws/2005/04/discovery}XAddrs')
            if xaddrs is not None:
                return {
                    'ip': ip,
                    'xaddrs': xaddrs.text,
                    'protocol': 'onvif',
                }
        except ET.ParseError:
            pass
        return None

onvif_discovery = ONVIFDiscovery()
```

**Integration with camera_discovery.py:**
```python
# In CameraDiscoveryService.scan_subnet(), add ONVIF discovery:
async def scan_with_onvif(self, subnet: str, ...):
    # First, try ONVIF WS-Discovery (fast, broadcast-based, default 3s timeout)
    onvif_cameras = await onvif_discovery.discover()  # Uses default timeout=3.0

    # Then, fall back to port scanning for non-ONVIF cameras
    port_scan_cameras = await self.scan_subnet(subnet, ...)

    # Merge results, prefer ONVIF info
    return self._merge_cameras(onvif_cameras, port_scan_cameras)
```

### REQ-14: Camera Authentication UI

**NOTE:** Many production cameras require credentials. Auth UI is critical.

```typescript
// packages/kiosk-ui/src/components/NetworkScan/CameraAuthDialog.tsx

import { useState } from 'react';

export interface CameraAuthDialogProps {
  cameraIp: string;
  onSubmit: (username: string, password: string) => void;
  onCancel: () => void;
  isLoading?: boolean;
  error?: string | null;
}

export function CameraAuthDialog({
  cameraIp,
  onSubmit,
  onCancel,
  isLoading = false,
  error = null,
}: CameraAuthDialogProps) {
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [rememberCredentials, setRememberCredentials] = useState(true);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(username, password);
  };

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
      <div className="bg-gray-800 rounded-lg p-6 w-96">
        <h3 className="text-xl font-semibold mb-4">Camera Authentication</h3>
        <p className="text-gray-400 text-sm mb-4">
          Enter credentials for {cameraIp}
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Username</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              autoComplete="username"
              data-testid="camera-auth-username"
            />
          </div>

          <div>
            <label className="block text-sm text-gray-400 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              autoComplete="current-password"
              data-testid="camera-auth-password"
            />
          </div>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={rememberCredentials}
              onChange={(e) => setRememberCredentials(e.target.checked)}
              className="rounded"
            />
            <span className="text-gray-400">Remember for this session</span>
          </label>

          {error && (
            <div className="text-red-400 text-sm">{error}</div>
          )}

          <div className="flex gap-3 justify-end pt-2">
            <button
              type="button"
              onClick={onCancel}
              className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isLoading || !password}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded disabled:opacity-50"
              data-testid="camera-auth-submit"
            >
              {isLoading ? 'Connecting...' : 'Connect'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
```

**Credential storage in useCameraStream hook:**
```typescript
// Add to useCameraStream.ts
import { useState, useCallback, useRef, useEffect } from 'react';

// Use ref instead of state to avoid re-renders on cache updates
const credentialCacheRef = useRef<Map<string, {username: string, password: string}>>(new Map());

// Clean up credentials on unmount (security: don't persist beyond session)
useEffect(() => {
  return () => {
    credentialCacheRef.current.clear();
  };
}, []);

const startStreamWithAuth = useCallback(async (
  cameraId: string,
  ip: string,
  port: number = 554,
  path: string = '/',
  username?: string,
  password?: string
) => {
  // Check credential cache first
  const cached = credentialCacheRef.current.get(ip);
  const finalUsername = username ?? cached?.username;
  const finalPassword = password ?? cached?.password;

  // Cache credentials if provided (for "remember this session")
  if (username && password) {
    credentialCacheRef.current.set(ip, { username, password });
  }

  // ... rest of implementation
}, []);

// Optional: Clear specific credentials
const clearCredentials = useCallback((ip?: string) => {
  if (ip) {
    credentialCacheRef.current.delete(ip);
  } else {
    credentialCacheRef.current.clear();
  }
}, []);
```

---

## Future Enhancements

1. **PTZ Controls** - Pan/tilt/zoom for supported cameras
2. **Snapshot Capture** - Save still images from preview
3. **Multi-Preview** - Grid view for multiple cameras
4. **Camera Profiles** - Save discovered cameras for quick access
5. **ONVIF Profile T** - Advanced ONVIF features (analytics, events)

---

## References

- [go2rtc Documentation](https://github.com/AlexxIT/go2rtc)
- SOW-007: Network Scan Page
- SOW-030: Network Scan Optimization
