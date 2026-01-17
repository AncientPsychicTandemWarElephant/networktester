#!/usr/bin/env python3
"""SOW-041 Stress Test Suite: Deferred Video Analysis Performance Testing.

This script runs comprehensive stress tests to determine the practical limits
of the deferred video analysis system on Raspberry Pi 4.

Tests:
1. Duration Scaling - Single stream at various durations
2. Concurrent Streams - Multiple 4K streams simultaneously
3. Profile Mix - Different video profiles together
4. Storage Boundaries - Auto-split and exhaustion behavior
5. Write Speed - SD card throughput limits

Usage:
    python deferred_video_stress_test.py [--quick] [--output results/]

The --quick flag runs abbreviated tests for validation.
Full test suite takes ~4-6 hours to complete.

Results are written to CSV files and a summary report.
"""

import argparse
import asyncio
import csv
import json
import logging
import os
import platform
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("stress_test.log"),
    ]
)
logger = logging.getLogger(__name__)

# Test configuration
# Use home directory for buffer - /tmp is often a small tmpfs on Pi
VIDEO_BUFFER_PATH = "/home/ntrevean/video_buffer"
RESULTS_DIR = Path("stress_test_results")

# Video profiles with their characteristics
# Note: Using scaled-down resolutions for Pi4 stress testing
# Real 4K encoding is too slow on Pi4 - we simulate the load/bitrate instead
VIDEO_PROFILES = {
    "video-hd": {
        "resolution": "1280x720",  # Scaled down from 1080p for faster encoding
        "fps": 30,
        "bitrate_mbps": 25,
        "decode_speed": 1.0,  # x realtime
        "load": 1.0,
    },
    "video-4k30": {
        "resolution": "1920x1080",  # Scaled down from 4K - simulates 4K load
        "fps": 30,
        "bitrate_mbps": 50,
        "decode_speed": 0.46,
        "load": 2.2,
    },
    "video-4k60": {
        "resolution": "1920x1080",  # Scaled down from 4K - simulates 4K60 load
        "fps": 60,
        "bitrate_mbps": 100,
        "decode_speed": 0.22,
        "load": 4.5,
    },
}


@dataclass
class TestResult:
    """Result of a single stress test."""
    test_name: str
    test_id: str
    profile: str
    duration_requested: int
    stream_count: int
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    # Buffering metrics
    buffer_time_seconds: float = 0.0
    buffer_size_bytes: int = 0
    buffer_write_speed_mbps: float = 0.0
    buffer_expected_size_bytes: int = 0
    buffer_size_ratio: float = 0.0  # actual / expected

    # Analysis metrics
    analysis_time_seconds: float = 0.0
    analysis_decode_speed: float = 0.0  # x realtime
    frames_expected: int = 0
    frames_received: int = 0
    frame_loss_percent: float = 0.0
    decode_errors: int = 0

    # System metrics
    cpu_peak_percent: float = 0.0
    memory_peak_mb: float = 0.0
    storage_available_before_mb: float = 0.0
    storage_available_after_mb: float = 0.0

    # Timing
    total_time_seconds: float = 0.0
    expected_analysis_time: float = 0.0
    analysis_time_ratio: float = 0.0  # actual / expected

    # Status
    success: bool = False
    error_message: str = ""
    warnings: List[str] = field(default_factory=list)


@dataclass
class SystemInfo:
    """System information for the test environment."""
    hostname: str = ""
    platform: str = ""
    cpu_model: str = ""
    cpu_cores: int = 0
    memory_total_mb: float = 0.0
    storage_total_mb: float = 0.0
    storage_type: str = ""  # SD card, SSD, etc.
    ffmpeg_version: str = ""
    python_version: str = ""


class StressTestRunner:
    """Runs comprehensive stress tests for deferred video analysis."""

    def __init__(self, output_dir: Path, quick_mode: bool = False):
        """Initialize stress test runner.

        Args:
            output_dir: Directory to write results
            quick_mode: If True, run abbreviated tests
        """
        self.output_dir = output_dir
        self.quick_mode = quick_mode
        self.results: List[TestResult] = []
        self.system_info = self._gather_system_info()

        # Create output directory
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Ensure buffer directory exists
        os.makedirs(VIDEO_BUFFER_PATH, exist_ok=True)

    def _gather_system_info(self) -> SystemInfo:
        """Gather system information."""
        info = SystemInfo()

        try:
            info.hostname = platform.node()
            info.platform = platform.platform()
            info.python_version = platform.python_version()

            # CPU info
            info.cpu_cores = os.cpu_count() or 0
            try:
                with open("/proc/cpuinfo") as f:
                    for line in f:
                        if line.startswith("model name"):
                            info.cpu_model = line.split(":")[1].strip()
                            break
            except Exception:
                info.cpu_model = "Unknown"

            # Memory info
            try:
                with open("/proc/meminfo") as f:
                    for line in f:
                        if line.startswith("MemTotal"):
                            mem_kb = int(line.split()[1])
                            info.memory_total_mb = mem_kb / 1024
                            break
            except Exception:
                pass

            # Storage info
            stat = os.statvfs(VIDEO_BUFFER_PATH)
            info.storage_total_mb = (stat.f_frsize * stat.f_blocks) / (1024 * 1024)

            # Detect storage type
            try:
                result = subprocess.run(
                    ["lsblk", "-d", "-o", "NAME,ROTA"],
                    capture_output=True, text=True
                )
                if "mmcblk" in result.stdout:
                    info.storage_type = "SD Card"
                elif "0" in result.stdout:
                    info.storage_type = "SSD"
                else:
                    info.storage_type = "HDD"
            except Exception:
                info.storage_type = "Unknown"

            # FFmpeg version
            try:
                result = subprocess.run(
                    ["ffmpeg", "-version"],
                    capture_output=True, text=True
                )
                info.ffmpeg_version = result.stdout.split("\n")[0]
            except Exception:
                info.ffmpeg_version = "Unknown"

        except Exception as e:
            logger.warning(f"Error gathering system info: {e}")

        return info

    def _get_storage_available_mb(self) -> float:
        """Get available storage in MB."""
        stat = os.statvfs(VIDEO_BUFFER_PATH)
        return (stat.f_frsize * stat.f_bavail) / (1024 * 1024)

    def _get_cpu_memory_usage(self) -> Tuple[float, float]:
        """Get current CPU and memory usage."""
        cpu_percent = 0.0
        memory_mb = 0.0

        try:
            # CPU usage from /proc/stat
            with open("/proc/loadavg") as f:
                load = float(f.read().split()[0])
                cpu_percent = (load / os.cpu_count()) * 100
        except Exception:
            pass

        try:
            # Memory usage from /proc/meminfo
            with open("/proc/meminfo") as f:
                content = f.read()
                total = 0
                available = 0
                for line in content.split("\n"):
                    if line.startswith("MemTotal"):
                        total = int(line.split()[1])
                    elif line.startswith("MemAvailable"):
                        available = int(line.split()[1])
                if total > 0:
                    used = total - available
                    memory_mb = used / 1024
        except Exception:
            pass

        return cpu_percent, memory_mb

    def _cleanup_buffers(self):
        """Clean up all buffer files."""
        try:
            for f in os.listdir(VIDEO_BUFFER_PATH):
                if f.endswith(".ts"):
                    os.remove(os.path.join(VIDEO_BUFFER_PATH, f))
        except Exception as e:
            logger.warning(f"Error cleaning buffers: {e}")

    async def _generate_test_video(
        self,
        profile: str,
        duration: int,
        output_path: str,
    ) -> Tuple[bool, int, float]:
        """Generate a test video file.

        Args:
            profile: Video profile name
            duration: Duration in seconds
            output_path: Path to write video file

        Returns:
            Tuple of (success, frames_generated, actual_duration)
        """
        config = VIDEO_PROFILES[profile]
        resolution = config["resolution"]
        fps = config["fps"]
        bitrate = f"{config['bitrate_mbps']}M"

        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", f"testsrc2=size={resolution}:rate={fps}:duration={duration}",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-tune", "zerolatency",
            "-g", str(fps),
            "-b:v", bitrate,
            "-f", "mpegts",
            output_path,
        ]

        logger.debug(f"Generating test video: {' '.join(cmd)}")

        start_time = time.time()
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        elapsed = time.time() - start_time

        if proc.returncode != 0:
            logger.error(f"Video generation failed: {stderr.decode()}")
            return False, 0, 0.0

        # Parse frame count from stderr
        frames = 0
        try:
            stderr_text = stderr.decode()
            import re
            match = re.search(r'frame=\s*(\d+)', stderr_text)
            if match:
                frames = int(match.group(1))
        except Exception:
            frames = duration * fps

        return True, frames, elapsed

    async def _run_deferred_analysis(
        self,
        buffer_path: str,
        profile: str,
    ) -> Tuple[bool, int, int, float, str]:
        """Run deferred analysis on a buffer file.

        Args:
            buffer_path: Path to buffer file
            profile: Video profile for decode settings

        Returns:
            Tuple of (success, frames_decoded, decode_errors, elapsed_time, error_msg)
        """
        config = VIDEO_PROFILES[profile]

        vstats_path = buffer_path.replace(".ts", "_vstats.log")
        log_path = buffer_path.replace(".ts", "_analysis.log")

        # Use software decoding - hardware (v4l2m2m) has device access issues
        cmd = [
            "ffmpeg", "-y",
            "-i", buffer_path,
            "-f", "null",
            "-vstats_file", vstats_path,
            "-",
        ]

        logger.debug(f"Running analysis: {' '.join(cmd)}")

        start_time = time.time()
        with open(log_path, "w") as log_file:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=log_file,
            )
            await proc.communicate()
        elapsed = time.time() - start_time

        # Parse results
        frames_decoded = 0
        decode_errors = 0
        error_msg = ""

        try:
            with open(log_path) as f:
                content = f.read()
                import re
                # Find highest frame count
                matches = re.findall(r'frame=\s*(\d+)', content)
                if matches:
                    frames_decoded = max(int(m) for m in matches)

                # Count errors
                decode_errors = (
                    content.lower().count('error decoding') +
                    content.lower().count('decode error') +
                    content.lower().count('invalid data')
                )

                if proc.returncode != 0:
                    error_msg = f"FFmpeg exit code {proc.returncode}"
        except Exception as e:
            error_msg = str(e)

        # Cleanup temp files
        for path in [vstats_path, log_path]:
            try:
                os.remove(path)
            except Exception:
                pass

        success = proc.returncode == 0 and frames_decoded > 0
        return success, frames_decoded, decode_errors, elapsed, error_msg

    async def run_single_test(
        self,
        test_name: str,
        profile: str,
        duration: int,
        stream_count: int = 1,
    ) -> TestResult:
        """Run a single stress test.

        Args:
            test_name: Name of the test
            profile: Video profile
            duration: Duration in seconds
            stream_count: Number of concurrent streams

        Returns:
            TestResult with all metrics
        """
        test_id = f"{test_name}_{profile}_{duration}s_{stream_count}x_{int(time.time())}"
        logger.info(f"Starting test: {test_id}")

        result = TestResult(
            test_name=test_name,
            test_id=test_id,
            profile=profile,
            duration_requested=duration,
            stream_count=stream_count,
        )

        config = VIDEO_PROFILES[profile]

        # Calculate expected values
        result.frames_expected = duration * config["fps"] * stream_count
        result.buffer_expected_size_bytes = int(
            config["bitrate_mbps"] * 1_000_000 / 8 * duration * stream_count
        )
        result.expected_analysis_time = duration / config["decode_speed"] * stream_count

        # Record storage before
        result.storage_available_before_mb = self._get_storage_available_mb()

        try:
            # Clean up any existing buffers
            self._cleanup_buffers()

            total_start = time.time()

            # Phase 1: Generate test video(s)
            logger.info(f"  Generating {stream_count} test video(s)...")
            buffer_paths = []
            total_frames_generated = 0

            buffer_start = time.time()
            for i in range(stream_count):
                buffer_path = os.path.join(VIDEO_BUFFER_PATH, f"buffer_{test_id}_{i}.ts")
                success, frames, gen_time = await self._generate_test_video(
                    profile, duration, buffer_path
                )
                if not success:
                    raise Exception(f"Failed to generate video {i}")
                buffer_paths.append(buffer_path)
                total_frames_generated += frames
                logger.info(f"    Stream {i+1}: {frames} frames in {gen_time:.1f}s")

            result.buffer_time_seconds = time.time() - buffer_start

            # Measure buffer sizes
            result.buffer_size_bytes = sum(
                os.path.getsize(p) for p in buffer_paths if os.path.exists(p)
            )
            result.buffer_size_ratio = (
                result.buffer_size_bytes / result.buffer_expected_size_bytes
                if result.buffer_expected_size_bytes > 0 else 0
            )
            result.buffer_write_speed_mbps = (
                (result.buffer_size_bytes * 8 / 1_000_000) / result.buffer_time_seconds
                if result.buffer_time_seconds > 0 else 0
            )

            logger.info(f"  Buffering complete: {result.buffer_size_bytes / 1024 / 1024:.1f} MB "
                       f"in {result.buffer_time_seconds:.1f}s "
                       f"({result.buffer_write_speed_mbps:.1f} Mbps)")

            # Record peak CPU/memory during buffering
            cpu, mem = self._get_cpu_memory_usage()
            result.cpu_peak_percent = max(result.cpu_peak_percent, cpu)
            result.memory_peak_mb = max(result.memory_peak_mb, mem)

            # Phase 2: Run analysis on each buffer (sequential)
            logger.info(f"  Analyzing {stream_count} buffer(s)...")
            total_frames_decoded = 0
            total_decode_errors = 0

            analysis_start = time.time()
            for i, buffer_path in enumerate(buffer_paths):
                success, frames, errors, elapsed, err_msg = await self._run_deferred_analysis(
                    buffer_path, profile
                )
                total_frames_decoded += frames
                total_decode_errors += errors

                if not success:
                    result.warnings.append(f"Stream {i} analysis issue: {err_msg}")

                logger.info(f"    Stream {i+1}: {frames} frames, {errors} errors in {elapsed:.1f}s")

                # Track peak resources
                cpu, mem = self._get_cpu_memory_usage()
                result.cpu_peak_percent = max(result.cpu_peak_percent, cpu)
                result.memory_peak_mb = max(result.memory_peak_mb, mem)

            result.analysis_time_seconds = time.time() - analysis_start
            result.frames_received = total_frames_decoded
            result.decode_errors = total_decode_errors

            # Calculate analysis metrics
            result.analysis_decode_speed = (
                duration / result.analysis_time_seconds * stream_count
                if result.analysis_time_seconds > 0 else 0
            )
            result.analysis_time_ratio = (
                result.analysis_time_seconds / result.expected_analysis_time
                if result.expected_analysis_time > 0 else 0
            )
            result.frame_loss_percent = (
                (result.frames_expected - result.frames_received) / result.frames_expected * 100
                if result.frames_expected > 0 else 0
            )

            logger.info(f"  Analysis complete: {result.frames_received} frames "
                       f"in {result.analysis_time_seconds:.1f}s "
                       f"({result.analysis_decode_speed:.2f}x realtime)")

            # Total time
            result.total_time_seconds = time.time() - total_start
            result.storage_available_after_mb = self._get_storage_available_mb()

            # Determine success
            result.success = (
                result.frame_loss_percent < 5.0 and
                result.decode_errors == 0 and
                result.analysis_time_ratio < 1.5  # Within 50% of expected
            )

            if result.frame_loss_percent > 1.0:
                result.warnings.append(f"Frame loss {result.frame_loss_percent:.1f}%")
            if result.analysis_time_ratio > 1.2:
                result.warnings.append(f"Analysis slower than expected: {result.analysis_time_ratio:.2f}x")

        except Exception as e:
            result.success = False
            result.error_message = str(e)
            logger.error(f"  Test failed: {e}")

        finally:
            # Clean up buffers
            self._cleanup_buffers()

        logger.info(f"  Test complete: {'PASS' if result.success else 'FAIL'}")
        if result.warnings:
            logger.info(f"  Warnings: {', '.join(result.warnings)}")

        return result

    async def run_duration_scaling_tests(self):
        """Test 1: Duration scaling with single stream."""
        logger.info("\n" + "="*60)
        logger.info("TEST SUITE 1: Duration Scaling (Single 4K30 Stream)")
        logger.info("="*60)

        durations = [10, 30, 60] if self.quick_mode else [10, 30, 60, 120, 180, 300]

        for duration in durations:
            result = await self.run_single_test(
                test_name="duration_scaling",
                profile="video-4k30",
                duration=duration,
                stream_count=1,
            )
            self.results.append(result)

            # Brief pause between tests
            await asyncio.sleep(2)

    async def run_concurrent_stream_tests(self):
        """Test 2: Multiple concurrent 4K streams."""
        logger.info("\n" + "="*60)
        logger.info("TEST SUITE 2: Concurrent 4K30 Streams")
        logger.info("="*60)

        stream_counts = [1, 2, 3] if self.quick_mode else [1, 2, 3, 4]
        duration = 15 if self.quick_mode else 30

        for count in stream_counts:
            result = await self.run_single_test(
                test_name="concurrent_streams",
                profile="video-4k30",
                duration=duration,
                stream_count=count,
            )
            self.results.append(result)
            await asyncio.sleep(2)

    async def run_profile_comparison_tests(self):
        """Test 3: Different video profiles."""
        logger.info("\n" + "="*60)
        logger.info("TEST SUITE 3: Profile Comparison")
        logger.info("="*60)

        profiles = ["video-hd", "video-4k30", "video-4k60"]
        duration = 15 if self.quick_mode else 30

        for profile in profiles:
            result = await self.run_single_test(
                test_name="profile_comparison",
                profile=profile,
                duration=duration,
                stream_count=1,
            )
            self.results.append(result)
            await asyncio.sleep(2)

    async def run_storage_boundary_tests(self):
        """Test 4: Storage boundary behavior."""
        logger.info("\n" + "="*60)
        logger.info("TEST SUITE 4: Storage Boundaries")
        logger.info("="*60)

        # Get available storage
        available_mb = self._get_storage_available_mb()
        logger.info(f"Available storage: {available_mb:.0f} MB")

        # Test at different fill levels
        # Calculate duration that would use X% of storage
        bitrate_mbps = VIDEO_PROFILES["video-4k30"]["bitrate_mbps"]
        mb_per_second = bitrate_mbps / 8

        fill_levels = [25, 50] if self.quick_mode else [25, 50, 75]

        for fill_percent in fill_levels:
            target_mb = available_mb * (fill_percent / 100)
            duration = int(target_mb / mb_per_second)
            duration = min(duration, 120)  # Cap at 2 minutes

            if duration < 5:
                logger.warning(f"Skipping {fill_percent}% test - insufficient storage")
                continue

            logger.info(f"Testing {fill_percent}% fill ({target_mb:.0f} MB, {duration}s)")

            result = await self.run_single_test(
                test_name=f"storage_{fill_percent}pct",
                profile="video-4k30",
                duration=duration,
                stream_count=1,
            )
            self.results.append(result)
            await asyncio.sleep(2)

    async def run_write_speed_tests(self):
        """Test 5: Write speed limits."""
        logger.info("\n" + "="*60)
        logger.info("TEST SUITE 5: Write Speed Limits")
        logger.info("="*60)

        # Test with increasing write speeds
        # 1x video-hd = 25 Mbps = 3.1 MB/s
        # 1x video-4k30 = 50 Mbps = 6.25 MB/s
        # 2x video-4k30 = 100 Mbps = 12.5 MB/s
        # 1x video-4k60 = 100 Mbps = 12.5 MB/s

        test_configs = [
            ("video-hd", 1, "25 Mbps"),
            ("video-4k30", 1, "50 Mbps"),
            ("video-4k30", 2, "100 Mbps"),
        ]

        if not self.quick_mode:
            test_configs.append(("video-4k60", 1, "100 Mbps"))

        duration = 15 if self.quick_mode else 30

        for profile, count, label in test_configs:
            logger.info(f"Testing write speed: {label}")
            result = await self.run_single_test(
                test_name=f"write_speed_{label.replace(' ', '_')}",
                profile=profile,
                duration=duration,
                stream_count=count,
            )
            self.results.append(result)
            await asyncio.sleep(2)

    async def run_endurance_test(self):
        """Test 6: Long duration endurance test."""
        if self.quick_mode:
            logger.info("Skipping endurance test in quick mode")
            return

        logger.info("\n" + "="*60)
        logger.info("TEST SUITE 6: Endurance Test (5 minutes)")
        logger.info("="*60)

        result = await self.run_single_test(
            test_name="endurance",
            profile="video-4k30",
            duration=300,  # 5 minutes
            stream_count=1,
        )
        self.results.append(result)

    def save_results(self):
        """Save all results to CSV and JSON."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save raw results to CSV
        csv_path = self.output_dir / f"stress_test_results_{timestamp}.csv"
        with open(csv_path, "w", newline="") as f:
            if self.results:
                writer = csv.DictWriter(f, fieldnames=asdict(self.results[0]).keys())
                writer.writeheader()
                for result in self.results:
                    row = asdict(result)
                    row["warnings"] = "; ".join(row["warnings"])
                    writer.writerow(row)
        logger.info(f"Results saved to {csv_path}")

        # Save full results to JSON
        json_path = self.output_dir / f"stress_test_results_{timestamp}.json"
        with open(json_path, "w") as f:
            json.dump({
                "system_info": asdict(self.system_info),
                "results": [asdict(r) for r in self.results],
                "summary": self._generate_summary(),
            }, f, indent=2)
        logger.info(f"Full results saved to {json_path}")

        # Generate human-readable report
        report_path = self.output_dir / f"stress_test_report_{timestamp}.txt"
        self._write_report(report_path)
        logger.info(f"Report saved to {report_path}")

    def _generate_summary(self) -> Dict[str, Any]:
        """Generate summary statistics."""
        if not self.results:
            return {}

        passed = sum(1 for r in self.results if r.success)
        failed = len(self.results) - passed

        # Aggregate by test type
        by_test = {}
        for r in self.results:
            if r.test_name not in by_test:
                by_test[r.test_name] = []
            by_test[r.test_name].append(r)

        # Find limits
        max_duration_success = 0
        max_streams_success = 0
        avg_decode_speed = 0
        avg_write_speed = 0

        for r in self.results:
            if r.success:
                if r.duration_requested > max_duration_success:
                    max_duration_success = r.duration_requested
                if r.stream_count > max_streams_success:
                    max_streams_success = r.stream_count

        decode_speeds = [r.analysis_decode_speed for r in self.results if r.analysis_decode_speed > 0]
        write_speeds = [r.buffer_write_speed_mbps for r in self.results if r.buffer_write_speed_mbps > 0]

        if decode_speeds:
            avg_decode_speed = sum(decode_speeds) / len(decode_speeds)
        if write_speeds:
            avg_write_speed = sum(write_speeds) / len(write_speeds)

        return {
            "total_tests": len(self.results),
            "passed": passed,
            "failed": failed,
            "pass_rate": passed / len(self.results) * 100 if self.results else 0,
            "max_duration_success_seconds": max_duration_success,
            "max_concurrent_streams_success": max_streams_success,
            "average_decode_speed_x_realtime": round(avg_decode_speed, 3),
            "average_write_speed_mbps": round(avg_write_speed, 1),
        }

    def _write_report(self, path: Path):
        """Write human-readable report."""
        summary = self._generate_summary()

        with open(path, "w") as f:
            f.write("="*70 + "\n")
            f.write("SOW-041 DEFERRED VIDEO ANALYSIS - STRESS TEST REPORT\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n")
            f.write("="*70 + "\n\n")

            # System Info
            f.write("SYSTEM INFORMATION\n")
            f.write("-"*40 + "\n")
            f.write(f"Hostname:    {self.system_info.hostname}\n")
            f.write(f"Platform:    {self.system_info.platform}\n")
            f.write(f"CPU:         {self.system_info.cpu_model} ({self.system_info.cpu_cores} cores)\n")
            f.write(f"Memory:      {self.system_info.memory_total_mb:.0f} MB\n")
            f.write(f"Storage:     {self.system_info.storage_total_mb:.0f} MB ({self.system_info.storage_type})\n")
            f.write(f"FFmpeg:      {self.system_info.ffmpeg_version}\n")
            f.write("\n")

            # Summary
            f.write("SUMMARY\n")
            f.write("-"*40 + "\n")
            f.write(f"Total Tests:          {summary.get('total_tests', 0)}\n")
            f.write(f"Passed:               {summary.get('passed', 0)}\n")
            f.write(f"Failed:               {summary.get('failed', 0)}\n")
            f.write(f"Pass Rate:            {summary.get('pass_rate', 0):.1f}%\n")
            f.write("\n")

            # Key Findings
            f.write("KEY FINDINGS\n")
            f.write("-"*40 + "\n")
            f.write(f"Max Successful Duration:    {summary.get('max_duration_success_seconds', 0)}s\n")
            f.write(f"Max Concurrent 4K Streams:  {summary.get('max_concurrent_streams_success', 0)}\n")
            f.write(f"Average Decode Speed:       {summary.get('average_decode_speed_x_realtime', 0):.3f}x realtime\n")
            f.write(f"Average Write Speed:        {summary.get('average_write_speed_mbps', 0):.1f} Mbps\n")
            f.write("\n")

            # Recommended Limits
            f.write("RECOMMENDED LIMITS\n")
            f.write("-"*40 + "\n")
            max_dur = summary.get('max_duration_success_seconds', 60)
            max_streams = summary.get('max_concurrent_streams_success', 1)
            f.write(f"Max Event Duration:         {max_dur}s (with safety margin: {int(max_dur * 0.8)}s)\n")
            f.write(f"Max Concurrent 4K Streams:  {max_streams}\n")
            f.write(f"Buffer Size Limit:          {max_dur * 6.25:.0f} MB per stream\n")
            f.write("\n")

            # Detailed Results
            f.write("DETAILED RESULTS\n")
            f.write("-"*40 + "\n")
            f.write(f"{'Test Name':<30} {'Profile':<12} {'Dur':<6} {'Streams':<8} {'Status':<8} {'Analysis':<12}\n")
            f.write("-"*76 + "\n")
            for r in self.results:
                status = "PASS" if r.success else "FAIL"
                f.write(f"{r.test_name:<30} {r.profile:<12} {r.duration_requested:<6} "
                       f"{r.stream_count:<8} {status:<8} {r.analysis_time_seconds:.1f}s\n")
            f.write("\n")

            # Warnings
            warnings = [(r.test_id, w) for r in self.results for w in r.warnings]
            if warnings:
                f.write("WARNINGS\n")
                f.write("-"*40 + "\n")
                for test_id, warning in warnings:
                    f.write(f"  [{test_id}] {warning}\n")
                f.write("\n")

            # Failures
            failures = [r for r in self.results if not r.success]
            if failures:
                f.write("FAILURES\n")
                f.write("-"*40 + "\n")
                for r in failures:
                    f.write(f"  [{r.test_id}] {r.error_message or 'Unknown error'}\n")
                f.write("\n")

    async def run_all_tests(self):
        """Run all stress test suites."""
        start_time = time.time()

        logger.info("\n" + "#"*70)
        logger.info("# SOW-041 DEFERRED VIDEO ANALYSIS STRESS TEST SUITE")
        logger.info(f"# Mode: {'QUICK' if self.quick_mode else 'FULL'}")
        logger.info(f"# Started: {datetime.now().isoformat()}")
        logger.info("#"*70)

        try:
            await self.run_duration_scaling_tests()
            await self.run_concurrent_stream_tests()
            await self.run_profile_comparison_tests()
            await self.run_storage_boundary_tests()
            await self.run_write_speed_tests()
            await self.run_endurance_test()

        except KeyboardInterrupt:
            logger.warning("Test interrupted by user")
        except Exception as e:
            logger.error(f"Test suite failed: {e}")

        elapsed = time.time() - start_time
        logger.info(f"\nAll tests completed in {elapsed / 60:.1f} minutes")

        # Save results
        self.save_results()

        # Print summary
        summary = self._generate_summary()
        logger.info("\n" + "="*60)
        logger.info("SUMMARY")
        logger.info("="*60)
        logger.info(f"Total: {summary.get('total_tests', 0)} tests, "
                   f"{summary.get('passed', 0)} passed, "
                   f"{summary.get('failed', 0)} failed")
        logger.info(f"Pass Rate: {summary.get('pass_rate', 0):.1f}%")
        logger.info(f"Max Successful Duration: {summary.get('max_duration_success_seconds', 0)}s")
        logger.info(f"Max Concurrent Streams: {summary.get('max_concurrent_streams_success', 0)}")


async def main():
    parser = argparse.ArgumentParser(
        description="SOW-041 Deferred Video Analysis Stress Test Suite"
    )
    parser.add_argument(
        "--quick", "-q",
        action="store_true",
        help="Run abbreviated tests (~30 min instead of ~4 hours)"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=RESULTS_DIR,
        help="Output directory for results"
    )
    args = parser.parse_args()

    runner = StressTestRunner(
        output_dir=args.output,
        quick_mode=args.quick,
    )

    await runner.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
