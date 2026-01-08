"""Factory for generating mock device data."""

import random
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class MockDevice:
    """Mock device for testing.

    Attributes:
        ip: Device IP address
        name: Device display name
        device_type: Device category (camera, sensor, etc.)
        online: Whether device is reachable
        ping_ms: Round-trip ping time in milliseconds
        ports: List of port status dictionaries
    """
    ip: str
    name: str
    device_type: str
    online: bool
    ping_ms: Optional[float]
    ports: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "ip": self.ip,
            "name": self.name,
            "device_type": self.device_type,
            "online": self.online,
            "ping_ms": self.ping_ms,
            "ports": self.ports,
        }


class DeviceFactory:
    """Generate realistic device data for testing.

    Provides preset scenarios for different test conditions including
    all devices online, some offline, degraded network, and unknown devices.
    """

    # Known devices on the robotics network (10.42.0.x)
    KNOWN_DEVICES = [
        ("10.42.0.1", "Controller PC", "controller", []),
        ("10.42.0.10", "Robot TCP-RS485", "serial", [1002, 1003]),
        ("10.42.0.11", "Front Camera", "camera", [554, 8554]),
        ("10.42.0.12", "Payload Camera", "camera", [554, 8554]),
        ("10.42.0.13", "Rear Camera", "camera", [554]),
        ("10.42.0.20", "Auxiliary TCP-Serial", "serial", [1002]),
        ("10.42.0.100", "Magneto (LattePanda)", "compute", []),
        ("10.42.0.101", "Magneto Femto", "camera", []),
        ("10.42.0.111", "Scope 4K Femto", "camera", [1002, 1003]),
        ("10.42.0.113", "Monic PWM PCB", "control", [1002]),
        ("10.42.0.201", "Argus Lidar", "lidar", [2368, 56300]),
        ("10.42.0.202", "Argus TCP2Serial/IMU", "serial", [1002, 1003]),
        ("10.42.0.205", "Sonobotics UT Module", "sensor", []),
        ("10.42.0.206", "Thornetix UT Module", "sensor", [3134]),
    ]

    @classmethod
    def all_online(cls) -> List[MockDevice]:
        """Generate all devices in healthy online state.

        Returns:
            List of MockDevice with all devices online and responsive
        """
        return [
            MockDevice(
                ip=ip,
                name=name,
                device_type=dtype,
                online=True,
                ping_ms=round(random.uniform(0.5, 2.0), 1),
                ports=[{"port": p, "open": True} for p in ports],
            )
            for ip, name, dtype, ports in cls.KNOWN_DEVICES
        ]

    @classmethod
    def some_offline(cls, offline_count: int = 3) -> List[MockDevice]:
        """Generate device list with some devices offline.

        Args:
            offline_count: Number of devices to mark as offline

        Returns:
            List of MockDevice with specified number offline
        """
        devices = cls.all_online()
        offline_count = min(offline_count, len(devices))
        offline_indices = random.sample(range(len(devices)), offline_count)

        for i in offline_indices:
            devices[i].online = False
            devices[i].ping_ms = None
            devices[i].ports = [
                {"port": p["port"], "open": False}
                for p in devices[i].ports
            ]

        return devices

    @classmethod
    def degraded_network(cls) -> List[MockDevice]:
        """Generate devices with degraded network conditions.

        All devices online but with high latency and some port failures.

        Returns:
            List of MockDevice with degraded conditions
        """
        devices = cls.all_online()

        for device in devices:
            # 20% chance of port failure for each port
            for port in device.ports:
                if random.random() < 0.2:
                    port["open"] = False
            # Higher latency
            device.ping_ms = round(random.uniform(1.0, 10.0), 1)

        return devices

    @classmethod
    def with_unknown(cls) -> List[MockDevice]:
        """Generate device list including unknown devices.

        Returns:
            List of MockDevice with additional unknown devices
        """
        devices = cls.all_online()

        # Add unknown devices
        devices.append(MockDevice(
            ip="10.42.0.99",
            name="(Unknown Device)",
            device_type="unknown",
            online=True,
            ping_ms=round(random.uniform(1.0, 5.0), 1),
            ports=[],
        ))
        devices.append(MockDevice(
            ip="10.42.0.150",
            name="(Unknown Device)",
            device_type="unknown",
            online=True,
            ping_ms=round(random.uniform(0.5, 3.0), 1),
            ports=[{"port": 80, "open": True}],
        ))

        return devices

    @classmethod
    def empty(cls) -> List[MockDevice]:
        """Generate empty device list.

        Returns:
            Empty list for testing no-device scenarios
        """
        return []

    @classmethod
    def single_device(cls, ip: str = "10.42.0.11") -> List[MockDevice]:
        """Generate single device for focused testing.

        Args:
            ip: IP address of device to return

        Returns:
            List containing single MockDevice
        """
        for device_ip, name, dtype, ports in cls.KNOWN_DEVICES:
            if device_ip == ip:
                return [MockDevice(
                    ip=device_ip,
                    name=name,
                    device_type=dtype,
                    online=True,
                    ping_ms=round(random.uniform(0.5, 2.0), 1),
                    ports=[{"port": p, "open": True} for p in ports],
                )]

        # Return generic device if not found
        return [MockDevice(
            ip=ip,
            name="Test Device",
            device_type="unknown",
            online=True,
            ping_ms=1.0,
            ports=[],
        )]
