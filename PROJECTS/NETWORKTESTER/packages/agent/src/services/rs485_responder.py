"""SOW-044: RS485 serial traffic responder service.

Implements a TCP-based command/response pattern simulating Modbus-style
RS485 serial communication for latency testing.
"""

import asyncio
import logging
import socket
import struct
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from statistics import mean, stdev

logger = logging.getLogger(__name__)


class RS485ResponderError(Exception):
    """Raised when RS485 responder operations fail."""
    pass


# Port range for RS485 testing (separate from video 5210-5219, iperf3 5201-5209)
RS485_PORT_RANGE_START = 5220
RS485_PORT_RANGE_END = 5229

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
        "byte_time_us": 87,  # 10 bits / 115200 baud * 1e6
    },
    "rs485-fast": {
        "baud_rate": 921600,
        "command_rate_hz": 100,
        "target_rtt_ms": 10,
        "max_jitter_percent": 10,
        "command_size_bytes": 64,
        "response_size_bytes": 64,
        "byte_time_us": 11,  # 10 bits / 921600 baud * 1e6
    },
}

# Command packet format (SOW-044 Section 3.2)
# | 0xAA | SEQ_H | SEQ_L | LEN | PAYLOAD... | CRC_H | CRC_L |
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
class ResponderSession:
    """Tracks an RS485 responder session."""
    responder_id: str
    port: int
    profile: str
    duration: int
    status: str  # "starting", "listening", "receiving", "completed", "failed", "stopped"
    created_at: datetime = field(default_factory=datetime.utcnow)
    server_socket: Optional[socket.socket] = None
    client_socket: Optional[socket.socket] = None

    # Metrics
    commands_received: int = 0
    commands_responded: int = 0
    crc_errors: int = 0
    sequence_errors: int = 0
    timeout_errors: int = 0

    # RTT tracking (measured on responder side for validation)
    response_times_us: List[int] = field(default_factory=list)

    # Sequence tracking
    last_sequence: int = -1
    out_of_order_count: int = 0

    error_message: Optional[str] = None

    # Task handle for cleanup
    _task: Optional[asyncio.Task] = None


class RS485Responder:
    """Service for responding to RS485 command packets.

    Listens for TCP connections and responds to command packets
    with properly formatted response packets. Measures response
    latency and tracks error conditions.
    """

    def __init__(self):
        """Initialize RS485 responder service."""
        self._sessions: Dict[str, ResponderSession] = {}

    def _is_port_available(self, port: int) -> bool:
        """Check if a port is available for listening.

        Args:
            port: Port number to check

        Returns:
            bool: True if port is available
        """
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(('0.0.0.0', port))
            sock.close()
            return True
        except socket.error:
            return False

    async def start_responder(
        self,
        port: int,
        duration: int,
        profile: str,
    ) -> str:
        """Start RS485 responder on specified port.

        Args:
            port: TCP port to listen on (5220-5229)
            duration: Expected duration in seconds
            profile: RS485 profile ("rs485-slow", "rs485-standard", "rs485-fast")

        Returns:
            str: responder_id for tracking this session

        Raises:
            RS485ResponderError: If responder cannot be started
            ValueError: If port out of range or profile invalid
        """
        # Validate inputs
        if port < RS485_PORT_RANGE_START or port > RS485_PORT_RANGE_END:
            raise ValueError(
                f"Port must be between {RS485_PORT_RANGE_START} and {RS485_PORT_RANGE_END}"
            )

        if profile not in RS485_PROFILES:
            raise ValueError(f"Invalid profile: {profile}. Valid: {list(RS485_PROFILES.keys())}")

        # Check port availability
        if not self._is_port_available(port):
            raise RS485ResponderError(f"Port {port} is already in use")

        # Create session
        responder_id = str(uuid.uuid4())[:8]

        session = ResponderSession(
            responder_id=responder_id,
            port=port,
            profile=profile,
            duration=duration,
            status="starting",
        )
        self._sessions[responder_id] = session

        try:
            # Create TCP server socket
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            server_socket.setblocking(False)
            server_socket.bind(('0.0.0.0', port))
            server_socket.listen(1)

            session.server_socket = server_socket
            session.status = "listening"

            logger.info(f"RS485 responder {responder_id} listening on port {port} ({profile})")

            # Start background task to handle connections
            task = asyncio.create_task(self._handle_connections(responder_id, duration + 10))
            session._task = task

            return responder_id

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            raise RS485ResponderError(f"Failed to start RS485 responder: {e}")

    async def _handle_connections(self, responder_id: str, timeout: int) -> None:
        """Background task to handle incoming connections.

        Args:
            responder_id: Session ID to handle
            timeout: Maximum time to wait in seconds
        """
        session = self._sessions.get(responder_id)
        if not session or not session.server_socket:
            return

        start_time = time.time()
        loop = asyncio.get_event_loop()

        try:
            while time.time() - start_time < timeout:
                # Check if stopped
                if session.status == "stopped":
                    break

                try:
                    # Accept connection with timeout
                    client_socket, addr = await asyncio.wait_for(
                        loop.sock_accept(session.server_socket),
                        timeout=1.0
                    )

                    client_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    session.client_socket = client_socket
                    session.status = "receiving"

                    logger.info(f"RS485 responder {responder_id} accepted connection from {addr}")

                    # Handle commands from this connection
                    await self._handle_commands(responder_id)

                except asyncio.TimeoutError:
                    continue
                except Exception as e:
                    logger.debug(f"Connection error for {responder_id}: {e}")
                    continue

            # Timeout or completed
            if session.status != "stopped":
                session.status = "completed"
                logger.info(
                    f"RS485 responder {responder_id} completed: "
                    f"{session.commands_received} commands, {session.commands_responded} responses"
                )

        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            logger.error(f"RS485 responder {responder_id} failed: {e}")

    async def _handle_commands(self, responder_id: str) -> None:
        """Handle command packets from connected client.

        Args:
            responder_id: Session ID
        """
        session = self._sessions.get(responder_id)
        if not session or not session.client_socket:
            return

        profile_info = RS485_PROFILES.get(session.profile, {})
        loop = asyncio.get_event_loop()
        buffer = b""

        try:
            while session.status == "receiving":
                # Read data with timeout
                try:
                    data = await asyncio.wait_for(
                        loop.sock_recv(session.client_socket, 1024),
                        timeout=5.0
                    )

                    if not data:
                        # Connection closed
                        break

                    buffer += data

                    # Process complete packets from buffer
                    while len(buffer) >= MIN_PACKET_SIZE:
                        # Look for command header
                        if buffer[0] != COMMAND_HEADER:
                            # Skip invalid byte
                            buffer = buffer[1:]
                            continue

                        # Check if we have enough data
                        if len(buffer) < 4:
                            break

                        payload_len = buffer[3]
                        packet_len = MIN_PACKET_SIZE + payload_len

                        if len(buffer) < packet_len:
                            break

                        # Extract packet
                        packet = buffer[:packet_len]
                        buffer = buffer[packet_len:]

                        # Process packet
                        receive_time_ns = time.time_ns()
                        response = self._process_command(session, packet, receive_time_ns)

                        if response:
                            # Send response immediately
                            await loop.sock_sendall(session.client_socket, response)
                            session.commands_responded += 1

                except asyncio.TimeoutError:
                    session.timeout_errors += 1
                    continue

        except Exception as e:
            logger.debug(f"Command handling error for {responder_id}: {e}")
        finally:
            if session.client_socket:
                try:
                    session.client_socket.close()
                except Exception:
                    pass
                session.client_socket = None

    def _process_command(
        self,
        session: ResponderSession,
        packet: bytes,
        receive_time_ns: int
    ) -> Optional[bytes]:
        """Process a command packet and generate response.

        Args:
            session: Responder session
            packet: Raw command packet
            receive_time_ns: Receive timestamp in nanoseconds

        Returns:
            Response packet bytes or None if invalid
        """
        session.commands_received += 1

        # Parse packet
        # | 0xAA | SEQ_H | SEQ_L | LEN | PAYLOAD... | CRC_H | CRC_L |
        header = packet[0]
        sequence = (packet[1] << 8) | packet[2]
        payload_len = packet[3]
        payload = packet[4:4+payload_len]
        received_crc = (packet[-2] << 8) | packet[-1]

        # Validate CRC
        calculated_crc = calculate_crc16(packet[:-2])
        if calculated_crc != received_crc:
            session.crc_errors += 1
            logger.debug(f"CRC error: expected {calculated_crc:04X}, got {received_crc:04X}")
            return None

        # Check sequence
        if session.last_sequence >= 0:
            expected_seq = (session.last_sequence + 1) & 0xFFFF
            if sequence != expected_seq:
                session.sequence_errors += 1
                if sequence < expected_seq and sequence != 0:
                    session.out_of_order_count += 1

        session.last_sequence = sequence

        # Build response
        # | 0x55 | SEQ_H | SEQ_L | LEN | PAYLOAD... | CRC_H | CRC_L |
        response_payload = payload  # Echo payload
        response_body = bytes([
            RESPONSE_HEADER,
            (sequence >> 8) & 0xFF,
            sequence & 0xFF,
            len(response_payload),
        ]) + response_payload

        response_crc = calculate_crc16(response_body)
        response = response_body + bytes([
            (response_crc >> 8) & 0xFF,
            response_crc & 0xFF,
        ])

        # Calculate response time (processing delay)
        send_time_ns = time.time_ns()
        response_time_us = (send_time_ns - receive_time_ns) // 1000
        session.response_times_us.append(response_time_us)

        return response

    def stop_responder(self, responder_id: str) -> bool:
        """Stop an RS485 responder.

        Args:
            responder_id: Session ID to stop

        Returns:
            bool: True if responder was stopped
        """
        session = self._sessions.get(responder_id)
        if not session:
            return False

        session.status = "stopped"

        # Close sockets
        if session.client_socket:
            try:
                session.client_socket.close()
            except Exception:
                pass

        if session.server_socket:
            try:
                session.server_socket.close()
            except Exception:
                pass

        # Cancel task
        if session._task and not session._task.done():
            session._task.cancel()

        logger.info(f"Stopped RS485 responder {responder_id}")
        return True

    def stop_all_responders(self) -> int:
        """Stop all running responders.

        Returns:
            int: Number of responders stopped
        """
        stopped = 0
        for responder_id in list(self._sessions.keys()):
            session = self._sessions[responder_id]
            if session.status in ("listening", "receiving", "starting"):
                if self.stop_responder(responder_id):
                    stopped += 1
        return stopped

    def stop_responder_by_port(self, port: int) -> bool:
        """Stop responder by port number (SOW-046: Pre-cleanup support).

        Args:
            port: Port number to stop responder on

        Returns:
            bool: True if a responder was found and stopped
        """
        for responder_id, session in list(self._sessions.items()):
            if session.port == port and session.status in ("listening", "receiving", "starting"):
                self.stop_responder(responder_id)
                logger.info(f"Stopped RS485 responder on port {port} (pre-cleanup)")
                return True
        return False

    def get_responder_status(self, responder_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a responder.

        Args:
            responder_id: Session ID

        Returns:
            dict: Status information or None if not found
        """
        session = self._sessions.get(responder_id)
        if not session:
            return None

        return {
            "responder_id": session.responder_id,
            "port": session.port,
            "profile": session.profile,
            "status": session.status,
            "created_at": session.created_at.isoformat(),
            "commands_received": session.commands_received,
            "commands_responded": session.commands_responded,
        }

    def get_results(self, responder_id: str, commands_sent: int) -> Dict[str, Any]:
        """Get validation results for a responder.

        Args:
            responder_id: Session ID
            commands_sent: Number of commands the sender reports sending

        Returns:
            dict: RS485 validation metrics

        Raises:
            RS485ResponderError: If session not found
        """
        session = self._sessions.get(responder_id)
        if not session:
            raise RS485ResponderError(f"Responder {responder_id} not found")

        profile_info = RS485_PROFILES.get(session.profile, {})
        target_rtt_ms = profile_info.get("target_rtt_ms", 25)

        # Calculate success rate
        success_rate = (
            (session.commands_responded / commands_sent * 100)
            if commands_sent > 0 else 0
        )

        # Calculate lost commands
        commands_lost = commands_sent - session.commands_responded
        loss_percent = (commands_lost / commands_sent * 100) if commands_sent > 0 else 0

        # Response time stats (responder-side processing time)
        response_times = session.response_times_us

        result = {
            "responder_id": responder_id,
            "status": session.status,
            "profile": session.profile,
            "port": session.port,
            "commands_sent": commands_sent,
            "commands_received": session.commands_received,
            "commands_responded": session.commands_responded,
            "commands_lost": commands_lost,
            "loss_percent": round(loss_percent, 2),
            "success_rate_percent": round(success_rate, 2),
            "crc_errors": session.crc_errors,
            "sequence_errors": session.sequence_errors,
            "out_of_order_count": session.out_of_order_count,
            "timeout_errors": session.timeout_errors,
            "target_rtt_ms": target_rtt_ms,
            # Response processing times (agent-side only)
            "processing_stats": {
                "count": len(response_times),
            },
        }

        if response_times:
            sorted_times = sorted(response_times)
            result["processing_stats"].update({
                "min_us": sorted_times[0],
                "max_us": sorted_times[-1],
                "avg_us": int(mean(response_times)),
                "p50_us": sorted_times[len(sorted_times) // 2],
                "p95_us": sorted_times[int(len(sorted_times) * 0.95)] if len(sorted_times) >= 20 else sorted_times[-1],
                "p99_us": sorted_times[int(len(sorted_times) * 0.99)] if len(sorted_times) >= 100 else sorted_times[-1],
            })
            if len(response_times) >= 2:
                result["processing_stats"]["stdev_us"] = int(stdev(response_times))

        return result

    def cleanup_session(self, responder_id: str) -> bool:
        """Clean up session data.

        Args:
            responder_id: Session ID to clean up

        Returns:
            bool: True if cleaned up
        """
        session = self._sessions.get(responder_id)
        if not session:
            return False

        self.stop_responder(responder_id)
        del self._sessions[responder_id]
        return True

    def get_all_responders(self) -> Dict[str, Any]:
        """Get status of all responders.

        Returns:
            dict: All responder status information
        """
        responders = []
        for responder_id, session in self._sessions.items():
            responders.append({
                "responder_id": session.responder_id,
                "port": session.port,
                "profile": session.profile,
                "status": session.status,
                "commands_received": session.commands_received,
            })

        available_ports = [
            port for port in range(RS485_PORT_RANGE_START, RS485_PORT_RANGE_END + 1)
            if all(s.port != port or s.status in ("completed", "failed", "stopped")
                   for s in self._sessions.values())
        ]

        return {
            "responders": responders,
            "available_ports": available_ports,
        }


# Singleton instance
_rs485_responder: Optional[RS485Responder] = None


def get_rs485_responder() -> RS485Responder:
    """Get global RS485 responder service instance.

    Returns:
        RS485Responder: Singleton service instance
    """
    global _rs485_responder
    if _rs485_responder is None:
        _rs485_responder = RS485Responder()
    return _rs485_responder
