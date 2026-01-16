"""
SOW-102: Serial client for RS485 and Lidar operations.

Handles RS485 responder and Lidar simulation.
"""

from typing import Dict, Any, List
from .base_client import BaseAgentClient


class SerialClient(BaseAgentClient):
    """RS485 and Lidar simulation operations."""

    # RS485 Operations
    async def start_rs485_responder(
        self,
        port: int,
        baud_rate: int = 115200,
        response_delay_ms: int = 5
    ) -> Dict[str, Any]:
        """Start RS485 responder."""
        response = await self._post(
            "/rs485/responder/start",
            json={
                "port": port,
                "baud_rate": baud_rate,
                "response_delay_ms": response_delay_ms
            }
        )
        return response.json()

    async def stop_rs485_responder(self, port: int) -> Dict[str, Any]:
        """Stop RS485 responder."""
        response = await self._post(f"/rs485/responder/{port}/stop")
        return response.json()

    async def get_rs485_status(self, port: int) -> Dict[str, Any]:
        """Get RS485 responder status."""
        response = await self._get(f"/rs485/{port}/status")
        return response.json()

    async def get_rs485_metrics(self, port: int) -> Dict[str, Any]:
        """Get RS485 metrics."""
        response = await self._get(f"/rs485/{port}/metrics")
        return response.json()

    async def stop_all_rs485(self) -> Dict[str, Any]:
        """Stop all RS485 responders."""
        response = await self._post("/rs485/responders/stop-all")
        return response.json()

    async def get_all_rs485(self) -> List[Dict[str, Any]]:
        """Get all running RS485 responders."""
        response = await self._get("/rs485/responders")
        return response.json()

    # Lidar Operations
    async def start_lidar_simulator(
        self,
        port: int,
        profile: str = "lidar-vlp16",
        rotation_hz: int = 20
    ) -> Dict[str, Any]:
        """Start Lidar packet simulator."""
        response = await self._post(
            "/lidar/simulator/start",
            json={
                "port": port,
                "profile": profile,
                "rotation_hz": rotation_hz
            }
        )
        return response.json()

    async def stop_lidar_simulator(self, port: int) -> Dict[str, Any]:
        """Stop Lidar simulator."""
        response = await self._post(f"/lidar/simulator/{port}/stop")
        return response.json()

    async def get_lidar_status(self, port: int) -> Dict[str, Any]:
        """Get Lidar simulator status."""
        response = await self._get(f"/lidar/{port}/status")
        return response.json()

    async def get_lidar_metrics(self, port: int) -> Dict[str, Any]:
        """Get Lidar metrics."""
        response = await self._get(f"/lidar/{port}/metrics")
        return response.json()

    async def stop_all_lidar(self) -> Dict[str, Any]:
        """Stop all Lidar simulators."""
        response = await self._post("/lidar/simulators/stop-all")
        return response.json()

    async def get_all_lidar(self) -> List[Dict[str, Any]]:
        """Get all running Lidar simulators."""
        response = await self._get("/lidar/simulators")
        return response.json()

    async def start_lidar_validator(
        self,
        port: int,
        profile: str = "lidar-vlp16",
        duration: int = 10
    ) -> Dict[str, Any]:
        """Start Lidar validator (receives and validates packets)."""
        response = await self._post(
            "/lidar/validator/start",
            json={
                "port": port,
                "profile": profile,
                "duration": duration
            }
        )
        return response.json()

    async def stop_lidar_validator(self, port: int) -> Dict[str, Any]:
        """Stop Lidar validator."""
        response = await self._post(f"/lidar/validator/{port}/stop")
        return response.json()

    async def get_lidar_validation_results(self, port: int) -> Dict[str, Any]:
        """Get Lidar validation results."""
        response = await self._get(f"/lidar/validator/{port}/results")
        return response.json()
