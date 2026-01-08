"""Interface management package for NetworkTester.

Provides utilities for managing network interfaces, namespaces,
and iperf3 execution for multi-port testing.
"""

from .interface_manager import InterfaceManager, InterfaceStatus, get_interface_manager
from .namespace_utils import NamespaceManager, create_namespace, delete_namespace
from .usb_detection import detect_usb_eth_adapters, get_adapter_by_path
from .iperf3_runner import run_iperf3_in_namespace, run_multi_port_test
from .config import InterfaceConfig, load_config, save_config

__all__ = [
    "InterfaceManager",
    "InterfaceStatus",
    "get_interface_manager",
    "NamespaceManager",
    "create_namespace",
    "delete_namespace",
    "detect_usb_eth_adapters",
    "get_adapter_by_path",
    "run_iperf3_in_namespace",
    "run_multi_port_test",
    "InterfaceConfig",
    "load_config",
    "save_config",
]
