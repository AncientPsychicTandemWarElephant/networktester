"""SOW-045: Lidar traffic validation service.

Implements a UDP-based burst-rotation pattern validator for simulating
Lidar sensor traffic (Velodyne, Ouster style).
"""

import asyncio
import logging
import socket
import struct
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set
from statistics import mean

# SOW-084: Import shared downsampling utility
try:
    from shared.src.downsampling import downsample, MAX_SPARKLINE_POINTS
except ImportError:
    # Fallback if shared module not in path
    MAX_SPARKLINE_POINTS = 500
    def downsample(values, max_points=500):
        if not values or len(values) <= max_points:
            return [float(v) for v in values] if values else []
        step = len(values) / max_points
        result = []
        for i in range(max_points):
            start = int(i * step)
            end = int((i + 1) * step)
            chunk = values[start:end]
            if chunk:
                result.append(round(sum(chunk) / len(chunk), 2))
        return result

logger = logging.getLogger(__name__)


class LidarValidatorError(Exception):
    """Raised when Lidar validation operations fail."""
    pass


# Port range for Lidar testing (separate from video 5210-5219, RS485 5220-5229)
LIDAR_PORT_RANGE_START = 5230
LIDAR_PORT_RANGE_END = 5239

# Lidar profile configurations matching SOW-045 Section 2.2
LIDAR_PROFILES = {
    "lidar-vlp16": {
        "name": "Velodyne VLP-16",
        "beams": 16,
        "rotation_hz": 20,
        "packets_per_rotation": 40,
        "packet_size_bytes": 1248,  # Velodyne VLP-16 packet size
        "data_rate_mbps": 6.4,
        "rotation_period_ms": 50,
        "burst_duration_ms": 40,  # ~40ms burst
        "gap_duration_ms": 10,    # ~10ms gap
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "16-beam entry-level Lidar",
    },
    "lidar-vlp32": {
        "name": "Velodyne VLP-32",
        "beams": 32,
        "rotation_hz": 20,
        "packets_per_rotation": 80,
        "packet_size_bytes": 1248,  # Velodyne packet size
        "data_rate_mbps": 12.8,
        "rotation_period_ms": 50,
        "burst_duration_ms": 40,
        "gap_duration_ms": 10,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "32-beam mid-range Lidar",
    },
    "lidar-os1-64": {
        "name": "Ouster OS1-64",
        "beams": 64,
        "rotation_hz": 20,
        "packets_per_rotation": 200,
        "packet_size_bytes": 1456,  # Ouster OS1 packet size
        "data_rate_mbps": 38,
        "rotation_period_ms": 50,
        "burst_duration_ms": 45,
        "gap_duration_ms": 5,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "64-beam high-resolution Lidar",
    },
    "lidar-mid360": {
        "name": "Livox MID-360",
        "beams": 1,  # Non-repetitive scan pattern (not traditional beam count)
        "rotation_hz": 10,  # 10 Hz frame rate
        "packets_per_rotation": 200,  # ~200,000 pts/sec / 10 Hz / ~100 pts/pkt
        "packet_size_bytes": 1400,  # Livox UDP packet size
        "data_rate_mbps": 25,  # ~200k pts × 14 bytes + overhead
        "rotation_period_ms": 100,  # 10 Hz = 100ms per frame
        "burst_duration_ms": 90,  # Spread over most of frame
        "gap_duration_ms": 10,
        "max_loss_percent": 1.5,  # Moderate threshold for 25 Mbps
        "max_ooo_percent": 0.1,
        "description": "Livox MID-360 360° FOV solid-state Lidar",
    },
    # Legacy alias
    "lidar-os1": {
        "name": "Ouster OS1-64",
        "beams": 64,
        "rotation_hz": 20,
        "packets_per_rotation": 200,
        "packet_size_bytes": 1456,
        "data_rate_mbps": 38,
        "rotation_period_ms": 50,
        "burst_duration_ms": 45,
        "gap_duration_ms": 5,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "64-beam high-resolution Lidar",
    },
}

# SOW-045 § 2.4: Lidar packet header format (24 bytes total)
# | MAGIC (2) | SEQUENCE (4) | ROTATION (4) | PKT_IDX (2) | TIMESTAMP (8) | AZ_START (2) | AZ_END (2) |
# Followed by payload and 2-byte CRC16
LIDAR_MAGIC = 0x4C49  # "LI" for Lidar
HEADER_SIZE = 24
CRC_SIZE = 2


@dataclass
class RotationStats:
    """Statistics for a single rotation."""
    rotation_id: int
    packets_expected: int
    packets_received: int
    packets_out_of_order: int
    first_packet_time_ns: int
    last_packet_time_ns: int
    missing_indices: List[int] = field(default_factory=list)
    complete: bool = False


@dataclass
class GapEvent:
    """Represents a sequence gap event."""
    after_sequence: int
    gap_size: int
    timestamp: float


@dataclass
class ValidatorSession:
    """Tracks a Lidar validator session."""
    validator_id: str
    port: int
    profile: str
    duration: int
    status: str  # "starting", "listening", "receiving", "completed", "failed", "stopped"
    created_at: datetime = field(default_factory=datetime.utcnow)
    sock: Optional[socket.socket] = None

    # Packet tracking
    packets_received: int = 0
    packets_out_of_order: int = 0
    duplicate_count: int = 0  # SOW-045: Track duplicate packets
    sequence_errors: int = 0

    # Gap tracking (SOW-045 § 5.2)
    gap_events: List[GapEvent] = field(default_factory=list)

    # Rotation tracking
    rotations_complete: int = 0
    rotations_partial: int = 0
    current_rotation: Optional[RotationStats] = None
    rotation_history: List[RotationStats] = field(default_factory=list)

    # Timing
    inter_packet_times_us: List[int] = field(default_factory=list)
    last_packet_time_ns: int = 0

    # For packet sequence validation within rotation
    expected_packet_indices: Set[int] = field(default_factory=set)
    received_packet_indices: Set[int] = field(default_factory=set)
    last_rotation_id: int = -1
    last_sequence: int = -1

    error_message: Optional[str] = None

    # Task handle for cleanup
    _task: Optional[asyncio.Task] = None

    # SOW-056: Per-second metrics tracking
    per_second_buckets: Dict[int, Dict[str, int]] = field(default_factory=dict)
    # Key: elapsed second (0, 1, 2, ...)
    # Value: {"packets": N, "bytes": N}
    first_packet_time: Optional[float] = None  # Reference timestamp for bucketing

    # SOW-084: Scan completion timestamps for sparkline
    scan_completion_times: List[float] = field(default_factory=list)


class LidarValidator:
    """Service for validating Lidar packet streams.

    Listens for UDP packets and validates:
    - Packet sequence within rotations
    - Rotation completeness
    - Out-of-order detection
    - Inter-packet timing
    """

    def __init__(self):
        """Initialize Lidar validator service."""
        self._sessions: Dict[str, ValidatorSession] = {}

    def _is_port_available(self, port: int) -> bool:
        """Check if a port is available for listening.

        Args:
            port: Port number to check

        Returns:
            bool: True if port is available
        """
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(('0.0.0.0', port))
            sock.close()
            return True
        except socket.error:
            return False

    async def prepare_validator(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> str:
        """Prepare Lidar validator socket and session (SOW-059).

        This method sets up the socket and session but does NOT start
        the packet receiving task. Use run_receive_packets() to start
        receiving packets after the HTTP response is sent.

        Args:
            port: UDP port to listen on (5230-5239)
            duration: Expected duration in seconds
            profile: Lidar profile ("lidar-vlp16", "lidar-vlp32", "lidar-os1-64")

        Returns:
            str: validator_id for tracking this session

        Raises:
            LidarValidatorError: If validator cannot be prepared
            ValueError: If port out of range or profile invalid
        """
        # Validate inputs
        if port < LIDAR_PORT_RANGE_START or port > LIDAR_PORT_RANGE_END:
            raise ValueError(
                f"Port must be between {LIDAR_PORT_RANGE_START} and {LIDAR_PORT_RANGE_END}"
            )

        if profile not in LIDAR_PROFILES:
            raise ValueError(f"Invalid profile: {profile}. Valid: {list(LIDAR_PROFILES.keys())}")

        # Check port availability
        if not self._is_port_available(port):
            raise LidarValidatorError(f"Port {port} is already in use")

        # Create session
        validator_id = str(uuid.uuid4())[:8]

        session = ValidatorSession(
            validator_id=validator_id,
            port=port,
            profile=profile,
            duration=duration,
            status="starting",
        )
        self._sessions[validator_id] = session

        try:
            # Create UDP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            # Large receive buffer for burst traffic
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
            sock.setblocking(False)
            sock.bind(('0.0.0.0', port))

            session.sock = sock
            session.status = "listening"

            logger.info(f"Lidar validator {validator_id} prepared on port {port} ({profile})")

            return validator_id

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            raise LidarValidatorError(f"Failed to prepare Lidar validator: {e}")

    def run_receive_packets(self, validator_id: str, timeout: int) -> None:
        """Run packet receiving task (SOW-059 - for FastAPI BackgroundTasks).

        This is a synchronous wrapper that runs the async _receive_packets
        coroutine. Designed to be called by FastAPI BackgroundTasks.

        Args:
            validator_id: Session ID to receive packets for
            timeout: Maximum time to wait in seconds
        """
        logger.info(f"Lidar validator {validator_id} starting packet reception (background task)")

        # Run the async receive function in a new event loop
        # BackgroundTasks runs in a thread pool, so we need our own loop
        try:
            asyncio.run(self._receive_packets(validator_id, timeout))
        except Exception as e:
            logger.error(f"Lidar validator {validator_id}: run_receive_packets failed: {type(e).__name__}: {e}")

    async def start_validator(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> str:
        """Start Lidar validator on specified port (legacy method).

        Note: SOW-059 recommends using prepare_validator() + run_receive_packets()
        with FastAPI BackgroundTasks for proper HTTP response timing.

        Args:
            port: UDP port to listen on (5230-5239)
            duration: Expected duration in seconds
            profile: Lidar profile ("lidar-vlp16", "lidar-vlp32", "lidar-os1-64")

        Returns:
            str: validator_id for tracking this session

        Raises:
            LidarValidatorError: If validator cannot be started
            ValueError: If port out of range or profile invalid
        """
        # Use prepare_validator for setup
        validator_id = await self.prepare_validator(port, duration, profile)
        session = self._sessions[validator_id]

        # Start background task
        task = asyncio.create_task(
            self._receive_packets(validator_id, duration + 10),
            name=f"lidar-validator-{validator_id}"
        )
        session._task = task

        logger.info(f"Lidar validator {validator_id} task started")

        return validator_id

    async def _receive_packets(self, validator_id: str, timeout: int) -> None:
        """Background task to receive and validate packets.

        Args:
            validator_id: Session ID
            timeout: Maximum time to wait in seconds
        """
        session = self._sessions.get(validator_id)
        if not session or not session.sock:
            logger.error(f"Lidar validator {validator_id}: session or socket is None")
            return

        profile_info = LIDAR_PROFILES.get(session.profile, {})
        packets_per_rotation = profile_info.get("packets_per_rotation", 40)
        packet_size = profile_info.get("packet_size_bytes", 1248)

        # Debug: check socket state
        sock = session.sock
        logger.info(f"Lidar validator {validator_id}: socket fd={sock.fileno()}, blocking={sock.getblocking()}")

        start_time = time.time()
        loop = asyncio.get_event_loop()
        logger.info(f"Lidar validator {validator_id}: using event loop {loop}")

        try:
            while time.time() - start_time < timeout:
                # Check if stopped
                if session.status == "stopped":
                    break

                try:
                    # Receive packet with timeout
                    # Use run_in_executor for uvloop compatibility (uvloop doesn't implement sock_recvfrom)
                    def blocking_recv():
                        import select
                        # Use select for timeout
                        ready, _, _ = select.select([sock], [], [], 1.0)
                        if ready:
                            return sock.recvfrom(packet_size + 64)
                        return None

                    result = await loop.run_in_executor(None, blocking_recv)

                    if result is None:
                        # Timeout
                        continue

                    data, addr = result

                    # Debug: log first few packets
                    if session.packets_received < 3:
                        logger.info(f"Lidar validator {validator_id}: received {len(data)} bytes from {addr}")

                    if session.status == "listening":
                        session.status = "receiving"

                    receive_time_ns = time.time_ns()

                    # Process packet
                    self._process_packet(session, data, receive_time_ns, packets_per_rotation)

                except Exception as e:
                    logger.warning(f"Packet receive error for {validator_id}: {type(e).__name__}: {e}")
                    continue

            # Finalize current rotation if any
            if session.current_rotation:
                self._finalize_rotation(session)

            # Mark as completed
            if session.status != "stopped":
                session.status = "completed"
                logger.info(
                    f"Lidar validator {validator_id} completed: "
                    f"{session.packets_received} packets, "
                    f"{session.rotations_complete} complete rotations"
                )

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            logger.error(f"Lidar validator {validator_id} failed: {e}")

    def _process_packet(
        self,
        session: ValidatorSession,
        data: bytes,
        receive_time_ns: int,
        packets_per_rotation: int
    ) -> None:
        """Process a received Lidar packet per SOW-045 § 2.4.

        Args:
            session: Validator session
            data: Raw packet data
            receive_time_ns: Receive timestamp in nanoseconds
            packets_per_rotation: Expected packets per rotation
        """
        session.packets_received += 1

        # SOW-056: Per-second time bucketing
        current_time = time.time()
        if session.first_packet_time is None:
            session.first_packet_time = current_time

        elapsed = current_time - session.first_packet_time
        bucket_second = int(elapsed)

        # Initialize bucket if needed
        if bucket_second not in session.per_second_buckets:
            session.per_second_buckets[bucket_second] = {"packets": 0, "bytes": 0}

        # Accumulate packet count and bytes
        session.per_second_buckets[bucket_second]["packets"] += 1
        session.per_second_buckets[bucket_second]["bytes"] += len(data)

        # Track inter-packet timing
        if session.last_packet_time_ns > 0:
            inter_packet_us = (receive_time_ns - session.last_packet_time_ns) // 1000
            if inter_packet_us < 100000:  # Only track reasonable gaps (< 100ms)
                session.inter_packet_times_us.append(inter_packet_us)
        session.last_packet_time_ns = receive_time_ns

        # Parse header (24 bytes)
        if len(data) < HEADER_SIZE:
            return

        # SOW-045 § 2.4: | MAGIC (2) | SEQUENCE (4) | ROTATION (4) | PKT_IDX (2) | TIMESTAMP (8) | AZ_START (2) | AZ_END (2) |
        magic, sequence, rotation_id, packet_index, timestamp_us, az_start, az_end = struct.unpack(
            ">HIIHQHH", data[:HEADER_SIZE]
        )

        if magic != LIDAR_MAGIC:
            return

        # Check sequence order and detect gaps/duplicates
        if session.last_sequence >= 0:
            if sequence == session.last_sequence:
                # Duplicate packet
                session.duplicate_count += 1
            elif sequence < session.last_sequence:
                # Out-of-order (sequence went backwards)
                session.packets_out_of_order += 1
            elif sequence > session.last_sequence + 1:
                # Gap detected - packets missing between last_sequence and sequence
                gap_size = sequence - session.last_sequence - 1
                session.gap_events.append(GapEvent(
                    after_sequence=session.last_sequence,
                    gap_size=gap_size,
                    timestamp=time.time(),
                ))
                session.sequence_errors += gap_size

        session.last_sequence = max(session.last_sequence, sequence)

        # Check for new rotation
        if rotation_id != session.last_rotation_id:
            # Finalize previous rotation
            if session.current_rotation:
                self._finalize_rotation(session)

            # Start new rotation
            session.current_rotation = RotationStats(
                rotation_id=rotation_id,
                packets_expected=packets_per_rotation,
                packets_received=0,
                packets_out_of_order=0,
                first_packet_time_ns=receive_time_ns,
                last_packet_time_ns=receive_time_ns,
            )
            session.expected_packet_indices = set(range(packets_per_rotation))
            session.received_packet_indices = set()
            session.last_rotation_id = rotation_id

        # Update current rotation
        if session.current_rotation:
            session.current_rotation.packets_received += 1
            session.current_rotation.last_packet_time_ns = receive_time_ns

            # Track received packet index
            if packet_index in session.expected_packet_indices:
                if packet_index in session.received_packet_indices:
                    # Duplicate within rotation
                    session.current_rotation.packets_out_of_order += 1
                else:
                    session.received_packet_indices.add(packet_index)
            else:
                # Out-of-range packet index
                session.current_rotation.packets_out_of_order += 1

    def _finalize_rotation(self, session: ValidatorSession) -> None:
        """Finalize a rotation and record statistics.

        Args:
            session: Validator session
        """
        if not session.current_rotation:
            return

        rotation = session.current_rotation

        # SOW-084: Record scan completion time for sparkline
        session.scan_completion_times.append(time.time())

        # Determine missing packets
        missing = session.expected_packet_indices - session.received_packet_indices
        rotation.missing_indices = sorted(list(missing))

        # Check if complete
        rotation.complete = len(missing) == 0

        if rotation.complete:
            session.rotations_complete += 1
        else:
            session.rotations_partial += 1

        # Add to history (keep last 100 rotations)
        session.rotation_history.append(rotation)
        if len(session.rotation_history) > 100:
            session.rotation_history.pop(0)

        session.current_rotation = None

    def stop_validator(self, validator_id: str) -> bool:
        """Stop a Lidar validator.

        Args:
            validator_id: Session ID to stop

        Returns:
            bool: True if validator was stopped
        """
        session = self._sessions.get(validator_id)
        if not session:
            return False

        session.status = "stopped"

        # Close socket
        if session.sock:
            try:
                session.sock.close()
            except Exception:
                pass

        # Cancel task
        if session._task and not session._task.done():
            session._task.cancel()

        logger.info(f"Stopped Lidar validator {validator_id}")
        return True

    def stop_all_validators(self) -> int:
        """Stop all running validators.

        Returns:
            int: Number of validators stopped
        """
        stopped = 0
        for validator_id in list(self._sessions.keys()):
            session = self._sessions[validator_id]
            if session.status in ("listening", "receiving", "starting"):
                if self.stop_validator(validator_id):
                    stopped += 1
        return stopped

    def stop_validator_by_port(self, port: int) -> bool:
        """Stop validator by port number (SOW-046: Pre-cleanup support).

        Args:
            port: Port number to stop validator on

        Returns:
            bool: True if a validator was found and stopped
        """
        for validator_id, session in list(self._sessions.items()):
            if session.port == port and session.status in ("listening", "receiving", "starting"):
                self.stop_validator(validator_id)
                logger.info(f"Stopped Lidar validator on port {port} (pre-cleanup)")
                return True
        return False

    def get_validator_status(self, validator_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a validator.

        Args:
            validator_id: Session ID

        Returns:
            dict: Status information or None if not found
        """
        session = self._sessions.get(validator_id)
        if not session:
            return None

        return {
            "validator_id": session.validator_id,
            "port": session.port,
            "profile": session.profile,
            "status": session.status,
            "created_at": session.created_at.isoformat(),
            "packets_received": session.packets_received,
            "rotations_complete": session.rotations_complete,
        }

    def get_results(self, validator_id: str, packets_sent: int) -> Dict[str, Any]:
        """Get validation results for a validator.

        Args:
            validator_id: Session ID
            packets_sent: Number of packets the sender reports sending

        Returns:
            dict: Lidar validation metrics per SOW-045 § 6.1

        Raises:
            LidarValidatorError: If session not found
        """
        session = self._sessions.get(validator_id)
        if not session:
            raise LidarValidatorError(f"Validator {validator_id} not found")

        profile_info = LIDAR_PROFILES.get(session.profile, {})
        packets_per_rotation = profile_info.get("packets_per_rotation", 40)

        # Calculate metrics
        packets_lost = max(0, packets_sent - session.packets_received)
        loss_percent = (packets_lost / packets_sent * 100) if packets_sent > 0 else 0
        ooo_percent = (session.packets_out_of_order / session.packets_received * 100) if session.packets_received > 0 else 0

        total_rotations = session.rotations_complete + session.rotations_partial
        scan_loss_percent = (session.rotations_partial / total_rotations * 100) if total_rotations > 0 else 0

        # Calculate expected rotations
        rotation_hz = profile_info.get("rotation_hz", 20)
        expected_rotations = session.duration * rotation_hz

        # Gap event statistics (SOW-045 § 5.2)
        gap_events_count = len(session.gap_events)
        largest_gap = max((g.gap_size for g in session.gap_events), default=0)

        result = {
            "validator_id": validator_id,
            "status": session.status,
            "profile": session.profile,
            "port": session.port,
            "packets_sent": packets_sent,
            "packets_received": session.packets_received,
            "packets_lost": packets_lost,
            "loss_percent": round(loss_percent, 3),
            "packets_out_of_order": session.packets_out_of_order,
            "out_of_order_percent": round(ooo_percent, 3),
            "duplicate_count": session.duplicate_count,  # SOW-045 § 6.1
            "sequence_errors": session.sequence_errors,
            "rotations_complete": session.rotations_complete,
            "rotations_partial": session.rotations_partial,
            "rotations_expected": expected_rotations,
            "scan_loss_percent": round(scan_loss_percent, 2),
            "packets_per_rotation": packets_per_rotation,
            # SOW-045 § 6.1: Gap event tracking
            "gap_events": gap_events_count,
            "largest_gap": largest_gap,
        }

        # Inter-packet timing stats
        if session.inter_packet_times_us:
            times = session.inter_packet_times_us
            sorted_times = sorted(times)
            result["timing_stats"] = {
                "count": len(times),
                "min_us": sorted_times[0],
                "max_us": sorted_times[-1],
                "avg_us": int(mean(times)),
                "p50_us": sorted_times[len(sorted_times) // 2],
                "p95_us": sorted_times[int(len(sorted_times) * 0.95)] if len(sorted_times) >= 20 else sorted_times[-1],
            }

        # Recent rotation info
        if session.rotation_history:
            recent = session.rotation_history[-10:]
            result["recent_rotations"] = [
                {
                    "rotation_id": r.rotation_id,
                    "packets_received": r.packets_received,
                    "packets_expected": r.packets_expected,
                    "complete": r.complete,
                    "missing_count": len(r.missing_indices),
                }
                for r in recent
            ]

        # SOW-056: Build per_second_metrics array for RX overlay
        per_second_metrics = []

        # Calculate expected packets per second for this profile
        expected_packets_per_second = rotation_hz * packets_per_rotation

        # Determine the actual duration based on buckets or session duration
        max_bucket = max(session.per_second_buckets.keys()) if session.per_second_buckets else 0
        actual_duration = max(session.duration, max_bucket + 1)

        for second in range(actual_duration):
            bucket = session.per_second_buckets.get(second, {"packets": 0, "bytes": 0})

            packets_received_sec = bucket["packets"]
            bytes_received_sec = bucket["bytes"]
            throughput_mbps = (bytes_received_sec * 8) / 1_000_000  # bits to Mbps

            # Calculate loss for this second
            loss_percent_sec = 0
            if expected_packets_per_second > 0:
                loss_percent_sec = max(0, (expected_packets_per_second - packets_received_sec) / expected_packets_per_second * 100)

            per_second_metrics.append({
                "elapsed_seconds": second,
                "packets_received": packets_received_sec,
                "packets_expected": expected_packets_per_second,
                "bytes_received": bytes_received_sec,
                "throughput_mbps": round(throughput_mbps, 2),
                "loss_percent": round(loss_percent_sec, 2),
            })

        result["per_second_metrics"] = per_second_metrics

        # SOW-084: Compute scan timings for sparkline
        scan_timings = []
        times = session.scan_completion_times
        if len(times) >= 2:
            for i in range(1, len(times)):
                delta_ms = (times[i] - times[i-1]) * 1000
                scan_timings.append(round(delta_ms, 2))

        scan_timings_downsampled = downsample(scan_timings)

        expected_interval_ms = profile_info.get("rotation_period_ms", 50)
        avg_interval_ms = round(mean(scan_timings), 2) if scan_timings else expected_interval_ms

        result["plotData"] = {
            "type": "lidar",
            "metrics": {
                "scanCount": session.rotations_complete + session.rotations_partial,
                "expectedScans": expected_rotations,
                "scanTimings": scan_timings_downsampled,
                "avgIntervalMs": avg_interval_ms,
                "packetsReceived": session.packets_received,
                "packetsExpected": packets_sent,
                "packetsLost": packets_lost,
                "lossPercent": round(loss_percent, 2),
            }
        }

        return result

    def cleanup_session(self, validator_id: str) -> bool:
        """Clean up session data.

        Args:
            validator_id: Session ID to clean up

        Returns:
            bool: True if cleaned up
        """
        session = self._sessions.get(validator_id)
        if not session:
            return False

        self.stop_validator(validator_id)
        del self._sessions[validator_id]
        return True

    def get_all_validators(self) -> Dict[str, Any]:
        """Get status of all validators.

        Returns:
            dict: All validator status information
        """
        validators = []
        for validator_id, session in self._sessions.items():
            validators.append({
                "validator_id": session.validator_id,
                "port": session.port,
                "profile": session.profile,
                "status": session.status,
                "packets_received": session.packets_received,
            })

        available_ports = [
            port for port in range(LIDAR_PORT_RANGE_START, LIDAR_PORT_RANGE_END + 1)
            if all(s.port != port or s.status in ("completed", "failed", "stopped")
                   for s in self._sessions.values())
        ]

        return {
            "validators": validators,
            "available_ports": available_ports,
        }


# Singleton instance
_lidar_validator: Optional[LidarValidator] = None


def get_lidar_validator() -> LidarValidator:
    """Get global Lidar validator service instance.

    Returns:
        LidarValidator: Singleton service instance
    """
    global _lidar_validator
    if _lidar_validator is None:
        _lidar_validator = LidarValidator()
    return _lidar_validator
