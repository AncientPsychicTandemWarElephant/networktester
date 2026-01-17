"""SOW-041: Deferred Video Analysis Orchestration Service.

Handles video load calculation, storage management, and deferred analysis
coordination between Kiosk and Agent.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Callable

from .agent import get_agent_client, AgentClientError

logger = logging.getLogger(__name__)


class DeferredAnalysisError(Exception):
    """Raised when deferred analysis fails."""
    pass


# Video decode load factors (from SOW-041)
# Load of 1.0 = one 1080p@30fps stream = full real-time capacity
VIDEO_DECODE_LOAD: Dict[str, float] = {
    "video-hd": 1.0,      # 1080p@30fps baseline
    "video-4k": 2.2,      # 4K@15fps: 1/0.46 = 2.2x load (legacy name)
    "video-4k30": 2.2,    # 4K@30fps: 1/0.46 = 2.2x load
    "video-4k60": 4.5,    # 4K@60fps: ~4.5x load
}

# Video bitrates in Mbps
VIDEO_BITRATES_MBPS: Dict[str, int] = {
    "video-hd": 25,
    "video-4k": 50,
    "video-4k30": 50,
    "video-4k60": 100,
}

# Decode speeds (x realtime)
DECODE_SPEEDS: Dict[str, float] = {
    "video-hd": 1.0,
    "video-4k": 0.46,
    "video-4k30": 0.46,
    "video-4k60": 0.22,
}

# Default safety margin for storage
STORAGE_SAFETY_MARGIN = 0.8

# Progress poll interval in milliseconds
PROGRESS_POLL_INTERVAL_MS = 500


@dataclass
class PortConfig:
    """Configuration for a single port/stream."""
    port: int
    traffic_type: str  # e.g., "video-hd", "video-4k30", "iperf-tcp"


@dataclass
class AutoSplitInfo:
    """Information about auto-split sub-events."""
    part_number: int
    total_parts: int
    original_event_name: str
    duration: int  # Duration of this sub-event


@dataclass
class DeferredEventInfo:
    """Information about deferred analysis for an event."""
    requires_deferred: bool
    video_load: float
    estimated_analysis_time: int  # seconds
    max_duration: int  # Maximum duration before storage fills
    auto_splits: Optional[List[AutoSplitInfo]] = None


@dataclass
class AnalysisProgress:
    """Current analysis progress."""
    receiver_id: str
    status: str  # "analyzing", "completed", "failed"
    frames_processed: int
    frames_total: int
    percent: int
    error: Optional[str] = None


def is_video_profile(traffic_type: str) -> bool:
    """Check if traffic type is a video profile.

    Args:
        traffic_type: Traffic type string

    Returns:
        bool: True if video profile
    """
    return traffic_type in VIDEO_DECODE_LOAD


def calculate_video_load(ports: List[PortConfig]) -> float:
    """Calculate total video decode load.

    Args:
        ports: List of port configurations

    Returns:
        float: Total decode load (1.0 = full real-time capacity)
    """
    return sum(
        VIDEO_DECODE_LOAD.get(p.traffic_type, 0)
        for p in ports
        if is_video_profile(p.traffic_type)
    )


def requires_deferred_analysis(ports: List[PortConfig]) -> bool:
    """Check if event requires deferred analysis.

    Args:
        ports: List of port configurations

    Returns:
        bool: True if deferred mode needed (load > 1.0)
    """
    return calculate_video_load(ports) > 1.0


def estimate_analysis_time(ports: List[PortConfig], duration: int) -> int:
    """Estimate total analysis time for all video streams.

    Analysis runs sequentially per stream to avoid CPU contention.

    Args:
        ports: List of port configurations
        duration: Event duration in seconds

    Returns:
        int: Estimated analysis time in seconds
    """
    total_time = 0.0
    for port in ports:
        if is_video_profile(port.traffic_type):
            decode_speed = DECODE_SPEEDS.get(port.traffic_type, 1.0)
            total_time += duration / decode_speed
    return int(total_time)


def calculate_max_event_duration(
    ports: List[PortConfig],
    usable_bytes: int,
    safety_margin: float = STORAGE_SAFETY_MARGIN,
) -> int:
    """Calculate maximum event duration before storage fills.

    Args:
        ports: List of port configurations
        usable_bytes: Available storage in bytes
        safety_margin: Fraction of storage to actually use (default 0.8)

    Returns:
        int: Maximum duration in seconds
    """
    video_ports = [p for p in ports if is_video_profile(p.traffic_type)]
    if not video_ports:
        return 86400  # 24 hours - effectively unlimited

    # Total bytes per second for all video streams
    bytes_per_sec = sum(
        VIDEO_BITRATES_MBPS.get(p.traffic_type, 25) * 1_000_000 / 8
        for p in video_ports
    )

    if bytes_per_sec == 0:
        return 86400

    effective_bytes = usable_bytes * safety_margin
    return int(effective_bytes / bytes_per_sec)


def calculate_auto_splits(
    event_name: str,
    requested_duration: int,
    max_duration: int,
) -> List[AutoSplitInfo]:
    """Calculate auto-split sub-events when duration exceeds storage.

    Args:
        event_name: Original event name
        requested_duration: Requested event duration
        max_duration: Maximum duration per sub-event

    Returns:
        list: Auto-split info for each sub-event
    """
    if max_duration <= 0:
        max_duration = 1  # Minimum 1 second

    if requested_duration <= max_duration:
        return []  # No split needed

    total_parts = (requested_duration + max_duration - 1) // max_duration
    splits = []

    remaining = requested_duration
    for i in range(total_parts):
        part_duration = min(remaining, max_duration)
        splits.append(AutoSplitInfo(
            part_number=i + 1,
            total_parts=total_parts,
            original_event_name=event_name,
            duration=part_duration,
        ))
        remaining -= part_duration

    return splits


class DeferredAnalysisOrchestrator:
    """Orchestrates deferred video analysis between Kiosk and Agent.

    Handles pre-event storage checks, mode selection, analysis coordination,
    and progress tracking.
    """

    def __init__(self):
        """Initialize orchestrator."""
        self._agent_client = get_agent_client()
        self._active_receivers: Dict[str, Dict[str, Any]] = {}

    async def get_event_info(
        self,
        event_name: str,
        ports: List[PortConfig],
        duration: int,
    ) -> DeferredEventInfo:
        """Get deferred analysis info for an event.

        Queries storage and calculates whether deferred mode is needed.

        Args:
            event_name: Event name
            ports: Port configurations
            duration: Requested duration

        Returns:
            DeferredEventInfo: Analysis info for planning
        """
        video_load = calculate_video_load(ports)
        needs_deferred = video_load > 1.0

        if not needs_deferred:
            return DeferredEventInfo(
                requires_deferred=False,
                video_load=video_load,
                estimated_analysis_time=0,
                max_duration=86400,
            )

        # Query storage from Agent
        try:
            storage_info = await self._agent_client.get_storage_info()
            usable_bytes = storage_info.get("usable_bytes", 0)
        except AgentClientError as e:
            logger.warning(f"Failed to query storage: {e}")
            usable_bytes = 500 * 1024 * 1024  # Assume 500MB if can't query

        max_duration = calculate_max_event_duration(ports, usable_bytes)
        analysis_time = estimate_analysis_time(ports, duration)

        # Check if auto-split needed
        auto_splits = None
        if duration > max_duration:
            auto_splits = calculate_auto_splits(event_name, duration, max_duration)

        return DeferredEventInfo(
            requires_deferred=True,
            video_load=video_load,
            estimated_analysis_time=analysis_time,
            max_duration=max_duration,
            auto_splits=auto_splits,
        )

    async def start_deferred_receiver(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> str:
        """Start video receiver in deferred mode.

        Args:
            port: UDP port
            duration: Expected duration
            profile: Video profile

        Returns:
            str: receiver_id

        Raises:
            DeferredAnalysisError: If start fails
        """
        try:
            result = await self._agent_client.start_video_receiver(
                port=port,
                duration=duration,
                profile=profile,
                mode="deferred",
            )
            receiver_id = result["receiver_id"]
            self._active_receivers[receiver_id] = {
                "port": port,
                "profile": profile,
                "duration": duration,
                "status": "buffering",
            }
            logger.info(f"Started deferred receiver {receiver_id} on port {port}")
            return receiver_id
        except AgentClientError as e:
            raise DeferredAnalysisError(f"Failed to start deferred receiver: {e}")

    async def run_analysis(
        self,
        receiver_id: str,
        progress_callback: Optional[Callable[[AnalysisProgress], None]] = None,
    ) -> Dict[str, Any]:
        """Run analysis on buffered video and wait for completion.

        Args:
            receiver_id: Receiver session ID
            progress_callback: Optional callback for progress updates

        Returns:
            dict: Analysis results

        Raises:
            DeferredAnalysisError: If analysis fails
        """
        try:
            # Start analysis
            await self._agent_client.start_video_analysis(receiver_id)
            logger.info(f"Started analysis for {receiver_id}")

            # Poll for completion
            while True:
                progress = await self._agent_client.get_video_analysis_progress(receiver_id)
                status = progress.get("status", "unknown")

                if progress_callback:
                    progress_callback(AnalysisProgress(
                        receiver_id=receiver_id,
                        status=status,
                        frames_processed=progress.get("frames_processed", 0),
                        frames_total=progress.get("frames_total", 0),
                        percent=progress.get("percent", 0),
                        error=progress.get("error"),
                    ))

                if status == "completed":
                    logger.info(f"Analysis completed for {receiver_id}")
                    break
                elif status == "failed":
                    error = progress.get("error", "Unknown error")
                    raise DeferredAnalysisError(f"Analysis failed: {error}")

                await asyncio.sleep(PROGRESS_POLL_INTERVAL_MS / 1000)

            # Analysis complete - get results
            # Estimate frames from duration and profile
            receiver_info = self._active_receivers.get(receiver_id, {})
            profile = receiver_info.get("profile", "video-hd")
            duration = receiver_info.get("duration", 10)

            fps_map = {"video-hd": 30, "video-4k": 15, "video-4k30": 30, "video-4k60": 60}
            frames_sent = duration * fps_map.get(profile, 30)

            results = await self._agent_client.get_video_results(receiver_id, frames_sent)
            return results

        except AgentClientError as e:
            raise DeferredAnalysisError(f"Analysis error: {e}")

    async def retry_analysis(
        self,
        receiver_id: str,
        progress_callback: Optional[Callable[[AnalysisProgress], None]] = None,
    ) -> Dict[str, Any]:
        """Retry failed analysis.

        Args:
            receiver_id: Receiver session ID
            progress_callback: Optional callback for progress updates

        Returns:
            dict: Analysis results

        Raises:
            DeferredAnalysisError: If retry fails
        """
        try:
            await self._agent_client.retry_video_analysis(receiver_id)
            return await self.run_analysis(receiver_id, progress_callback)
        except AgentClientError as e:
            raise DeferredAnalysisError(f"Failed to retry analysis: {e}")

    async def skip_analysis(self, receiver_id: str) -> Dict[str, Any]:
        """Skip analysis and return partial/no results.

        Args:
            receiver_id: Receiver session ID

        Returns:
            dict: Skip result
        """
        try:
            result = await self._agent_client.skip_video_analysis(receiver_id)
            logger.info(f"Skipped analysis for {receiver_id}")
            return result
        except AgentClientError as e:
            logger.error(f"Failed to skip analysis: {e}")
            return {"receiver_id": receiver_id, "status": "skipped"}

    async def cleanup_receiver(self, receiver_id: str) -> Dict[str, Any]:
        """Clean up receiver and delete buffer.

        Args:
            receiver_id: Receiver session ID

        Returns:
            dict: Cleanup result
        """
        try:
            result = await self._agent_client.delete_video_buffer(receiver_id)
            self._active_receivers.pop(receiver_id, None)
            logger.info(f"Cleaned up receiver {receiver_id}")
            return result
        except AgentClientError as e:
            logger.error(f"Failed to cleanup receiver: {e}")
            return {"receiver_id": receiver_id, "bytes_freed": 0}

    async def cleanup_all_storage(self) -> Dict[str, Any]:
        """Clean up all storage on Agent.

        Returns:
            dict: Cleanup result
        """
        try:
            result = await self._agent_client.cleanup_storage()
            self._active_receivers.clear()
            logger.info(f"Cleaned up all storage: {result.get('bytes_freed', 0)} bytes freed")
            return result
        except AgentClientError as e:
            logger.error(f"Failed to cleanup storage: {e}")
            return {"bytes_freed": 0, "files_deleted": 0}


# Singleton instance
_orchestrator: Optional[DeferredAnalysisOrchestrator] = None


def get_deferred_orchestrator() -> DeferredAnalysisOrchestrator:
    """Get global deferred analysis orchestrator instance.

    Returns:
        DeferredAnalysisOrchestrator: Singleton instance
    """
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = DeferredAnalysisOrchestrator()
    return _orchestrator
