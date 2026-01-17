"""
SOW-110: Stream Management API Endpoints (REQ-5)
"""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional
import logging

from ..services.rtsp_proxy import rtsp_proxy

logger = logging.getLogger(__name__)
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
async def start_stream(request: Request, body: StartStreamRequest) -> StreamResponse:
    """Start streaming from a camera via go2rtc."""
    # Build RTSP URL
    if body.username and body.password:
        rtsp_url = f"rtsp://{body.username}:{body.password}@{body.ip}:{body.port}{body.path}"
    else:
        rtsp_url = f"rtsp://{body.ip}:{body.port}{body.path}"

    try:
        stream_url = await rtsp_proxy.add_stream(body.camera_id, rtsp_url)
        return StreamResponse(
            camera_id=body.camera_id,
            stream_url=stream_url,
            webrtc_url=f"/api/streams/webrtc/{body.camera_id}",
        )
    except RuntimeError as e:
        logger.error(f"Failed to start stream: {e}")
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
