"""Tests for iperf3 simulator."""

import pytest

from mock_agent.config import MockAgentConfig
from mock_agent.iperf3_simulator import generate_iperf3_result, generate_iperf3_error


class TestIperf3ResultGenerator:
    """Tests for iperf3 result generation."""

    def test_generate_tcp_result_structure(self):
        """Test that TCP result has correct structure."""
        result = generate_iperf3_result(duration_seconds=5, protocol="tcp")

        assert "start" in result
        assert "intervals" in result
        assert "end" in result
        assert len(result["intervals"]) == 5

    def test_generate_udp_result_has_jitter(self):
        """Test that UDP result includes jitter metrics."""
        result = generate_iperf3_result(duration_seconds=5, protocol="udp")

        assert "sum" in result["end"]
        assert "jitter_ms" in result["end"]["sum"]
        assert "lost_percent" in result["end"]["sum"]

    def test_throughput_within_variance(self):
        """Test throughput is within configured variance."""
        config = MockAgentConfig(
            base_throughput_mbps=1000,
            throughput_variance_mbps=50,
        )
        result = generate_iperf3_result(config=config)

        throughput_mbps = result["end"]["sum_sent"]["bits_per_second"] / 1_000_000
        assert 950 <= throughput_mbps <= 1050

    def test_parallel_streams_in_output(self):
        """Test parallel streams count is in output."""
        result = generate_iperf3_result(parallel_streams=4)

        assert result["start"]["test_start"]["num_streams"] == 4

    def test_interval_count_matches_duration(self):
        """Test that interval count matches duration."""
        duration = 15
        result = generate_iperf3_result(duration_seconds=duration)

        assert len(result["intervals"]) == duration


class TestIperf3ErrorGenerator:
    """Tests for iperf3 error generation."""

    def test_connection_refused_error(self):
        """Test connection refused error."""
        error = generate_iperf3_error("connection_refused")

        assert "error" in error
        assert "Connection refused" in error["error"]

    def test_timeout_error(self):
        """Test timeout error."""
        error = generate_iperf3_error("timeout")

        assert "error" in error
        assert "timed out" in error["error"]

    def test_unknown_error_defaults_to_connection_refused(self):
        """Test unknown error type defaults to connection refused."""
        error = generate_iperf3_error("unknown_error_type")

        assert "Connection refused" in error["error"]
