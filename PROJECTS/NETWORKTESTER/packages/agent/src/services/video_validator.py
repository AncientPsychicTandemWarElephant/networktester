"""SOW-040: Video validation service for receiving and analyzing video streams."""

import asyncio
import logging
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from statistics import mean
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class VideoValidatorError(Exception):
    """Raised when video validation fails."""
    pass


class FFmpegNotInstalledError(VideoValidatorError):
    """Raised when FFmpeg is not installed."""
    pass


# Port range for video streaming (separate from iperf3 5201-5209)
VIDEO_PORT_RANGE_START = 5210
VIDEO_PORT_RANGE_END = 5219

# SOW-041: Buffer path for deferred analysis
VIDEO_BUFFER_PATH = "/tmp/video_buffer"

# Video profile configurations
VIDEO_PROFILES = {
    "video-hd": {
        "resolution": "1920x1080",
        "fps": 30,
        "bitrate_mbps": 25,
    },
    "video-4k": {
        "resolution": "3840x2160",
        "fps": 15,  # 15fps for Pi4 compatibility
        "bitrate_mbps": 50,
    },
    "video-4k60": {
        "resolution": "3840x2160",
        "fps": 60,
        "bitrate_mbps": 100,
    },
}


@dataclass
class ReceiverSession:
    """Tracks a video receiver session."""
    receiver_id: str
    port: int
    profile: str
    duration: int
    status: str  # "starting", "listening", "receiving", "completed", "failed", "stopped", "buffering", "analyzing"
    created_at: datetime = field(default_factory=datetime.utcnow)
    process: Optional[subprocess.Popen] = None
    log_path: Optional[str] = None
    vstats_path: Optional[str] = None
    frames_received: int = 0
    decode_errors: int = 0
    error_message: Optional[str] = None
    # SOW-041: Deferred analysis fields
    mode: str = "realtime"  # "realtime" | "deferred"
    buffer_path: Optional[str] = None
    analysis_status: Optional[str] = None  # "analyzing" | "completed" | "failed"
    analysis_process: Optional[subprocess.Popen] = None
    frames_processed: int = 0
    frames_total: int = 0
    analysis_error: Optional[str] = None
    analysis_start_time: Optional[float] = None
    analysis_duration: Optional[float] = None


class VideoValidator:
    """Service for receiving and validating video streams.

    Manages FFmpeg receiver processes that listen for MPEG-TS/UDP
    video streams and extract frame-level metrics.
    """

    def __init__(self):
        """Initialize video validator service."""
        self._ffmpeg_path: Optional[str] = None
        self._sessions: Dict[str, ReceiverSession] = {}
        self._temp_dir = tempfile.mkdtemp(prefix="video_validator_")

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

    def _is_port_available(self, port: int) -> bool:
        """Check if a port is available for listening.

        Args:
            port: Port number to check

        Returns:
            bool: True if port is available
        """
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(('0.0.0.0', port))
            sock.close()
            return True
        except socket.error:
            return False

    async def start_receiver(
        self,
        port: int,
        duration: int,
        profile: str,
        mode: str = "realtime",  # SOW-041: "realtime" | "deferred"
    ) -> str:
        """Start video receiver on specified port.

        Args:
            port: UDP port to listen on (5210-5219)
            duration: Expected duration in seconds
            profile: Video profile ("video-hd", "video-4k30", "video-4k60")
            mode: "realtime" for live decode, "deferred" for buffer-to-disk (SOW-041)

        Returns:
            str: receiver_id for tracking this session

        Raises:
            VideoValidatorError: If receiver cannot be started
            ValueError: If port out of range or profile invalid
        """
        # Validate inputs
        if port < VIDEO_PORT_RANGE_START or port > VIDEO_PORT_RANGE_END:
            raise ValueError(
                f"Port must be between {VIDEO_PORT_RANGE_START} and {VIDEO_PORT_RANGE_END}"
            )

        if profile not in VIDEO_PROFILES:
            raise ValueError(f"Invalid profile: {profile}. Valid: {list(VIDEO_PROFILES.keys())}")

        if mode not in ("realtime", "deferred"):
            raise ValueError(f"Invalid mode: {mode}. Valid: realtime, deferred")

        # Check FFmpeg availability
        ffmpeg_path = self.get_ffmpeg_path()

        # Check port availability
        if not self._is_port_available(port):
            raise VideoValidatorError(f"Port {port} is already in use")

        # Create session
        receiver_id = str(uuid.uuid4())[:8]
        log_path = os.path.join(self._temp_dir, f"{receiver_id}_ffmpeg.log")
        vstats_path = os.path.join(self._temp_dir, f"{receiver_id}_vstats.log")

        # SOW-041: Set up buffer path for deferred mode
        buffer_path = None
        if mode == "deferred":
            os.makedirs(VIDEO_BUFFER_PATH, exist_ok=True)
            buffer_path = os.path.join(VIDEO_BUFFER_PATH, f"buffer_{receiver_id}.ts")

        session = ReceiverSession(
            receiver_id=receiver_id,
            port=port,
            profile=profile,
            duration=duration,
            status="starting",
            log_path=log_path,
            vstats_path=vstats_path,
            mode=mode,
            buffer_path=buffer_path,
        )
        self._sessions[receiver_id] = session

        # Build FFmpeg command based on mode
        if mode == "deferred":
            # SOW-041: Deferred mode - buffer to disk, no decode
            cmd = [
                ffmpeg_path,
                "-y",  # Overwrite output files
                "-i", f"udp://0.0.0.0:{port}?fifo_size=5000000&overrun_nonfatal=1&timeout=5000000",
                "-c", "copy",  # No transcode, just copy stream to file
                buffer_path,
            ]
        else:
            # Realtime mode: Decode and count frames
            # For 4K profiles, try hardware decode first (h264_v4l2m2m on Pi4)
            use_hwdec = profile in ("video-4k30", "video-4k60")

            cmd = [
                ffmpeg_path,
                "-y",  # Overwrite output files
            ]

            # Add hardware decoder for 4K content
            if use_hwdec:
                cmd.extend(["-c:v", "h264_v4l2m2m"])

            cmd.extend([
                "-i", f"udp://0.0.0.0:{port}?fifo_size=5000000&overrun_nonfatal=1&timeout=5000000",
                "-f", "null",  # Discard output
                "-vstats_file", vstats_path,  # Per-frame stats
                "-",  # Output to stdout (discarded)
            ])

        logger.info(f"Starting video receiver {receiver_id} on port {port} (mode={mode}): {' '.join(cmd)}")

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

            # Wait briefly for FFmpeg to start listening
            await asyncio.sleep(0.5)

            # Check if process started successfully
            if process.poll() is not None:
                session.status = "failed"
                session.error_message = "FFmpeg process exited immediately"
                raise VideoValidatorError("FFmpeg receiver failed to start")

            session.status = "buffering" if mode == "deferred" else "listening"
            logger.info(f"Video receiver {receiver_id} {'buffering' if mode == 'deferred' else 'listening'} on port {port}")

            # Start background task to monitor completion
            asyncio.create_task(self._monitor_receiver(receiver_id, duration + 10))

            return receiver_id

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            raise VideoValidatorError(f"Failed to start video receiver: {e}")

    async def _monitor_receiver(self, receiver_id: str, timeout: int) -> None:
        """Background task to monitor receiver completion.

        Args:
            receiver_id: Session ID to monitor
            timeout: Maximum time to wait in seconds
        """
        session = self._sessions.get(receiver_id)
        if not session or not session.process:
            return

        start_time = time.time()

        while time.time() - start_time < timeout:
            # Check if process has exited
            if session.process.poll() is not None:
                # Process ended
                if session.mode == "deferred":
                    # SOW-041: Deferred mode - mark as buffered, ready for analysis
                    session.status = "buffered"
                    if session.buffer_path and os.path.exists(session.buffer_path):
                        buffer_size = os.path.getsize(session.buffer_path)
                        logger.info(
                            f"Video receiver {receiver_id} buffered: "
                            f"{buffer_size / 1024 / 1024:.1f} MB to {session.buffer_path}"
                        )
                    else:
                        session.status = "failed"
                        session.error_message = "Buffer file not created"
                        logger.error(f"Video receiver {receiver_id} failed: buffer file not created")
                else:
                    # Realtime mode - parse results immediately
                    session.status = "completed"
                    self._parse_receiver_results(session)
                    logger.info(
                        f"Video receiver {receiver_id} completed: "
                        f"{session.frames_received} frames, {session.decode_errors} errors"
                    )
                return

            await asyncio.sleep(0.5)

        # Timeout reached - stop receiver
        logger.warning(f"Video receiver {receiver_id} timed out after {timeout}s")
        self.stop_receiver(receiver_id)

    def _parse_receiver_results(self, session: ReceiverSession) -> None:
        """Parse FFmpeg output to extract metrics.

        Args:
            session: Session to parse results for
        """
        # Parse FFmpeg stderr log for frame count and errors
        if session.log_path and os.path.exists(session.log_path):
            try:
                with open(session.log_path) as f:
                    content = f.read()

                # Extract frame count - find ALL matches and take the highest value
                # FFmpeg outputs multiple progress lines like "frame=  298 fps= 30"
                frame_matches = re.findall(r'frame=\s*(\d+)', content)
                if frame_matches:
                    session.frames_received = max(int(f) for f in frame_matches)

                # Count decode errors
                session.decode_errors = (
                    content.lower().count('error decoding') +
                    content.lower().count('decode error') +
                    content.lower().count('invalid data')
                )

                logger.debug(f"Parsed results for {session.receiver_id}: {content[-500:]}")

            except Exception as e:
                logger.warning(f"Failed to parse FFmpeg log: {e}")

    def stop_receiver(self, receiver_id: str) -> bool:
        """Stop a video receiver.

        Args:
            receiver_id: Session ID to stop

        Returns:
            bool: True if receiver was stopped
        """
        session = self._sessions.get(receiver_id)
        if not session:
            return False

        if session.process and session.process.poll() is None:
            session.process.terminate()
            try:
                session.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                session.process.kill()

        if session.status not in ("completed", "failed"):
            session.status = "stopped"

        # Parse any available results
        self._parse_receiver_results(session)

        logger.info(f"Stopped video receiver {receiver_id}")
        return True

    def stop_all_receivers(self) -> int:
        """Stop all running receivers.

        Returns:
            int: Number of receivers stopped
        """
        stopped = 0
        for receiver_id in list(self._sessions.keys()):
            session = self._sessions[receiver_id]
            if session.status in ("listening", "receiving", "starting", "buffering"):
                if self.stop_receiver(receiver_id):
                    stopped += 1
        return stopped

    # SOW-041: Deferred Analysis Methods

    async def start_analysis(self, receiver_id: str) -> Dict[str, Any]:
        """Start analysis of buffered video.

        Args:
            receiver_id: Session ID to analyze

        Returns:
            dict: Analysis start info with frames_total estimate

        Raises:
            VideoValidatorError: If session not found or buffer invalid
        """
        session = self._sessions.get(receiver_id)
        if not session:
            raise VideoValidatorError(f"Receiver {receiver_id} not found")

        if session.mode != "deferred":
            raise VideoValidatorError(f"Receiver {receiver_id} is not in deferred mode")

        if session.status != "buffered":
            raise VideoValidatorError(
                f"Receiver {receiver_id} not ready for analysis (status: {session.status})"
            )

        # Validate buffer file
        if not session.buffer_path or not os.path.exists(session.buffer_path):
            raise VideoValidatorError("Buffer file not found")

        file_size = os.path.getsize(session.buffer_path)
        if file_size == 0:
            raise VideoValidatorError("Buffer file is empty")

        # Estimate frames from file size and profile
        profile_info = VIDEO_PROFILES.get(session.profile, {})
        bitrate_bps = profile_info.get("bitrate_mbps", 25) * 1_000_000
        fps = profile_info.get("fps", 30)
        estimated_duration = file_size * 8 / bitrate_bps
        frames_total = int(estimated_duration * fps)

        session.frames_total = frames_total
        session.frames_processed = 0
        session.analysis_status = "analyzing"
        session.status = "analyzing"
        session.analysis_start_time = time.time()
        session.analysis_error = None

        # Build FFmpeg analysis command
        ffmpeg_path = self.get_ffmpeg_path()
        analysis_log_path = os.path.join(self._temp_dir, f"{receiver_id}_analysis.log")
        vstats_path = os.path.join(self._temp_dir, f"{receiver_id}_vstats.log")
        session.vstats_path = vstats_path

        # Use hardware decode for 4K content on Pi
        use_hwdec = session.profile in ("video-4k30", "video-4k60")

        cmd = [ffmpeg_path, "-y"]

        if use_hwdec:
            cmd.extend(["-c:v", "h264_v4l2m2m"])

        cmd.extend([
            "-i", session.buffer_path,
            "-f", "null",
            "-vstats_file", vstats_path,
            "-progress", "pipe:1",  # Output progress to stdout
            "-",
        ])

        logger.info(f"Starting analysis for {receiver_id}: {' '.join(cmd)}")

        try:
            with open(analysis_log_path, "w") as log_file:
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=log_file,
                    stdin=subprocess.DEVNULL,
                    text=True,
                )

            session.analysis_process = process
            session.log_path = analysis_log_path

            # Start background task to monitor analysis
            asyncio.create_task(self._monitor_analysis(receiver_id))

            return {
                "receiver_id": receiver_id,
                "status": "analyzing",
                "buffer_size_bytes": file_size,
                "frames_total": frames_total,
            }

        except Exception as e:
            session.analysis_status = "failed"
            session.status = "failed"
            session.analysis_error = str(e)
            raise VideoValidatorError(f"Failed to start analysis: {e}")

    async def _monitor_analysis(self, receiver_id: str) -> None:
        """Background task to monitor analysis progress.

        Args:
            receiver_id: Session ID to monitor
        """
        session = self._sessions.get(receiver_id)
        if not session or not session.analysis_process:
            return

        try:
            # Read progress from stdout
            while True:
                if session.analysis_process.poll() is not None:
                    break

                line = session.analysis_process.stdout.readline()
                if not line:
                    await asyncio.sleep(0.1)
                    continue

                # Parse FFmpeg progress output
                if line.startswith("frame="):
                    try:
                        frame_num = int(line.split("=")[1].strip())
                        session.frames_processed = frame_num
                    except (ValueError, IndexError):
                        pass

                await asyncio.sleep(0.01)

            # Process ended - parse results
            session.analysis_duration = time.time() - (session.analysis_start_time or time.time())

            # Parse the analysis log for frame count
            self._parse_receiver_results(session)

            if session.analysis_process.returncode == 0:
                session.analysis_status = "completed"
                session.status = "analyzed"
                logger.info(
                    f"Analysis completed for {receiver_id}: "
                    f"{session.frames_received} frames in {session.analysis_duration:.1f}s"
                )
            else:
                session.analysis_status = "failed"
                session.status = "failed"
                session.analysis_error = f"FFmpeg exited with code {session.analysis_process.returncode}"
                logger.error(f"Analysis failed for {receiver_id}: {session.analysis_error}")

        except Exception as e:
            session.analysis_status = "failed"
            session.status = "failed"
            session.analysis_error = str(e)
            logger.error(f"Analysis error for {receiver_id}: {e}")

    def get_analysis_progress(self, receiver_id: str) -> Dict[str, Any]:
        """Get analysis progress for a session.

        Args:
            receiver_id: Session ID

        Returns:
            dict: Progress information

        Raises:
            VideoValidatorError: If session not found
        """
        session = self._sessions.get(receiver_id)
        if not session:
            raise VideoValidatorError(f"Receiver {receiver_id} not found")

        percent = 0
        if session.frames_total > 0:
            percent = min(100, int(session.frames_processed / session.frames_total * 100))

        return {
            "receiver_id": receiver_id,
            "status": session.analysis_status or session.status,
            "frames_processed": session.frames_processed,
            "frames_total": session.frames_total,
            "percent": percent,
            "error": session.analysis_error,
        }

    async def retry_analysis(self, receiver_id: str) -> Dict[str, Any]:
        """Retry failed analysis.

        Args:
            receiver_id: Session ID to retry

        Returns:
            dict: New analysis start info

        Raises:
            VideoValidatorError: If session not found or not in failed state
        """
        session = self._sessions.get(receiver_id)
        if not session:
            raise VideoValidatorError(f"Receiver {receiver_id} not found")

        if session.analysis_status != "failed":
            raise VideoValidatorError(f"Analysis is not in failed state: {session.analysis_status}")

        # Stop any lingering process
        if session.analysis_process and session.analysis_process.poll() is None:
            session.analysis_process.terminate()
            try:
                session.analysis_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                session.analysis_process.kill()

        # Reset to buffered state and retry
        session.status = "buffered"
        session.analysis_status = None
        session.analysis_error = None
        session.frames_processed = 0

        return await self.start_analysis(receiver_id)

    def skip_analysis(self, receiver_id: str) -> Dict[str, Any]:
        """Skip analysis and return partial/empty results.

        Args:
            receiver_id: Session ID to skip

        Returns:
            dict: Skip confirmation
        """
        session = self._sessions.get(receiver_id)
        if not session:
            raise VideoValidatorError(f"Receiver {receiver_id} not found")

        # Stop analysis process if running
        if session.analysis_process and session.analysis_process.poll() is None:
            session.analysis_process.terminate()
            try:
                session.analysis_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                session.analysis_process.kill()

        session.analysis_status = "skipped"
        session.status = "skipped"
        logger.info(f"Analysis skipped for {receiver_id}")

        return {
            "receiver_id": receiver_id,
            "status": "skipped",
            "frames_processed": session.frames_processed,
            "frames_total": session.frames_total,
        }

    def delete_buffer(self, receiver_id: str) -> Dict[str, Any]:
        """Delete buffer file and free storage.

        Args:
            receiver_id: Session ID

        Returns:
            dict: Cleanup results with bytes freed
        """
        session = self._sessions.get(receiver_id)
        if not session:
            raise VideoValidatorError(f"Receiver {receiver_id} not found")

        bytes_freed = 0
        if session.buffer_path and os.path.exists(session.buffer_path):
            bytes_freed = os.path.getsize(session.buffer_path)
            try:
                os.remove(session.buffer_path)
                logger.info(f"Deleted buffer for {receiver_id}: {bytes_freed / 1024 / 1024:.1f} MB freed")
            except OSError as e:
                logger.error(f"Failed to delete buffer for {receiver_id}: {e}")
                raise VideoValidatorError(f"Failed to delete buffer: {e}")

        return {
            "receiver_id": receiver_id,
            "bytes_freed": bytes_freed,
        }

    def get_receiver_status(self, receiver_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a receiver.

        Args:
            receiver_id: Session ID

        Returns:
            dict: Status information or None if not found
        """
        session = self._sessions.get(receiver_id)
        if not session:
            return None

        result = {
            "receiver_id": session.receiver_id,
            "port": session.port,
            "profile": session.profile,
            "status": session.status,
            "created_at": session.created_at.isoformat(),
            "mode": session.mode,
        }

        # SOW-041: Include deferred mode info
        if session.mode == "deferred":
            result["buffer_path"] = session.buffer_path
            if session.buffer_path and os.path.exists(session.buffer_path):
                result["buffer_size_bytes"] = os.path.getsize(session.buffer_path)
            if session.analysis_status:
                result["analysis_status"] = session.analysis_status
                result["frames_processed"] = session.frames_processed
                result["frames_total"] = session.frames_total

        return result

    def get_results(self, receiver_id: str, frames_sent: int) -> Dict[str, Any]:
        """Get validation results for a receiver.

        Args:
            receiver_id: Session ID
            frames_sent: Number of frames the sender reports sending

        Returns:
            dict: Video validation metrics

        Raises:
            VideoValidatorError: If session not found or not completed
        """
        session = self._sessions.get(receiver_id)
        if not session:
            raise VideoValidatorError(f"Receiver {receiver_id} not found")

        # If still running, parse current results
        if session.status in ("listening", "receiving"):
            self._parse_receiver_results(session)

        profile_info = VIDEO_PROFILES.get(session.profile, {})
        fps = profile_info.get("fps", 30)

        # Calculate frame loss
        frames_expected = frames_sent
        frames_lost = max(0, frames_expected - session.frames_received)
        loss_percent = (frames_lost / frames_expected * 100) if frames_expected > 0 else 0

        # Parse PTS gaps from vstats file
        pts_gaps = self._parse_pts_gaps(session.vstats_path, fps) if session.vstats_path else []

        # SOW-052: Parse per-second metrics from vstats file
        per_second_metrics = self._parse_vstats_per_second(session.vstats_path, fps)

        result = {
            "receiver_id": receiver_id,
            "status": session.status,
            "profile": session.profile,
            "port": session.port,
            "frames_expected": frames_expected,
            "frames_received": session.frames_received,
            "frames_decoded": session.frames_received,  # Same as received if no decode errors
            "decode_errors": session.decode_errors,
            "frame_loss_percent": round(loss_percent, 2),
            "pts_gaps": pts_gaps,
            "gop_size": fps,  # 1-second GOP = fps frames
            "analysisMode": session.mode,  # SOW-041: "realtime" or "deferred"
            # SOW-052: Per-second time-series data for plotting
            "per_second_metrics": per_second_metrics,
        }

        # SOW-041: Include deferred mode metrics
        if session.mode == "deferred":
            result["analysisDuration"] = session.analysis_duration
            if session.buffer_path and os.path.exists(session.buffer_path):
                result["bufferSizeBytes"] = os.path.getsize(session.buffer_path)

        # SOW-084: Compute sparkline data for frontend plots
        frame_timings = self._compute_frame_timings(session.vstats_path)
        target_interval_ms = 1000.0 / fps  # e.g., 33.33ms for 30fps

        # Calculate jitter stats from frame timings
        jitter_values = [abs(t - target_interval_ms) for t in frame_timings] if frame_timings else []
        avg_jitter_ms = round(mean(jitter_values), 2) if jitter_values else 0.0
        max_jitter_ms = round(max(jitter_values), 2) if jitter_values else 0.0

        # Downsample for sparkline (max 500 points)
        frame_timings_downsampled = self._downsample(frame_timings, 500)

        result["plotData"] = {
            "type": "video",
            "metrics": {
                "frameCount": session.frames_received,
                "frameTimings": frame_timings_downsampled,
                "avgJitterMs": avg_jitter_ms,
                "maxJitterMs": max_jitter_ms,
                "droppedFrames": session.decode_errors,
                "targetIntervalMs": round(target_interval_ms, 2),
            }
        }

        return result

    # ==========================================================================
    # SOW-084: Frame timing computation for sparkline plots
    # ==========================================================================

    def _downsample(self, values: List[float], max_points: int = 500) -> List[float]:
        """Downsample array to max_points using simple averaging.

        Args:
            values: Input array of numeric values
            max_points: Maximum output size (default 500)

        Returns:
            Downsampled array, or original if already within limit
        """
        if not values or len(values) <= max_points:
            return list(values) if values else []

        step = len(values) / max_points
        result = []
        for i in range(max_points):
            start = int(i * step)
            end = int((i + 1) * step)
            chunk = values[start:end]
            if chunk:
                result.append(round(sum(chunk) / len(chunk), 2))
        return result

    def _compute_frame_timings(self, vstats_path: str) -> List[float]:
        """Compute inter-frame intervals in milliseconds from vstats.

        Args:
            vstats_path: Path to FFmpeg vstats file

        Returns:
            list: Inter-frame intervals in ms
        """
        if not vstats_path or not os.path.exists(vstats_path):
            return []

        frame_times = []  # Time values from vstats

        try:
            with open(vstats_path) as f:
                for line in f:
                    # Parse time from vstats: time=00:00:00.03
                    time_match = re.search(r'time=(\d+):(\d+):(\d+)\.(\d+)', line)
                    if time_match:
                        hours = int(time_match.group(1))
                        mins = int(time_match.group(2))
                        secs = int(time_match.group(3))
                        frac = int(time_match.group(4)) / 100  # Centiseconds
                        total_secs = hours * 3600 + mins * 60 + secs + frac
                        frame_times.append(total_secs)
        except Exception as e:
            logger.warning(f"Failed to compute frame timings: {e}")
            return []

        # Calculate deltas between consecutive frames
        if len(frame_times) < 2:
            return []

        timings = []
        for i in range(1, len(frame_times)):
            delta_ms = (frame_times[i] - frame_times[i - 1]) * 1000
            timings.append(round(delta_ms, 2))

        return timings

    # ==========================================================================
    # SOW-052: Per-second metrics parsing for time-series plotting
    # ==========================================================================

    def _parse_vstats_per_second(self, vstats_path: str, fps: int) -> List[Dict[str, Any]]:
        """Parse vstats file to extract per-second metrics.

        vstats format example:
        frame=   0 q=0.0 PSNR=... size=... time=00:00:00.03 ...
        frame=   1 q=0.0 PSNR=... size=... time=00:00:00.06 ...

        Args:
            vstats_path: Path to FFmpeg vstats file
            fps: Expected frames per second from profile

        Returns:
            list: Per-second metrics [{elapsed_seconds, frames_received, expected_frames, frame_loss_percent, pts_gaps}]
        """
        if not vstats_path or not os.path.exists(vstats_path):
            return []

        # Track frames per second
        frames_per_second: Dict[int, int] = {}
        gaps_per_second: Dict[int, int] = {}
        prev_frame_num = -1

        try:
            with open(vstats_path) as f:
                for line in f:
                    # Parse frame number and time
                    frame_match = re.search(r'frame=\s*(\d+)', line)
                    time_match = re.search(r'time=(\d+):(\d+):(\d+)\.(\d+)', line)

                    if frame_match and time_match:
                        frame_num = int(frame_match.group(1))
                        hours = int(time_match.group(1))
                        mins = int(time_match.group(2))
                        secs = int(time_match.group(3))

                        # Calculate second offset
                        second = hours * 3600 + mins * 60 + secs

                        # Count frame
                        frames_per_second[second] = frames_per_second.get(second, 0) + 1

                        # Detect gaps (frame number jumps > 1)
                        if prev_frame_num >= 0 and frame_num > prev_frame_num + 1:
                            gap_count = frame_num - prev_frame_num - 1
                            gaps_per_second[second] = gaps_per_second.get(second, 0) + gap_count

                        prev_frame_num = frame_num

        except Exception as e:
            logger.warning(f"Failed to parse vstats for per-second metrics: {e}")
            return []

        # Build result array
        if not frames_per_second:
            return []

        max_second = max(frames_per_second.keys())
        result = []

        for second in range(max_second + 1):
            frames = frames_per_second.get(second, 0)
            gaps = gaps_per_second.get(second, 0)
            expected = fps  # From profile

            loss_percent = round((expected - frames) / expected * 100, 2) if expected > 0 else 0.0

            result.append({
                'elapsed_seconds': second,
                'frames_received': frames,
                'expected_frames': expected,
                'frame_loss_percent': max(0.0, loss_percent),  # Don't report negative loss
                'pts_gaps': gaps,
            })

        return result

    def _parse_pts_gaps(self, vstats_path: str, fps: int) -> List[Dict[str, Any]]:
        """Detect missing frames via PTS gaps.

        Args:
            vstats_path: Path to FFmpeg vstats file
            fps: Frames per second

        Returns:
            list: Detected PTS gaps
        """
        if not vstats_path or not os.path.exists(vstats_path):
            return []

        gaps = []
        expected_increment = 1.0 / fps
        threshold = expected_increment * 1.5
        prev_pts = None
        frame_num = 0

        try:
            with open(vstats_path) as f:
                for line in f:
                    # vstats format: frame= N ... pts= N
                    pts_match = re.search(r'pts=\s*(\d+)', line)
                    if pts_match:
                        pts = int(pts_match.group(1)) / 90000  # PTS is in 90kHz units
                        if prev_pts is not None and (pts - prev_pts) > threshold:
                            missing_count = int((pts - prev_pts) / expected_increment) - 1
                            gaps.append({
                                "after_frame": frame_num,
                                "gap_duration_ms": round((pts - prev_pts) * 1000, 2),
                                "estimated_missing": missing_count,
                            })
                        prev_pts = pts
                        frame_num += 1
        except Exception as e:
            logger.warning(f"Failed to parse vstats: {e}")

        return gaps

    def cleanup_session(self, receiver_id: str) -> bool:
        """Clean up session data and temp files.

        Args:
            receiver_id: Session ID to clean up

        Returns:
            bool: True if cleaned up
        """
        session = self._sessions.get(receiver_id)
        if not session:
            return False

        # Stop if still running
        self.stop_receiver(receiver_id)

        # Remove temp files
        for path in [session.log_path, session.vstats_path]:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except Exception:
                    pass

        del self._sessions[receiver_id]
        return True

    def get_all_receivers(self) -> Dict[str, Any]:
        """Get status of all receivers.

        Returns:
            dict: All receiver status information
        """
        receivers = []
        for receiver_id, session in self._sessions.items():
            receivers.append({
                "receiver_id": session.receiver_id,
                "port": session.port,
                "profile": session.profile,
                "status": session.status,
                "frames_received": session.frames_received,
            })

        available_ports = [
            port for port in range(VIDEO_PORT_RANGE_START, VIDEO_PORT_RANGE_END + 1)
            if all(s.port != port or s.status in ("completed", "failed", "stopped")
                   for s in self._sessions.values())
        ]

        return {
            "receivers": receivers,
            "available_ports": available_ports,
            "ffmpeg_installed": self.is_ffmpeg_installed(),
        }


# Singleton instance
_video_validator: Optional[VideoValidator] = None


def get_video_validator() -> VideoValidator:
    """Get global video validator service instance.

    Returns:
        VideoValidator: Singleton service instance
    """
    global _video_validator
    if _video_validator is None:
        _video_validator = VideoValidator()
    return _video_validator
