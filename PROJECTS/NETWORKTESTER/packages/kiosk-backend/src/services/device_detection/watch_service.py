"""Watch mode service for continuous device monitoring."""

import asyncio
import logging
import secrets
import time
from datetime import datetime
from typing import Optional

from .scanner import get_device_scanner
from .models import (
    DeviceStatus,
    DeviceScanResult,
    WatchResult,
    StatusChange,
)

logger = logging.getLogger(__name__)


class WatchSession:
    """A watch session for monitoring a device."""

    def __init__(
        self,
        watch_id: str,
        device_ip: str,
        poll_interval_ms: int,
        include_ports: bool = True,
    ):
        """Initialize watch session.

        Args:
            watch_id: Watch session identifier
            device_ip: IP address to watch
            poll_interval_ms: Polling interval in milliseconds
            include_ports: Whether to check ports
        """
        self.watch_id = watch_id
        self.device_ip = device_ip
        self.poll_interval_ms = poll_interval_ms
        self.include_ports = include_ports

        self._status = "watching"
        self._polls_completed = 0
        self._last_poll: Optional[datetime] = None
        self._current_device_status: Optional[DeviceScanResult] = None
        self._status_changes: list[StatusChange] = []
        self._started_at = datetime.utcnow()
        self._task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()

    @property
    def is_running(self) -> bool:
        """Check if watch is running."""
        return self._status == "watching"

    def start(self) -> None:
        """Start the watch polling loop."""
        if self._task is None or self._task.done():
            self._stop_event.clear()
            self._task = asyncio.create_task(self._poll_loop())
            logger.info(f"Started watch session {self.watch_id} for {self.device_ip}")

    def stop(self) -> None:
        """Stop the watch polling loop."""
        self._status = "stopped"
        self._stop_event.set()
        if self._task and not self._task.done():
            self._task.cancel()
        logger.info(f"Stopped watch session {self.watch_id}")

    async def _poll_loop(self) -> None:
        """Main polling loop."""
        scanner = get_device_scanner()

        while not self._stop_event.is_set():
            try:
                # Scan the device
                result = await scanner.scan(
                    device_ips=[self.device_ip],
                    include_ports=self.include_ports,
                )

                self._last_poll = datetime.utcnow()
                self._polls_completed += 1

                # Update current status
                if result.devices:
                    new_status = result.devices[0]

                    # Check for status change
                    if self._current_device_status is not None:
                        if new_status.status != self._current_device_status.status:
                            self._status_changes.append(StatusChange(
                                timestamp=self._last_poll,
                                from_status=self._current_device_status.status,
                                to_status=new_status.status,
                            ))
                            logger.info(
                                f"Watch {self.watch_id}: Status change "
                                f"{self._current_device_status.status.value} -> "
                                f"{new_status.status.value}"
                            )

                    self._current_device_status = new_status

                # Wait for next poll
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self.poll_interval_ms / 1000,
                )

            except asyncio.TimeoutError:
                # Normal timeout, continue polling
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Watch poll error: {e}")
                await asyncio.sleep(1)

    def get_result(self) -> WatchResult:
        """Get current watch result.

        Returns:
            WatchResult: Current watch status
        """
        duration = (datetime.utcnow() - self._started_at).total_seconds()

        return WatchResult(
            watch_id=self.watch_id,
            device_ip=self.device_ip,
            poll_interval_ms=self.poll_interval_ms,
            status=self._status,
            polls_completed=self._polls_completed,
            last_poll=self._last_poll,
            current_device_status=self._current_device_status,
            status_changes=self._status_changes,
            duration_seconds=duration,
        )


class WatchService:
    """Manages watch sessions for device monitoring."""

    MAX_CONCURRENT_WATCHES = 10

    def __init__(self):
        """Initialize watch service."""
        self._active_watches: dict[str, WatchSession] = {}

    def generate_watch_id(self) -> str:
        """Generate unique watch ID.

        Returns:
            str: Watch ID
        """
        return f"watch_{secrets.token_hex(4)}"

    async def start_watch(
        self,
        device_ip: str,
        poll_interval_ms: int = 2000,
        include_ports: bool = True,
    ) -> WatchResult:
        """Start a watch session for a device.

        Args:
            device_ip: IP address to watch
            poll_interval_ms: Polling interval in milliseconds
            include_ports: Whether to check ports

        Returns:
            WatchResult: Watch session info

        Raises:
            ValueError: If max watches exceeded
        """
        if len(self._active_watches) >= self.MAX_CONCURRENT_WATCHES:
            raise ValueError(f"Maximum {self.MAX_CONCURRENT_WATCHES} concurrent watches allowed")

        watch_id = self.generate_watch_id()

        session = WatchSession(
            watch_id=watch_id,
            device_ip=device_ip,
            poll_interval_ms=poll_interval_ms,
            include_ports=include_ports,
        )

        self._active_watches[watch_id] = session
        session.start()

        return session.get_result()

    def get_watch(self, watch_id: str) -> Optional[WatchResult]:
        """Get a watch session status.

        Args:
            watch_id: Watch session identifier

        Returns:
            WatchResult: Watch result or None
        """
        session = self._active_watches.get(watch_id)
        if session is None:
            return None
        return session.get_result()

    def stop_watch(self, watch_id: str) -> Optional[WatchResult]:
        """Stop a watch session.

        Args:
            watch_id: Watch session identifier

        Returns:
            WatchResult: Final watch result or None
        """
        session = self._active_watches.pop(watch_id, None)
        if session is None:
            return None

        session.stop()
        return session.get_result()

    def get_active_watches(self) -> list[WatchResult]:
        """Get all active watch sessions.

        Returns:
            list: Active watch results
        """
        return [session.get_result() for session in self._active_watches.values()]

    def stop_all(self) -> int:
        """Stop all active watches.

        Returns:
            int: Number of watches stopped
        """
        count = len(self._active_watches)
        for session in self._active_watches.values():
            session.stop()
        self._active_watches.clear()
        return count


# Singleton instance
_watch_service: Optional[WatchService] = None


def get_watch_service() -> WatchService:
    """Get global watch service instance.

    Returns:
        WatchService: Singleton instance
    """
    global _watch_service
    if _watch_service is None:
        _watch_service = WatchService()
    return _watch_service
