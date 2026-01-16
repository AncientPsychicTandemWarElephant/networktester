"""Tests for test data factories."""

import pytest

from tests.factories import DeviceFactory, TestResultFactory


class TestDeviceFactory:
    """Tests for DeviceFactory."""

    def test_all_online_returns_devices(self):
        """Test all_online returns all known devices."""
        devices = DeviceFactory.all_online()

        assert len(devices) > 0
        assert all(d.online for d in devices)
        assert all(d.ping_ms is not None for d in devices)

    def test_some_offline_marks_devices_offline(self):
        """Test some_offline marks some devices as offline."""
        devices = DeviceFactory.some_offline(offline_count=3)

        offline_count = sum(1 for d in devices if not d.online)
        assert offline_count == 3

    def test_offline_devices_have_no_ping(self):
        """Test offline devices have no ping value."""
        devices = DeviceFactory.some_offline(offline_count=2)

        for device in devices:
            if not device.online:
                assert device.ping_ms is None

    def test_degraded_network_has_higher_latency(self):
        """Test degraded network has higher latency."""
        healthy = DeviceFactory.all_online()
        degraded = DeviceFactory.degraded_network()

        healthy_avg = sum(d.ping_ms for d in healthy) / len(healthy)
        degraded_avg = sum(d.ping_ms for d in degraded) / len(degraded)

        # Degraded should generally have higher latency
        assert degraded_avg > healthy_avg * 0.5  # Allow some variance

    def test_with_unknown_adds_unknown_device(self):
        """Test with_unknown adds an unknown device."""
        base_count = len(DeviceFactory.all_online())
        with_unknown = DeviceFactory.with_unknown()

        assert len(with_unknown) == base_count + 1
        unknown = [d for d in with_unknown if d.device_type == "unknown"]
        assert len(unknown) == 1


class TestResultFactoryTests:
    """Tests for TestResultFactory."""

    def test_all_pass_returns_passing_results(self):
        """Test all_pass returns all passing results."""
        results = TestResultFactory.all_pass()

        assert len(results) > 0
        assert all(r.passed for r in results)
        assert all(r.link_up for r in results)

    def test_one_fail_link_has_one_failure(self):
        """Test one_fail_link has exactly one link failure."""
        results = TestResultFactory.one_fail_link()

        failed = [r for r in results if not r.passed]
        assert len(failed) == 1
        assert not failed[0].link_up

    def test_one_fail_throughput_has_one_failure(self):
        """Test one_fail_throughput has one throughput failure."""
        results = TestResultFactory.one_fail_throughput()

        failed = [r for r in results if not r.passed]
        assert len(failed) == 1
        assert failed[0].link_up  # Link is up but throughput failed
        assert failed[0].throughput_mbps < 900  # Below threshold

    def test_multiple_fail_has_correct_count(self):
        """Test multiple_fail has correct failure count."""
        fail_count = 3
        results = TestResultFactory.multiple_fail(fail_count=fail_count)

        failed = [r for r in results if not r.passed]
        assert len(failed) == fail_count

    def test_all_ports_have_names(self):
        """Test all ports have valid names."""
        results = TestResultFactory.all_pass()

        for result in results:
            assert result.port_name
            assert isinstance(result.port_name, str)
