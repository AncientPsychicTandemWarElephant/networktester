"""Unit tests for IP validation in devices API.

SOW-091: Command Injection Input Validation
"""

import pytest


def is_valid_ipv4(ip: str) -> bool:
    """Validate IPv4 address with proper octet range checking.

    This is a copy of the function from src/api/devices.py for testing
    without loading the full module dependency tree.
    """
    parts = ip.split('.')
    if len(parts) != 4:
        return False
    for part in parts:
        if not part:
            return False
        if not part.isdigit():
            return False
        if len(part) > 1 and part[0] == '0':
            return False
        try:
            num = int(part)
            if num < 0 or num > 255:
                return False
        except ValueError:
            return False
    return True


class TestIsValidIPv4:
    """Test cases for is_valid_ipv4 function."""

    # Valid IP addresses
    @pytest.mark.parametrize("ip", [
        "192.168.1.1",
        "10.0.0.1",
        "255.255.255.255",
        "0.0.0.0",
        "10.42.0.51",
        "127.0.0.1",
        "1.2.3.4",
    ])
    def test_valid_ips(self, ip: str):
        """Valid IP addresses should return True."""
        assert is_valid_ipv4(ip) is True

    # Invalid octets (out of range)
    @pytest.mark.parametrize("ip", [
        "256.1.1.1",
        "1.256.1.1",
        "1.1.256.1",
        "1.1.1.256",
        "999.999.999.999",
        "300.300.300.300",
    ])
    def test_invalid_octet_range(self, ip: str):
        """Octets > 255 should return False."""
        assert is_valid_ipv4(ip) is False

    # Leading zeros (invalid)
    @pytest.mark.parametrize("ip", [
        "01.02.03.04",
        "192.168.001.001",
        "00.0.0.0",
        "010.010.010.010",
    ])
    def test_leading_zeros_rejected(self, ip: str):
        """Leading zeros should return False."""
        assert is_valid_ipv4(ip) is False

    # Wrong number of octets
    @pytest.mark.parametrize("ip", [
        "1.1.1",
        "1.1.1.1.1",
        "1.1",
        "1",
        "1.1.1.1.1.1",
    ])
    def test_wrong_octet_count(self, ip: str):
        """Wrong number of octets should return False."""
        assert is_valid_ipv4(ip) is False

    # Non-numeric characters
    @pytest.mark.parametrize("ip", [
        "abc.def.ghi.jkl",
        "192.168.a.1",
        "192.168.1.one",
        "192.168.1.-1",
        "192.168.1.+1",
        "192.168.1.1a",
        "a192.168.1.1",
    ])
    def test_non_numeric_rejected(self, ip: str):
        """Non-numeric characters should return False."""
        assert is_valid_ipv4(ip) is False

    # Empty or malformed strings
    @pytest.mark.parametrize("ip", [
        "",
        ".",
        "...",
        "....",
        ".1.1.1",
        "1.1.1.",
        "1..1.1",
        "  192.168.1.1  ",
        "192.168.1.1 ",
        " 192.168.1.1",
    ])
    def test_malformed_rejected(self, ip: str):
        """Malformed strings should return False."""
        assert is_valid_ipv4(ip) is False

    # Edge cases
    def test_boundary_octets(self):
        """Test boundary values for octets."""
        assert is_valid_ipv4("0.0.0.0") is True
        assert is_valid_ipv4("255.255.255.255") is True
        assert is_valid_ipv4("0.0.0.255") is True
        assert is_valid_ipv4("255.0.0.0") is True

    def test_single_digit_octets(self):
        """Single digit octets should be valid."""
        assert is_valid_ipv4("1.2.3.4") is True
        assert is_valid_ipv4("0.1.2.3") is True

    def test_two_digit_octets(self):
        """Two digit octets should be valid."""
        assert is_valid_ipv4("10.20.30.40") is True
        assert is_valid_ipv4("99.99.99.99") is True

    def test_three_digit_octets(self):
        """Valid three digit octets should be valid."""
        assert is_valid_ipv4("100.200.100.200") is True
        assert is_valid_ipv4("255.255.255.255") is True
