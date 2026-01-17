"""
SOW-110: ONVIF Discovery Service

WS-Discovery for ONVIF-compliant cameras (REQ-13).
"""

import asyncio
from xml.etree import ElementTree as ET
import socket
import uuid
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ONVIFDiscovery:
    """WS-Discovery for ONVIF-compliant cameras."""

    WS_DISCOVERY_PORT = 3702
    MULTICAST_IP = "239.255.255.250"

    # WS-Discovery probe message
    PROBE_MESSAGE = '''<?xml version="1.0" encoding="UTF-8"?>
    <s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope"
                xmlns:a="http://schemas.xmlsoap.org/ws/2004/08/addressing"
                xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery"
                xmlns:dn="http://www.onvif.org/ver10/network/wsdl">
      <s:Header>
        <a:Action>http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</a:Action>
        <a:MessageID>uuid:{uuid}</a:MessageID>
        <a:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</a:To>
      </s:Header>
      <s:Body>
        <d:Probe>
          <d:Types>dn:NetworkVideoTransmitter</d:Types>
        </d:Probe>
      </s:Body>
    </s:Envelope>'''

    # Default timeout matches integration example (3.0 seconds for fast discovery)
    async def discover(self, timeout: float = 3.0) -> list[dict]:
        """
        Discover ONVIF cameras on local network via WS-Discovery.

        Args:
            timeout: Discovery timeout in seconds (default 3.0 for fast scans)

        Returns:
            List of discovered cameras with ip, xaddrs, and protocol
        """
        cameras = []
        sock = None

        try:
            # Create UDP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
            sock.setblocking(False)

            # Send probe
            msg = self.PROBE_MESSAGE.format(uuid=uuid.uuid4())
            sock.sendto(msg.encode(), (self.MULTICAST_IP, self.WS_DISCOVERY_PORT))
            logger.info(f"Sent ONVIF WS-Discovery probe (timeout={timeout}s)")

            # Collect responses
            loop = asyncio.get_event_loop()
            end_time = loop.time() + timeout
            seen_ips = set()

            while loop.time() < end_time:
                try:
                    data, addr = sock.recvfrom(65535)
                    ip = addr[0]

                    # Skip duplicates
                    if ip in seen_ips:
                        continue
                    seen_ips.add(ip)

                    camera = self._parse_probe_match(data, ip)
                    if camera:
                        cameras.append(camera)
                        logger.info(f"ONVIF discovery found camera at {ip}")
                except BlockingIOError:
                    await asyncio.sleep(0.1)

        except Exception as e:
            logger.error(f"ONVIF discovery error: {e}")
        finally:
            # Always close socket, even on exception
            if sock is not None:
                sock.close()

        logger.info(f"ONVIF discovery complete. Found {len(cameras)} cameras")
        return cameras

    def _parse_probe_match(self, data: bytes, ip: str) -> Optional[dict]:
        """Parse WS-Discovery ProbeMatch response."""
        try:
            root = ET.fromstring(data)
            # Extract XAddrs (service URL)
            # Try both namespaced and non-namespaced
            namespaces = {
                'd': 'http://schemas.xmlsoap.org/ws/2005/04/discovery',
            }

            xaddrs = root.find('.//d:XAddrs', namespaces)
            if xaddrs is None:
                # Try without namespace
                xaddrs = root.find('.//{http://schemas.xmlsoap.org/ws/2005/04/discovery}XAddrs')

            if xaddrs is not None and xaddrs.text:
                return {
                    'ip': ip,
                    'xaddrs': xaddrs.text,
                    'protocol': 'onvif',
                }
        except ET.ParseError as e:
            logger.debug(f"Failed to parse ONVIF response from {ip}: {e}")
        return None


# Singleton instance
onvif_discovery = ONVIFDiscovery()
