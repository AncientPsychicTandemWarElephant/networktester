"""
SOW-102: Video validation client.

Handles video streaming and deferred analysis operations.
"""

from typing import Dict, Any, List, Optional
from enum import Enum
from .base_client import BaseAgentClient


class VideoProfile(Enum):
    """Video validation profiles."""
    HD_30FPS = "hd_30fps"
    HD_60FPS = "hd_60fps"
    FHD_30FPS = "fhd_30fps"
    FHD_60FPS = "fhd_60fps"
    UHD_30FPS = "uhd_30fps"


class VideoClient(BaseAgentClient):
    """Video validation operations."""

    # Frontend → Backend profile mapping
    PROFILE_MAP = {
        "video-hd": VideoProfile.HD_30FPS,
        "video-hd-60": VideoProfile.HD_60FPS,
        "video-fhd": VideoProfile.FHD_30FPS,
        "video-fhd-60": VideoProfile.FHD_60FPS,
        "video-uhd": VideoProfile.UHD_30FPS,
    }

    def _resolve_profile(self, profile: str) -> str:
        """Resolve frontend profile name to backend profile value."""
        video_profile = self.PROFILE_MAP.get(profile, VideoProfile.HD_30FPS)
        return video_profile.value

    async def start_validation(
        self,
        port: int,
        profile: str,
        duration: int
    ) -> Dict[str, Any]:
        """Start video stream validation."""
        backend_profile = self._resolve_profile(profile)
        response = await self._post(
            "/video/validate/start",
            json={
                "port": port,
                "profile": backend_profile,
                "duration": duration
            }
        )
        return response.json()

    async def stop_validation(self, port: int) -> Dict[str, Any]:
        """Stop video validation."""
        response = await self._post(f"/video/validate/{port}/stop")
        return response.json()

    async def get_validation_status(self, port: int) -> Dict[str, Any]:
        """Get current validation status."""
        response = await self._get(f"/video/validate/{port}/status")
        return response.json()

    async def get_validation_results(self, port: int) -> Dict[str, Any]:
        """Get validation results."""
        response = await self._get(f"/video/validate/{port}/results")
        return response.json()

    async def stop_all_validations(self) -> Dict[str, Any]:
        """Stop all running validations."""
        response = await self._post("/video/validate/stop-all")
        return response.json()

    async def get_all_validations(self) -> List[Dict[str, Any]]:
        """Get all running validations."""
        response = await self._get("/video/validations")
        return response.json()

    # Deferred analysis operations
    async def start_deferred_analysis(
        self,
        session_id: str,
        segments: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Start deferred video analysis."""
        response = await self._post(
            "/video/deferred/start",
            json={"session_id": session_id, "segments": segments}
        )
        return response.json()

    async def get_deferred_status(self, session_id: str) -> Dict[str, Any]:
        """Get deferred analysis status."""
        response = await self._get(f"/video/deferred/{session_id}/status")
        return response.json()

    async def get_deferred_results(self, session_id: str) -> Dict[str, Any]:
        """Get deferred analysis results."""
        response = await self._get(f"/video/deferred/{session_id}/results")
        return response.json()

    async def cancel_deferred_analysis(self, session_id: str) -> Dict[str, Any]:
        """Cancel deferred analysis."""
        response = await self._post(f"/video/deferred/{session_id}/cancel")
        return response.json()
