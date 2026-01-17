"""Load test endpoints."""

import asyncio
import logging
from datetime import datetime
from enum import Enum
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from ..models.schemas import LoadTestStartRequest
from ..models.errors import (
    create_error_response,
    TEST_ALREADY_RUNNING,
    TEST_NOT_FOUND,
    AGENT_UNREACHABLE,
)
from ..services import (
    get_session_manager,
    get_agent_client,
    get_iperf3_runner,
    get_interface_manager,
    get_config_service,
    get_video_stream_service,
    get_rs485_command_service,
    get_lidar_simulator_service,
    TRAFFIC_PROFILES,
    # SOW-106: System checks
    check_storage_for_video_test,
    check_udp_buffers,
    has_video_events,
    has_lidar_events,
)
from ..services.results_storage import get_results_storage
from ..services.session_manager import SessionExistsError
from ..services.agent_client import AgentClientError
from ..services.iperf3_runner import Iperf3RunnerError
from ..services.video_stream import VideoStreamError
from ..services.rs485_command import RS485CommandError
from ..services.lidar_simulator import LidarSimulatorError, LIDAR_PROFILES
from ..middleware import limiter
from ..utils.sanitize import sanitize_event_name

logger = logging.getLogger(__name__)
router = APIRouter()


# =============================================================================
# SOW-038: Validation Constants
# =============================================================================

MAX_EVENTS = 100  # Increased for comprehensive stress test profiles
MIN_SEGMENT_DURATION = 2  # seconds
MAX_TOTAL_DURATION = 7200  # 2 hours (increased for SOW-067 stress test profiles)
MIN_TOTAL_DURATION = 5  # seconds
MAX_EVENT_NAME_LENGTH = 50

# SOW-067: Bandwidth override limits
MIN_BANDWIDTH_MBPS = 1
MAX_BANDWIDTH_MBPS = 10000

VALID_TRAFFIC_TYPES = [
    # Bulk traffic
    "bulk-tcp", "bulk-udp",
    "bulk-tcp-bidir", "bulk-udp-bidir",  # SOW-049: Added bidirectional
    # Video profiles (SOW-049: Updated to match frontend profiles.ts)
    "video-4k60", "video-4k30",
    "video-1080p60", "video-1080p30",
    "video-720p30",
    # Legacy video (kept for backwards compatibility)
    "video-hd", "video-4k",
    # RS485 profiles
    "rs485-slow", "rs485-standard", "rs485-fast",
    # Lidar profiles
    "lidar-vlp16", "lidar-vlp32", "lidar-os1-64", "lidar-os1", "lidar-mid360",
    # Control
    "off"
]

# SOW-068 BUG-003 FIX: Valid channel names for validation
VALID_CHANNELS = ["CH 1", "CH 2", "CH 3", "CH 4"]


class ErrorCode(str, Enum):
    """SOW-038: Standard error codes."""
    VALIDATION_ERROR = "VALIDATION_ERROR"
    CONCURRENT_TEST = "CONCURRENT_TEST"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    AGENT_UNAVAILABLE = "AGENT_UNAVAILABLE"
    AGENT_CONNECTION_LOST = "AGENT_CONNECTION_LOST"
    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    INTERNAL_ERROR = "INTERNAL_ERROR"


def create_validation_error(
    message: str,
    field: str = None,
    constraint: str = None,
    value: Any = None,
    limit: Any = None,
) -> dict:
    """Create a standardized validation error response.

    Args:
        message: Human-readable error message
        field: Field that failed validation
        constraint: Constraint that was violated
        value: Actual value provided
        limit: Limit that was exceeded

    Returns:
        Error response dict
    """
    error = {
        "code": ErrorCode.VALIDATION_ERROR.value,
        "message": message,
    }
    if field or constraint:
        error["details"] = {}
        if field:
            error["details"]["field"] = field
        if constraint:
            error["details"]["constraint"] = constraint
        if value is not None:
            error["details"]["value"] = value
        if limit is not None:
            error["details"]["limit"] = limit
    return {"error": error}


def validate_load_test_request(body: LoadTestStartRequest) -> tuple[bool, dict]:
    """Validate load test request against SOW-038 limits.

    Args:
        body: The request body to validate

    Returns:
        Tuple of (is_valid, error_response or None)
    """
    # Duration validation
    if body.duration_seconds < MIN_TOTAL_DURATION:
        return False, create_validation_error(
            f"Duration must be at least {MIN_TOTAL_DURATION} seconds",
            field="duration_seconds",
            constraint="min_duration",
            value=body.duration_seconds,
            limit=MIN_TOTAL_DURATION,
        )

    if body.duration_seconds > MAX_TOTAL_DURATION:
        return False, create_validation_error(
            f"Duration cannot exceed {MAX_TOTAL_DURATION} seconds (1 hour)",
            field="duration_seconds",
            constraint="max_duration",
            value=body.duration_seconds,
            limit=MAX_TOTAL_DURATION,
        )

    # Ports validation (already enforced by schema, but double-check)
    if not body.ports or len(body.ports) == 0:
        return False, create_validation_error(
            "At least one port is required",
            field="ports",
            constraint="min_length",
            value=0,
            limit=1,
        )

    # Event-chunked specific validation
    if body.test_method.value == "event-chunked" and body.events:
        events = body.events

        # Max events check
        if len(events) > MAX_EVENTS:
            return False, create_validation_error(
                f"Cannot have more than {MAX_EVENTS} events",
                field="events",
                constraint="max_events",
                value=len(events),
                limit=MAX_EVENTS,
            )

        # Validate each event
        for i, event in enumerate(events):
            event_time = event.get("time", 0)
            event_name = event.get("name", "")

            # Negative time check
            if event_time < 0:
                return False, create_validation_error(
                    f"Event time cannot be negative (event {i}: {event_time}s)",
                    field=f"events[{i}].time",
                    constraint="min_time",
                    value=event_time,
                    limit=0,
                )

            # Time beyond duration check
            if event_time > body.duration_seconds:
                return False, create_validation_error(
                    f"Event time cannot exceed test duration (event {i}: {event_time}s > {body.duration_seconds}s)",
                    field=f"events[{i}].time",
                    constraint="max_time",
                    value=event_time,
                    limit=body.duration_seconds,
                )

            # Event name length check
            if len(event_name) > MAX_EVENT_NAME_LENGTH:
                return False, create_validation_error(
                    f"Event name cannot exceed {MAX_EVENT_NAME_LENGTH} characters",
                    field=f"events[{i}].name",
                    constraint="max_length",
                    value=len(event_name),
                    limit=MAX_EVENT_NAME_LENGTH,
                )

            # Validate channel configs for this event
            channel_configs = event.get("channelConfigs", [])
            if channel_configs:
                for j, cc in enumerate(channel_configs):
                    # SOW-068 BUG-003 FIX: Validate channel name
                    channel = cc.get("channel", "")
                    if channel and channel not in VALID_CHANNELS:
                        return False, create_validation_error(
                            f"Invalid channel: '{channel}'. Valid channels: {', '.join(VALID_CHANNELS)}",
                            field=f"events[{i}].channelConfigs[{j}].channel",
                            constraint="valid_channel",
                            value=channel,
                            limit=VALID_CHANNELS,
                        )

                    traffic_type = cc.get("trafficType", "")
                    if traffic_type and traffic_type not in VALID_TRAFFIC_TYPES:
                        return False, create_validation_error(
                            f"Invalid traffic type: '{traffic_type}'. Valid types: {', '.join(VALID_TRAFFIC_TYPES)}",
                            field=f"events[{i}].channelConfigs[{j}].trafficType",
                            constraint="valid_traffic_type",
                            value=traffic_type,
                            limit=VALID_TRAFFIC_TYPES,
                        )

                    # SOW-067: Validate bandwidthMbps if provided
                    bandwidth_mbps = cc.get("bandwidthMbps")
                    if bandwidth_mbps is not None:
                        if not isinstance(bandwidth_mbps, (int, float)):
                            return False, create_validation_error(
                                f"bandwidthMbps must be a number, got {type(bandwidth_mbps).__name__}",
                                field=f"events[{i}].channelConfigs[{j}].bandwidthMbps",
                                constraint="type",
                                value=bandwidth_mbps,
                                limit="number",
                            )
                        if bandwidth_mbps < 0:
                            return False, create_validation_error(
                                f"bandwidthMbps cannot be negative",
                                field=f"events[{i}].channelConfigs[{j}].bandwidthMbps",
                                constraint="min_value",
                                value=bandwidth_mbps,
                                limit=0,
                            )
                        # Only validate range if > 0 (0 means use profile default)
                        if bandwidth_mbps > 0 and bandwidth_mbps < MIN_BANDWIDTH_MBPS:
                            return False, create_validation_error(
                                f"bandwidthMbps must be at least {MIN_BANDWIDTH_MBPS} Mbps (or 0 for profile default)",
                                field=f"events[{i}].channelConfigs[{j}].bandwidthMbps",
                                constraint="min_value",
                                value=bandwidth_mbps,
                                limit=MIN_BANDWIDTH_MBPS,
                            )
                        if bandwidth_mbps > MAX_BANDWIDTH_MBPS:
                            return False, create_validation_error(
                                f"bandwidthMbps cannot exceed {MAX_BANDWIDTH_MBPS} Mbps",
                                field=f"events[{i}].channelConfigs[{j}].bandwidthMbps",
                                constraint="max_value",
                                value=bandwidth_mbps,
                                limit=MAX_BANDWIDTH_MBPS,
                            )

                    # SOW-107 REQ-7: Validate bandwidthPercent if provided
                    bandwidth_percent = cc.get("bandwidthPercent")
                    if bandwidth_percent is not None:
                        if not isinstance(bandwidth_percent, (int, float)):
                            return False, create_validation_error(
                                f"bandwidthPercent must be a number, got {type(bandwidth_percent).__name__}",
                                field=f"events[{i}].channelConfigs[{j}].bandwidthPercent",
                                constraint="type",
                                value=bandwidth_percent,
                                limit="number",
                            )
                        if bandwidth_percent < 1:
                            return False, create_validation_error(
                                f"bandwidthPercent must be at least 1%",
                                field=f"events[{i}].channelConfigs[{j}].bandwidthPercent",
                                constraint="min_value",
                                value=bandwidth_percent,
                                limit=1,
                            )
                        if bandwidth_percent > 100:
                            return False, create_validation_error(
                                f"bandwidthPercent cannot exceed 100%",
                                field=f"events[{i}].channelConfigs[{j}].bandwidthPercent",
                                constraint="max_value",
                                value=bandwidth_percent,
                                limit=100,
                            )

        # SOW-038 F004: Check for duplicate event times
        sorted_events = sorted(events, key=lambda e: e.get("time", 0))
        seen_times = set()
        for event in sorted_events:
            event_time = event.get("time", 0)
            if event_time in seen_times:
                return False, create_validation_error(
                    f"Duplicate event time: {event_time}s (events must have unique times)",
                    field="events",
                    constraint="unique_times",
                    value=event_time,
                    limit="unique",
                )
            seen_times.add(event_time)

        # Check minimum segment duration
        for i, event in enumerate(sorted_events):
            start_time = event.get("time", 0)
            if i + 1 < len(sorted_events):
                end_time = sorted_events[i + 1].get("time", body.duration_seconds)
            else:
                end_time = body.duration_seconds

            segment_duration = end_time - start_time
            if segment_duration < MIN_SEGMENT_DURATION:
                return False, create_validation_error(
                    f"Segment duration cannot be less than {MIN_SEGMENT_DURATION} seconds "
                    f"(segment '{event.get('name', i)}': {segment_duration}s)",
                    field=f"events",
                    constraint="min_segment_duration",
                    value=segment_duration,
                    limit=MIN_SEGMENT_DURATION,
                )

    return True, None


def port_to_channel(port: str) -> str:
    """Convert backend port name to frontend channel format.

    Examples:
        port1 -> CH 1
        port2 -> CH 2
        eth1 -> CH 1 (legacy support)
    """
    if port.startswith("port"):
        num = port[4:]
        return f"CH {num}"
    if port.startswith("eth"):
        num = port[3:]
        return f"CH {num}"
    return port


async def run_load_test(session_id: str) -> None:
    """Background task for running load test.

    Runs in intervals to provide live metrics during the test.

    Args:
        session_id: Test session ID
    """
    session_manager = get_session_manager()
    agent_client = get_agent_client()
    iperf3_runner = get_iperf3_runner()
    interface_manager = get_interface_manager()

    session = session_manager.get_session(session_id)
    if not session:
        return

    config = session.config
    ports = config.get("ports", [])
    total_duration = config.get("duration_seconds", 120)
    traffic_type = config.get("traffic_type", "udp")
    parallel_streams = config.get("parallel_streams", 4)

    # Use short intervals for live metrics (5 seconds per interval)
    INTERVAL_SECONDS = 5
    num_intervals = max(1, total_duration // INTERVAL_SECONDS)

    port_metrics = {port: {"throughputMbps": 0, "status": "pending"} for port in ports}
    cumulative_throughput = {port: [] for port in ports}  # Track all readings

    try:
        # Start iperf3 servers on Agent for each port
        for i, port in enumerate(ports):
            iperf3_port = 5201 + i
            try:
                await agent_client.start_iperf3_server(iperf3_port)
            except AgentClientError as e:
                logger.error(f"Failed to start server for {port}: {e}")
                port_metrics[port]["status"] = "failed"

        # Small delay for servers to start
        await asyncio.sleep(0.5)

        # Run tests in intervals for live metrics
        for interval in range(num_intervals):
            # Check if session was stopped
            current_session = session_manager.get_session(session_id)
            if not current_session or current_session.status != "running":
                logger.info(f"Session {session_id} stopped, ending test")
                break

            # Run one interval of tests concurrently
            async def run_port_interval(port: str, port_index: int) -> dict[str, Any]:
                port_config = interface_manager.get_port_config(port)
                if not port_config:
                    return {"port": port, "throughputMbps": 0, "status": "failed"}

                # Validate interface is UP before running test
                if not interface_manager.is_port_up(port):
                    interface_name = port_config.get("interface", port)
                    logger.warning(f"Skipping test on {port} - interface {interface_name} is DOWN")
                    return {"port": port, "throughputMbps": 0, "status": "disconnected"}

                iperf3_port = 5201 + port_index

                try:
                    agent_ip = get_config_service().get_agent_ip()
                    if traffic_type == "udp":
                        result = await iperf3_runner.run_udp_test(
                            server_ip=agent_ip,
                            port=iperf3_port,
                            duration=INTERVAL_SECONDS,
                            bandwidth="1G",
                            namespace=port_config.get("namespace"),
                            bind_ip=port_config.get("ip"),
                        )
                    elif traffic_type == "bidirectional":
                        result = await iperf3_runner.run_tcp_test(
                            server_ip=agent_ip,
                            port=iperf3_port,
                            duration=INTERVAL_SECONDS,
                            parallel=parallel_streams,
                            namespace=port_config.get("namespace"),
                            bind_ip=port_config.get("ip"),
                            bidirectional=True,
                        )
                    else:
                        result = await iperf3_runner.run_tcp_test(
                            server_ip=agent_ip,
                            port=iperf3_port,
                            duration=INTERVAL_SECONDS,
                            parallel=parallel_streams,
                            namespace=port_config.get("namespace"),
                            bind_ip=port_config.get("ip"),
                        )

                    throughput = result.get("throughput_mbps", 0)
                    status = "healthy" if throughput > 800 else "degraded" if throughput > 400 else "failed"

                    return {
                        "port": port,
                        "throughputMbps": round(throughput, 2),
                        "status": status,
                    }

                except Iperf3RunnerError as e:
                    logger.error(f"Interval test failed for port {port}: {e}")
                    return {"port": port, "throughputMbps": 0, "status": "failed"}

            # Run all port tests concurrently for this interval
            tasks = [
                run_port_interval(port, i)
                for i, port in enumerate(ports)
                if port_metrics[port]["status"] != "failed"
            ]

            interval_results = await asyncio.gather(*tasks, return_exceptions=True)

            # Update live metrics after each interval
            current_port_metrics = []
            total_throughput = 0

            for result in interval_results:
                if isinstance(result, Exception):
                    logger.error(f"Interval exception: {result}")
                    continue

                port = result["port"]
                throughput = result.get("throughput_mbps", 0)
                cumulative_throughput[port].append(throughput)
                port_metrics[port] = result
                current_port_metrics.append(result)
                total_throughput += throughput

            # Calculate aggregate
            theoretical_max = len(ports) * 1000
            efficiency = (total_throughput / theoretical_max * 100) if theoretical_max > 0 else 0

            # Update session results for live polling
            session.results = {
                "aggregate": {
                    "throughputMbps": round(total_throughput, 2),
                    "theoreticalMaxMbps": theoretical_max,
                    "efficiencyPercent": round(efficiency, 2),
                },
                "ports": current_port_metrics,
                "metrics": {
                    "interval": interval + 1,
                    "totalIntervals": num_intervals,
                },
            }

            logger.info(f"Interval {interval + 1}/{num_intervals}: {total_throughput:.1f} Mbps total")

        # Stop all servers
        await agent_client.stop_all_iperf3_servers()

        # Calculate final aggregate from all readings
        final_port_metrics = []
        total_avg_throughput = 0

        for port in ports:
            readings = cumulative_throughput[port]
            if readings:
                avg_throughput = sum(readings) / len(readings)
                status = "healthy" if avg_throughput > 800 else "degraded" if avg_throughput > 400 else "failed"
                final_port_metrics.append({
                    "port": port,
                    "throughputMbps": round(avg_throughput, 2),
                    "status": status,
                })
                total_avg_throughput += avg_throughput

        theoretical_max = len(ports) * 1000
        efficiency = (total_avg_throughput / theoretical_max * 100) if theoretical_max > 0 else 0

        # SOW-093: Await async session method
        await session_manager.complete_session({
            "aggregate": {
                "throughputMbps": round(total_throughput, 2),
                "theoreticalMaxMbps": theoretical_max,
                "efficiencyPercent": round(efficiency, 2),
            },
            "ports": final_port_metrics,
            "metrics": {
                "avgLatencyMs": 0,  # Would need to aggregate from results
                "packetLossPercent": 0,
                "retransmits": 0,
                "jitterMs": 0,
            },
        })

        # Persist results to storage
        try:
            storage = get_results_storage()
            storage.save_test_result(
                test_type="load",
                started_at=session.started_at or datetime.utcnow(),
                completed_at=datetime.utcnow(),
                status="completed",
                overall_result="pass" if efficiency >= 80 else "fail",
                config=session.config,
                port_results=final_port_metrics,
            )
            logger.info(f"Saved load test results for session {session_id}")
        except Exception as e:
            logger.error(f"Failed to save test results: {e}")

    except Exception as e:
        logger.exception(f"Load test failed: {e}")
        # SOW-093: Await async session method
        await session_manager.fail_session(str(e))


def channel_to_port(channel: str) -> str:
    """Convert frontend channel name to backend port name.

    Args:
        channel: Frontend channel (e.g., "CH 1", "ch1")

    Returns:
        Backend port name (e.g., "port1")
    """
    # Handle various formats: "CH 1", "ch1", "CH1"
    channel_lower = channel.lower().replace(" ", "")
    if channel_lower.startswith("ch"):
        num = channel_lower[2:]
        return f"port{num}"
    return channel


def build_segments(events: list, total_duration: int, default_configs: list) -> list:
    """Build test segments from timeline events.

    Args:
        events: Timeline events with time, name, channelConfigs
        total_duration: Total test duration in seconds
        default_configs: Default channel configurations

    Returns:
        List of segment definitions
    """
    if not events:
        # No events = single segment for entire duration
        return [{
            "event_name": "Full Test",
            "start_time": 0,
            "end_time": total_duration,
            "channel_configs": default_configs,
        }]

    # Sort events by time
    sorted_events = sorted(events, key=lambda e: e.get("time", 0))

    segments = []
    for i, event in enumerate(sorted_events):
        start_time = event.get("time", 0)

        # End time is next event's start or total duration
        if i + 1 < len(sorted_events):
            end_time = sorted_events[i + 1].get("time", total_duration)
        else:
            end_time = total_duration

        # SOW-106 R5: Sanitize event names to prevent XSS/injection
        raw_name = event.get("name", f"Event {i}")
        segments.append({
            "event_name": sanitize_event_name(raw_name),
            "start_time": start_time,
            "end_time": end_time,
            "channel_configs": event.get("channelConfigs", default_configs),
        })

    return segments


# SOW-040: Video profiles that use true video validation
# SOW-049: Updated to match frontend profiles.ts
VIDEO_PROFILES = {
    "video-4k60", "video-4k30",
    "video-1080p60", "video-1080p30",
    "video-720p30",
    # Legacy (kept for backwards compatibility)
    "video-hd", "video-4k",
}

# Video port offset (video uses 5210+, iperf3 uses 5201+)
VIDEO_PORT_OFFSET = 5210

# SOW-044: RS485 profiles that use true RS485 validation
RS485_PROFILES = {"rs485-slow", "rs485-standard", "rs485-fast"}

# RS485 port offset (RS485 uses 5220+)
RS485_PORT_OFFSET = 5220

# SOW-045: Lidar profiles that use true Lidar validation
LIDAR_PROFILES_SET = {"lidar-vlp16", "lidar-vlp32", "lidar-os1-64", "lidar-os1", "lidar-mid360"}

# Lidar port offset (Lidar uses 5230+)
LIDAR_PORT_OFFSET = 5230

# =============================================================================
# SOW-055: RX Data Overlay Configuration
# =============================================================================

# Cooldown duration between segments (seconds)
COOLDOWN_SECONDS = 5

# Traffic types that use iperf3 (eligible for RX metrics capture)
IPERF3_TRAFFIC_TYPES = {"bulk-tcp", "bulk-udp", "bulk-tcp-bidir", "bulk-udp-bidir"}

# Threshold for TX/RX mismatch warning (%)
RX_MISMATCH_THRESHOLD_TCP = 1.0
RX_MISMATCH_THRESHOLD_UDP = 5.0


async def run_video_test(
    port_info: dict,
    duration: int,
    agent_ip: str,
    agent_client,
    video_stream_service,
) -> dict:
    """Run true video validation test for a single port.

    SOW-040: Uses FFmpeg streaming and frame-level validation.

    Args:
        port_info: Port configuration with traffic type
        duration: Test duration in seconds
        agent_ip: Agent IP address
        agent_client: Agent API client
        video_stream_service: Video streaming service

    Returns:
        dict: Port result with video metrics
    """
    port = port_info["port"]
    port_index = port_info.get("port_index", 0)
    traffic_type = port_info["traffic_type"]
    port_config = port_info["port_config"]

    # Use video port range (5210-5219)
    video_port = VIDEO_PORT_OFFSET + port_index

    try:
        # Step 1: Start receiver on Agent (must be ready before sender)
        logger.info(f"Starting video receiver on Agent port {video_port} for {traffic_type}")
        receiver_response = await agent_client.start_video_receiver(
            port=video_port,
            duration=duration,
            profile=traffic_type,
        )
        receiver_id = receiver_response.get("receiver_id")

        if not receiver_id:
            raise VideoStreamError("No receiver_id returned from Agent")

        # Step 2: Wait for receiver to be ready (500ms buffer per SOW-040)
        await asyncio.sleep(0.5)

        # Step 3: Stream video from Kiosk to Agent
        logger.info(f"Starting video stream to {agent_ip}:{video_port}")
        stream_result = await video_stream_service.start_stream(
            target_ip=agent_ip,
            port=video_port,
            profile=traffic_type,
            duration=duration,
            namespace=port_config.get("namespace"),
        )

        frames_sent = stream_result.get("frames_sent", 0)
        logger.info(f"Video stream completed: {frames_sent} frames sent")

        # Step 4: Wait for receiver to process buffered frames
        # The sender runs faster than realtime, so give receiver time to catch up
        await asyncio.sleep(2.0)

        # Step 5: Get validation results from Agent
        video_results = await agent_client.get_video_results(
            receiver_id=receiver_id,
            frames_sent=frames_sent,
        )

        # Step 5: Calculate metrics
        frames_received = video_results.get("frames_received", 0)
        decode_errors = video_results.get("decode_errors", 0)
        frame_loss_percent = video_results.get("frame_loss_percent", 0)

        # Calculate throughput from bytes sent and duration
        bytes_sent = stream_result.get("bytes_sent", 0)
        duration_actual = stream_result.get("duration_actual", duration)
        throughput_mbps = (bytes_sent * 8 / 1_000_000) / duration_actual if duration_actual > 0 else 0

        # Determine status based on SOW-040 thresholds
        if frame_loss_percent > 5 or decode_errors > 3:
            status = "failed"
        elif frame_loss_percent > 1 or decode_errors > 0:
            status = "degraded"
        else:
            status = "healthy"

        return {
            "port": port,
            "trafficType": traffic_type,
            "throughputMbps": round(throughput_mbps, 2),
            "status": status,
            # Legacy fields (set to None for video - use videoMetrics instead)
            "jitterMs": None,
            "lossPercent": None,
            "lostPackets": None,
            "totalPackets": None,
            # SOW-040: Video-specific metrics
            "videoMetrics": {
                "framesSent": frames_sent,
                "framesReceived": frames_received,
                "framesDecoded": frames_received,
                "decodeErrors": decode_errors,
                "frameLossPercent": round(frame_loss_percent, 2),
                "ptsGaps": video_results.get("pts_gaps", []),
                "gopSize": video_results.get("gop_size", 30),
                "avgBitrateKbps": int(throughput_mbps * 1000),
                "profile": traffic_type,
                # SOW-052: Per-second time-series data for plotting
                "perSecondMetrics": video_results.get("per_second_metrics", []),
            },
        }

    except Exception as e:
        logger.error(f"Video test failed for {port}: {e}")
        return {
            "port": port,
            "trafficType": traffic_type,
            "throughputMbps": 0,
            "status": "failed",
            "error": str(e),
        }


async def run_rs485_test(
    port_info: dict,
    duration: int,
    agent_ip: str,
    agent_client,
    rs485_command_service,
) -> dict:
    """Run true RS485 validation test for a single port.

    SOW-044: Uses TCP command/response pattern and RTT measurement.

    Args:
        port_info: Port configuration with traffic type
        duration: Test duration in seconds
        agent_ip: Agent IP address
        agent_client: Agent API client
        rs485_command_service: RS485 command service

    Returns:
        dict: Port result with RS485 metrics
    """
    port = port_info["port"]
    port_index = port_info.get("port_index", 0)
    traffic_type = port_info["traffic_type"]
    port_config = port_info["port_config"]

    # Use RS485 port range (5220-5229)
    rs485_port = RS485_PORT_OFFSET + port_index
    responder_id = None  # Track for cleanup

    try:
        # SOW-046: Pre-cleanup - stop any existing responder on this port
        try:
            await agent_client.stop_rs485_responder_by_port(rs485_port)
            logger.info(f"Pre-cleanup: Stopped existing RS485 responder on port {rs485_port}")
        except Exception:
            pass  # No responder to stop, continue

        # Step 1: Start responder on Agent (must be ready before sender)
        logger.info(f"Starting RS485 responder on Agent port {rs485_port} for {traffic_type}")
        responder_response = await agent_client.start_rs485_responder(
            port=rs485_port,
            duration=duration,
            profile=traffic_type,
        )
        responder_id = responder_response.get("responder_id")

        if not responder_id:
            raise RS485CommandError("No responder_id returned from Agent")

        # Step 2: Wait for responder to be ready (500ms buffer)
        await asyncio.sleep(0.5)

        # Step 3: Start command session from Kiosk to Agent
        logger.info(f"Starting RS485 commands to {agent_ip}:{rs485_port}")
        session_id = await rs485_command_service.start_session(
            target_ip=agent_ip,
            port=rs485_port,
            profile=traffic_type,
            duration=duration,
            namespace=port_config.get("namespace"),
        )

        # Step 4: Wait for completion
        await rs485_command_service.wait_for_completion(session_id, timeout=duration + 10)

        # Step 5: Get results from sender
        sender_results = rs485_command_service.get_results(session_id)
        commands_sent = sender_results.get("commands_sent", 0)

        logger.info(f"RS485 session completed: {commands_sent} commands sent")

        # Step 6: Get validation results from Agent
        agent_results = await agent_client.get_rs485_results(
            responder_id=responder_id,
            commands_sent=commands_sent,
        )

        # Step 7: Calculate metrics (sender-side RTT is authoritative)
        rtt_stats = sender_results.get("rtt_stats", {})
        success_rate = sender_results.get("success_rate_percent", 0)
        throughput_mbps = sender_results.get("throughput_mbps", 0)

        # Get profile info for thresholds
        profile_info = TRAFFIC_PROFILES.get(traffic_type, {})
        target_rtt_ms = profile_info.get("target_rtt_ms", 25)
        target_jitter_percent = profile_info.get("max_jitter_percent", 20)
        baud_rate = profile_info.get("baud_rate", 115200)

        # Calculate jitter percentage (relative to target RTT for meaningful thresholds)
        rtt_avg_ms = rtt_stats.get("avg_ms", 0)
        jitter_ms = rtt_stats.get("jitter_ms", 0)
        # Use target_rtt_ms as denominator - when RTT is much faster than target,
        # jitter relative to actual RTT becomes meaninglessly large
        jitter_percent = (jitter_ms / target_rtt_ms * 100) if target_rtt_ms > 0 else 0

        # SOW-044 § 6.2: Determine status based on thresholds
        rtt_p95_ms = rtt_stats.get("p95_ms", 999)

        # Fail conditions (threshold × 1.5)
        if success_rate < 99 or rtt_p95_ms > target_rtt_ms * 1.5 or jitter_percent > target_jitter_percent * 1.5:
            status = "failed"
        # Degraded conditions (at or slightly above threshold)
        elif success_rate < 100 or rtt_p95_ms > target_rtt_ms or jitter_percent > target_jitter_percent:
            status = "degraded"
        else:
            status = "healthy"

        # Get agent processing stats
        agent_processing = agent_results.get("processing_stats", {})

        # Calculate error totals
        crc_errors = sender_results.get("crc_errors", 0)
        timeout_errors = sender_results.get("timeout_errors", 0)
        sequence_errors = sender_results.get("sequence_errors", 0)
        total_errors = crc_errors + timeout_errors + sequence_errors

        return {
            "port": port,
            "trafficType": traffic_type,
            "throughputMbps": round(throughput_mbps, 4),
            "status": status,
            # Legacy fields (set to None for RS485 - use rs485Metrics instead)
            "jitterMs": jitter_ms,
            "lossPercent": round(100 - success_rate, 2),
            "lostPackets": commands_sent - sender_results.get("responses_received", 0),
            "totalPackets": commands_sent,
            # SOW-044: RS485-specific metrics
            "rs485Metrics": {
                "profile": traffic_type,
                "baudRate": baud_rate,
                "commandsSent": commands_sent,
                "commandsReceived": sender_results.get("responses_received", 0),
                "successRatePercent": round(success_rate, 2),
                "errors": total_errors,
                "rttMinMs": rtt_stats.get("min_ms", 0),
                "rttMaxMs": rtt_stats.get("max_ms", 0),
                "rttAvgMs": rtt_avg_ms,
                "rttP50Ms": rtt_stats.get("p50_ms", 0),
                "rttP95Ms": rtt_stats.get("p95_ms", 0),
                "rttP99Ms": rtt_stats.get("p99_ms", 0),
                "jitterMs": jitter_ms,
                "jitterPercent": round(jitter_percent, 2),
                "commandsPerSec": sender_results.get("actual_command_rate_hz", 0),
                "targetRttMs": target_rtt_ms,
                "targetJitterPercent": target_jitter_percent,
                "agentProcessingAvgUs": agent_processing.get("avg_us", 0),
                "agentProcessingMaxUs": agent_processing.get("max_us", 0),
                "crcErrors": crc_errors,
                "timeoutErrors": timeout_errors,
                "sequenceErrors": sequence_errors,
            },
        }

    except Exception as e:
        logger.error(f"RS485 test failed for {port}: {e}")
        return {
            "port": port,
            "trafficType": traffic_type,
            "throughputMbps": 0,
            "status": "failed",
            "error": str(e),
        }
    finally:
        # Always stop the responder to free the port for next test
        if responder_id:
            try:
                await agent_client.stop_rs485_responder(responder_id)
                logger.info(f"Stopped RS485 responder {responder_id}")
            except Exception as e:
                logger.warning(f"Failed to stop RS485 responder {responder_id}: {e}")


async def run_lidar_test(
    port_info: dict,
    duration: int,
    agent_ip: str,
    agent_client,
    lidar_simulator_service,
) -> dict:
    """Run true Lidar validation test for a single port.

    SOW-045: Uses UDP burst-rotation pattern and packet validation.

    Args:
        port_info: Port configuration with traffic type
        duration: Test duration in seconds
        agent_ip: Agent IP address
        agent_client: Agent API client
        lidar_simulator_service: Lidar simulator service

    Returns:
        dict: Port result with Lidar metrics
    """
    port = port_info["port"]
    port_index = port_info.get("port_index", 0)
    traffic_type = port_info["traffic_type"]
    port_config = port_info["port_config"]

    # Use Lidar port range (5230-5239)
    lidar_port = LIDAR_PORT_OFFSET + port_index
    validator_id = None  # Track for cleanup

    try:
        # SOW-046: Pre-cleanup - stop any existing validator on this port
        try:
            await agent_client.stop_lidar_validator_by_port(lidar_port)
            logger.info(f"Pre-cleanup: Stopped existing Lidar validator on port {lidar_port}")
        except Exception:
            pass  # No validator to stop, continue

        # Step 1: Start validator on Agent (must be ready before sender)
        logger.info(f"Starting Lidar validator on Agent port {lidar_port} for {traffic_type}")
        validator_response = await agent_client.start_lidar_validator(
            port=lidar_port,
            duration=duration,
            profile=traffic_type,
        )
        validator_id = validator_response.get("validator_id")

        if not validator_id:
            raise LidarSimulatorError("No validator_id returned from Agent")

        # Step 2: Wait for validator to be ready (500ms buffer)
        await asyncio.sleep(0.5)

        # Step 3: Start Lidar simulation from Kiosk to Agent
        # Pass bind_ip to ensure traffic uses correct interface
        bind_ip = port_config.get("ip")
        logger.info(f"Starting Lidar simulation to {agent_ip}:{lidar_port} (bind_ip={bind_ip})")
        session_id = await lidar_simulator_service.start_session(
            target_ip=agent_ip,
            port=lidar_port,
            profile=traffic_type,
            duration=duration,
            namespace=port_config.get("namespace"),
            bind_ip=bind_ip,
        )

        # Step 4: Wait for completion
        await lidar_simulator_service.wait_for_completion(session_id, timeout=duration + 10)

        # Step 5: Get results from sender
        sender_results = lidar_simulator_service.get_results(session_id)
        packets_sent = sender_results.get("packets_sent", 0)

        logger.info(f"Lidar simulation completed: {packets_sent} packets sent")

        # Step 6: Small delay for Agent to process final packets
        await asyncio.sleep(1.0)

        # Step 7: Get validation results from Agent
        agent_results = await agent_client.get_lidar_results(
            validator_id=validator_id,
            packets_sent=packets_sent,
        )

        # Step 8: Calculate metrics
        loss_percent = agent_results.get("loss_percent", 100)
        ooo_percent = agent_results.get("out_of_order_percent", 100)
        scan_loss_percent = agent_results.get("scan_loss_percent", 100)
        throughput_mbps = sender_results.get("throughput_mbps", 0)

        # Get profile info for thresholds (SOW-045 § 2.2)
        profile_info = LIDAR_PROFILES.get(traffic_type, {})
        target_data_rate = profile_info.get("data_rate_mbps", 10)
        max_loss_percent = profile_info.get("max_loss_percent", 0.5)
        max_ooo_percent = profile_info.get("max_ooo_percent", 0.1)

        # SOW-045 § 6.2: Determine status based on thresholds
        # Fail: Packet Loss >max_loss_percent*1.5, OoO >0.5%, Scan Loss >5%
        # Degraded: Loss >max_loss_percent, OoO >max_ooo_percent (0.1%), Scan Loss >1%
        # Healthy: All within thresholds
        # Note: Fail threshold uses profile's max_loss_percent * 1.5 to account for
        # variance in high-throughput profiles like OS1-64
        fail_loss_threshold = max(2.0, max_loss_percent * 1.5)  # At least 2%, or 1.5x profile max
        if loss_percent > fail_loss_threshold or ooo_percent > 0.5 or scan_loss_percent > 5:
            status = "failed"
        elif loss_percent > max_loss_percent or ooo_percent > max_ooo_percent or scan_loss_percent > 1:
            status = "degraded"
        else:
            status = "healthy"

        return {
            "port": port,
            "trafficType": traffic_type,
            "throughputMbps": round(throughput_mbps, 2),
            "status": status,
            # Legacy fields
            "jitterMs": None,
            "lossPercent": round(loss_percent, 3),
            "lostPackets": agent_results.get("packets_lost", 0),
            "totalPackets": packets_sent,
            # SOW-045 § 6.1: Lidar-specific metrics
            "lidarMetrics": {
                "profile": traffic_type,
                "sensorName": profile_info.get("name", traffic_type),
                "packetsSent": packets_sent,
                "packetsReceived": agent_results.get("packets_received", 0),
                "packetsLost": agent_results.get("packets_lost", 0),
                "lossPercent": round(loss_percent, 3),
                "outOfOrderCount": agent_results.get("packets_out_of_order", 0),
                "outOfOrderPercent": round(ooo_percent, 3),
                "duplicateCount": agent_results.get("duplicate_count", 0),
                "rotationsSent": sender_results.get("rotations_sent", 0),
                "rotationsComplete": agent_results.get("rotations_complete", 0),
                "rotationsPartial": agent_results.get("rotations_partial", 0),
                "scanLossPercent": round(scan_loss_percent, 2),
                "gapEvents": agent_results.get("gap_events", 0),
                "largestGap": agent_results.get("largest_gap", 0),
                "actualRotationHz": round(sender_results.get("actual_rotation_hz", 0), 2),
                "targetRotationHz": profile_info.get("rotation_hz", 20),
                "targetLossPercent": max_loss_percent,
                "targetOooPercent": max_ooo_percent,
            },
        }

    except Exception as e:
        logger.error(f"Lidar test failed for {port}: {e}")
        return {
            "port": port,
            "trafficType": traffic_type,
            "throughputMbps": 0,
            "status": "failed",
            "error": str(e),
        }
    finally:
        # Always stop the validator to free the port for next test
        if validator_id:
            try:
                await agent_client.stop_lidar_validator(validator_id)
                logger.info(f"Stopped Lidar validator {validator_id}")
            except Exception as e:
                logger.warning(f"Failed to stop Lidar validator {validator_id}: {e}")


async def run_segment_tests(
    active_ports: list,
    duration: int,
    agent_ip: str,
    iperf3_runner,
    agent_client=None,
    video_stream_service=None,
    rs485_command_service=None,
    lidar_simulator_service=None,
    session=None,  # SOW-051: Pass session for live metrics
) -> list:
    """Run tests for all ports in a segment.

    SOW-040: Routes video profiles to true video validation when available.
    SOW-044: Routes RS485 profiles to true RS485 validation.
    SOW-045: Routes Lidar profiles to true Lidar validation.

    Args:
        active_ports: List of port configs with traffic types
        duration: Test duration in seconds
        agent_ip: Agent IP address
        iperf3_runner: iperf3 runner service
        agent_client: Agent API client (for video/RS485/Lidar tests)
        video_stream_service: Video streaming service (for video tests)
        rs485_command_service: RS485 command service (for RS485 tests)
        lidar_simulator_service: Lidar simulator service (for Lidar tests)

    Returns:
        List of port results
    """
    # Check if video streaming is available
    video_available = (
        video_stream_service is not None
        and video_stream_service.is_ffmpeg_installed()
    )

    # RS485 is always available (pure Python, no dependencies)
    rs485_available = rs485_command_service is not None

    # Lidar is always available (pure Python, no dependencies)
    lidar_available = lidar_simulator_service is not None

    async def run_port_test(port_info: dict) -> dict:
        port = port_info["port"]
        iperf3_port = port_info["iperf3_port"]
        traffic_type = port_info["traffic_type"]
        port_config = port_info["port_config"]
        bandwidth_override = port_info.get("bandwidth_mbps")  # SOW-067: Optional bandwidth override

        # Validate interface is UP before running any traffic tests
        # This prevents showing fake throughput for disconnected interfaces
        interface_manager = get_interface_manager()
        if not interface_manager.is_port_up(port):
            interface_name = port_config.get("interface", port) if port_config else port
            logger.warning(f"Skipping test on {port} - interface {interface_name} is DOWN")
            return {
                "port": port,
                "channel": port.replace("port", "CH "),
                "throughputMbps": 0,
                "status": "disconnected",
                "error": f"Interface {interface_name} is not connected",
            }

        # SOW-040: Route video profiles to true video validation
        if traffic_type in VIDEO_PROFILES and video_available and agent_client:
            return await run_video_test(
                port_info=port_info,
                duration=duration,
                agent_ip=agent_ip,
                agent_client=agent_client,
                video_stream_service=video_stream_service,
            )

        # SOW-044: Route RS485 profiles to true RS485 validation
        if traffic_type in RS485_PROFILES and rs485_available and agent_client:
            return await run_rs485_test(
                port_info=port_info,
                duration=duration,
                agent_ip=agent_ip,
                agent_client=agent_client,
                rs485_command_service=rs485_command_service,
            )

        # SOW-045: Route Lidar profiles to true Lidar validation
        if traffic_type in LIDAR_PROFILES_SET and lidar_available and agent_client:
            return await run_lidar_test(
                port_info=port_info,
                duration=duration,
                agent_ip=agent_ip,
                agent_client=agent_client,
                lidar_simulator_service=lidar_simulator_service,
            )

        # Fallback to iperf3 for non-video profiles or when FFmpeg unavailable
        if traffic_type in VIDEO_PROFILES and not video_available:
            logger.warning(
                f"FFmpeg not available, falling back to bandwidth simulation for {traffic_type}"
            )

        profile = TRAFFIC_PROFILES.get(traffic_type, TRAFFIC_PROFILES["bulk-tcp"])

        # SOW-067: Determine bandwidth to use (override or profile default)
        if bandwidth_override and bandwidth_override > 0:
            # Use override - convert to iperf3 format (e.g., 50 -> "50M")
            bandwidth = f"{int(bandwidth_override)}M"
            logger.info(f"[{port}] SOW-067: Using bandwidth override: {bandwidth}")
        else:
            # Use profile default
            bandwidth = profile.get("bandwidth", "0")
            logger.info(f"[{port}] Using profile default bandwidth: {bandwidth}")

        # SOW-051: Define callback for live metrics updates
        def on_interval(interval: dict) -> None:
            """Called for each iperf3 interval - updates session live metrics."""
            throughput = interval.get("throughput_mbps", 0)
            logger.info(f"[LIVE] {port}: {throughput:.1f} Mbps interval received")
            if session:
                # Fix: Use 'or 0' pattern to handle None values from iperf3 JSON
                lost_packets = interval.get("lost_packets") or 0
                packets = interval.get("packets") or 0
                session.update_live_metrics_sync(port, {
                    "throughputMbps": throughput,
                    "jitterMs": interval.get("jitter_ms"),
                    "lossPercent": (
                        lost_packets / max(packets, 1) * 100
                        if packets > 0 else None
                    ),
                    "status": "testing",
                })

        try:
            if profile["protocol"] == "udp":
                # SOW-051: Use streaming for UDP tests when session available
                # SOW-067: Use determined bandwidth (override or profile default)
                if session:
                    result = await iperf3_runner.run_udp_test_streaming(
                        server_ip=agent_ip,
                        port=iperf3_port,
                        duration=duration,
                        bandwidth=bandwidth,  # SOW-067: Use override or profile default
                        namespace=port_config.get("namespace"),
                        bind_ip=port_config.get("ip"),
                        on_interval=on_interval,
                    )
                else:
                    result = await iperf3_runner.run_udp_test(
                        server_ip=agent_ip,
                        port=iperf3_port,
                        duration=duration,
                        bandwidth=bandwidth,  # SOW-067: Use override or profile default
                        namespace=port_config.get("namespace"),
                        bind_ip=port_config.get("ip"),
                    )
            else:
                # SOW-051: Use streaming for TCP tests when session available
                # SOW-067: Use determined bandwidth for TCP as well
                if session:
                    result = await iperf3_runner.run_tcp_test_streaming(
                        server_ip=agent_ip,
                        port=iperf3_port,
                        duration=duration,
                        parallel=profile.get("streams", 4),
                        bandwidth=bandwidth,  # SOW-067: Use override or profile default
                        namespace=port_config.get("namespace"),
                        bind_ip=port_config.get("ip"),
                        on_interval=on_interval,
                    )
                else:
                    result = await iperf3_runner.run_tcp_test(
                        server_ip=agent_ip,
                        port=iperf3_port,
                        duration=duration,
                        parallel=profile.get("streams", 4),
                        bandwidth=bandwidth,  # SOW-067: Use override or profile default
                        namespace=port_config.get("namespace"),
                        bind_ip=port_config.get("ip"),
                    )

            throughput = result.get("throughput_mbps", 0)
            # SOW-067: Use relative thresholds based on target bandwidth
            # If bandwidth override specified, use relative thresholds (80%/40% of target)
            # Otherwise fall back to absolute thresholds for unlimited tests
            if bandwidth_override and bandwidth_override > 0:
                # Relative thresholds: healthy >= 80%, degraded >= 40%, failed < 40%
                healthy_threshold = bandwidth_override * 0.8
                degraded_threshold = bandwidth_override * 0.4
                status = "healthy" if throughput >= healthy_threshold else "degraded" if throughput >= degraded_threshold else "failed"
            else:
                # Absolute thresholds for unlimited/gigabit tests
                status = "healthy" if throughput > 800 else "degraded" if throughput > 400 else "failed"

            # SOW-039: Include jitter and packet loss metrics for video testing validation
            # SOW-067: Include bandwidth requested and actual for reporting
            return {
                "port": port,
                "trafficType": traffic_type,
                "throughputMbps": round(throughput, 2),
                "status": status,
                # SOW-067: Bandwidth override tracking
                "bandwidthRequested": bandwidth_override,  # None if not specified, else Mbps int
                "bandwidthActual": bandwidth,  # iperf3 format string (e.g., "50M", "0")
                # UDP-specific metrics (available for video profiles)
                "jitterMs": result.get("jitter_ms"),
                "lossPercent": result.get("loss_percent"),
                "lostPackets": result.get("lost_packets"),
                "totalPackets": result.get("total_packets"),
                # Per-second interval data for variance visibility
                "intervals": result.get("intervals", []),
            }

        except Exception as e:
            logger.error(f"Segment test failed for {port}: {e}")
            return {
                "port": port,
                "trafficType": traffic_type,
                "throughputMbps": 0,
                "status": "failed",
            }

    tasks = [run_port_test(p) for p in active_ports]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    return [r for r in results if isinstance(r, dict)]


def calculate_final_results(segments: list) -> dict:
    """Calculate final aggregate results from all segments.

    Args:
        segments: List of completed segment results

    Returns:
        Final results dict
    """
    populated = [s for s in segments if s.get("state") == "populated"]

    if not populated:
        return {"segments": segments, "aggregate": {}}

    total_throughput = sum(
        s.get("aggregate", {}).get("throughputMbps", 0)
        for s in populated
    )
    avg_throughput = total_throughput / len(populated)

    return {
        "segments": segments,
        "aggregate": {
            "avgThroughputMbps": round(avg_throughput, 2),
            "segmentsCompleted": len(populated),
            "segmentsTotal": len(segments),
        },
    }


async def run_event_chunked_test(session_id: str) -> None:
    """Run event-chunked test with segment-based execution.

    SOW-038: Implements failure handling with consecutive failure tracking.

    Args:
        session_id: Test session ID
    """
    session_manager = get_session_manager()
    agent_client = get_agent_client()
    iperf3_runner = get_iperf3_runner()
    interface_manager = get_interface_manager()
    config_service = get_config_service()

    session = session_manager.get_session(session_id)
    if not session:
        return

    config = session.config
    total_duration = config.get("duration_seconds", 120)
    events = config.get("events") or []
    channel_configs = config.get("channel_configs") or []
    ports = config.get("ports") or []

    # SOW-053: Debug logging for channel_configs (SOURCE OF TRUTH)
    logger.info(f"SOW-053 DEBUG: channel_configs from request = {channel_configs}")
    logger.info(f"SOW-053 DEBUG: events = {events}")

    # Build segments from events
    segments = build_segments(events, total_duration, channel_configs)

    # SOW-038: Consecutive failure tracking
    MAX_CONSECUTIVE_FAILURES = 3
    consecutive_failures = 0
    failed_segments = []

    # Initialize results structure
    session.results = {
        "segments": [
            {
                "index": i,
                "event_name": seg["event_name"],
                "start_time": seg["start_time"],
                "end_time": seg["end_time"],
                "state": "pending",
                "channels": None,
                "aggregate": None,
                # Include channel_configs so frontend can show expected traffic during testing
                "channel_configs": seg.get("channel_configs", []),
            }
            for i, seg in enumerate(segments)
        ],
        "current_segment": None,
    }

    try:
        for i, segment in enumerate(segments):
            # SOW-038: Check consecutive failure limit
            if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                logger.error(f"Stopping test: {MAX_CONSECUTIVE_FAILURES} consecutive segment failures")
                # Mark remaining segments as skipped
                for j in range(i, len(segments)):
                    session.results["segments"][j]["state"] = "skipped"
                # Add error info to results
                session.results["error"] = {
                    "code": ErrorCode.AGENT_CONNECTION_LOST.value,
                    "message": f"Test stopped after {MAX_CONSECUTIVE_FAILURES} consecutive segment failures",
                    "last_successful_segment": i - MAX_CONSECUTIVE_FAILURES - 1 if i > MAX_CONSECUTIVE_FAILURES else None,
                    "failed_segments": failed_segments,
                }
                break
            # Check if stopped
            current = session_manager.get_session(session_id)
            if not current or current.status != "running":
                # Mark remaining as skipped
                for j in range(i, len(segments)):
                    session.results["segments"][j]["state"] = "skipped"
                break

            segment_duration = segment["end_time"] - segment["start_time"]
            if segment_duration <= 0:
                continue

            # Update current segment
            # SOW-073: Record actual start time when segment begins testing
            actual_start = session.elapsed_seconds if session else 0
            session.results["current_segment"] = {
                "index": i,
                "event_name": segment["event_name"],
                "start_time": segment["start_time"],
                "end_time": segment["end_time"],
                "state": "testing",
                "progress_percent": 0,
                "actual_start_time": round(actual_start, 2),  # SOW-073: When traffic actually begins
            }
            session.results["segments"][i]["state"] = "testing"
            session.results["segments"][i]["actual_start_time"] = round(actual_start, 2)

            # Get channel configs for this segment
            seg_channels = segment.get("channel_configs", channel_configs)

            # Fallback: if no channel configs, default each port to bulk-tcp
            if not seg_channels:
                logger.warning(
                    f"No channel_configs for segment {i}, defaulting all ports to bulk-tcp"
                )
                seg_channels = [
                    {"channel": f"CH {j+1}", "trafficType": "bulk-tcp"}
                    for j in range(len(ports))
                ]

            # Start iperf3 servers on Agent
            # IMPORTANT: Only run channels that are ALL THREE:
            # 1. Enabled in the channel table (channel_configs from request) - SOURCE OF TRUTH
            # 2. Configured in the event with trafficType != "off"
            # 3. Have their interface physically UP
            active_ports = []
            skipped_ports = []

            # SOW-053: Build set of ALLOWED ports from original channel_configs
            # Channel table is the SOURCE OF TRUTH - events cannot override "off" channels
            # If channel_configs is empty, allow all ports (backwards compatibility)
            allowed_ports = set()
            use_channel_table_filter = bool(channel_configs)

            for cc in channel_configs:
                port = channel_to_port(cc.get("channel", ""))
                traffic_type = cc.get("trafficType", "off")
                if port and traffic_type and traffic_type != "off":
                    allowed_ports.add(port)

            logger.info(f"Channel table allows ports: {allowed_ports} (filtering enabled: {use_channel_table_filter})")

            # Build a map of what channels the EVENT wants to run
            # SOW-067: Store both traffic_type and optional bandwidthMbps
            # SOW-107 REQ-7: Resolve bandwidthPercent to bandwidthMbps using link speed
            event_channel_map = {}
            for cc in seg_channels:
                port = channel_to_port(cc.get("channel", ""))
                traffic_type = cc.get("trafficType", "off")
                bandwidth_mbps = cc.get("bandwidthMbps")  # SOW-067: Optional bandwidth override
                bandwidth_percent = cc.get("bandwidthPercent")  # SOW-107: Percentage override

                # SOW-107 REQ-7: Resolve bandwidthPercent to Mbps if specified
                if bandwidth_mbps is None and bandwidth_percent is not None and bandwidth_percent > 0:
                    link_speed_info = interface_manager.get_port_link_speed(port)
                    link_speed = link_speed_info.get("link_speed_mbps", 1000)
                    if link_speed <= 0:
                        link_speed = 1000  # Default to 1 Gbps if detection fails
                    bandwidth_mbps = (bandwidth_percent / 100) * link_speed
                    logger.info(f"[{port}] SOW-107: Resolved {bandwidth_percent}% of {link_speed}Mbps = {bandwidth_mbps:.0f}Mbps")

                if traffic_type and traffic_type != "off":
                    # SOW-053: Only include if port is allowed by channel table (or if no table provided)
                    if not use_channel_table_filter or port in allowed_ports:
                        event_channel_map[port] = {
                            "traffic_type": traffic_type,
                            "bandwidth_mbps": bandwidth_mbps,  # SOW-067/107: May be None (use profile default)
                        }
                    else:
                        logger.info(f"Filtering out {port}: disabled in channel table (source of truth)")

            logger.info(f"Event wants to run (after filtering): {event_channel_map}")

            # Now check which of those channels have interfaces UP
            # SOW-067: event_channel_map now stores {port: {traffic_type, bandwidth_mbps}}
            for port, channel_info in event_channel_map.items():
                traffic_type = channel_info["traffic_type"]
                bandwidth_mbps = channel_info.get("bandwidth_mbps")  # SOW-067: May be None

                port_config = interface_manager.get_port_config(port)
                if not port_config:
                    logger.warning(f"Skipping {port}: no port config found")
                    continue

                # Check if port's interface is actually up
                if not interface_manager.is_port_up(port):
                    logger.warning(f"Skipping {port}: interface {port_config.get('interface')} is DOWN")
                    skipped_ports.append({
                        "port": port,
                        "reason": f"Interface {port_config.get('interface')} is DOWN",
                    })
                    continue

                # Get port index for iperf3 port assignment
                port_num = int(port.replace("port", "")) - 1
                iperf3_port = 5201 + port_num

                # SOW-067: Log bandwidth override if specified
                bw_log = f", bandwidthMbps={bandwidth_mbps}" if bandwidth_mbps else ""
                logger.info(f"Running {port} with traffic_type={traffic_type}, iperf3_port={iperf3_port}{bw_log}")
                try:
                    # SOW-055 FIX: Only start daemon server for non-iperf3 traffic types
                    # iperf3-based traffic (bulk-tcp, bulk-udp, etc.) will use one-shot servers
                    # which are started below. Starting both causes port conflicts.
                    if traffic_type not in IPERF3_TRAFFIC_TYPES:
                        await agent_client.start_iperf3_server(iperf3_port)
                    active_ports.append({
                        "port": port,
                        "port_index": port_num,
                        "iperf3_port": iperf3_port,
                        "traffic_type": traffic_type,
                        "port_config": port_config,
                        "bandwidth_mbps": bandwidth_mbps,  # SOW-067: Pass through to run_segment_tests
                    })
                except AgentClientError as e:
                    logger.error(f"Failed to start server for {port}: {e}")

            # Log skipped ports for visibility
            if skipped_ports:
                logger.info(f"Skipped {len(skipped_ports)} ports due to interface status: {skipped_ports}")

            # =================================================================
            # SOW-055: Start one-shot servers for iperf3-based traffic
            # =================================================================
            oneshot_server_ids = {}
            iperf3_ports_in_use = []

            for port_info in active_ports:
                traffic_type = port_info["traffic_type"]
                if traffic_type in IPERF3_TRAFFIC_TYPES:
                    iperf3_port = port_info["iperf3_port"]
                    port_name = port_info["port"]
                    try:
                        # Start one-shot server for RX metrics capture
                        logger.info(f"SOW-055: Starting one-shot server on port {iperf3_port} for {port_name}")
                        resp = await agent_client.start_oneshot_server(
                            port=iperf3_port,
                            duration=segment_duration + 10,  # Buffer for completion
                        )
                        oneshot_server_ids[port_name] = resp.get("server_id")
                        iperf3_ports_in_use.append(iperf3_port)
                        logger.info(f"SOW-055: One-shot server started on port {iperf3_port} (id={resp.get('server_id', 'unknown')[:8]}...)")
                    except AgentClientError as e:
                        logger.warning(f"SOW-055: Failed to start one-shot server for {port_name}: {e}")

            await asyncio.sleep(0.3)  # Server startup delay

            # SOW-040: Get video stream service for video profiles
            video_stream_service = get_video_stream_service()

            # SOW-044: Get RS485 command service for RS485 profiles
            rs485_command_service = get_rs485_command_service()

            # SOW-045: Get Lidar simulator service for Lidar profiles
            lidar_simulator_service = get_lidar_simulator_service()

            # Run tests for all active ports
            # SOW-051: Pass session for live metrics streaming
            port_results = await run_segment_tests(
                active_ports,
                segment_duration,
                config_service.get_agent_ip(),
                iperf3_runner,
                agent_client=agent_client,
                video_stream_service=video_stream_service,
                rs485_command_service=rs485_command_service,
                lidar_simulator_service=lidar_simulator_service,
                session=session,
            )

            # SOW-051: Clear live metrics after segment completes
            session.clear_live_metrics()

            # Stop daemon servers (one-shot servers self-terminate)
            await agent_client.stop_all_iperf3_servers()

            # =================================================================
            # SOW-055: Cooldown Phase - Fetch RX Metrics
            # =================================================================
            rx_metrics = {}
            if oneshot_server_ids:
                logger.info(f"SOW-055: Entering cooldown phase for segment {i} ({COOLDOWN_SECONDS}s)")

                # Update session state to cooldown
                session.results["current_segment"]["state"] = "cooldown"
                session.results["current_segment"]["cooldown_remaining"] = COOLDOWN_SECONDS

                # Fetch RX metrics from one-shot servers
                for port_name, server_id in oneshot_server_ids.items():
                    if not server_id:
                        continue
                    try:
                        logger.info(f"SOW-055: Fetching RX metrics for {port_name} (server_id={server_id[:8]}...)")
                        rx_result = await agent_client.get_oneshot_results(
                            server_id=server_id,
                            timeout=segment_duration + 15,
                        )
                        rx_metrics[port_name] = rx_result
                        # SOW-055 F005: Log format per spec
                        logger.info(f"SOW-055: RX data received: {port_name} avg {rx_result.get('avg_throughput_mbps', 0):.2f} Mbps")
                    except AgentClientError as e:
                        logger.warning(f"SOW-055: Failed to get RX metrics for {port_name}: {e}")
                    except Exception as e:
                        logger.warning(f"SOW-055: Error fetching RX metrics for {port_name}: {e}")

                # Calculate TX/RX comparison and merge into port_results
                for port_result in port_results:
                    port_name = port_result.get("port")
                    if port_name in rx_metrics:
                        rx = rx_metrics[port_name]
                        tx_mbps = port_result.get("throughputMbps", 0)
                        rx_mbps = rx.get("avg_throughput_mbps", 0)

                        # Calculate mismatch percentage
                        if tx_mbps > 0:
                            mismatch_pct = abs(tx_mbps - rx_mbps) / tx_mbps * 100
                        else:
                            mismatch_pct = 0 if rx_mbps == 0 else 100

                        # Determine threshold based on traffic type
                        traffic_type = port_result.get("trafficType", "bulk-tcp")
                        threshold = RX_MISMATCH_THRESHOLD_UDP if "udp" in traffic_type else RX_MISMATCH_THRESHOLD_TCP

                        # SOW-055 F004: Use "loss" instead of "diff" per spec
                        if mismatch_pct > threshold:
                            logger.warning(f"SOW-055: TX/RX mismatch for {port_name}: TX={tx_mbps:.2f} Mbps, RX={rx_mbps:.2f} Mbps ({mismatch_pct:.1f}% loss)")
                        else:
                            logger.info(f"SOW-055: TX/RX match for {port_name}: TX={tx_mbps:.2f} Mbps, RX={rx_mbps:.2f} Mbps ({mismatch_pct:.1f}% loss)")

                        # Add RX metrics to port result
                        port_result["rxMetrics"] = {
                            "throughputMbps": round(rx_mbps, 2),
                            "totalBytes": rx.get("total_bytes", 0),
                            "durationSeconds": rx.get("duration_seconds", 0),
                            "intervals": rx.get("intervals", []),
                            "mismatchPercent": round(mismatch_pct, 2),
                        }

                # SOW-055 F003: Log cooldown display start per spec
                logger.info(f"SOW-055: Cooldown: displaying comparison for {COOLDOWN_SECONDS}s")

                # Wait for cooldown duration (countdown)
                for remaining in range(COOLDOWN_SECONDS, 0, -1):
                    session.results["current_segment"]["cooldown_remaining"] = remaining
                    await asyncio.sleep(1.0)

                logger.info(f"SOW-055: Cooldown complete for segment {i}")

            # Calculate aggregate
            total_throughput = sum(r.get("throughputMbps", 0) for r in port_results)
            theoretical_max = len(active_ports) * 1000
            efficiency = (total_throughput / theoretical_max * 100) if theoretical_max > 0 else 0

            # SOW-038: Check if segment had failures
            all_failed = all(r.get("status") == "failed" for r in port_results) if port_results else True
            any_failed = any(r.get("status") == "failed" for r in port_results) if port_results else False

            if all_failed and active_ports:
                # All ports failed - increment consecutive failure counter
                consecutive_failures += 1
                failed_segments.append(i)
                segment_state = "failed"
                logger.warning(f"Segment {i} failed ({consecutive_failures} consecutive failures)")
            else:
                # At least one port succeeded - reset counter
                consecutive_failures = 0
                segment_state = "populated"

            # Store segment results (with RX metrics if available)
            session.results["segments"][i] = {
                "index": i,
                "eventName": segment["event_name"],
                "startTime": segment["start_time"],
                "endTime": segment["end_time"],
                "state": segment_state,
                "channels": port_results,
                "skippedChannels": skipped_ports,  # Include skipped channels info
                "aggregate": {
                    "throughputMbps": round(total_throughput, 2),
                    "theoreticalMaxMbps": theoretical_max,
                    "efficiencyPercent": round(efficiency, 2),
                },
                # SOW-055: Include raw RX metrics for debugging
                "rxMetricsRaw": rx_metrics if rx_metrics else None,
            }

            if any_failed and not all_failed:
                logger.warning(f"Segment {i} partial failure: some ports failed")

            logger.info(f"Segment {i} complete: {total_throughput:.1f} Mbps (state={segment_state})")

        # Mark session complete
        final_results = calculate_final_results(session.results["segments"])
        # SOW-093: Await async session method
        await session_manager.complete_session(final_results)

        # Persist results to storage (same as run_load_test)
        try:
            storage = get_results_storage()

            # Build port_results from segments
            port_results_for_storage = []
            for segment in session.results.get("segments", []):
                # Handle None channels (skipped/pending segments)
                channels = segment.get("channels") or []
                for ch in channels:
                    port_results_for_storage.append({
                        "port_name": ch.get("port", "unknown"),
                        "link_status": "up",
                        "speed_gbps": ch.get("throughputMbps", 0) / 1000,
                        "throughput_mbps": ch.get("throughputMbps", 0),
                        "result": "pass" if ch.get("status") == "healthy" else "fail",
                        "tested_at": datetime.utcnow().isoformat(),
                    })

            # Calculate overall result from final_results
            overall_efficiency = final_results.get("overall_efficiency_percent", 0)
            overall_result = "pass" if overall_efficiency >= 80 else "fail"

            # SOW-067: Include metrics_history (segments) and events for plot reconstruction
            storage.save_test_result(
                test_type="load",
                started_at=session.started_at or datetime.utcnow(),
                completed_at=datetime.utcnow(),
                status="completed",
                overall_result=overall_result,
                config=session.config,
                port_results=port_results_for_storage,
                # Include segment data for plot reconstruction on results page
                metrics_history=session.results.get("segments", []),
                # Include event definitions for event markers on plot
                events=session.config.get("events", []),
            )
            logger.info(f"Saved event-chunked test results for session {session_id}")
        except Exception as e:
            logger.error(f"Failed to save event-chunked test results: {e}")

    except Exception as e:
        logger.exception(f"Event-chunked test failed: {e}")
        # SOW-093: Await async session method
        await session_manager.fail_session(str(e))


@router.post("/load-test/start", status_code=201)
@limiter.limit("5/minute")
async def start_load_test(
    request: Request,
    body: LoadTestStartRequest,
):
    """Start a load test (all ports simultaneously).

    Args:
        request: HTTP request (for rate limiting)
        body: Test configuration

    Returns:
        dict: Session information
    """
    # SOW-038: Validate request before processing
    is_valid, validation_error = validate_load_test_request(body)
    if not is_valid:
        raise HTTPException(status_code=400, detail=validation_error)

    session_manager = get_session_manager()
    agent_client = get_agent_client()

    # Verify Agent is reachable
    try:
        await agent_client.health_check()
    except AgentClientError as e:
        error = create_error_response(
            AGENT_UNREACHABLE,
            f"Cannot connect to Agent: {e}",
        )
        raise HTTPException(status_code=502, detail=error.model_dump())

    # SOW-106 R1: Check storage for video tests
    events = body.events or []
    if has_video_events(events):
        storage_check = await check_storage_for_video_test(events, body.duration_seconds)
        if not storage_check["passed"]:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "INSUFFICIENT_STORAGE",
                        "message": storage_check["message"],
                        "details": {
                            "available_mb": storage_check["available_mb"],
                            "required_mb": storage_check["required_mb"],
                            "required_with_margin_mb": storage_check["required_with_margin_mb"],
                            "safety_factor": 2,
                        }
                    }
                }
            )

    # SOW-106 R3: Check UDP buffers for Lidar tests (BLOCKING)
    if has_lidar_events(events):
        udp_check = check_udp_buffers(block_for_lidar=True)
        if not udp_check["passed"]:
            raise HTTPException(
                status_code=400,
                detail={
                    "error": {
                        "code": "UDP_BUFFER_MISCONFIGURED",
                        "message": udp_check["message"],
                        "remediation": udp_check.get("remediation"),
                        "details": {
                            "rmem_max": udp_check["rmem_max"],
                            "rmem_default": udp_check["rmem_default"],
                            "required_rmem_max": 8388608,
                        }
                    }
                }
            )

    # Create session
    # SOW-093: Await async session method
    try:
        session = await session_manager.create_session(
            session_type="load",
            config={
                "traffic_type": body.traffic_type,
                "duration_seconds": body.duration_seconds,
                "bandwidth_target": body.bandwidth_target.model_dump(),
                "parallel_streams": body.parallel_streams,
                "ports": body.ports,
                "traffic_pattern": body.traffic_pattern,
                # SOW-034: Test method and event support
                "test_method": body.test_method.value,
                "events": body.events,
                "channel_configs": body.channel_configs,
                "thresholds": body.thresholds,
            },
            prefix="load",
        )
    except SessionExistsError as e:
        error = create_error_response(
            TEST_ALREADY_RUNNING,
            str(e),
        )
        raise HTTPException(status_code=409, detail=error.model_dump())

    # Start the test in background - route based on test_method
    async def run_test():
        if body.test_method.value == "event-chunked":
            await run_event_chunked_test(session.session_id)
        else:
            await run_load_test(session.session_id)

    session_manager.start_session(run_test)

    return {
        "session_id": session.session_id,
        "status": "started",
        "config": session.config,
    }


@router.get("/load-test/{session_id}/metrics")
@limiter.limit("60/minute")  # SOW-038 § 3.3
async def get_load_test_metrics(
    request: Request,
    session_id: str,
):
    """Get live load test metrics.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID

    Returns:
        dict: Current metrics
    """
    session_manager = get_session_manager()
    session = session_manager.get_session(session_id)

    if not session:
        error = create_error_response(
            TEST_NOT_FOUND,
            f"Test session {session_id} not found",
            {"session_id": session_id},
        )
        raise HTTPException(status_code=404, detail=error.model_dump())

    results = session.results
    test_method = session.config.get("test_method", "continuous")

    # SOW-036: Handle event-chunked response format
    if test_method == "event-chunked":
        segments = results.get("segments", [])

        # SOW-051: Include live metrics when testing
        live_metrics = session.get_live_metrics()
        current_segment = results.get("current_segment")

        # Merge live metrics into response if we're testing and have live data
        if current_segment and live_metrics:
            # Build enhanced response with live data
            live_channels = [
                {
                    "port": m.get("port", ""),
                    "throughputMbps": m.get("throughputMbps", 0),
                    "jitterMs": m.get("jitterMs"),
                    "lossPercent": m.get("lossPercent"),
                    "status": "testing",
                }
                for m in live_metrics
            ]

            return {
                "sessionId": session.session_id,
                "status": session.status,
                "testMethod": "event-chunked",
                "elapsedSeconds": round(session.elapsed_seconds, 2),
                "totalSeconds": session.config.get("duration_seconds", 120),
                "currentSegment": current_segment,
                "segments": segments,
                "liveMetrics": live_channels,  # SOW-051: Real-time data
                "live": True,  # Flag indicating live data is present
            }

        response = {
            "sessionId": session.session_id,
            "status": session.status,
            "testMethod": "event-chunked",
            "elapsedSeconds": round(session.elapsed_seconds, 2),
            "totalSeconds": session.config.get("duration_seconds", 120),
            "currentSegment": current_segment,
            "segments": segments,
        }
        # Include error if present (for debugging)
        if results.get("error"):
            response["error"] = results.get("error")
        return response

    # Continuous method - existing format
    # Build channels array for frontend compatibility (CH 1, CH 2, etc.)
    ports_data = results.get("ports", [])
    channels = [
        {
            "channel": port_to_channel(p.get("port", "")),
            "throughputMbps": p.get("throughputMbps", 0),
            "status": "active" if p.get("status") == "healthy" else "idle",
        }
        for p in ports_data
    ]

    return {
        "sessionId": session.session_id,
        "status": session.status,
        "elapsedSeconds": round(session.elapsed_seconds, 2),
        "totalSeconds": session.config.get("duration_seconds", 120),
        "testMethod": "continuous",
        "channels": channels,  # Frontend compatibility (CH 1, CH 2 format)
        "aggregate": results.get("aggregate", {
            "throughputMbps": 0,
            "theoreticalMaxMbps": 0,
            "efficiencyPercent": 0,
        }),
        "ports": ports_data,  # Keep for backwards compatibility
        "metrics": results.get("metrics", {}),
    }


@router.post("/load-test/{session_id}/stop")
@limiter.limit("10/minute")
async def stop_load_test(
    request: Request,
    session_id: str,
):
    """Stop load test.

    Args:
        request: HTTP request (for rate limiting)
        session_id: Test session ID

    Returns:
        dict: Final results
    """
    session_manager = get_session_manager()
    agent_client = get_agent_client()
    iperf3_runner = get_iperf3_runner()

    session = session_manager.get_session(session_id)

    if not session:
        error = create_error_response(
            TEST_NOT_FOUND,
            f"Test session {session_id} not found",
            {"session_id": session_id},
        )
        raise HTTPException(status_code=404, detail=error.model_dump())

    # SOW-038 D4: Handle already stopped/completed sessions (idempotent)
    if session.status in ("stopped", "completed", "failed"):
        return {
            "session_id": session_id,
            "status": session.status,
            "results": session.results,
        }

    # Stop all iperf3 processes
    iperf3_runner.stop_all()

    try:
        await agent_client.stop_all_iperf3_servers()
    except AgentClientError:
        pass

    # SOW-040: Stop all video receivers on Agent
    try:
        await agent_client.stop_all_video_receivers()
    except AgentClientError:
        pass

    # SOW-040: Stop all video streams on Kiosk
    video_stream_service = get_video_stream_service()
    video_stream_service.stop_all_streams()

    # SOW-044: Stop all RS485 responders on Agent
    try:
        await agent_client.stop_all_rs485_responders()
    except AgentClientError:
        pass

    # SOW-044: Stop all RS485 command sessions on Kiosk
    rs485_command_service = get_rs485_command_service()
    rs485_command_service.stop_all_sessions()

    # SOW-045: Stop all Lidar validators on Agent
    try:
        await agent_client.stop_all_lidar_validators()
    except AgentClientError:
        pass

    # SOW-045: Stop all Lidar simulator sessions on Kiosk
    lidar_simulator_service = get_lidar_simulator_service()
    lidar_simulator_service.stop_all_sessions()

    # SOW-093: Await async session method
    results = await session_manager.stop_session()

    return {
        "session_id": session_id,
        "status": "stopped",
        "results": results.get("results", {}) if results else {},
    }
