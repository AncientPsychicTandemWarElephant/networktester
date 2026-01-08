"""USB-ETH adapter detection utilities."""

import glob
import logging
import os
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class USBEthAdapter:
    """Represents a detected USB-ETH adapter."""

    name: str  # Interface name (e.g., "eth1")
    usb_path: Optional[str]  # USB bus path (e.g., "1-1.2")
    mac_address: str
    device_path: str
    vendor_id: Optional[str] = None
    product_id: Optional[str] = None


def detect_usb_eth_adapters() -> list[USBEthAdapter]:
    """Detect all USB-ETH adapters on the system.

    Scans /sys/class/net for network interfaces that are
    connected via USB bus.

    Returns:
        list[USBEthAdapter]: Detected adapters
    """
    adapters = []

    for iface_path in glob.glob("/sys/class/net/*"):
        iface_name = os.path.basename(iface_path)

        # Skip loopback and virtual interfaces
        if iface_name in ("lo", "docker0", "br-*"):
            continue

        # Check if this is a USB device
        device_link = os.path.join(iface_path, "device")
        if not os.path.islink(device_link):
            continue

        device_path = os.path.realpath(device_link)

        # Must be on USB bus
        if "/usb" not in device_path:
            continue

        # Extract USB path (e.g., "1-1.2")
        usb_path = _extract_usb_path(device_path)

        # Get MAC address
        mac_address = _read_mac_address(iface_path)

        # Get vendor/product IDs
        vendor_id, product_id = _get_usb_ids(device_path)

        adapters.append(USBEthAdapter(
            name=iface_name,
            usb_path=usb_path,
            mac_address=mac_address,
            device_path=device_path,
            vendor_id=vendor_id,
            product_id=product_id,
        ))

        logger.debug(
            f"Found USB-ETH adapter: {iface_name} at {usb_path} "
            f"(MAC: {mac_address})"
        )

    return adapters


def get_adapter_by_path(usb_path: str) -> Optional[USBEthAdapter]:
    """Find a USB-ETH adapter by its USB path.

    Args:
        usb_path: USB bus path (e.g., "1-1.2")

    Returns:
        USBEthAdapter: Adapter if found, None otherwise
    """
    adapters = detect_usb_eth_adapters()
    for adapter in adapters:
        if adapter.usb_path == usb_path:
            return adapter
    return None


def get_adapter_by_mac(mac_address: str) -> Optional[USBEthAdapter]:
    """Find a USB-ETH adapter by MAC address.

    Args:
        mac_address: MAC address (e.g., "00:11:22:33:44:55")

    Returns:
        USBEthAdapter: Adapter if found, None otherwise
    """
    mac_lower = mac_address.lower()
    adapters = detect_usb_eth_adapters()
    for adapter in adapters:
        if adapter.mac_address.lower() == mac_lower:
            return adapter
    return None


def get_adapter_by_name(name: str) -> Optional[USBEthAdapter]:
    """Find a USB-ETH adapter by interface name.

    Args:
        name: Interface name (e.g., "eth1")

    Returns:
        USBEthAdapter: Adapter if found, None otherwise
    """
    adapters = detect_usb_eth_adapters()
    for adapter in adapters:
        if adapter.name == name:
            return adapter
    return None


def _extract_usb_path(device_path: str) -> Optional[str]:
    """Extract USB bus path from device path.

    Args:
        device_path: Full device path from /sys

    Returns:
        str: USB path (e.g., "1-1.2") or None
    """
    # Device path looks like:
    # /sys/devices/platform/soc/3f980000.usb/usb1/1-1/1-1.2/1-1.2:1.0/net/eth1
    parts = device_path.split("/")

    for part in parts:
        # Look for USB path pattern: "1-1.2" or "1-1"
        if "-" in part and ":" not in part and part[0].isdigit():
            # Validate format: digit-digit or digit-digit.digit
            if all(c.isdigit() or c in "-." for c in part):
                return part

    return None


def _read_mac_address(iface_path: str) -> str:
    """Read MAC address from sysfs.

    Args:
        iface_path: Path to interface in /sys/class/net

    Returns:
        str: MAC address or "unknown"
    """
    mac_file = os.path.join(iface_path, "address")
    try:
        if os.path.exists(mac_file):
            with open(mac_file, "r") as f:
                return f.read().strip()
    except Exception:
        pass
    return "unknown"


def _get_usb_ids(device_path: str) -> tuple[Optional[str], Optional[str]]:
    """Get USB vendor and product IDs.

    Args:
        device_path: Device path in /sys

    Returns:
        tuple: (vendor_id, product_id) or (None, None)
    """
    # Navigate up to find USB device directory
    current = device_path
    while current and current != "/":
        vendor_file = os.path.join(current, "idVendor")
        product_file = os.path.join(current, "idProduct")

        if os.path.exists(vendor_file) and os.path.exists(product_file):
            try:
                with open(vendor_file) as f:
                    vendor_id = f.read().strip()
                with open(product_file) as f:
                    product_id = f.read().strip()
                return vendor_id, product_id
            except Exception:
                pass

        current = os.path.dirname(current)

    return None, None


def identify_adapter_model(adapter: USBEthAdapter) -> str:
    """Identify the adapter model from USB IDs.

    Args:
        adapter: USB-ETH adapter

    Returns:
        str: Model name or "Unknown"
    """
    # Common USB-ETH adapter vendor/product IDs
    known_adapters = {
        ("0b95", "772b"): "ASIX AX88772B",
        ("0b95", "7720"): "ASIX AX88772",
        ("2357", "0601"): "TP-Link UE300",
        ("0bda", "8153"): "Realtek RTL8153",
        ("0bda", "8152"): "Realtek RTL8152",
        ("05ac", "1402"): "Apple USB-ETH",
    }

    key = (adapter.vendor_id, adapter.product_id)
    return known_adapters.get(key, "Unknown")
