"""SOW-040: Video validation API endpoints."""

from fastapi import APIRouter, HTTPException, Request, Body
from pydantic import BaseModel, Field
from typing import Optional

from ..services.video_validator import (
    get_video_validator,
    VideoValidatorError,
    FFmpegNotInstalledError,
    VIDEO_PORT_RANGE_START,
    VIDEO_PORT_RANGE_END,
)
from ..middleware import limiter

router = APIRouter()


class VideoStartReceiverRequest(BaseModel):
    """Request to start video receiver."""
    port: int = Field(
        VIDEO_PORT_RANGE_START,
        ge=VIDEO_PORT_RANGE_START,
        le=VIDEO_PORT_RANGE_END,
        description="UDP port to listen on (5210-5219)"
    )
    duration: int = Field(
        10,
        ge=1,
        le=7200,
        description="Expected duration in seconds (1s - 2hr)"
    )
    profile: str = Field(
        "video-hd",
        description="Video profile: video-hd, video-4k30, video-4k60"
    )
    # SOW-041: Deferred analysis mode
    mode: str = Field(
        "realtime",
        description="Mode: 'realtime' for live decode, 'deferred' for buffer-to-disk"
    )


class VideoResultsRequest(BaseModel):
    """Request to get video results."""
    frames_sent: int = Field(
        ...,
        ge=0,
        description="Number of frames the sender reports sending"
    )


@router.post("/video/start-receiver", status_code=201)
@limiter.limit("60/minute")
async def start_video_receiver(request: Request, body: VideoStartReceiverRequest):
    """Start video receiver on specified port.

    The receiver listens for MPEG-TS/UDP video streams and validates
    frame integrity. Call this BEFORE starting the video sender.

    Args:
        request: HTTP request (for rate limiting)
        body: Receiver configuration

    Returns:
        dict: {receiver_id, status, port}
    """
    validator = get_video_validator()

    # Check FFmpeg availability
    if not validator.is_ffmpeg_installed():
        raise HTTPException(
            status_code=503,
            detail={
                "error": "ffmpeg_not_installed",
                "message": "FFmpeg is not installed on this system. Video validation unavailable.",
            }
        )

    try:
        receiver_id = await validator.start_receiver(
            port=body.port,
            duration=body.duration,
            profile=body.profile,
            mode=body.mode,  # SOW-041: deferred mode support
        )

        # SOW-041: Return appropriate status based on mode
        status = "buffering" if body.mode == "deferred" else "listening"
        return {
            "receiver_id": receiver_id,
            "status": status,
            "port": body.port,
            "profile": body.profile,
            "mode": body.mode,
            "message": f"Video receiver {'buffering' if body.mode == 'deferred' else 'ready'} on UDP port {body.port}",
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except VideoValidatorError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/video/{receiver_id}/results")
@limiter.limit("60/minute")
async def get_video_results(
    request: Request,
    receiver_id: str,
    body: VideoResultsRequest,
):
    """Get validation results for a video receiver.

    Call this AFTER the video stream has completed to get frame-level
    validation metrics.

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID
        body: Contains frames_sent from sender

    Returns:
        dict: Video validation metrics including frame loss, decode errors, PTS gaps
    """
    validator = get_video_validator()

    try:
        results = validator.get_results(receiver_id, body.frames_sent)
        return results

    except VideoValidatorError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/video/{receiver_id}/status")
@limiter.limit("100/minute")
async def get_video_receiver_status(request: Request, receiver_id: str):
    """Get current status of a video receiver.

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID

    Returns:
        dict: Status information
    """
    validator = get_video_validator()

    status = validator.get_receiver_status(receiver_id)
    if status is None:
        raise HTTPException(status_code=404, detail=f"Receiver {receiver_id} not found")

    return status


@router.post("/video/{receiver_id}/stop")
@limiter.limit("60/minute")
async def stop_video_receiver(request: Request, receiver_id: str):
    """Stop a video receiver.

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID

    Returns:
        dict: Stop confirmation
    """
    validator = get_video_validator()

    if validator.stop_receiver(receiver_id):
        return {
            "receiver_id": receiver_id,
            "status": "stopped",
        }
    else:
        raise HTTPException(status_code=404, detail=f"Receiver {receiver_id} not found")


@router.post("/video/stop-all")
@limiter.limit("60/minute")
async def stop_all_video_receivers(request: Request):
    """Stop all running video receivers.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: Number of receivers stopped
    """
    validator = get_video_validator()
    stopped = validator.stop_all_receivers()

    return {
        "status": "stopped",
        "stopped_count": stopped,
    }


@router.get("/video/status")
@limiter.limit("100/minute")
async def get_all_video_status(request: Request):
    """Get status of all video receivers.

    Args:
        request: HTTP request (for rate limiting)

    Returns:
        dict: All receiver status and available ports
    """
    validator = get_video_validator()
    return validator.get_all_receivers()


@router.delete("/video/{receiver_id}")
@limiter.limit("60/minute")
async def cleanup_video_receiver(request: Request, receiver_id: str):
    """Clean up a video receiver session and temp files.

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID

    Returns:
        dict: Cleanup confirmation
    """
    validator = get_video_validator()

    if validator.cleanup_session(receiver_id):
        return {
            "receiver_id": receiver_id,
            "status": "cleaned_up",
        }
    else:
        raise HTTPException(status_code=404, detail=f"Receiver {receiver_id} not found")


# SOW-041: Deferred Video Analysis Endpoints

@router.post("/video/{receiver_id}/analyze", status_code=201)
@limiter.limit("60/minute")
async def start_video_analysis(request: Request, receiver_id: str):
    """Start analysis of a buffered video file (deferred mode).

    Call this AFTER the video stream has completed buffering to disk.
    Only works for receivers started with mode="deferred".

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID

    Returns:
        dict: Analysis start info with frames_total estimate
    """
    validator = get_video_validator()

    try:
        result = await validator.start_analysis(receiver_id)
        return result
    except VideoValidatorError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/video/{receiver_id}/analyze/progress")
@limiter.limit("120/minute")
async def get_video_analysis_progress(request: Request, receiver_id: str):
    """Get analysis progress for a deferred video session.

    Poll this endpoint during analysis to get progress updates.

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID

    Returns:
        dict: Progress info with status, frames_processed, frames_total, percent
    """
    validator = get_video_validator()

    try:
        result = validator.get_analysis_progress(receiver_id)
        return result
    except VideoValidatorError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/video/{receiver_id}/analyze/retry")
@limiter.limit("60/minute")
async def retry_video_analysis(request: Request, receiver_id: str):
    """Retry a failed video analysis.

    Use this if analysis failed and you want to retry.

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID

    Returns:
        dict: New analysis start info
    """
    validator = get_video_validator()

    try:
        result = await validator.retry_analysis(receiver_id)
        return result
    except VideoValidatorError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/video/{receiver_id}/analyze/skip")
@limiter.limit("60/minute")
async def skip_video_analysis(request: Request, receiver_id: str):
    """Skip video analysis and return partial/no results.

    Use this to skip a failed or slow analysis and continue the test.

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID

    Returns:
        dict: Skip confirmation
    """
    validator = get_video_validator()

    try:
        result = validator.skip_analysis(receiver_id)
        return result
    except VideoValidatorError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/video/{receiver_id}/buffer")
@limiter.limit("60/minute")
async def delete_video_buffer(request: Request, receiver_id: str):
    """Delete a video buffer file and free storage.

    Call this after analysis is complete to free disk space.

    Args:
        request: HTTP request (for rate limiting)
        receiver_id: Receiver session ID

    Returns:
        dict: Cleanup result with bytes_freed
    """
    validator = get_video_validator()

    try:
        result = validator.delete_buffer(receiver_id)
        return result
    except VideoValidatorError as e:
        raise HTTPException(status_code=400, detail=str(e))
