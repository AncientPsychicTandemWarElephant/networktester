"""Device data factory for testing."""

import random
from dataclasses import dataclass
from typing import Optional


@dataclass
class MockDevice:
    """Mock device for testing."""

    ip: str
    name: str
    device_type: str
    online: bool
    ping_ms: Optional[float]
    ports: list[dict]


class DeviceFactory:
    """Generate realistic device data for testing."""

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
    def all_online(cls) -> list[MockDevice]:
        """All devices online with good metrics."""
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
    def some_offline(cls, offline_count: int = 3) -> list[MockDevice]:
        """Some devices offline."""
        devices = cls.all_online()
        offline_indices = random.sample(range(len(devices)), min(offline_count, len(devices)))
        for i in offline_indices:
            devices[i].online = False
            devices[i].ping_ms = None
            devices[i].ports = [{"port": p["port"], "open": False} for p in devices[i].ports]
        return devices

    @classmethod
    def degraded_network(cls) -> list[MockDevice]:
        """All online but some ports failing."""
        devices = cls.all_online()
        for device in devices:
            for port in device.ports:
                if random.random() < 0.2:  # 20% port failure
                    port["open"] = False
            device.ping_ms = round(random.uniform(1.0, 10.0), 1)  # Higher latency
        return devices

    @classmethod
    def with_unknown(cls) -> list[MockDevice]:
        """Include unknown devices."""
        devices = cls.all_online()
        devices.append(
            MockDevice(
                ip="10.42.0.99",
                name="(Unknown Device)",
                device_type="unknown",
                online=True,
                ping_ms=round(random.uniform(1.0, 5.0), 1),
                ports=[],
            )
        )
        return devices
