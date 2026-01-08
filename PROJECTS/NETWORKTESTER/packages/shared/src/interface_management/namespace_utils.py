"""Network namespace management utilities."""

import logging
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)


class NamespaceError(Exception):
    """Raised when namespace operation fails."""

    pass


class NamespaceManager:
    """Manages network namespace operations.

    Provides methods for creating, deleting, and configuring
    network namespaces for interface isolation.
    """

    @staticmethod
    def list_namespaces() -> list[str]:
        """List all network namespaces.

        Returns:
            list[str]: Namespace names
        """
        try:
            result = subprocess.run(
                ["ip", "netns", "list"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode != 0:
                return []

            namespaces = []
            for line in result.stdout.strip().split("\n"):
                if line:
                    # Format: "ns-name (id: X)"
                    name = line.split()[0] if line.split() else ""
                    if name:
                        namespaces.append(name)
            return namespaces

        except Exception as e:
            logger.error(f"Failed to list namespaces: {e}")
            return []

    @staticmethod
    def namespace_exists(namespace: str) -> bool:
        """Check if namespace exists.

        Args:
            namespace: Namespace name

        Returns:
            bool: True if exists
        """
        return namespace in NamespaceManager.list_namespaces()

    @staticmethod
    def create_namespace(namespace: str) -> bool:
        """Create a network namespace.

        Args:
            namespace: Namespace name

        Returns:
            bool: True if created successfully

        Raises:
            NamespaceError: If creation fails (requires root)
        """
        if NamespaceManager.namespace_exists(namespace):
            logger.info(f"Namespace {namespace} already exists")
            return True

        try:
            result = subprocess.run(
                ["ip", "netns", "add", namespace],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                raise NamespaceError(f"Failed to create namespace: {result.stderr}")

            logger.info(f"Created namespace {namespace}")
            return True

        except subprocess.TimeoutExpired:
            raise NamespaceError("Namespace creation timed out")
        except PermissionError:
            raise NamespaceError("Root privileges required to create namespace")

    @staticmethod
    def delete_namespace(namespace: str) -> bool:
        """Delete a network namespace.

        Args:
            namespace: Namespace name

        Returns:
            bool: True if deleted successfully
        """
        if not NamespaceManager.namespace_exists(namespace):
            return True

        try:
            result = subprocess.run(
                ["ip", "netns", "del", namespace],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                logger.error(f"Failed to delete namespace: {result.stderr}")
                return False

            logger.info(f"Deleted namespace {namespace}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete namespace {namespace}: {e}")
            return False

    @staticmethod
    def move_interface_to_namespace(
        interface: str,
        namespace: str,
    ) -> bool:
        """Move a network interface into a namespace.

        Args:
            interface: Interface name (e.g., "eth1")
            namespace: Target namespace name

        Returns:
            bool: True if successful

        Raises:
            NamespaceError: If move fails
        """
        try:
            result = subprocess.run(
                ["ip", "link", "set", interface, "netns", namespace],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                raise NamespaceError(f"Failed to move interface: {result.stderr}")

            logger.info(f"Moved {interface} to namespace {namespace}")
            return True

        except subprocess.TimeoutExpired:
            raise NamespaceError("Interface move timed out")
        except PermissionError:
            raise NamespaceError("Root privileges required")

    @staticmethod
    def configure_interface_in_namespace(
        interface: str,
        namespace: str,
        ip: str,
        netmask: str = "255.255.255.0",
    ) -> bool:
        """Configure an interface within a namespace.

        Args:
            interface: Interface name
            namespace: Namespace name
            ip: IP address
            netmask: Network mask

        Returns:
            bool: True if successful
        """
        try:
            # Calculate CIDR prefix from netmask
            prefix = sum(bin(int(x)).count("1") for x in netmask.split("."))

            # Set IP address
            result = subprocess.run(
                [
                    "ip", "netns", "exec", namespace,
                    "ip", "addr", "add", f"{ip}/{prefix}", "dev", interface,
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0 and "File exists" not in result.stderr:
                logger.error(f"Failed to set IP: {result.stderr}")
                return False

            # Bring interface up
            result = subprocess.run(
                [
                    "ip", "netns", "exec", namespace,
                    "ip", "link", "set", interface, "up",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                logger.error(f"Failed to bring up interface: {result.stderr}")
                return False

            # Bring up loopback
            result = subprocess.run(
                [
                    "ip", "netns", "exec", namespace,
                    "ip", "link", "set", "lo", "up",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )

            logger.info(f"Configured {interface} in {namespace} with IP {ip}")
            return True

        except Exception as e:
            logger.error(f"Failed to configure interface: {e}")
            return False

    @staticmethod
    def run_in_namespace(
        namespace: str,
        command: list[str],
        timeout: int = 30,
    ) -> subprocess.CompletedProcess:
        """Run a command in a network namespace.

        Args:
            namespace: Namespace name
            command: Command and arguments
            timeout: Timeout in seconds

        Returns:
            CompletedProcess: Command result
        """
        full_cmd = ["ip", "netns", "exec", namespace] + command
        return subprocess.run(
            full_cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )


# Convenience functions
def create_namespace(namespace: str) -> bool:
    """Create a network namespace.

    Args:
        namespace: Namespace name

    Returns:
        bool: True if successful
    """
    try:
        return NamespaceManager.create_namespace(namespace)
    except NamespaceError as e:
        logger.error(str(e))
        return False


def delete_namespace(namespace: str) -> bool:
    """Delete a network namespace.

    Args:
        namespace: Namespace name

    Returns:
        bool: True if successful
    """
    return NamespaceManager.delete_namespace(namespace)
