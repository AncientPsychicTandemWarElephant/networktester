#!/usr/bin/env python3
"""
NETWORKTESTER - Test Orchestrator
Coordinates the full test sequence for tether validation.
"""

import time
import subprocess
import json
from dataclasses import dataclass, field
from typing import List, Callable, Optional, Dict, Any
from enum import Enum
from datetime import datetime
import sys
from pathlib import Path

# Add shared package
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "shared" / "src"))

from diagnostics import NetworkDiagnostics, NICStats, LinkInfo, TestStatus


class TestPhase(Enum):
    IDLE = "idle"
    LINK_CHECK = "link_check"
    ERROR_BASELINE = "error_baseline"
    LATENCY_TEST = "latency_test"
    THROUGHPUT_TX = "throughput_tx"
    THROUGHPUT_RX = "throughput_rx"
    STRESS_TEST = "stress_test"
    ERROR_CHECK = "error_check"
    COMPLETE = "complete"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TestResult:
    """Result of a single test phase."""
    phase: TestPhase
    status: TestStatus
    message: str
    value: Optional[str] = None
    threshold: Optional[str] = None
    duration_ms: float = 0
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TetherTestReport:
    """Complete test report for a tether."""
    serial_number: str
    timestamp: str
    overall_status: TestStatus
    duration_seconds: float
    link_info: Optional[LinkInfo] = None
    stats_before: Optional[NICStats] = None
    stats_after: Optional[NICStats] = None
    results: List[TestResult] = field(default_factory=list)

    # Summary metrics
    throughput_tx_mbps: float = 0
    throughput_rx_mbps: float = 0
    latency_avg_ms: float = 0
    latency_max_ms: float = 0
    jitter_ms: float = 0
    packet_loss_pct: float = 0
    error_count: int = 0

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return {
            'serial_number': self.serial_number,
            'timestamp': self.timestamp,
            'overall_status': self.overall_status.value,
            'duration_seconds': self.duration_seconds,
            'link_info': {
                'speed': self.link_info.speed if self.link_info else 0,
                'duplex': self.link_info.duplex if self.link_info else 'unknown',
                'mac': self.link_info.mac_address if self.link_info else '',
            },
            'metrics': {
                'throughput_tx_mbps': self.throughput_tx_mbps,
                'throughput_rx_mbps': self.throughput_rx_mbps,
                'latency_avg_ms': self.latency_avg_ms,
                'latency_max_ms': self.latency_max_ms,
                'jitter_ms': self.jitter_ms,
                'packet_loss_pct': self.packet_loss_pct,
                'error_count': self.error_count,
            },
            'results': [
                {
                    'phase': r.phase.value,
                    'status': r.status.value,
                    'message': r.message,
                    'value': r.value,
                    'threshold': r.threshold,
                    'duration_ms': r.duration_ms,
                }
                for r in self.results
            ],
        }


# Thresholds for pass/warn/fail
THRESHOLDS = {
    'throughput_pass': 90,      # % of link speed
    'throughput_warn': 80,
    'latency_pass': 5,          # ms
    'latency_warn': 10,
    'jitter_pass': 2,           # ms
    'jitter_warn': 5,
    'packet_loss_pass': 0,      # %
    'packet_loss_warn': 0.1,
}


class TestOrchestrator:
    """Orchestrates the full tether test sequence."""

    def __init__(self, interface: str = "eth0", agent_ip: str = "192.168.100.2"):
        self.interface = interface
        self.agent_ip = agent_ip
        self.diag = NetworkDiagnostics(interface)

        self.current_phase = TestPhase.IDLE
        self.cancelled = False
        self.progress_callback: Optional[Callable[[TestPhase, float, str], None]] = None
        self.data_callback: Optional[Callable[[str, Any], None]] = None

        self.report: Optional[TetherTestReport] = None

    def set_progress_callback(self, callback: Callable[[TestPhase, float, str], None]):
        """Set callback for progress updates: (phase, progress_pct, message)"""
        self.progress_callback = callback

    def set_data_callback(self, callback: Callable[[str, Any], None]):
        """Set callback for live data: (data_type, value)"""
        self.data_callback = callback

    def _emit_data(self, data_type: str, value: Any):
        """Emit live data via callback."""
        if self.data_callback:
            self.data_callback(data_type, value)

    def _update_progress(self, phase: TestPhase, progress: float, message: str):
        """Update progress via callback."""
        self.current_phase = phase
        if self.progress_callback:
            self.progress_callback(phase, progress, message)

    def cancel(self):
        """Cancel the current test."""
        self.cancelled = True

    def run_test(self, serial_number: str) -> TetherTestReport:
        """Run the complete test sequence."""
        self.cancelled = False
        start_time = time.time()

        self.report = TetherTestReport(
            serial_number=serial_number,
            timestamp=datetime.now().isoformat(),
            overall_status=TestStatus.PASS,
            duration_seconds=0,
        )

        # Define test sequence
        tests = [
            (TestPhase.LINK_CHECK, self._test_link, 5),
            (TestPhase.ERROR_BASELINE, self._capture_baseline, 10),
            (TestPhase.LATENCY_TEST, self._test_latency, 25),
            (TestPhase.THROUGHPUT_TX, self._test_throughput_tx, 45),
            (TestPhase.THROUGHPUT_RX, self._test_throughput_rx, 65),
            (TestPhase.STRESS_TEST, self._test_stress, 90),
            (TestPhase.ERROR_CHECK, self._check_errors, 95),
        ]

        for phase, test_func, progress in tests:
            if self.cancelled:
                self.report.overall_status = TestStatus.SKIP
                self.current_phase = TestPhase.CANCELLED
                break

            self._update_progress(phase, progress, f"Running {phase.value}...")

            try:
                result = test_func()
                self.report.results.append(result)

                if result.status == TestStatus.FAIL:
                    self.report.overall_status = TestStatus.FAIL
                elif result.status == TestStatus.WARN and self.report.overall_status == TestStatus.PASS:
                    self.report.overall_status = TestStatus.WARN

            except Exception as e:
                self.report.results.append(TestResult(
                    phase=phase,
                    status=TestStatus.FAIL,
                    message=f"Exception: {str(e)}",
                    duration_ms=0,
                ))
                self.report.overall_status = TestStatus.FAIL

        self.report.duration_seconds = time.time() - start_time
        self._update_progress(TestPhase.COMPLETE, 100, "Test complete")
        self.current_phase = TestPhase.COMPLETE

        return self.report

    def _test_link(self) -> TestResult:
        """Test 1: Check link status."""
        start = time.time()

        info = self.diag.get_link_info()
        self.report.link_info = info

        # Emit link info for live display
        self._emit_data('link_info', info)

        if not info.link_detected:
            return TestResult(
                phase=TestPhase.LINK_CHECK,
                status=TestStatus.FAIL,
                message="No link detected",
                value="DOWN",
                duration_ms=(time.time() - start) * 1000,
            )

        status = TestStatus.PASS
        if info.speed < 100:
            status = TestStatus.FAIL
        elif info.speed < 1000 and info.duplex != "full":
            status = TestStatus.WARN

        return TestResult(
            phase=TestPhase.LINK_CHECK,
            status=status,
            message=f"Link at {info.speed} Mbps {info.duplex}",
            value=f"{info.speed} Mbps",
            threshold=">=100 Mbps",
            duration_ms=(time.time() - start) * 1000,
            details={'speed': info.speed, 'duplex': info.duplex, 'driver': info.driver},
        )

    def _capture_baseline(self) -> TestResult:
        """Test 2: Capture error counter baseline."""
        start = time.time()

        self.report.stats_before = self.diag.get_nic_stats()

        return TestResult(
            phase=TestPhase.ERROR_BASELINE,
            status=TestStatus.PASS,
            message="Baseline captured",
            duration_ms=(time.time() - start) * 1000,
        )

    def _test_latency(self) -> TestResult:
        """Test 3: Measure latency and packet loss with streaming output."""
        start = time.time()
        import re

        try:
            # Use streaming ping (not -q) so we can emit per-sample data
            process = subprocess.Popen(
                ['ping', '-c', '100', '-i', '0.05', self.agent_ip],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )

            samples = []
            received = 0
            sent = 0

            # Read output line by line
            for line in process.stdout:
                if self.cancelled:
                    process.terminate()
                    break

                # Parse individual ping response: "64 bytes from X: icmp_seq=1 ttl=64 time=0.123 ms"
                time_match = re.search(r'time=([\d.]+)\s*ms', line)
                if time_match:
                    rtt = float(time_match.group(1))
                    samples.append(rtt)
                    received += 1
                    # Emit each latency sample for live plotting
                    self._emit_data('latency_sample', rtt)

                # Count sent packets
                if 'icmp_seq=' in line:
                    sent += 1

            process.wait(timeout=10)

            # Calculate statistics
            if samples:
                min_ms = min(samples)
                max_ms = max(samples)
                avg_ms = sum(samples) / len(samples)
                # Calculate jitter as standard deviation
                variance = sum((x - avg_ms) ** 2 for x in samples) / len(samples)
                jitter = variance ** 0.5
            else:
                min_ms = avg_ms = max_ms = jitter = 0

            loss_pct = ((sent - received) / sent * 100) if sent > 0 else 100

            self.report.latency_avg_ms = avg_ms
            self.report.latency_max_ms = max_ms
            self.report.jitter_ms = jitter
            self.report.packet_loss_pct = loss_pct

            # Determine status
            if loss_pct > THRESHOLDS['packet_loss_warn']:
                status = TestStatus.FAIL
                message = f"Packet loss {loss_pct:.1f}%"
            elif avg_ms > THRESHOLDS['latency_warn']:
                status = TestStatus.FAIL
                message = f"High latency {avg_ms:.1f}ms"
            elif avg_ms > THRESHOLDS['latency_pass'] or jitter > THRESHOLDS['jitter_pass']:
                status = TestStatus.WARN
                message = f"Latency {avg_ms:.1f}ms, jitter {jitter:.1f}ms"
            else:
                status = TestStatus.PASS
                message = f"Latency {avg_ms:.1f}ms, 0% loss"

            return TestResult(
                phase=TestPhase.LATENCY_TEST,
                status=status,
                message=message,
                value=f"{avg_ms:.2f}ms",
                threshold=f"<{THRESHOLDS['latency_pass']}ms",
                duration_ms=(time.time() - start) * 1000,
                details={
                    'min_ms': min_ms, 'avg_ms': avg_ms, 'max_ms': max_ms,
                    'jitter_ms': jitter, 'loss_pct': loss_pct, 'samples': len(samples)
                },
            )

        except subprocess.TimeoutExpired:
            return TestResult(
                phase=TestPhase.LATENCY_TEST,
                status=TestStatus.FAIL,
                message="Ping timeout",
                duration_ms=(time.time() - start) * 1000,
            )
        except Exception as e:
            return TestResult(
                phase=TestPhase.LATENCY_TEST,
                status=TestStatus.FAIL,
                message=f"Ping error: {str(e)}",
                duration_ms=(time.time() - start) * 1000,
            )

    def _run_iperf_streaming(self, reverse: bool = False, duration: int = 10,
                              data_type: str = 'throughput') -> Dict:
        """Run iperf3 with per-second streaming callbacks."""
        # Use -i 1 for per-second interval reports
        cmd = ['iperf3', '-c', self.agent_ip, '-t', str(duration), '-J', '-i', '1']
        if reverse:
            cmd.append('-R')

        samples = []

        try:
            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )

            # Collect all output (iperf3 -J outputs complete JSON at end)
            output, stderr = process.communicate(timeout=duration + 30)

            if process.returncode == 0:
                data = json.loads(output)

                # Emit per-interval samples for live plotting
                intervals = data.get('intervals', [])
                for interval in intervals:
                    streams = interval.get('streams', [])
                    if streams:
                        # Sum all streams for this interval
                        total_bps = sum(s.get('bits_per_second', 0) for s in streams)
                        mbps = total_bps / 1_000_000
                        samples.append(mbps)

                        if not self.cancelled:
                            self._emit_data(data_type, mbps)

                # Get final summary
                end = data.get('end', {})
                if reverse:
                    stream = end.get('sum_received', end.get('sum_sent', {}))
                else:
                    stream = end.get('sum_sent', {})

                return {
                    'bits_per_second': stream.get('bits_per_second', 0),
                    'bytes': stream.get('bytes', 0),
                    'retransmits': stream.get('retransmits', 0),
                    'samples': samples,
                    'success': True,
                }

        except subprocess.TimeoutExpired:
            process.kill()
        except Exception as e:
            pass

        return {'success': False, 'error': 'iperf3 failed', 'samples': samples}

    def _run_iperf(self, reverse: bool = False, duration: int = 10) -> Dict:
        """Run iperf3 test (non-streaming, for compatibility)."""
        cmd = ['iperf3', '-c', self.agent_ip, '-t', str(duration), '-J']
        if reverse:
            cmd.append('-R')

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=duration + 30)
            if result.returncode == 0:
                data = json.loads(result.stdout)
                end = data.get('end', {})

                if reverse:
                    stream = end.get('sum_received', end.get('sum_sent', {}))
                else:
                    stream = end.get('sum_sent', {})

                return {
                    'bits_per_second': stream.get('bits_per_second', 0),
                    'bytes': stream.get('bytes', 0),
                    'retransmits': stream.get('retransmits', 0),
                    'success': True,
                }
        except Exception as e:
            pass

        return {'success': False, 'error': 'iperf3 failed'}

    def _test_throughput_tx(self) -> TestResult:
        """Test 4: Measure TX throughput with live streaming."""
        start = time.time()

        result = self._run_iperf_streaming(reverse=False, duration=10, data_type='throughput_tx')

        if not result.get('success'):
            return TestResult(
                phase=TestPhase.THROUGHPUT_TX,
                status=TestStatus.FAIL,
                message="iperf3 failed",
                duration_ms=(time.time() - start) * 1000,
            )

        mbps = result['bits_per_second'] / 1_000_000
        self.report.throughput_tx_mbps = mbps

        # Calculate % of link speed
        link_speed = self.report.link_info.speed if self.report.link_info else 100
        pct = (mbps / link_speed) * 100

        if pct >= THRESHOLDS['throughput_pass']:
            status = TestStatus.PASS
        elif pct >= THRESHOLDS['throughput_warn']:
            status = TestStatus.WARN
        else:
            status = TestStatus.FAIL

        return TestResult(
            phase=TestPhase.THROUGHPUT_TX,
            status=status,
            message=f"TX: {mbps:.1f} Mbps ({pct:.0f}%)",
            value=f"{mbps:.1f} Mbps",
            threshold=f">{THRESHOLDS['throughput_pass']}%",
            duration_ms=(time.time() - start) * 1000,
            details={'mbps': mbps, 'retransmits': result.get('retransmits', 0),
                     'samples': result.get('samples', [])},
        )

    def _test_throughput_rx(self) -> TestResult:
        """Test 5: Measure RX throughput with live streaming."""
        start = time.time()

        result = self._run_iperf_streaming(reverse=True, duration=10, data_type='throughput_rx')

        if not result.get('success'):
            return TestResult(
                phase=TestPhase.THROUGHPUT_RX,
                status=TestStatus.FAIL,
                message="iperf3 failed",
                duration_ms=(time.time() - start) * 1000,
            )

        mbps = result['bits_per_second'] / 1_000_000
        self.report.throughput_rx_mbps = mbps

        link_speed = self.report.link_info.speed if self.report.link_info else 100
        pct = (mbps / link_speed) * 100

        if pct >= THRESHOLDS['throughput_pass']:
            status = TestStatus.PASS
        elif pct >= THRESHOLDS['throughput_warn']:
            status = TestStatus.WARN
        else:
            status = TestStatus.FAIL

        return TestResult(
            phase=TestPhase.THROUGHPUT_RX,
            status=status,
            message=f"RX: {mbps:.1f} Mbps ({pct:.0f}%)",
            value=f"{mbps:.1f} Mbps",
            threshold=f">{THRESHOLDS['throughput_pass']}%",
            duration_ms=(time.time() - start) * 1000,
            details={'mbps': mbps, 'samples': result.get('samples', [])},
        )

    def _test_stress(self) -> TestResult:
        """Test 6: Bidirectional stress test with live streaming."""
        start = time.time()

        tx_samples = []
        rx_samples = []

        try:
            # Use -i 1 for per-second interval reports
            cmd = ['iperf3', '-c', self.agent_ip, '-t', '15', '--bidir', '-J', '-i', '1']
            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )

            output, stderr = process.communicate(timeout=45)

            if process.returncode != 0:
                return TestResult(
                    phase=TestPhase.STRESS_TEST,
                    status=TestStatus.FAIL,
                    message="Stress test failed",
                    duration_ms=(time.time() - start) * 1000,
                )

            data = json.loads(output)

            # Emit per-interval samples for live plotting
            intervals = data.get('intervals', [])
            for interval in intervals:
                streams = interval.get('streams', [])
                if streams:
                    # In bidir mode, typically stream 0 is TX, stream 1 is RX
                    interval_tx = 0
                    interval_rx = 0
                    for i, stream in enumerate(streams):
                        mbps = stream.get('bits_per_second', 0) / 1_000_000
                        if i % 2 == 0:
                            interval_tx += mbps
                        else:
                            interval_rx += mbps

                    tx_samples.append(interval_tx)
                    rx_samples.append(interval_rx)

                    if not self.cancelled:
                        self._emit_data('stress_tx', interval_tx)
                        self._emit_data('stress_rx', interval_rx)

            # Extract final bidirectional results
            end = data.get('end', {})
            streams = end.get('streams', [])

            total_tx = 0
            total_rx = 0

            for stream in streams:
                sender = stream.get('sender', {})
                receiver = stream.get('receiver', {})
                total_tx += sender.get('bits_per_second', 0)
                total_rx += receiver.get('bits_per_second', 0)

            tx_mbps = total_tx / 1_000_000
            rx_mbps = total_rx / 1_000_000

            return TestResult(
                phase=TestPhase.STRESS_TEST,
                status=TestStatus.PASS,
                message=f"Bidir: TX {tx_mbps:.0f} + RX {rx_mbps:.0f} Mbps",
                value=f"{tx_mbps + rx_mbps:.0f} Mbps",
                duration_ms=(time.time() - start) * 1000,
                details={'tx_mbps': tx_mbps, 'rx_mbps': rx_mbps,
                         'tx_samples': tx_samples, 'rx_samples': rx_samples},
            )

        except subprocess.TimeoutExpired:
            process.kill()
            return TestResult(
                phase=TestPhase.STRESS_TEST,
                status=TestStatus.FAIL,
                message="Stress test timeout",
                duration_ms=(time.time() - start) * 1000,
            )

    def _check_errors(self) -> TestResult:
        """Test 7: Check error counters."""
        start = time.time()

        self.report.stats_after = self.diag.get_nic_stats()
        delta = self.report.stats_after.delta(self.report.stats_before)

        # Emit error stats for live display
        self._emit_data('error_stats', {
            'before': self.report.stats_before,
            'after': self.report.stats_after,
            'delta': delta,
        })

        errors = []
        if delta.rx_crc_errors > 0:
            errors.append(f"CRC:{delta.rx_crc_errors}")
        if delta.rx_frame_errors > 0:
            errors.append(f"Frame:{delta.rx_frame_errors}")
        if delta.rx_fifo_errors > 0:
            errors.append(f"FIFO:{delta.rx_fifo_errors}")
        if delta.collisions > 0:
            errors.append(f"Coll:{delta.collisions}")

        self.report.error_count = (
            delta.rx_crc_errors + delta.rx_frame_errors +
            delta.rx_fifo_errors + delta.collisions
        )

        if errors:
            return TestResult(
                phase=TestPhase.ERROR_CHECK,
                status=TestStatus.FAIL,
                message=f"Errors: {', '.join(errors)}",
                value=str(self.report.error_count),
                threshold="0",
                duration_ms=(time.time() - start) * 1000,
            )

        return TestResult(
            phase=TestPhase.ERROR_CHECK,
            status=TestStatus.PASS,
            message="No errors detected",
            value="0",
            threshold="0",
            duration_ms=(time.time() - start) * 1000,
            details={
                'rx_packets': delta.rx_packets,
                'tx_packets': delta.tx_packets,
                'rx_bytes': delta.rx_bytes,
                'tx_bytes': delta.tx_bytes,
            },
        )


def start_iperf_server_on_agent(agent_ip: str, ssh_user: str = "ntrevean") -> bool:
    """Start iperf3 server on agent via SSH."""
    try:
        # Kill any existing iperf3 server
        subprocess.run(
            ['ssh', f'{ssh_user}@{agent_ip}', 'pkill iperf3 2>/dev/null; iperf3 -s -D'],
            capture_output=True, timeout=10
        )
        time.sleep(1)
        return True
    except:
        return False


if __name__ == "__main__":
    # Quick test
    print("Starting iperf server on agent...")
    start_iperf_server_on_agent("10.0.0.48")

    print("Running test sequence...")
    orch = TestOrchestrator(interface="eth0", agent_ip="192.168.100.2")

    def progress(phase, pct, msg):
        print(f"[{pct:3.0f}%] {phase.value}: {msg}")

    orch.set_progress_callback(progress)
    report = orch.run_test("TEST-001")

    print()
    print(f"Overall: {report.overall_status.value.upper()}")
    print(f"Duration: {report.duration_seconds:.1f}s")
    print()

    for r in report.results:
        icon = {'pass': '[OK]', 'fail': '[FAIL]', 'warn': '[WARN]', 'skip': '[SKIP]'}
        print(f"  {icon.get(r.status.value, '?'):6} {r.phase.value}: {r.message}")
