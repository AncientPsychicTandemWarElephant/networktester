"""
SOW-113: Interface Detection Service

Detects which network interfaces have a device physically connected (link up).
"""

import subprocess
import re
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class InterfaceStatus:
    name: str
    has_carrier: bool      # Physical link detected
    current_ip: Optional[str]
    mac: Optional[str]


async def get_interfaces_with_carrier() -> list[InterfaceStatus]:
    """
    Detect interfaces with physical link (carrier).

    Uses 'ip link show' to check LOWER_UP flag.
    """
    result = subprocess.run(
        ['ip', '-o', 'link', 'show'],
        capture_output=True, text=True
    )

    interfaces = []
    for line in result.stdout.strip().split('\n'):
        # Parse: "2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> ..."
        match = re.match(r'\d+:\s+(\w+):', line)
        if not match:
            continue

        name = match.group(1)
        if name == 'lo':
            continue

        has_carrier = 'LOWER_UP' in line

        # Get IP address
        ip_result = subprocess.run(
            ['ip', '-o', '-4', 'addr', 'show', name],
            capture_output=True, text=True
        )
        ip_match = re.search(r'inet\s+(\d+\.\d+\.\d+\.\d+)', ip_result.stdout)
        current_ip = ip_match.group(1) if ip_match else None

        # Get MAC
        mac_match = re.search(r'link/ether\s+([\da-f:]+)', line)
        mac = mac_match.group(1) if mac_match else None

        interfaces.append(InterfaceStatus(
            name=name,
            has_carrier=has_carrier,
            current_ip=current_ip,
            mac=mac,
        ))

    return interfaces
