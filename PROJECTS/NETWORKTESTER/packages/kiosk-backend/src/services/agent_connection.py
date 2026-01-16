"""Agent connection management with automatic reconnection."""

import asyncio
import logging
from datetime import datetime
from enum import Enum
from typing import Optional, Callable, Any

import aiohttp

# SOW-094: Import centralized config
from ..config.loader import get_agent_url

logger = logging.getLogger(__name__)


class ConnectionState(str, Enum):
    """Agent connection states."""

    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    RECONNECTING = "reconnecting"
    OFFLINE = "offline"


# Configuration
RECONNECTION_CONFIG = {
    "health_check_interval_ms": 5000,
    "health_check_timeout_ms": 3000,
    "disconnect_threshold": 3,
    "reconnect_attempts": 10,
    "reconnect_backoff_base_ms": 1000,
    "reconnect_backoff_max_ms": 30000,
    "reconnect_backoff_multiplier": 2.0,
}


class AgentConnectionManager:
    """Manages connection to Agent with automatic reconnection."""

    def __init__(self, agent_url: str = None):
        """Initialize connection manager.

        SOW-094: Uses centralized config for default URL.

        Args:
            agent_url: URL of the Agent API (default from config)
        """
        if agent_url is None:
            agent_url = get_agent_url()
        self.agent_url = agent_url
        self.state: ConnectionState = ConnectionState.CONNECTING
        self.consecutive_failures = 0
        self.reconnect_attempts = 0
        self.last_seen: Optional[datetime] = None
        self.last_error: Optional[str] = None

        # Callbacks
        self.on_disconnect: Optional[Callable[[], Any]] = None
        self.on_reconnect: Optional[Callable[[], Any]] = None
        self.on_state_change: Optional[Callable[[ConnectionState], Any]] = None

        # Monitoring task
        self._monitor_task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()

    @property
    def is_connected(self) -> bool:
        """Check if connected to Agent."""
        return self.state == ConnectionState.CONNECTED

    def start_monitoring(self) -> None:
        """Start background connection monitoring."""
        if self._monitor_task is None or self._monitor_task.done():
            self._stop_event.clear()
            self._monitor_task = asyncio.create_task(self._monitoring_loop())
            logger.info("Started Agent connection monitoring")

    def stop_monitoring(self) -> None:
        """Stop background connection monitoring."""
        self._stop_event.set()
        if self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()
        logger.info("Stopped Agent connection monitoring")

    async def _monitoring_loop(self) -> None:
        """Main monitoring loop."""
        while not self._stop_event.is_set():
            try:
                healthy = await self._health_check()
                if healthy:
                    await self._handle_healthy()
                else:
                    await self._handle_unhealthy("Health check returned non-200")
            except asyncio.CancelledError:
                break
            except Exception as e:
                await self._handle_unhealthy(str(e))

            # Wait for next check
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=RECONNECTION_CONFIG["health_check_interval_ms"] / 1000,
                )
                break  # Stop event was set
            except asyncio.TimeoutError:
                continue  # Normal timeout, continue monitoring

    async def _health_check(self) -> bool:
        """Perform health check against Agent.

        Returns:
            bool: True if healthy
        """
        try:
            timeout = aiohttp.ClientTimeout(
                total=RECONNECTION_CONFIG["health_check_timeout_ms"] / 1000
            )
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"{self.agent_url}/api/v1/health") as resp:
                    return resp.status == 200
        except Exception:
            return False

    async def _handle_healthy(self) -> None:
        """Handle successful health check."""
        was_disconnected = self.state in (
            ConnectionState.DISCONNECTED,
            ConnectionState.RECONNECTING,
            ConnectionState.OFFLINE,
        )

        old_state = self.state
        self.state = ConnectionState.CONNECTED
        self.consecutive_failures = 0
        self.reconnect_attempts = 0
        self.last_seen = datetime.utcnow()
        self.last_error = None

        if old_state != self.state and self.on_state_change:
            await self._call_async_or_sync(self.on_state_change, self.state)

        if was_disconnected and self.on_reconnect:
            logger.info("Agent connection restored")
            await self._call_async_or_sync(self.on_reconnect)

    async def _handle_unhealthy(self, reason: str) -> None:
        """Handle failed health check.

        Args:
            reason: Failure reason
        """
        self.consecutive_failures += 1
        self.last_error = reason

        if self.consecutive_failures >= RECONNECTION_CONFIG["disconnect_threshold"]:
            if self.state == ConnectionState.CONNECTED:
                # First time going offline
                old_state = self.state
                self.state = ConnectionState.DISCONNECTED
                logger.warning(f"Agent connection lost: {reason}")

                if self.on_state_change:
                    await self._call_async_or_sync(self.on_state_change, self.state)

                if self.on_disconnect:
                    await self._call_async_or_sync(self.on_disconnect)

            # Start/continue reconnection
            await self._attempt_reconnect()

    async def _attempt_reconnect(self) -> None:
        """Attempt to reconnect with exponential backoff."""
        if self.reconnect_attempts >= RECONNECTION_CONFIG["reconnect_attempts"]:
            if self.state != ConnectionState.OFFLINE:
                self.state = ConnectionState.OFFLINE
                logger.error("Max reconnection attempts reached, Agent presumed offline")
                if self.on_state_change:
                    await self._call_async_or_sync(self.on_state_change, self.state)
            return

        old_state = self.state
        self.state = ConnectionState.RECONNECTING
        self.reconnect_attempts += 1

        if old_state != self.state and self.on_state_change:
            await self._call_async_or_sync(self.on_state_change, self.state)

        # Calculate backoff delay
        delay_ms = min(
            RECONNECTION_CONFIG["reconnect_backoff_base_ms"]
            * (RECONNECTION_CONFIG["reconnect_backoff_multiplier"] ** (self.reconnect_attempts - 1)),
            RECONNECTION_CONFIG["reconnect_backoff_max_ms"],
        )

        logger.info(
            f"Reconnection attempt {self.reconnect_attempts}/"
            f"{RECONNECTION_CONFIG['reconnect_attempts']} in {delay_ms}ms"
        )

        await asyncio.sleep(delay_ms / 1000)

    async def _call_async_or_sync(self, callback: Callable, *args) -> None:
        """Call a callback that may be async or sync.

        Args:
            callback: The callback function
            *args: Arguments to pass
        """
        try:
            result = callback(*args)
            if asyncio.iscoroutine(result):
                await result
        except Exception as e:
            logger.error(f"Callback error: {e}")

    def get_status(self) -> dict[str, Any]:
        """Get current connection status.

        Returns:
            dict: Connection status
        """
        return {
            "state": self.state.value,
            "last_seen": self.last_seen.isoformat() + "Z" if self.last_seen else None,
            "consecutive_failures": self.consecutive_failures,
            "reconnect_attempts": self.reconnect_attempts,
            "max_reconnect_attempts": RECONNECTION_CONFIG["reconnect_attempts"],
            "last_error": self.last_error,
        }


# Singleton instance
_connection_manager: Optional[AgentConnectionManager] = None


def get_connection_manager() -> AgentConnectionManager:
    """Get global connection manager instance.

    Returns:
        AgentConnectionManager: Singleton instance
    """
    global _connection_manager
    if _connection_manager is None:
        _connection_manager = AgentConnectionManager()
    return _connection_manager
