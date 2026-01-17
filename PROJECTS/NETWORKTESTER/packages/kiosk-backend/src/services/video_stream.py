"""SOW-040: Video streaming service for sending test patterns to Agent."""

import asyncio
import logging
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class VideoStreamError(Exception):
    """Raised when video streaming fails."""
    pass


class FFmpegNotInstalledError(VideoStreamError):
    """Raised when FFmpeg is not installed."""
    pass


# Port range for video streaming (separate from iperf3 5201-5209)
VIDEO_PORT_RANGE_START = 5210
VIDEO_PORT_RANGE_END = 5219

# Video profile configurations per SOW-040
VIDEO_STREAM_PROFILES = {
    "video-hd": {
        "resolution": "1920x1080",
        "fps": 30,
        "bitrate": "25M",
        "gop_size": 30,  # 1-second I-frame interval
        "preset": "ultrafast",
        "tune": "zerolatency",
        "bitrate_mbps": 25,
    },
    "video-4k": {
        "resolution": "3840x2160",
        "fps": 15,  # 15fps for Pi4 compatibility (CPU can't encode 4K@30fps)
        "bitrate": "50M",
        "gop_size": 15,  # 1-second I-frame interval
        "preset": "ultrafast",
        "tune": "zerolatency",
        "bitrate_mbps": 50,
    },
    "video-4k60": {
        "resolution": "3840x2160",
        "fps": 60,
        "bitrate": "100M",
        "gop_size": 60,
        "preset": "ultrafast",
        "tune": "zerolatency",
        "bitrate_mbps": 100,
        "pi4_warning": "May drop frames on Raspberry Pi 4",
    },
}

# SOW-049: Video profile mapping from frontend names to streaming profiles
# Frontend uses more specific names, mapping to actual encoding profiles
VIDEO_PROFILE_MAP = {
    "video-hd": "video-hd",
    "video-4k": "video-4k",
    "video-4k30": "video-4k",       # 4K @ 30fps -> video-4k (encoded at 15fps on Pi4)
    "video-4k60": "video-4k60",
    "video-1080p30": "video-hd",    # 1080p @ 30fps -> video-hd
    "video-1080p60": "video-hd",    # 1080p @ 60fps -> video-hd (closest)
    "video-720p30": "video-hd",     # 720p @ 30fps -> video-hd (closest)
}


@dataclass
class StreamSession:
    """Tracks a video streaming session."""
    stream_id: str
    target_ip: str
    port: int
    profile: str
    duration: int
    status: str  # "starting", "streaming", "completed", "failed", "stopped"
    created_at: datetime = field(default_factory=datetime.utcnow)
    process: Optional[subprocess.Popen] = None
    log_path: Optional[str] = None
    frames_sent: int = 0
    bytes_sent: int = 0
    duration_actual: float = 0.0
    error_message: Optional[str] = None


class VideoStreamService:
    """Service for streaming video test patterns to Agent.

    Manages FFmpeg processes that generate and stream H.264/MPEG-TS
    test patterns to the Agent for validation.
    """

    def __init__(self):
        """Initialize video stream service."""
        self._ffmpeg_path: Optional[str] = None
        self._sessions: Dict[str, StreamSession] = {}
        self._temp_dir = tempfile.mkdtemp(prefix="video_stream_")

    def is_ffmpeg_installed(self) -> bool:
        """Check if FFmpeg is installed and accessible.

        Returns:
            bool: True if FFmpeg is available
        """
        self._ffmpeg_path = shutil.which("ffmpeg")
        return self._ffmpeg_path is not None

    def get_ffmpeg_path(self) -> str:
        """Get path to FFmpeg binary.

        Returns:
            str: Path to FFmpeg binary

        Raises:
            FFmpegNotInstalledError: If FFmpeg not installed
        """
        if self._ffmpeg_path is None:
            self._ffmpeg_path = shutil.which("ffmpeg")
        if self._ffmpeg_path is None:
            raise FFmpegNotInstalledError("FFmpeg not installed")
        return self._ffmpeg_path

    async def start_stream(
        self,
        target_ip: str,
        port: int,
        profile: str,
        duration: int,
        namespace: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Start video stream to target.

        Args:
            target_ip: Agent IP address
            port: UDP port on Agent (5210-5219)
            profile: Video profile ("video-hd", "video-4k30", "video-4k60")
            duration: Duration in seconds
            namespace: Network namespace to run in (optional)

        Returns:
            dict: {stream_id, frames_sent, bytes_sent, duration_actual}

        Raises:
            VideoStreamError: If streaming fails
            ValueError: If parameters invalid
        """
        # Validate inputs
        if port < VIDEO_PORT_RANGE_START or port > VIDEO_PORT_RANGE_END:
            raise ValueError(
                f"Port must be between {VIDEO_PORT_RANGE_START} and {VIDEO_PORT_RANGE_END}"
            )

        # SOW-049: Map frontend profile to streaming profile
        original_profile = profile
        profile = VIDEO_PROFILE_MAP.get(profile, profile)
        if original_profile != profile:
            logger.debug(f"Mapped video profile {original_profile} -> {profile}")

        if profile not in VIDEO_STREAM_PROFILES:
            raise ValueError(f"Invalid profile: {original_profile}. Valid: {list(VIDEO_PROFILE_MAP.keys())}")

        # SOW-051: Extended video duration limit for HD video validation testing
        if duration < 1 or duration > 7200:
            raise ValueError("Duration must be between 1 and 7200 seconds (2 hours)")

        # Check FFmpeg availability
        ffmpeg_path = self.get_ffmpeg_path()

        # Get profile config
        config = VIDEO_STREAM_PROFILES[profile]

        # Generate unique stream ID
        import uuid
        stream_id = str(uuid.uuid4())[:8]

        # Create log file
        log_path = os.path.join(self._temp_dir, f"{stream_id}_ffmpeg.log")

        # Create session
        session = StreamSession(
            stream_id=stream_id,
            target_ip=target_ip,
            port=port,
            profile=profile,
            duration=duration,
            status="starting",
            log_path=log_path,
        )
        self._sessions[stream_id] = session

        # Build FFmpeg command
        resolution = config["resolution"]
        fps = config["fps"]
        bitrate = config["bitrate"]
        gop_size = config["gop_size"]
        preset = config["preset"]
        tune = config["tune"]

        # Generate test pattern with frame counter overlay
        cmd = [
            ffmpeg_path,
            "-y",
            "-f", "lavfi",
            "-i", f"testsrc2=size={resolution}:rate={fps}:duration={duration}",
            "-vf", f"drawtext=text='FRAME %{{frame_num}}':fontsize=72:x=10:y=10:fontcolor=white:box=1:boxcolor=black@0.5",
            "-c:v", "libx264",
            "-preset", preset,
            "-tune", tune,
            "-g", str(gop_size),
            "-keyint_min", str(gop_size),
            "-b:v", bitrate,
            "-maxrate", bitrate,
            "-bufsize", str(int(bitrate.rstrip('M')) * 2) + "M",
            "-f", "mpegts",
            f"udp://{target_ip}:{port}?pkt_size=1316",
        ]

        # Wrap in namespace if specified
        if namespace:
            cmd = ["sudo", "ip", "netns", "exec", namespace] + cmd

        logger.info(f"Starting video stream {stream_id} to {target_ip}:{port}: {' '.join(cmd)}")

        try:
            # Start FFmpeg process
            with open(log_path, "w") as log_file:
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=log_file,
                    stdin=subprocess.DEVNULL,
                )

            session.process = process
            session.status = "streaming"

            # Wait for stream to complete
            start_time = asyncio.get_event_loop().time()

            try:
                # Wait with timeout (duration + 30 seconds buffer)
                await asyncio.wait_for(
                    asyncio.create_task(self._wait_for_process(process)),
                    timeout=duration + 30
                )
            except asyncio.TimeoutError:
                logger.warning(f"Video stream {stream_id} timed out")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()

            end_time = asyncio.get_event_loop().time()
            session.duration_actual = round(end_time - start_time, 2)

            # Parse results from log
            self._parse_stream_results(session)

            if process.returncode == 0:
                session.status = "completed"
            else:
                session.status = "failed"
                if not session.error_message:
                    session.error_message = f"FFmpeg exited with code {process.returncode}"

            logger.info(
                f"Video stream {stream_id} completed: "
                f"{session.frames_sent} frames in {session.duration_actual}s"
            )

            return {
                "stream_id": stream_id,
                "status": session.status,
                "frames_sent": session.frames_sent,
                "bytes_sent": session.bytes_sent,
                "duration_actual": session.duration_actual,
                "profile": profile,
            }

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            logger.error(f"Video stream {stream_id} failed: {e}")
            raise VideoStreamError(f"Failed to stream video: {e}")

    async def _wait_for_process(self, process: subprocess.Popen) -> None:
        """Wait for process to complete asynchronously.

        Args:
            process: Subprocess to wait for
        """
        while process.poll() is None:
            await asyncio.sleep(0.1)

    def _parse_stream_results(self, session: StreamSession) -> None:
        """Parse FFmpeg output to extract metrics.

        Args:
            session: Session to parse results for
        """
        if not session.log_path or not os.path.exists(session.log_path):
            return

        try:
            with open(session.log_path) as f:
                content = f.read()

            # Extract frame count - find ALL matches and take the highest value
            # FFmpeg outputs multiple progress lines like "frame=  298 fps= 30"
            frame_matches = re.findall(r'frame=\s*(\d+)', content)
            if frame_matches:
                session.frames_sent = max(int(f) for f in frame_matches)

            # Extract bytes/size - try multiple patterns
            # 1. Final summary: "Lsize= 12345kB" or "video:12345kB"
            # 2. Progress lines: "size= 12345kB"
            # For UDP streaming, Lsize may be N/A, so check progress lines too
            size_match = re.search(r'Lsize=\s*(\d+)kB', content)
            if size_match:
                session.bytes_sent = int(size_match.group(1)) * 1024
            else:
                # Fallback: find all "size= NkB" values and take the highest
                size_matches = re.findall(r'size=\s*(\d+)kB', content)
                if size_matches:
                    session.bytes_sent = max(int(s) for s in size_matches) * 1024
                else:
                    # Last resort: calculate from bitrate and duration
                    profile = VIDEO_STREAM_PROFILES.get(session.profile, {})
                    bitrate_mbps = profile.get("bitrate_mbps", 25)
                    if session.duration_actual > 0:
                        session.bytes_sent = int(bitrate_mbps * 1_000_000 / 8 * session.duration_actual)

            # Check for errors
            if 'error' in content.lower() or 'Error' in content:
                error_lines = [
                    line for line in content.split('\n')
                    if 'error' in line.lower() or 'Error' in line
                ]
                if error_lines:
                    session.error_message = error_lines[0][:200]

            logger.debug(f"Parsed stream results for {session.stream_id}: {content[-500:]}")

        except Exception as e:
            logger.warning(f"Failed to parse FFmpeg log: {e}")

    def stop_stream(self, stream_id: str) -> bool:
        """Stop a video stream.

        Args:
            stream_id: Stream ID to stop

        Returns:
            bool: True if stream was stopped
        """
        session = self._sessions.get(stream_id)
        if not session:
            return False

        if session.process and session.process.poll() is None:
            session.process.terminate()
            try:
                session.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                session.process.kill()

        # Parse any available results
        self._parse_stream_results(session)

        if session.status not in ("completed", "failed"):
            session.status = "stopped"

        logger.info(f"Stopped video stream {stream_id}")
        return True

    def stop_all_streams(self) -> int:
        """Stop all running streams.

        Returns:
            int: Number of streams stopped
        """
        stopped = 0
        for stream_id in list(self._sessions.keys()):
            session = self._sessions[stream_id]
            if session.status in ("streaming", "starting"):
                if self.stop_stream(stream_id):
                    stopped += 1
        return stopped

    def get_stream_stats(self, stream_id: str) -> Optional[Dict[str, Any]]:
        """Get statistics for a stream.

        Args:
            stream_id: Stream ID

        Returns:
            dict: Stream statistics or None if not found
        """
        session = self._sessions.get(stream_id)
        if not session:
            return None

        return {
            "stream_id": session.stream_id,
            "target_ip": session.target_ip,
            "port": session.port,
            "profile": session.profile,
            "status": session.status,
            "frames_sent": session.frames_sent,
            "bytes_sent": session.bytes_sent,
            "duration_actual": session.duration_actual,
            "created_at": session.created_at.isoformat(),
        }

    def cleanup_session(self, stream_id: str) -> bool:
        """Clean up session data and temp files.

        Args:
            stream_id: Stream ID to clean up

        Returns:
            bool: True if cleaned up
        """
        session = self._sessions.get(stream_id)
        if not session:
            return False

        # Stop if still running
        self.stop_stream(stream_id)

        # Remove temp files
        if session.log_path and os.path.exists(session.log_path):
            try:
                os.remove(session.log_path)
            except Exception:
                pass

        del self._sessions[stream_id]
        return True


# Singleton instance
_video_stream_service: Optional[VideoStreamService] = None


def get_video_stream_service() -> VideoStreamService:
    """Get global video stream service instance.

    Returns:
        VideoStreamService: Singleton service instance
    """
    global _video_stream_service
    if _video_stream_service is None:
        _video_stream_service = VideoStreamService()
    return _video_stream_service
