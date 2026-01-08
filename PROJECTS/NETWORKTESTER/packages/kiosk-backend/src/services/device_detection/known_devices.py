"""Known device database for the robotics network."""

from typing import Optional, Any


# Known devices on the 10.42.0.x robotics network
KNOWN_DEVICES: dict[str, dict[str, Any]] = {
    # Controller Range
    "10.42.0.1": {
        "name": "Controller PC",
        "type": "controller",
        "tests": ["ping"],
    },
    "10.42.0.10": {
        "name": "Robot TCP-RS485",
        "type": "serial_bridge",
        "tests": ["ping", "tcp:1002", "tcp:1003"],
    },

    # Camera Range
    "10.42.0.11": {
        "name": "Front Camera",
        "type": "camera",
        "tests": ["ping", "tcp:554", "tcp:8554", "tcp:1000", "tcp:1002"],
    },
    "10.42.0.12": {
        "name": "Payload Camera",
        "type": "camera",
        "tests": ["ping", "tcp:554"],
    },
    "10.42.0.13": {
        "name": "Rear Camera",
        "type": "camera",
        "tests": ["ping", "tcp:554"],
    },

    # Auxiliary Range
    "10.42.0.20": {
        "name": "Auxiliary TCP-Serial",
        "type": "serial_bridge",
        "tests": ["ping", "tcp:1002"],
    },

    # Magneto Range
    "10.42.0.100": {
        "name": "Magneto (LattePanda)",
        "type": "compute",
        "tests": ["ping"],
    },
    "10.42.0.101": {
        "name": "Magneto Femto",
        "type": "camera",
        "tests": ["ping"],
    },

    # Camera Companion Range
    "10.42.0.111": {
        "name": "Scope 4K Femto",
        "type": "camera_companion",
        "tests": ["ping", "tcp:1002", "tcp:1003"],
    },
    "10.42.0.113": {
        "name": "Monic PWM PCB",
        "type": "controller",
        "tests": ["ping", "tcp:1002"],
    },

    # Sensor Range
    "10.42.0.201": {
        "name": "Argus Lidar",
        "type": "lidar",
        "tests": ["ping", "udp:2368", "udp:56300", "udp:56400"],
    },
    "10.42.0.202": {
        "name": "Argus TCP2Serial/IMU",
        "type": "serial_bridge",
        "tests": ["ping", "tcp:1002", "tcp:1003"],
    },
    "10.42.0.205": {
        "name": "Sonobotics UT Module",
        "type": "sensor",
        "tests": ["ping"],
    },
    "10.42.0.206": {
        "name": "Thornetix UT Module",
        "type": "sensor",
        "tests": ["ping", "tcp:3134"],
    },

    # Test Equipment
    "10.42.0.50": {
        "name": "Network Tester Controller",
        "type": "test_equipment",
        "tests": ["ping"],
    },
    "10.42.0.51": {
        "name": "Network Tester Agent",
        "type": "test_equipment",
        "tests": ["ping", "tcp:5201", "tcp:8080"],
    },
}


def get_device_config(ip: str) -> Optional[dict[str, Any]]:
    """Get configuration for a known device.

    Args:
        ip: Device IP address

    Returns:
        dict: Device configuration or None if not known
    """
    return KNOWN_DEVICES.get(ip)


def get_all_known_devices() -> list[dict[str, Any]]:
    """Get list of all known devices.

    Returns:
        list: List of device configurations with IP
    """
    devices = []
    for ip, config in KNOWN_DEVICES.items():
        devices.append({
            "ip": ip,
            "name": config["name"],
            "type": config["type"],
            "tests": config["tests"],
        })
    return devices


def get_known_ips() -> list[str]:
    """Get list of all known device IPs.

    Returns:
        list: IP addresses
    """
    return list(KNOWN_DEVICES.keys())


def get_devices_by_type(device_type: str) -> list[dict[str, Any]]:
    """Get devices filtered by type.

    Args:
        device_type: Device type to filter by

    Returns:
        list: Matching devices
    """
    return [
        {"ip": ip, **config}
        for ip, config in KNOWN_DEVICES.items()
        if config["type"] == device_type
    ]
