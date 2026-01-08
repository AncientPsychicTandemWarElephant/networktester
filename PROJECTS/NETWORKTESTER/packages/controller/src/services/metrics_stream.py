"""WebSocket-based metrics streaming for real-time test data.

Provides real-time metrics broadcasting during active tests with
automatic reconnection and message buffering.
"""

import asyncio
import logging
from typing import Dict, Set, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Type alias for WebSocket (compatible with FastAPI/Starlette)
WebSocket = Any


class MetricsStreamManager:
    """Manages WebSocket connections for real-time metrics streaming.

    Features:
    - Multiple concurrent connections per test session
    - Message buffering for reconnection recovery
    - Backpressure handling for slow clients
    - Automatic cleanup of dead connections
    """

    def __init__(self, buffer_size: int = 100):
        """Initialize metrics stream manager.

        Args:
            buffer_size: Maximum buffered messages per session (default: 100)
        """
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.message_buffer: Dict[str, list] = {}
        self.buffer_size = buffer_size
        self._stats = {
            "total_connections": 0,
            "total_messages": 0,
            "dropped_messages": 0,
        }

    async def connect(self, websocket: WebSocket, session_id: str):
        """Accept new WebSocket connection.

        Sends any buffered messages to reconnecting clients.

        Args:
            websocket: WebSocket connection
            session_id: Test session ID
        """
        await websocket.accept()

        if session_id not in self.active_connections:
            self.active_connections[session_id] = set()
            self.message_buffer[session_id] = []

        self.active_connections[session_id].add(websocket)
        self._stats["total_connections"] += 1

        logger.info(f"WebSocket connected for session {session_id}")

        # Send buffered messages on reconnect
        for msg in self.message_buffer[session_id]:
            try:
                await websocket.send_json(msg)
            except Exception:
                break

    def disconnect(self, websocket: WebSocket, session_id: str):
        """Handle WebSocket disconnection.

        Args:
            websocket: WebSocket connection
            session_id: Test session ID
        """
        if session_id in self.active_connections:
            self.active_connections[session_id].discard(websocket)
            logger.debug(f"WebSocket disconnected from session {session_id}")

    async def broadcast(self, session_id: str, message: Dict[str, Any]):
        """Broadcast message to all connected clients for a session.

        Messages are buffered for recovery and sent with timeout to
        handle slow clients (backpressure).

        Args:
            session_id: Test session ID
            message: Message dictionary to broadcast
        """
        # Add timestamp if not present
        if "timestamp" not in message:
            message["timestamp"] = datetime.utcnow().isoformat()

        # Buffer message
        if session_id in self.message_buffer:
            self.message_buffer[session_id].append(message)
            # Trim buffer if too large (keep most recent)
            if len(self.message_buffer[session_id]) > self.buffer_size:
                self.message_buffer[session_id] = self.message_buffer[session_id][-self.buffer_size:]

        self._stats["total_messages"] += 1

        # Send to connected clients
        if session_id not in self.active_connections:
            return

        dead_connections = set()
        for websocket in self.active_connections[session_id]:
            try:
                # Backpressure: drop message if client too slow (1 second timeout)
                await asyncio.wait_for(
                    websocket.send_json(message),
                    timeout=1.0
                )
            except asyncio.TimeoutError:
                logger.warning(f"Slow client in session {session_id}, dropping message")
                self._stats["dropped_messages"] += 1
            except Exception:
                dead_connections.add(websocket)

        # Clean up dead connections
        if dead_connections:
            self.active_connections[session_id] -= dead_connections
            logger.debug(f"Cleaned up {len(dead_connections)} dead connections")

    async def send_to_one(self, websocket: WebSocket, message: Dict[str, Any]):
        """Send message to a specific client.

        Args:
            websocket: Target WebSocket connection
            message: Message dictionary to send
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Failed to send message: {e}")

    def clear_session(self, session_id: str):
        """Clear session data when test completes.

        Args:
            session_id: Test session ID to clear
        """
        self.active_connections.pop(session_id, None)
        self.message_buffer.pop(session_id, None)
        logger.info(f"Cleared session {session_id}")

    def get_connection_count(self, session_id: Optional[str] = None) -> int:
        """Get number of active connections.

        Args:
            session_id: Optional session to count, or all sessions if None

        Returns:
            int: Number of active WebSocket connections
        """
        if session_id:
            return len(self.active_connections.get(session_id, set()))
        return sum(len(conns) for conns in self.active_connections.values())

    def get_stats(self) -> Dict[str, Any]:
        """Get streaming statistics.

        Returns:
            dict: Statistics including connection and message counts
        """
        return {
            **self._stats,
            "active_sessions": len(self.active_connections),
            "active_connections": self.get_connection_count(),
            "buffered_messages": sum(len(buf) for buf in self.message_buffer.values()),
        }


# Singleton instance for use with FastAPI
metrics_manager = MetricsStreamManager()


def get_metrics_manager() -> MetricsStreamManager:
    """Get the global metrics stream manager instance.

    Returns:
        MetricsStreamManager: Global manager instance
    """
    return metrics_manager
