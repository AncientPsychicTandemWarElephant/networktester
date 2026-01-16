"""
SOW-102: iperf3 client.

Handles iperf3 server management operations.
"""

from typing import Dict, Any, List
from .base_client import BaseAgentClient


class Iperf3Client(BaseAgentClient):
    """iperf3 server management operations."""

    async def start_server(
        self,
        port: int,
        protocol: str = "tcp",
        timeout: int = 30
    ) -> Dict[str, Any]:
        """Start iperf3 server on specified port."""
        response = await self._post(
            "/iperf3/server/start",
            json={"port": port, "protocol": protocol, "timeout": timeout}
        )
        return response.json()

    async def stop_server(self, port: int) -> Dict[str, Any]:
        """Stop iperf3 server on specified port."""
        response = await self._post(f"/iperf3/server/{port}/stop")
        return response.json()

    async def get_server_status(self, port: int) -> Dict[str, Any]:
        """Get iperf3 server status."""
        response = await self._get(f"/iperf3/server/{port}/status")
        return response.json()

    async def get_all_servers(self) -> List[Dict[str, Any]]:
        """Get all running iperf3 servers."""
        response = await self._get("/iperf3/servers")
        return response.json()

    async def stop_all_servers(self) -> Dict[str, Any]:
        """Stop all iperf3 servers."""
        response = await self._post("/iperf3/servers/stop-all")
        return response.json()

    async def start_one_shot_rx(
        self,
        port: int,
        duration: int,
        protocol: str = "udp"
    ) -> Dict[str, Any]:
        """Start one-shot RX server for metrics capture."""
        response = await self._post(
            "/iperf3/one-shot-rx",
            json={"port": port, "duration": duration, "protocol": protocol}
        )
        return response.json()

    async def get_rx_metrics(self, port: int) -> Dict[str, Any]:
        """Get RX metrics for a port."""
        response = await self._get(f"/iperf3/rx/{port}/metrics")
        return response.json()

    async def check_availability(self) -> bool:
        """Check if iperf3 is available on the agent."""
        try:
            response = await self._get("/iperf3/check")
            data = response.json()
            return data.get("available", False)
        except Exception:
            return False
