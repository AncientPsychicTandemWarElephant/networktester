"""
SOW-112: Camera Settings API Endpoints

Backend endpoints to read and write camera settings via Parantek API.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
import httpx
import asyncio
import re
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/cameras", tags=["camera-settings"])


class CameraInfoSettings(BaseModel):
    sensorName: str
    sensorWidth: int
    sensorHeight: int
    fps: int
    firmware: str


class CameraNetworkSettings(BaseModel):
    ip: str
    subnet: str
    gateway: str
    dns: str
    rtspPort: int
    httpPort: int
    dhcp: bool


class CameraVideoSettings(BaseModel):
    stream1Url: str
    stream2Url: str
    stream3Url: str
    codec: str
    bitrate: int
    resolution: str


class CameraOsdSettings(BaseModel):
    cameraName: str
    showDate: bool
    dateFormat: str
    showName: bool
    position: str


class CameraSettings(BaseModel):
    info: CameraInfoSettings
    network: CameraNetworkSettings
    video: CameraVideoSettings
    osd: CameraOsdSettings


def _extract_xml_value(xml_text: str, tag: str) -> Optional[str]:
    """Extract value from simple XML tag."""
    pattern = f"<{tag}>([^<]*)</{tag}>"
    match = re.search(pattern, xml_text)
    return match.group(1) if match else None


async def _fetch_xml(ip: str, port: int, endpoint: str) -> str:
    """Fetch XML from camera with default credentials."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        response = await client.get(
            f"http://{ip}:{port}/{endpoint}",
            auth=("admin", "admin")
        )
        response.raise_for_status()
        return response.text


@router.get("/{camera_ip}/settings")
async def get_camera_settings(
    camera_ip: str,
    port: int = Query(80, description="HTTP port")
) -> CameraSettings:
    """
    Get all camera settings.

    Fetches xml_1.xml (network), xml_2.xml (streams),
    xml_4.xml (info), and xml_13.xml (OSD).
    """
    try:
        # Fetch all XML files in parallel
        async with httpx.AsyncClient(timeout=5.0) as client:
            auth = ("admin", "admin")

            xml1_task = client.get(f"http://{camera_ip}:{port}/xml_1.xml", auth=auth)
            xml2_task = client.get(f"http://{camera_ip}:{port}/xml_2.xml", auth=auth)
            xml4_task = client.get(f"http://{camera_ip}:{port}/xml_4.xml", auth=auth)
            xml13_task = client.get(f"http://{camera_ip}:{port}/xml_13.xml", auth=auth)

            responses = await asyncio.gather(
                xml1_task, xml2_task, xml4_task, xml13_task,
                return_exceptions=True
            )

        xml1 = responses[0].text if not isinstance(responses[0], Exception) else ""
        xml2 = responses[1].text if not isinstance(responses[1], Exception) else ""
        xml4 = responses[2].text if not isinstance(responses[2], Exception) else ""
        xml13 = responses[3].text if not isinstance(responses[3], Exception) else ""

        # Parse info from xml_4.xml
        info = CameraInfoSettings(
            sensorName=_extract_xml_value(xml4, "SENSOR_NAME") or "Unknown",
            sensorWidth=int(_extract_xml_value(xml4, "SENSOR_WIDTH") or 0),
            sensorHeight=int(_extract_xml_value(xml4, "SENSOR_HEIGHT") or 0),
            fps=int(_extract_xml_value(xml4, "SENSOR_FPS") or 0),
            firmware=_extract_xml_value(xml4, "VERSION") or "Unknown",
        )

        # Parse network from xml_1.xml
        network = CameraNetworkSettings(
            ip=_extract_xml_value(xml1, "IP") or camera_ip,
            subnet=_extract_xml_value(xml1, "NETMASK") or "255.255.255.0",
            gateway=_extract_xml_value(xml1, "GATEWAY") or "",
            dns=_extract_xml_value(xml1, "DNS") or "",
            rtspPort=int(_extract_xml_value(xml1, "RTSPPORT") or 554),
            httpPort=int(_extract_xml_value(xml1, "HTTPPORT") or 80),
            dhcp=_extract_xml_value(xml1, "DHCP") == "1",
        )

        # Parse video from xml_2.xml
        video = CameraVideoSettings(
            stream1Url=_extract_xml_value(xml2, "URL1") or "/stream1",
            stream2Url=_extract_xml_value(xml2, "URL2") or "/stream2",
            stream3Url=_extract_xml_value(xml2, "URL3") or "/stream3",
            codec=_extract_xml_value(xml2, "VCODEC") or "H264",
            bitrate=int(_extract_xml_value(xml2, "BITRATE") or 4000),
            resolution=f"{info.sensorWidth}x{info.sensorHeight}",
        )

        # Parse OSD from xml_13.xml
        osd = CameraOsdSettings(
            cameraName=_extract_xml_value(xml13, "OSD_CANAME") or "",
            showDate=_extract_xml_value(xml13, "OSD_DATE") == "1",
            dateFormat=_extract_xml_value(xml13, "OSD_DATEFORMAT") or "YYYY-MM-DD",
            showName=_extract_xml_value(xml13, "OSD_NAME") == "1",
            position=_extract_xml_value(xml13, "OSD_POS") or "top-left",
        )

        return CameraSettings(
            info=info,
            network=network,
            video=video,
            osd=osd,
        )

    except httpx.HTTPError as e:
        logger.error(f"Failed to fetch camera settings from {camera_ip}: {e}")
        raise HTTPException(status_code=502, detail=f"Camera communication error: {e}")


@router.put("/{camera_ip}/settings/network")
async def update_network_settings(
    camera_ip: str,
    settings: CameraNetworkSettings,
    port: int = Query(80, description="HTTP port")
):
    """
    Update camera network settings.

    Note: Changing IP will make camera unreachable at old address.
    Uses /appquery.cgi with individual parameters (per Parantek API).
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            auth = ("admin", "admin")
            base_url = f"http://{camera_ip}:{port}/appquery.cgi"

            # Parantek API uses individual CGI calls per setting
            commands = []
            if settings.ip:
                commands.append(("n_t_ip", settings.ip))
            if settings.subnet:
                commands.append(("n_t_sn", settings.subnet))
            if settings.gateway:
                commands.append(("n_t_gw", settings.gateway))
            if settings.rtspPort:
                commands.append(("n_r_port", str(settings.rtspPort)))

            # Execute each command
            for param, value in commands:
                await client.get(
                    f"{base_url}?{param}={value}",
                    auth=auth
                )

            return {"status": "success", "message": "Network settings updated. Verify via XML read."}

    except httpx.HTTPError as e:
        logger.error(f"Failed to update network settings: {e}")
        raise HTTPException(status_code=502, detail=f"Camera communication error: {e}")


@router.put("/{camera_ip}/settings/osd")
async def update_osd_settings(
    camera_ip: str,
    settings: CameraOsdSettings,
    port: int = Query(80, description="HTTP port")
):
    """
    Update camera OSD (on-screen display) settings.

    Note: Camera name max length is 8 characters.
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            auth = ("admin", "admin")
            base_url = f"http://{camera_ip}:{port}/appquery.cgi"

            # Camera name must be max 8 chars
            camera_name = settings.cameraName[:8] if settings.cameraName else ""

            commands = [
                ("o_c_name", camera_name),
                ("o_d_sw", "1" if settings.showDate else "0"),
                ("o_n_sw", "1" if settings.showName else "0"),
            ]

            for param, value in commands:
                try:
                    await client.get(f"{base_url}?{param}={value}", auth=auth)
                except httpx.HTTPError:
                    pass  # CGI may not return response

            return {"status": "success", "message": "OSD settings updated. Verify via XML read."}

    except httpx.HTTPError as e:
        logger.error(f"Failed to update OSD settings: {e}")
        raise HTTPException(status_code=502, detail=f"Camera communication error: {e}")


@router.post("/{camera_ip}/reboot")
async def reboot_camera(
    camera_ip: str,
    port: int = Query(80, description="HTTP port")
):
    """Reboot the camera. Required after some settings changes."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.get(
                f"http://{camera_ip}:{port}/cgi_fun.cgi",
                params={"cmd": "reboot"},
                auth=("admin", "admin")
            )

            return {"status": "success", "message": "Reboot command sent"}

    except httpx.HTTPError as e:
        # Might timeout if camera reboots immediately
        if "timeout" in str(e).lower():
            return {"status": "success", "message": "Reboot in progress"}
        raise HTTPException(status_code=502, detail=f"Camera communication error: {e}")
