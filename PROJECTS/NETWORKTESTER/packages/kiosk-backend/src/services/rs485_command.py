"""SOW-044: RS485 serial traffic command generator service.

Generates TCP-based command/response traffic simulating Modbus-style
RS485 serial communication for latency testing.
"""

import asyncio
import logging
import socket
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from statistics import mean, stdev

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


class RS485CommandError(Exception):
    """Raised when RS485 command operations fail."""
    pass


# RS485 profile configurations matching SOW-044 Section 2.2
RS485_PROFILES = {
    "rs485-slow": {
        "baud_rate": 9600,
        "command_rate_hz": 10,
        "target_rtt_ms": 50,
        "max_jitter_percent": 20,
        "command_size_bytes": 32,
        "response_size_bytes": 32,
        "byte_time_us": 1042,  # 10 bits / 9600 baud * 1e6
    },
    "rs485-standard": {
        "baud_rate": 115200,
        "command_rate_hz": 50,
        "target_rtt_ms": 25,
        "max_jitter_percent": 15,
        "command_size_bytes": 48,
        "response_size_bytes": 48,
        "byte_time_us": 87,
    },
    "rs485-fast": {
        "baud_rate": 921600,
        "command_rate_hz": 100,
        "target_rtt_ms": 10,
        "max_jitter_percent": 10,
        "command_size_bytes": 64,
        "response_size_bytes": 64,
        "byte_time_us": 11,
    },
}

# Command/Response packet format
COMMAND_HEADER = 0xAA
RESPONSE_HEADER = 0x55
MIN_PACKET_SIZE = 6  # Header + Seq(2) + Len + CRC(2)


def calculate_crc16(data: bytes) -> int:
    """Calculate CRC-16/MODBUS for packet validation.

    Args:
        data: Bytes to calculate CRC over

    Returns:
        16-bit CRC value
    """
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc


@dataclass
class CommandSession:
    """Tracks an RS485 command session."""
    session_id: str
    target_ip: str
    port: int
    profile: str
    duration: int
    namespace: Optional[str] = None
    status: str = "starting"  # "starting", "sending", "completed", "failed", "stopped"
    created_at: datetime = field(default_factory=datetime.utcnow)

    # Socket
    sock: Optional[socket.socket] = None

    # Metrics
    commands_sent: int = 0
    responses_received: int = 0
    crc_errors: int = 0
    timeout_errors: int = 0
    sequence_errors: int = 0

    # RTT tracking (sender-side measurements - the authoritative RTT)
    rtt_times_us: List[int] = field(default_factory=list)

    # Bytes transferred
    bytes_sent: int = 0
    bytes_received: int = 0

    error_message: Optional[str] = None

    # Task handle
    _task: Optional[asyncio.Task] = None


class RS485CommandService:
    """Service for sending RS485 command packets.

    Connects to the RS485 responder and sends command packets,
    measuring round-trip time for each command/response pair.
    """

    def __init__(self):
        """Initialize RS485 command service."""
        self._sessions: Dict[str, CommandSession] = {}

    async def start_session(
        self,
        target_ip: str,
        port: int,
        profile: str,
        duration: int,
        namespace: Optional[str] = None,
    ) -> str:
        """Start RS485 command session.

        Args:
            target_ip: IP address of RS485 responder (Agent)
            port: TCP port to connect to (5220-5229)
            profile: RS485 profile ("rs485-slow", "rs485-standard", "rs485-fast")
            duration: Test duration in seconds
            namespace: Network namespace to use (optional)

        Returns:
            str: session_id for tracking this session

        Raises:
            RS485CommandError: If session cannot be started
            ValueError: If profile invalid
        """
        if profile not in RS485_PROFILES:
            raise ValueError(f"Invalid profile: {profile}. Valid: {list(RS485_PROFILES.keys())}")

        session_id = str(uuid.uuid4())[:8]

        session = CommandSession(
            session_id=session_id,
            target_ip=target_ip,
            port=port,
            profile=profile,
            duration=duration,
            namespace=namespace,
            status="starting",
        )
        self._sessions[session_id] = session

        try:
            # Create TCP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.settimeout(5.0)  # Connection timeout

            # Connect to responder
            logger.info(f"RS485 command session {session_id} connecting to {target_ip}:{port}")
            sock.connect((target_ip, port))
            sock.setblocking(False)

            session.sock = sock
            session.status = "sending"

            logger.info(f"RS485 command session {session_id} connected to {target_ip}:{port} ({profile})")

            # Start command sending task
            task = asyncio.create_task(self._run_commands(session_id))
            session._task = task

            return session_id

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            raise RS485CommandError(f"Failed to start RS485 command session: {e}")

    async def _run_commands(self, session_id: str) -> None:
        """Background task to send commands and receive responses.

        Args:
            session_id: Session ID
        """
        session = self._sessions.get(session_id)
        if not session or not session.sock:
            return

        profile_info = RS485_PROFILES.get(session.profile, {})
        command_rate_hz = profile_info.get("command_rate_hz", 50)
        command_size_bytes = profile_info.get("command_size_bytes", 48)
        target_rtt_ms = profile_info.get("target_rtt_ms", 25)
        # Calculate payload size from command size (minus header overhead)
        # Header: 0xAA(1) + SEQ(2) + LEN(1) + CRC(2) = 6 bytes overhead
        payload_size = max(1, command_size_bytes - 6)

        command_interval = 1.0 / command_rate_hz
        sequence = 0
        start_time = time.time()
        loop = asyncio.get_event_loop()

        try:
            while session.status == "sending":
                # Check duration
                elapsed = time.time() - start_time
                if elapsed >= session.duration:
                    break

                # Build command packet
                # | 0xAA | SEQ_H | SEQ_L | LEN | PAYLOAD... | CRC_H | CRC_L |
                payload = bytes([i & 0xFF for i in range(payload_size)])
                packet_body = bytes([
                    COMMAND_HEADER,
                    (sequence >> 8) & 0xFF,
                    sequence & 0xFF,
                    payload_size,
                ]) + payload

                packet_crc = calculate_crc16(packet_body)
                packet = packet_body + bytes([
                    (packet_crc >> 8) & 0xFF,
                    packet_crc & 0xFF,
                ])

                # Send command and measure RTT
                send_time_ns = time.time_ns()

                try:
                    await loop.sock_sendall(session.sock, packet)
                    session.commands_sent += 1
                    session.bytes_sent += len(packet)

                    # Wait for response with timeout
                    response = await asyncio.wait_for(
                        loop.sock_recv(session.sock, 256),
                        timeout=target_rtt_ms * 10 / 1000  # 10x target RTT timeout
                    )

                    receive_time_ns = time.time_ns()

                    if response:
                        session.bytes_received += len(response)

                        # Validate response
                        if self._validate_response(session, response, sequence):
                            session.responses_received += 1

                            # Calculate RTT
                            rtt_us = (receive_time_ns - send_time_ns) // 1000
                            session.rtt_times_us.append(rtt_us)

                except asyncio.TimeoutError:
                    session.timeout_errors += 1
                except Exception as e:
                    logger.debug(f"Command error for {session_id}: {e}")
                    session.timeout_errors += 1

                sequence = (sequence + 1) & 0xFFFF

                # Rate limiting - maintain command rate
                next_send_time = start_time + (session.commands_sent * command_interval)
                sleep_time = next_send_time - time.time()
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)

            # Complete
            session.status = "completed"
            logger.info(
                f"RS485 command session {session_id} completed: "
                f"{session.commands_sent} sent, {session.responses_received} received"
            )

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            logger.error(f"RS485 command session {session_id} failed: {e}")
        finally:
            if session.sock:
                try:
                    session.sock.close()
                except Exception:
                    pass

    def _validate_response(
        self,
        session: CommandSession,
        response: bytes,
        expected_sequence: int
    ) -> bool:
        """Validate a response packet.

        Args:
            session: Command session
            response: Raw response packet
            expected_sequence: Expected sequence number

        Returns:
            bool: True if response is valid
        """
        if len(response) < MIN_PACKET_SIZE:
            return False

        # Check header
        if response[0] != RESPONSE_HEADER:
            return False

        # Extract sequence
        sequence = (response[1] << 8) | response[2]
        if sequence != expected_sequence:
            session.sequence_errors += 1

        # Validate CRC
        received_crc = (response[-2] << 8) | response[-1]
        calculated_crc = calculate_crc16(response[:-2])

        if calculated_crc != received_crc:
            session.crc_errors += 1
            return False

        return True

    def stop_session(self, session_id: str) -> bool:
        """Stop a command session.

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

        logger.info(f"Stopped RS485 command session {session_id}")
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
            dict: RS485 command results with RTT metrics

        Raises:
            RS485CommandError: If session not found
        """
        session = self._sessions.get(session_id)
        if not session:
            raise RS485CommandError(f"Session {session_id} not found")

        profile_info = RS485_PROFILES.get(session.profile, {})
        target_rtt_ms = profile_info.get("target_rtt_ms", 25)
        command_rate_hz = profile_info.get("command_rate_hz", 50)

        # Calculate success rate
        success_rate = (
            (session.responses_received / session.commands_sent * 100)
            if session.commands_sent > 0 else 0
        )

        # Calculate actual command rate
        elapsed = (datetime.utcnow() - session.created_at).total_seconds()
        actual_rate = session.commands_sent / elapsed if elapsed > 0 else 0

        # Calculate throughput (very low for RS485)
        throughput_bps = (session.bytes_sent + session.bytes_received) * 8 / elapsed if elapsed > 0 else 0
        throughput_mbps = throughput_bps / 1_000_000

        result = {
            "session_id": session_id,
            "status": session.status,
            "profile": session.profile,
            "target_ip": session.target_ip,
            "port": session.port,
            "duration": session.duration,
            "commands_sent": session.commands_sent,
            "responses_received": session.responses_received,
            "success_rate_percent": round(success_rate, 2),
            "crc_errors": session.crc_errors,
            "timeout_errors": session.timeout_errors,
            "sequence_errors": session.sequence_errors,
            "bytes_sent": session.bytes_sent,
            "bytes_received": session.bytes_received,
            "throughput_mbps": round(throughput_mbps, 4),
            "target_rtt_ms": target_rtt_ms,
            "target_command_rate_hz": command_rate_hz,
            "actual_command_rate_hz": round(actual_rate, 1),
        }

        # Calculate RTT statistics
        rtt_times = session.rtt_times_us
        if rtt_times:
            sorted_times = sorted(rtt_times)
            result["rtt_stats"] = {
                "count": len(rtt_times),
                "min_us": sorted_times[0],
                "max_us": sorted_times[-1],
                "avg_us": int(mean(rtt_times)),
                "min_ms": round(sorted_times[0] / 1000, 3),
                "max_ms": round(sorted_times[-1] / 1000, 3),
                "avg_ms": round(mean(rtt_times) / 1000, 3),
                "p50_us": sorted_times[len(sorted_times) // 2],
                "p50_ms": round(sorted_times[len(sorted_times) // 2] / 1000, 3),
                "p95_us": sorted_times[int(len(sorted_times) * 0.95)] if len(sorted_times) >= 20 else sorted_times[-1],
                "p99_us": sorted_times[int(len(sorted_times) * 0.99)] if len(sorted_times) >= 100 else sorted_times[-1],
            }

            # Calculate jitter (stdev of RTT)
            if len(rtt_times) >= 2:
                jitter_us = stdev(rtt_times)
                result["rtt_stats"]["jitter_us"] = int(jitter_us)
                result["rtt_stats"]["jitter_ms"] = round(jitter_us / 1000, 3)

            # P95 in ms for threshold comparison
            p95_ms = result["rtt_stats"]["p95_us"] / 1000
            result["rtt_stats"]["p95_ms"] = round(p95_ms, 3)
            result["rtt_stats"]["p99_ms"] = round(result["rtt_stats"]["p99_us"] / 1000, 3)

            # SOW-084: Convert to ms and downsample for sparkline
            rtt_values_ms = [round(t / 1000, 2) for t in rtt_times]
            rtt_values_downsampled = downsample(rtt_values_ms)

            median_idx = len(sorted_times) // 2
            p95_idx = int(len(sorted_times) * 0.95) if len(sorted_times) >= 20 else -1

            result["plotData"] = {
                "type": "rs485",
                "metrics": {
                    "commandCount": session.commands_sent,
                    "successCount": session.responses_received,
                    "failCount": session.commands_sent - session.responses_received,
                    "rttValues": rtt_values_downsampled,
                    "medianRttMs": round(sorted_times[median_idx] / 1000, 2),
                    "p95RttMs": round(sorted_times[p95_idx] / 1000, 2) if p95_idx >= 0 else round(sorted_times[-1] / 1000, 2),
                    "maxRttMs": round(sorted_times[-1] / 1000, 2),
                    "avgRttMs": round(mean(rtt_times) / 1000, 2),
                }
            }
        else:
            result["plotData"] = {"type": "rs485", "metrics": None}

        return result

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
_rs485_command_service: Optional[RS485CommandService] = None


def get_rs485_command_service() -> RS485CommandService:
    """Get global RS485 command service instance.

    Returns:
        RS485CommandService: Singleton service instance
    """
    global _rs485_command_service
    if _rs485_command_service is None:
        _rs485_command_service = RS485CommandService()
    return _rs485_command_service
