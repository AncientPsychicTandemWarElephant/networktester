"""
SOW-110: RTSP Proxy Service

Manages go2rtc for RTSP to WebRTC transcoding (REQ-4).
"""

import asyncio
import subprocess
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)

# Optional httpx import - only needed for go2rtc API calls
try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False
    logger.warning("httpx not installed - some go2rtc features may be unavailable")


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
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
            self._process = None
            self._streams.clear()
            logger.info("go2rtc stopped")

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

        if not HAS_HTTPX:
            raise RuntimeError("httpx not installed - cannot add stream")

        async with httpx.AsyncClient() as client:
            # Add stream via API
            response = await client.put(
                f"{self.GO2RTC_API}/streams",
                params={"name": camera_id, "src": rtsp_url}
            )
            response.raise_for_status()

        self._streams[camera_id] = rtsp_url
        logger.info(f"Added stream {camera_id} from {rtsp_url}")

        # Return WebRTC URL
        return f"http://127.0.0.1:{self.GO2RTC_PORT}/stream/{camera_id}"

    async def remove_stream(self, camera_id: str):
        """Remove a stream from go2rtc."""
        if camera_id not in self._streams:
            return

        if HAS_HTTPX:
            try:
                async with httpx.AsyncClient() as client:
                    await client.delete(
                        f"{self.GO2RTC_API}/streams",
                        params={"name": camera_id}
                    )
            except Exception as e:
                logger.warning(f"Failed to remove stream from go2rtc: {e}")

        del self._streams[camera_id]
        logger.info(f"Removed stream {camera_id}")

    async def get_webrtc_offer(self, camera_id: str) -> dict:
        """Get WebRTC offer for a stream."""
        if not HAS_HTTPX:
            raise RuntimeError("httpx not installed")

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
