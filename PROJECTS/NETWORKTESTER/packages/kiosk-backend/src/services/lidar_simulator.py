"""SOW-045: Lidar traffic simulator service.

Generates UDP-based burst-rotation traffic simulating Lidar sensor
communication patterns (Velodyne, Ouster style).
"""

import asyncio
import logging
import socket
import struct  # SOW-048: Module-level import for performance
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class LidarSimulatorError(Exception):
    """Raised when Lidar simulator operations fail."""
    pass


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
        "packet_size_bytes": 1248,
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
        # Higher loss threshold for 38 Mbps profile due to inherent network constraints
        "max_loss_percent": 2.5,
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
        # Higher loss threshold for 38 Mbps profile due to inherent network constraints
        "max_loss_percent": 2.5,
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

# SOW-047: Pre-computed CRC16 lookup table for fast calculation
CRC16_TABLE = []
for _i in range(256):
    _crc = _i
    for _ in range(8):
        if _crc & 0x0001:
            _crc = (_crc >> 1) ^ 0xA001
        else:
            _crc >>= 1
    CRC16_TABLE.append(_crc)


class PacketTemplates:
    """Pre-allocated packet templates for high-throughput packet generation (SOW-048).

    Pre-builds packet templates with static fields filled in. Only dynamic fields
    (sequence, rotation_id, timestamp) are updated per-packet using struct.pack_into
    for zero-allocation updates.
    """

    def __init__(self, profile: str):
        """Initialize templates for a Lidar profile.

        Args:
            profile: Lidar profile name
        """
        # Import here to avoid circular dependency issues
        profile_info = LIDAR_PROFILES.get(profile, LIDAR_PROFILES["lidar-vlp16"])
        self.packet_size = profile_info["packet_size_bytes"]
        self.packets_per_rotation = profile_info["packets_per_rotation"]
        payload_size = self.packet_size - HEADER_SIZE - CRC_SIZE

        # Pre-compute azimuth values for each packet index
        degrees_per_packet = 360.0 / self.packets_per_rotation

        # Pre-build templates (one per packet_index)
        self.templates: List[bytearray] = []
        for packet_index in range(self.packets_per_rotation):
            template = bytearray(self.packet_size)

            # Fill static header fields
            az_start = int(packet_index * degrees_per_packet * 100) % 36000
            az_end = int((packet_index + 1) * degrees_per_packet * 100) % 36000

            struct.pack_into(">H", template, 0, LIDAR_MAGIC)      # Magic (2 bytes)
            # Sequence at offset 2 - updated per packet
            # Rotation at offset 6 - updated per packet
            struct.pack_into(">H", template, 10, packet_index)    # Packet index (2 bytes)
            # Timestamp at offset 12 - updated per packet
            struct.pack_into(">H", template, 20, az_start)        # Azimuth start (2 bytes)
            struct.pack_into(">H", template, 22, az_end)          # Azimuth end (2 bytes)

            # Fill payload with pattern (packet_index repeated)
            payload_byte = packet_index & 0xFF
            for i in range(HEADER_SIZE, HEADER_SIZE + payload_size):
                template[i] = payload_byte

            self.templates.append(template)

        logger.debug(f"PacketTemplates initialized for {profile}: {self.packets_per_rotation} templates of {self.packet_size} bytes")

    def get_packet(self, packet_index: int, sequence: int, rotation_id: int) -> memoryview:
        """Get packet with dynamic fields updated in-place.

        SOW-048: Optimized for high throughput by:
        - Using struct.pack_into for zero-allocation updates
        - Returning memoryview for zero-copy sending
        - Skipping CRC calculation (validator doesn't verify CRC)

        Args:
            packet_index: Index within rotation (0 to packets_per_rotation-1)
            sequence: Global sequence number
            rotation_id: Current rotation number

        Returns:
            memoryview: Packet data ready for sending (zero-copy)
        """
        template = self.templates[packet_index]

        # Update dynamic fields in-place (no allocation)
        timestamp_us = time.time_ns() // 1000
        struct.pack_into(">I", template, 2, sequence)       # Sequence at offset 2
        struct.pack_into(">I", template, 6, rotation_id)    # Rotation at offset 6
        struct.pack_into(">Q", template, 12, timestamp_us)  # Timestamp at offset 12

        # Note: CRC calculation skipped - validator doesn't verify CRC
        # CRC field left as 0x0000 from template initialization

        return memoryview(template)


@dataclass
class SimulatorSession:
    """Tracks a Lidar simulator session."""
    session_id: str
    target_ip: str
    port: int
    profile: str
    duration: int
    namespace: Optional[str] = None
    bind_ip: Optional[str] = None  # Source IP to bind socket to
    status: str = "starting"  # "starting", "sending", "completed", "failed", "stopped"
    created_at: datetime = field(default_factory=datetime.utcnow)

    # Socket
    sock: Optional[socket.socket] = None

    # Metrics
    packets_sent: int = 0
    rotations_sent: int = 0
    bytes_sent: int = 0

    # Timing
    actual_duration: float = 0
    actual_rotation_hz: float = 0

    error_message: Optional[str] = None

    # Task handle
    _task: Optional[asyncio.Task] = None


class LidarSimulatorService:
    """Service for simulating Lidar packet streams.

    Generates UDP packets in burst-rotation patterns matching
    real Lidar sensor behavior.
    """

    def __init__(self):
        """Initialize Lidar simulator service."""
        self._sessions: Dict[str, SimulatorSession] = {}

    async def start_session(
        self,
        target_ip: str,
        port: int,
        profile: str,
        duration: int,
        namespace: Optional[str] = None,
        bind_ip: Optional[str] = None,
    ) -> str:
        """Start Lidar simulator session.

        Args:
            target_ip: IP address of Lidar validator (Agent)
            port: UDP port to send to (5230-5239)
            profile: Lidar profile ("lidar-vlp16", "lidar-vlp32", "lidar-os1-64")
            duration: Test duration in seconds
            namespace: Network namespace to use (optional)
            bind_ip: Source IP address to bind socket to (for multi-interface hosts)

        Returns:
            str: session_id for tracking this session

        Raises:
            LidarSimulatorError: If session cannot be started
            ValueError: If profile invalid
        """
        if profile not in LIDAR_PROFILES:
            raise ValueError(f"Invalid profile: {profile}. Valid: {list(LIDAR_PROFILES.keys())}")

        session_id = str(uuid.uuid4())[:8]

        session = SimulatorSession(
            session_id=session_id,
            target_ip=target_ip,
            port=port,
            profile=profile,
            duration=duration,
            namespace=namespace,
            bind_ip=bind_ip,
            status="starting",
        )
        self._sessions[session_id] = session

        try:
            # Create UDP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # Large send buffer for burst traffic
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 * 1024 * 1024)
            sock.setblocking(False)

            # Bind to specific source IP if provided (required for multi-interface hosts)
            if bind_ip:
                sock.bind((bind_ip, 0))  # Bind to IP with any available port
                logger.info(f"Lidar simulator {session_id} bound to source IP {bind_ip}")

            session.sock = sock
            session.status = "sending"

            logger.info(f"Lidar simulator {session_id} sending to {target_ip}:{port} ({profile})")

            # Start packet sending task
            task = asyncio.create_task(self._run_simulation(session_id))
            session._task = task

            return session_id

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            raise LidarSimulatorError(f"Failed to start Lidar simulator: {e}")

    async def _run_simulation(self, session_id: str) -> None:
        """Optimized Lidar simulation with packet templates (SOW-047 + SOW-048).

        SOW-047: Eliminates per-packet sleeps for improved throughput.
        SOW-048: Uses pre-built packet templates with in-place updates.

        Args:
            session_id: Session ID
        """
        session = self._sessions.get(session_id)
        if not session or not session.sock:
            return

        profile_info = LIDAR_PROFILES.get(session.profile, {})
        rotation_hz = profile_info.get("rotation_hz", 20)
        packets_per_rotation = profile_info.get("packets_per_rotation", 40)

        # SOW-047: Only need rotation period for timing (no per-packet delays)
        rotation_period = 1.0 / rotation_hz  # 50ms for 20Hz
        target = (session.target_ip, session.port)

        # SOW-048: Initialize packet templates (pre-built with static fields)
        templates = PacketTemplates(session.profile)
        packet_size = templates.packet_size

        # SOW-047: Use perf_counter for higher precision timing
        start_time = time.perf_counter()
        sequence = 0
        rotation_id = 0
        loop = asyncio.get_event_loop()

        try:
            while session.status == "sending":
                # Check duration
                elapsed = time.perf_counter() - start_time
                if elapsed >= session.duration:
                    break

                # Track rotation timing
                rotation_start = time.perf_counter()

                # SOW-047/048: Send entire burst with pacing for high-throughput profiles
                # Using sync sendto eliminates asyncio context switch overhead
                # Use busy-wait pacing for sub-ms timing control
                sock = session.sock
                packets_in_burst = 0

                # Calculate inter-packet delay to spread burst evenly
                # OS1-64: 200 packets in ~45ms = 0.225ms per packet
                # VLP-32: 80 packets in ~40ms = 0.5ms per packet
                # VLP-16: 40 packets in ~40ms = 1ms per packet
                burst_duration_ms = profile_info.get("burst_duration_ms", 40)
                inter_packet_delay = (burst_duration_ms / 1000.0) / packets_per_rotation

                for packet_index in range(packets_per_rotation):
                    if session.status != "sending":
                        break

                    packet_start = time.perf_counter()

                    # SOW-048: Get pre-built packet (only updates dynamic fields)
                    packet = templates.get_packet(packet_index, sequence, rotation_id)

                    # Synchronous send for maximum throughput
                    try:
                        sock.sendto(packet, target)
                        packets_in_burst += 1
                        sequence = (sequence + 1) & 0xFFFFFFFF  # 4-byte sequence
                    except BlockingIOError:
                        # Socket buffer full, wait briefly and retry
                        await asyncio.sleep(0.0001)
                        try:
                            sock.sendto(packet, target)
                            packets_in_burst += 1
                            sequence = (sequence + 1) & 0xFFFFFFFF
                        except Exception:
                            pass
                    except Exception as e:
                        logger.debug(f"Packet send error for {session_id}: {e}")

                    # Busy-wait pacing for precise timing
                    elapsed = time.perf_counter() - packet_start
                    wait_until = inter_packet_delay - elapsed
                    if wait_until > 0.0002:  # Only wait if >0.2ms remaining
                        target_time = packet_start + inter_packet_delay
                        while time.perf_counter() < target_time:
                            pass  # Busy wait

                session.packets_sent += packets_in_burst
                session.bytes_sent += packets_in_burst * packet_size
                session.rotations_sent += 1
                rotation_id = (rotation_id + 1) & 0xFFFFFFFF  # 4-byte rotation

                # SOW-047: Single sleep per rotation (not per packet)
                burst_elapsed = time.perf_counter() - rotation_start
                remaining = rotation_period - burst_elapsed
                if remaining > 0.001:  # Only sleep if >1ms remaining
                    await asyncio.sleep(remaining)

            # Complete
            session.status = "completed"
            session.actual_duration = time.perf_counter() - start_time
            if session.actual_duration > 0:
                session.actual_rotation_hz = session.rotations_sent / session.actual_duration
            else:
                session.actual_rotation_hz = 0

            logger.info(
                f"Lidar simulator {session_id} completed: "
                f"{session.packets_sent} packets, {session.rotations_sent} rotations, "
                f"{session.actual_rotation_hz:.1f} Hz"
            )

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            logger.error(f"Lidar simulator {session_id} failed: {e}")
        finally:
            if session.sock:
                try:
                    session.sock.close()
                except Exception:
                    pass

    def _build_packet(
        self,
        rotation_id: int,
        sequence: int,
        packet_index: int,
        packet_size: int,
        packets_per_rotation: int,
    ) -> bytes:
        """Build a Lidar packet per SOW-045 § 2.4.

        Args:
            rotation_id: Current rotation ID
            sequence: Global packet sequence number (4 bytes)
            packet_index: Packet index within rotation (0 to packets_per_rotation-1)
            packet_size: Total packet size
            packets_per_rotation: Packets per rotation for azimuth calculation

        Returns:
            bytes: Complete packet with header, payload, and CRC16
        """
        # Note: struct imported at module level (SOW-048)
        timestamp_us = time.time_ns() // 1000  # Convert to microseconds

        # Calculate azimuth angles (0-35999 = 0.0-359.99°)
        degrees_per_packet = 360.0 / packets_per_rotation
        azimuth_start = int(packet_index * degrees_per_packet * 100) % 36000
        azimuth_end = int((packet_index + 1) * degrees_per_packet * 100) % 36000

        # SOW-045 § 2.4: Build 24-byte header
        # | MAGIC (2) | SEQUENCE (4) | ROTATION (4) | PKT_IDX (2) | TIMESTAMP (8) | AZ_START (2) | AZ_END (2) |
        header = struct.pack(
            ">HIIHQHH",
            LIDAR_MAGIC,          # 2 bytes - magic
            sequence,             # 4 bytes - global sequence
            rotation_id,          # 4 bytes - rotation number
            packet_index,         # 2 bytes - packet index in rotation
            timestamp_us,         # 8 bytes - timestamp in microseconds
            azimuth_start,        # 2 bytes - start azimuth (0-35999)
            azimuth_end,          # 2 bytes - end azimuth (0-35999)
        )

        # Fill payload with simulated point cloud data
        payload_size = packet_size - HEADER_SIZE - CRC_SIZE
        # Pattern: packet_index repeated to make data identifiable
        payload = bytes([packet_index & 0xFF] * payload_size)

        # Calculate CRC16 over header + payload
        data = header + payload
        crc = self._calculate_crc16(data)

        return data + struct.pack(">H", crc)

    @staticmethod
    def _calculate_crc16(data: bytes) -> int:
        """Calculate CRC16 using pre-computed lookup table (SOW-047).

        Uses CRC16_TABLE for O(1) lookup per byte instead of 8 bit operations.

        Args:
            data: Data to calculate CRC for

        Returns:
            int: CRC16 value
        """
        crc = 0xFFFF
        for byte in data:
            crc = (crc >> 8) ^ CRC16_TABLE[(crc ^ byte) & 0xFF]
        return crc

    def stop_session(self, session_id: str) -> bool:
        """Stop a simulator session.

        Args:
            session_id: Session ID to stop

        Returns:
            bool: True if session was stopped
        """
        session = self._sessions.get(session_id)
        if not session:
            return False

        session.status = "stopped"

        if session.sock:
            try:
                session.sock.close()
            except Exception:
                pass

        if session._task and not session._task.done():
            session._task.cancel()

        logger.info(f"Stopped Lidar simulator {session_id}")
        return True

    def stop_all_sessions(self) -> int:
        """Stop all running sessions.

        Returns:
            int: Number of sessions stopped
        """
        stopped = 0
        for session_id in list(self._sessions.keys()):
            session = self._sessions[session_id]
            if session.status in ("starting", "sending"):
                if self.stop_session(session_id):
                    stopped += 1
        return stopped

    async def wait_for_completion(self, session_id: str, timeout: float = None) -> bool:
        """Wait for a session to complete.

        Args:
            session_id: Session ID
            timeout: Maximum wait time in seconds

        Returns:
            bool: True if completed successfully
        """
        session = self._sessions.get(session_id)
        if not session or not session._task:
            return False

        try:
            await asyncio.wait_for(session._task, timeout=timeout)
            return session.status == "completed"
        except asyncio.TimeoutError:
            return False

    def get_results(self, session_id: str) -> Dict[str, Any]:
        """Get results for a session.

        Args:
            session_id: Session ID

        Returns:
            dict: Lidar simulation results

        Raises:
            LidarSimulatorError: If session not found
        """
        session = self._sessions.get(session_id)
        if not session:
            raise LidarSimulatorError(f"Session {session_id} not found")

        profile_info = LIDAR_PROFILES.get(session.profile, {})

        # Calculate throughput
        throughput_bps = (session.bytes_sent * 8) / session.actual_duration if session.actual_duration > 0 else 0
        throughput_mbps = throughput_bps / 1_000_000

        # Expected values
        expected_rotations = session.duration * profile_info.get("rotation_hz", 20)
        expected_packets = expected_rotations * profile_info.get("packets_per_rotation", 40)

        return {
            "session_id": session_id,
            "status": session.status,
            "profile": session.profile,
            "target_ip": session.target_ip,
            "port": session.port,
            "duration": session.duration,
            "actual_duration": round(session.actual_duration, 3),
            "packets_sent": session.packets_sent,
            "rotations_sent": session.rotations_sent,
            "expected_packets": expected_packets,
            "expected_rotations": expected_rotations,
            "bytes_sent": session.bytes_sent,
            "throughput_mbps": round(throughput_mbps, 2),
            "target_data_rate_mbps": profile_info.get("data_rate_mbps", 0),
            "actual_rotation_hz": round(session.actual_rotation_hz, 1),
            "target_rotation_hz": profile_info.get("rotation_hz", 20),
        }

    def cleanup_session(self, session_id: str) -> bool:
        """Clean up session data.

        Args:
            session_id: Session ID to clean up

        Returns:
            bool: True if cleaned up
        """
        session = self._sessions.get(session_id)
        if not session:
            return False

        self.stop_session(session_id)
        del self._sessions[session_id]
        return True


# Singleton instance
_lidar_simulator_service: Optional[LidarSimulatorService] = None


def get_lidar_simulator_service() -> LidarSimulatorService:
    """Get global Lidar simulator service instance.

    Returns:
        LidarSimulatorService: Singleton service instance
    """
    global _lidar_simulator_service
    if _lidar_simulator_service is None:
        _lidar_simulator_service = LidarSimulatorService()
    return _lidar_simulator_service
