#!/usr/bin/env python3
"""
NETWORKTESTER - Low-Level Network Diagnostics
Hardware-level network analysis and testing.
"""

import subprocess
import re
import time
import socket
import struct
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Tuple
from pathlib import Path
from enum import Enum


class TestStatus(Enum):
    PASS = "pass"
    FAIL = "fail"
    WARN = "warn"
    SKIP = "skip"


@dataclass
class NICStats:
    """Network interface statistics from kernel."""
    rx_bytes: int = 0
    tx_bytes: int = 0
    rx_packets: int = 0
    tx_packets: int = 0
    rx_errors: int = 0
    tx_errors: int = 0
    rx_dropped: int = 0
    tx_dropped: int = 0
    rx_crc_errors: int = 0
    rx_frame_errors: int = 0
    rx_fifo_errors: int = 0
    rx_missed_errors: int = 0
    tx_carrier_errors: int = 0
    tx_fifo_errors: int = 0
    collisions: int = 0

    def delta(self, other: 'NICStats') -> 'NICStats':
        """Calculate difference between two stat snapshots."""
        return NICStats(
            rx_bytes=self.rx_bytes - other.rx_bytes,
            tx_bytes=self.tx_bytes - other.tx_bytes,
            rx_packets=self.rx_packets - other.rx_packets,
            tx_packets=self.tx_packets - other.tx_packets,
            rx_errors=self.rx_errors - other.rx_errors,
            tx_errors=self.tx_errors - other.tx_errors,
            rx_dropped=self.rx_dropped - other.rx_dropped,
            tx_dropped=self.tx_dropped - other.tx_dropped,
            rx_crc_errors=self.rx_crc_errors - other.rx_crc_errors,
            rx_frame_errors=self.rx_frame_errors - other.rx_frame_errors,
            rx_fifo_errors=self.rx_fifo_errors - other.rx_fifo_errors,
            rx_missed_errors=self.rx_missed_errors - other.rx_missed_errors,
            tx_carrier_errors=self.tx_carrier_errors - other.tx_carrier_errors,
            tx_fifo_errors=self.tx_fifo_errors - other.tx_fifo_errors,
            collisions=self.collisions - other.collisions,
        )

    def has_errors(self) -> bool:
        """Check if any error counters are non-zero."""
        return any([
            self.rx_errors, self.tx_errors,
            self.rx_crc_errors, self.rx_frame_errors,
            self.rx_fifo_errors, self.rx_missed_errors,
            self.tx_carrier_errors, self.tx_fifo_errors,
            self.collisions
        ])


@dataclass
class LinkInfo:
    """Physical link information."""
    speed: int = 0  # Mbps
    duplex: str = "unknown"
    autoneg: bool = False
    link_detected: bool = False
    mtu: int = 1500
    mac_address: str = ""
    driver: str = ""


@dataclass
class DiagnosticResult:
    """Result of a diagnostic test."""
    name: str
    status: TestStatus
    value: str
    threshold: Optional[str] = None
    details: Optional[str] = None


@dataclass
class TetherReport:
    """Complete tether validation report."""
    serial_number: str
    timestamp: str
    duration_seconds: float
    overall_status: TestStatus
    link_info: LinkInfo
    stats_before: NICStats
    stats_after: NICStats
    stats_delta: NICStats
    diagnostics: List[DiagnosticResult] = field(default_factory=list)
    throughput_mbps: float = 0.0
    latency_ms: float = 0.0
    packet_loss_pct: float = 0.0
    jitter_ms: float = 0.0


class NetworkDiagnostics:
    """Low-level network diagnostics for tether validation."""

    def __init__(self, interface: str = "eth0"):
        self.interface = interface
        self.sys_path = Path(f"/sys/class/net/{interface}")
        self.stats_path = self.sys_path / "statistics"

    def get_nic_stats(self) -> NICStats:
        """Read NIC statistics from /sys/class/net/{iface}/statistics/"""
        stats = NICStats()

        stat_files = {
            'rx_bytes': 'rx_bytes',
            'tx_bytes': 'tx_bytes',
            'rx_packets': 'rx_packets',
            'tx_packets': 'tx_packets',
            'rx_errors': 'rx_errors',
            'tx_errors': 'tx_errors',
            'rx_dropped': 'rx_dropped',
            'tx_dropped': 'tx_dropped',
            'collisions': 'collisions',
        }

        for attr, filename in stat_files.items():
            try:
                value = int((self.stats_path / filename).read_text().strip())
                setattr(stats, attr, value)
            except (FileNotFoundError, ValueError):
                pass

        # Extended stats from ethtool
        ext_stats = self._get_ethtool_stats()
        for key, value in ext_stats.items():
            if hasattr(stats, key):
                setattr(stats, key, value)

        return stats

    def _get_ethtool_stats(self) -> Dict[str, int]:
        """Get extended statistics via ethtool."""
        stats = {}
        try:
            result = subprocess.run(
                ['/sbin/ethtool', '-S', self.interface],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                for line in result.stdout.split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip().replace(' ', '_').replace('-', '_')
                        try:
                            stats[key] = int(value.strip())
                        except ValueError:
                            pass
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        return stats

    def get_link_info(self) -> LinkInfo:
        """Get physical link information."""
        info = LinkInfo()

        # Basic info from sysfs
        try:
            info.mtu = int((self.sys_path / "mtu").read_text().strip())
        except:
            pass

        try:
            info.mac_address = (self.sys_path / "address").read_text().strip()
        except:
            pass

        try:
            carrier = (self.sys_path / "carrier").read_text().strip()
            info.link_detected = carrier == "1"
        except:
            pass

        # Detailed info from ethtool
        try:
            result = subprocess.run(
                ['/sbin/ethtool', self.interface],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                output = result.stdout

                # Parse speed
                match = re.search(r'Speed:\s*(\d+)', output)
                if match:
                    info.speed = int(match.group(1))

                # Parse duplex
                match = re.search(r'Duplex:\s*(\w+)', output)
                if match:
                    info.duplex = match.group(1).lower()

                # Parse auto-negotiation
                match = re.search(r'Auto-negotiation:\s*(\w+)', output)
                if match:
                    info.autoneg = match.group(1).lower() == 'on'

                # Parse link detected
                match = re.search(r'Link detected:\s*(\w+)', output)
                if match:
                    info.link_detected = match.group(1).lower() == 'yes'
        except:
            pass

        # Get driver info
        try:
            result = subprocess.run(
                ['/sbin/ethtool', '-i', self.interface],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                match = re.search(r'driver:\s*(\S+)', result.stdout)
                if match:
                    info.driver = match.group(1)
        except:
            pass

        return info

    def run_cable_test(self) -> DiagnosticResult:
        """Run cable diagnostics if supported (TDR)."""
        try:
            # Check if cable test is supported
            result = subprocess.run(
                ['/sbin/ethtool', '--cable-test', self.interface],
                capture_output=True, text=True, timeout=30
            )

            if "not supported" in result.stderr.lower():
                return DiagnosticResult(
                    name="Cable Test (TDR)",
                    status=TestStatus.SKIP,
                    value="Not supported by NIC"
                )

            if result.returncode == 0:
                # Parse results
                if "ok" in result.stdout.lower() or "pass" in result.stdout.lower():
                    return DiagnosticResult(
                        name="Cable Test (TDR)",
                        status=TestStatus.PASS,
                        value="No faults detected",
                        details=result.stdout
                    )
                else:
                    return DiagnosticResult(
                        name="Cable Test (TDR)",
                        status=TestStatus.FAIL,
                        value="Fault detected",
                        details=result.stdout
                    )
            else:
                return DiagnosticResult(
                    name="Cable Test (TDR)",
                    status=TestStatus.SKIP,
                    value="Test failed to run",
                    details=result.stderr
                )
        except subprocess.TimeoutExpired:
            return DiagnosticResult(
                name="Cable Test (TDR)",
                status=TestStatus.SKIP,
                value="Test timed out"
            )
        except FileNotFoundError:
            return DiagnosticResult(
                name="Cable Test (TDR)",
                status=TestStatus.SKIP,
                value="ethtool not found"
            )

    def check_link_status(self) -> DiagnosticResult:
        """Verify link is up and at expected speed."""
        info = self.get_link_info()

        if not info.link_detected:
            return DiagnosticResult(
                name="Link Status",
                status=TestStatus.FAIL,
                value="No link detected"
            )

        if info.speed < 1000:
            return DiagnosticResult(
                name="Link Status",
                status=TestStatus.WARN,
                value=f"{info.speed} Mbps {info.duplex}",
                threshold="1000 Mbps expected",
                details="Link negotiated below expected speed"
            )

        if info.duplex != "full":
            return DiagnosticResult(
                name="Link Status",
                status=TestStatus.WARN,
                value=f"{info.speed} Mbps {info.duplex}",
                threshold="Full duplex expected",
                details="Half duplex may indicate cable/switch issue"
            )

        return DiagnosticResult(
            name="Link Status",
            status=TestStatus.PASS,
            value=f"{info.speed} Mbps {info.duplex}"
        )

    def check_error_counters(self, duration: float = 10.0) -> List[DiagnosticResult]:
        """Monitor error counters over a period."""
        results = []

        stats_before = self.get_nic_stats()
        time.sleep(duration)
        stats_after = self.get_nic_stats()

        delta = stats_after.delta(stats_before)

        # Check each error type
        error_checks = [
            ('rx_crc_errors', 'RX CRC Errors', 'Bad checksums - cable/connector issue'),
            ('rx_frame_errors', 'RX Frame Errors', 'Malformed frames - physical layer'),
            ('rx_fifo_errors', 'RX FIFO Errors', 'Buffer overruns - NIC overwhelmed'),
            ('rx_missed_errors', 'RX Missed', 'Packets dropped by hardware'),
            ('tx_carrier_errors', 'TX Carrier Errors', 'Link instability'),
            ('tx_fifo_errors', 'TX FIFO Errors', 'Transmit buffer issues'),
            ('collisions', 'Collisions', 'Duplex mismatch or hub in path'),
        ]

        for attr, name, description in error_checks:
            value = getattr(delta, attr, 0)
            if value > 0:
                results.append(DiagnosticResult(
                    name=name,
                    status=TestStatus.FAIL,
                    value=str(value),
                    threshold="0",
                    details=description
                ))
            else:
                results.append(DiagnosticResult(
                    name=name,
                    status=TestStatus.PASS,
                    value="0"
                ))

        return results

    def measure_latency(self, target: str, count: int = 100) -> Tuple[float, float, float, float]:
        """
        Measure latency to target.
        Returns: (min_ms, avg_ms, max_ms, stddev_ms)
        """
        try:
            result = subprocess.run(
                ['ping', '-c', str(count), '-q', target],
                capture_output=True, text=True, timeout=count + 30
            )

            if result.returncode == 0:
                # Parse: rtt min/avg/max/mdev = 0.123/0.456/0.789/0.012 ms
                match = re.search(
                    r'rtt min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)',
                    result.stdout
                )
                if match:
                    return (
                        float(match.group(1)),
                        float(match.group(2)),
                        float(match.group(3)),
                        float(match.group(4))
                    )
        except:
            pass

        return (0.0, 0.0, 0.0, 0.0)

    def measure_packet_loss(self, target: str, count: int = 1000) -> float:
        """Measure packet loss percentage."""
        try:
            result = subprocess.run(
                ['ping', '-c', str(count), '-q', '-f', target],
                capture_output=True, text=True, timeout=60
            )

            # Parse: 1000 packets transmitted, 998 received, 0.2% packet loss
            match = re.search(r'(\d+)% packet loss', result.stdout)
            if match:
                return float(match.group(1))

            match = re.search(r'([\d.]+)% packet loss', result.stdout)
            if match:
                return float(match.group(1))
        except:
            pass

        return -1.0  # Error

    def run_iperf_test(self, server: str, duration: int = 10,
                       reverse: bool = False) -> Dict:
        """Run iperf3 throughput test."""
        cmd = ['iperf3', '-c', server, '-t', str(duration), '-J']
        if reverse:
            cmd.append('-R')

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=duration + 30)
            if result.returncode == 0:
                import json
                data = json.loads(result.stdout)
                return {
                    'bits_per_second': data['end']['sum_sent']['bits_per_second'],
                    'bytes': data['end']['sum_sent']['bytes'],
                    'retransmits': data['end']['sum_sent'].get('retransmits', 0),
                }
        except:
            pass

        return {}


class BERTester:
    """Bit Error Rate Testing using raw sockets."""

    # Test patterns
    PATTERNS = {
        'all_ones': b'\xff' * 1400,
        'all_zeros': b'\x00' * 1400,
        'alternating': b'\xaa' * 1400,
        'walking_one': bytes([1 << (i % 8) for i in range(1400)]),
        'prbs': None,  # Generated on init
    }

    def __init__(self, interface: str):
        self.interface = interface
        # Generate PRBS pattern
        self.PATTERNS['prbs'] = self._generate_prbs(1400)

    def _generate_prbs(self, length: int) -> bytes:
        """Generate pseudo-random bit sequence."""
        # Simple LFSR-based PRBS
        state = 0x1234
        result = bytearray(length)
        for i in range(length):
            byte = 0
            for bit in range(8):
                byte = (byte << 1) | (state & 1)
                newbit = ((state >> 0) ^ (state >> 2) ^ (state >> 3) ^ (state >> 5)) & 1
                state = (state >> 1) | (newbit << 15)
            result[i] = byte
        return bytes(result)

    def compare_patterns(self, sent: bytes, received: bytes) -> Dict:
        """Compare sent and received patterns, count bit errors."""
        errors = 0
        error_positions = []

        min_len = min(len(sent), len(received))

        for i in range(min_len):
            if sent[i] != received[i]:
                # Count bit differences
                xor = sent[i] ^ received[i]
                bit_errors = bin(xor).count('1')
                errors += bit_errors
                error_positions.append((i, sent[i], received[i]))

        return {
            'bit_errors': errors,
            'byte_errors': len(error_positions),
            'total_bits': min_len * 8,
            'ber': errors / (min_len * 8) if min_len > 0 else 0,
            'error_positions': error_positions[:10],  # First 10 only
        }


def run_quick_diagnostics(interface: str = "eth0") -> List[DiagnosticResult]:
    """Run a quick diagnostic check."""
    diag = NetworkDiagnostics(interface)
    results = []

    # Link status
    results.append(diag.check_link_status())

    # Cable test
    results.append(diag.run_cable_test())

    return results


if __name__ == "__main__":
    # Quick test
    import sys

    iface = sys.argv[1] if len(sys.argv) > 1 else "eth0"

    print(f"Running diagnostics on {iface}...")
    print("=" * 50)

    diag = NetworkDiagnostics(iface)

    # Link info
    info = diag.get_link_info()
    print(f"Link: {info.speed} Mbps, {info.duplex} duplex")
    print(f"MAC: {info.mac_address}")
    print(f"MTU: {info.mtu}")
    print(f"Driver: {info.driver}")
    print(f"Link detected: {info.link_detected}")
    print()

    # Stats
    stats = diag.get_nic_stats()
    print(f"RX: {stats.rx_packets} packets, {stats.rx_bytes} bytes")
    print(f"TX: {stats.tx_packets} packets, {stats.tx_bytes} bytes")
    print(f"Errors: RX={stats.rx_errors}, TX={stats.tx_errors}")
    print()

    # Quick diagnostics
    results = run_quick_diagnostics(iface)
    for r in results:
        status_icon = {"pass": "✓", "fail": "✗", "warn": "!", "skip": "-"}[r.status.value]
        print(f"[{status_icon}] {r.name}: {r.value}")
        if r.details:
            print(f"    {r.details}")
