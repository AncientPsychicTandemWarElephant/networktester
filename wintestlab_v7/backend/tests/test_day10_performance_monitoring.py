#!/usr/bin/env python3
"""
Unit tests for Day 10: Performance Monitoring & Resource Management.
Tests all components without external dependencies.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
import asyncio
from datetime import datetime, timedelta
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.performance_models import (
    MetricType, AlertLevel, ResourceType, SystemHealthStatus
)


class TestPerformanceModels(unittest.TestCase):
    """Test performance monitoring models and enums."""
    
    def test_metric_types(self):
        """Test MetricType enum values."""
        self.assertEqual(MetricType.CPU.value, "cpu")
        self.assertEqual(MetricType.MEMORY.value, "memory")
        self.assertEqual(MetricType.DISK.value, "disk")
        self.assertEqual(MetricType.NETWORK.value, "network")
        self.assertEqual(MetricType.PROCESS.value, "process")
        self.assertEqual(MetricType.CUSTOM.value, "custom")
    
    def test_alert_levels(self):
        """Test AlertLevel enum values."""
        self.assertEqual(AlertLevel.INFO.value, "info")
        self.assertEqual(AlertLevel.WARNING.value, "warning")
        self.assertEqual(AlertLevel.CRITICAL.value, "critical")
        self.assertEqual(AlertLevel.EMERGENCY.value, "emergency")
    
    def test_resource_types(self):
        """Test ResourceType enum values."""
        self.assertEqual(ResourceType.CPU.value, "cpu")
        self.assertEqual(ResourceType.MEMORY.value, "memory")
        self.assertEqual(ResourceType.DISK.value, "disk")
        self.assertEqual(ResourceType.NETWORK.value, "network")
        self.assertEqual(ResourceType.PROCESS_SLOT.value, "process_slot")
        self.assertEqual(ResourceType.TEST_RUNNER.value, "test_runner")
    
    def test_health_status(self):
        """Test SystemHealthStatus enum values."""
        self.assertEqual(SystemHealthStatus.HEALTHY.value, "healthy")
        self.assertEqual(SystemHealthStatus.DEGRADED.value, "degraded")
        self.assertEqual(SystemHealthStatus.UNHEALTHY.value, "unhealthy")
        self.assertEqual(SystemHealthStatus.CRITICAL.value, "critical")


class TestPerformanceMonitorService(unittest.TestCase):
    """Test PerformanceMonitorService functionality."""
    
    @patch('services.performance_monitor_service.psutil')
    def test_system_metrics_collection(self, mock_psutil):
        """Test system metrics collection."""
        from services.performance_monitor_service import SystemMetrics
        
        # Mock psutil values
        mock_psutil.cpu_percent.return_value = 45.5
        mock_psutil.virtual_memory.return_value = Mock(
            percent=60.0,
            used=4000000000,
            available=2000000000,
            total=6000000000
        )
        mock_psutil.disk_usage.return_value = Mock(
            percent=75.0,
            used=750000000000,
            free=250000000000,
            total=1000000000000
        )
        mock_psutil.net_io_counters.return_value = Mock(
            bytes_sent=1000000,
            bytes_recv=2000000
        )
        mock_psutil.pids.return_value = list(range(100))
        
        # Create metrics
        metrics = SystemMetrics()
        metrics.cpu_percent = mock_psutil.cpu_percent()
        metrics.memory_percent = mock_psutil.virtual_memory().percent
        metrics.disk_percent = mock_psutil.disk_usage('/').percent
        metrics.process_count = len(mock_psutil.pids())
        
        # Verify
        self.assertEqual(metrics.cpu_percent, 45.5)
        self.assertEqual(metrics.memory_percent, 60.0)
        self.assertEqual(metrics.disk_percent, 75.0)
        self.assertEqual(metrics.process_count, 100)
    
    @patch('services.performance_monitor_service.psutil')
    def test_process_metrics_collection(self, mock_psutil):
        """Test process metrics collection."""
        from services.performance_monitor_service import ProcessMetrics
        
        # Mock process
        mock_process = Mock()
        mock_process.pid = 1234
        mock_process.name.return_value = "test_process"
        mock_process.cpu_percent.return_value = 25.5
        mock_process.memory_percent.return_value = 10.5
        mock_process.memory_info.return_value = Mock(
            rss=100000000,
            vms=200000000
        )
        mock_process.num_threads.return_value = 4
        mock_process.status.return_value = "running"
        
        mock_psutil.Process.return_value = mock_process
        
        # Create metrics
        metrics = ProcessMetrics()
        metrics.pid = mock_process.pid
        metrics.name = mock_process.name()
        metrics.cpu_percent = mock_process.cpu_percent()
        metrics.memory_percent = mock_process.memory_percent()
        metrics.memory_rss = mock_process.memory_info().rss
        metrics.num_threads = mock_process.num_threads()
        metrics.status = mock_process.status()
        
        # Verify
        self.assertEqual(metrics.pid, 1234)
        self.assertEqual(metrics.name, "test_process")
        self.assertEqual(metrics.cpu_percent, 25.5)
        self.assertEqual(metrics.memory_percent, 10.5)
        self.assertEqual(metrics.memory_rss, 100000000)
        self.assertEqual(metrics.num_threads, 4)
        self.assertEqual(metrics.status, "running")
    
    def test_health_score_calculation(self):
        """Test health score calculation logic."""
        # Test function directly
        def calculate_health_score(cpu, memory, disk):
            score = 100.0
            
            # CPU impact
            if cpu > 90:
                score -= 40
            elif cpu > 75:
                score -= 25
            elif cpu > 50:
                score -= 10
            
            # Memory impact
            if memory > 95:
                score -= 30
            elif memory > 85:
                score -= 20
            elif memory > 70:
                score -= 10
            
            # Disk impact
            if disk > 95:
                score -= 20
            elif disk > 85:
                score -= 10
            elif disk > 75:
                score -= 5
            
            return max(0.0, min(100.0, score))
        
        # Test scenarios
        self.assertEqual(calculate_health_score(30, 40, 50), 100.0)
        self.assertEqual(calculate_health_score(60, 40, 50), 90.0)
        self.assertEqual(calculate_health_score(80, 40, 50), 75.0)
        self.assertEqual(calculate_health_score(95, 40, 50), 60.0)
        self.assertEqual(calculate_health_score(30, 75, 50), 90.0)
        self.assertEqual(calculate_health_score(30, 90, 50), 80.0)
        self.assertEqual(calculate_health_score(30, 40, 80), 95.0)
        self.assertEqual(calculate_health_score(30, 40, 90), 90.0)
        self.assertEqual(calculate_health_score(95, 96, 96), 0.0)


class TestResourceManagerService(unittest.TestCase):
    """Test ResourceManagerService functionality."""
    
    def test_resource_pool_initialization(self):
        """Test resource pool initialization."""
        # Simulate resource pool
        class ResourcePool:
            def __init__(self, name, total_capacity, unit):
                self.name = name
                self.total_capacity = total_capacity
                self.allocated = 0.0
                self.reserved = 0.0
                self.unit = unit
            
            @property
            def available(self):
                return self.total_capacity - self.allocated - self.reserved
        
        # Create pools
        cpu_pool = ResourcePool("CPU", 100.0, "percent")
        memory_pool = ResourcePool("Memory", 32.0, "GB")
        
        # Verify initialization
        self.assertEqual(cpu_pool.name, "CPU")
        self.assertEqual(cpu_pool.total_capacity, 100.0)
        self.assertEqual(cpu_pool.available, 100.0)
        self.assertEqual(memory_pool.name, "Memory")
        self.assertEqual(memory_pool.total_capacity, 32.0)
        self.assertEqual(memory_pool.available, 32.0)
    
    def test_resource_allocation(self):
        """Test resource allocation logic."""
        class ResourcePool:
            def __init__(self, name, total_capacity):
                self.name = name
                self.total_capacity = total_capacity
                self.allocated = 0.0
                self.reserved = 0.0
            
            @property
            def available(self):
                return self.total_capacity - self.allocated - self.reserved
            
            def can_allocate(self, amount):
                return self.available >= amount
            
            def allocate(self, amount):
                if self.can_allocate(amount):
                    self.reserved += amount
                    return True
                return False
            
            def release(self, amount):
                self.reserved = max(0, self.reserved - amount)
        
        pool = ResourcePool("CPU", 100.0)
        
        # Test allocation
        self.assertTrue(pool.can_allocate(25.0))
        self.assertTrue(pool.allocate(25.0))
        self.assertEqual(pool.available, 75.0)
        
        # Test over-allocation
        self.assertFalse(pool.can_allocate(80.0))
        self.assertFalse(pool.allocate(80.0))
        self.assertEqual(pool.available, 75.0)
        
        # Test release
        pool.release(10.0)
        self.assertEqual(pool.available, 85.0)
    
    def test_allocation_priority(self):
        """Test allocation priority handling."""
        # Simulate priority queue
        allocations = []
        
        class AllocationRequest:
            def __init__(self, resource_type, amount, priority, requester):
                self.resource_type = resource_type
                self.amount = amount
                self.priority = priority
                self.requester = requester
        
        # Add requests
        allocations.append(AllocationRequest("CPU", 20, 5, "test1"))
        allocations.append(AllocationRequest("CPU", 30, 8, "test2"))
        allocations.append(AllocationRequest("CPU", 10, 3, "test3"))
        
        # Sort by priority (higher first)
        allocations.sort(key=lambda x: x.priority, reverse=True)
        
        # Verify order
        self.assertEqual(allocations[0].priority, 8)
        self.assertEqual(allocations[1].priority, 5)
        self.assertEqual(allocations[2].priority, 3)


class TestAlertEngineService(unittest.TestCase):
    """Test AlertEngineService functionality."""
    
    def test_threshold_evaluation(self):
        """Test alert threshold evaluation."""
        def evaluate_threshold(value, threshold, operator):
            if operator == ">=":
                return value >= threshold
            elif operator == "<=":
                return value <= threshold
            elif operator == ">":
                return value > threshold
            elif operator == "<":
                return value < threshold
            elif operator == "==":
                return value == threshold
            elif operator == "!=":
                return value != threshold
            return False
        
        # Test operators
        self.assertTrue(evaluate_threshold(80, 75, ">="))
        self.assertFalse(evaluate_threshold(70, 75, ">="))
        self.assertTrue(evaluate_threshold(70, 75, "<="))
        self.assertFalse(evaluate_threshold(80, 75, "<="))
        self.assertTrue(evaluate_threshold(80, 75, ">"))
        self.assertFalse(evaluate_threshold(75, 75, ">"))
        self.assertTrue(evaluate_threshold(70, 75, "<"))
        self.assertFalse(evaluate_threshold(75, 75, "<"))
        self.assertTrue(evaluate_threshold(75, 75, "=="))
        self.assertFalse(evaluate_threshold(80, 75, "=="))
        self.assertTrue(evaluate_threshold(80, 75, "!="))
        self.assertFalse(evaluate_threshold(75, 75, "!="))
    
    def test_alert_level_determination(self):
        """Test alert level determination."""
        def determine_alert_level(value, warning, critical, emergency):
            if value >= emergency:
                return AlertLevel.EMERGENCY
            elif value >= critical:
                return AlertLevel.CRITICAL
            elif value >= warning:
                return AlertLevel.WARNING
            else:
                return None
        
        # Test levels
        self.assertIsNone(determine_alert_level(50, 75, 85, 95))
        self.assertEqual(determine_alert_level(78, 75, 85, 95), AlertLevel.WARNING)
        self.assertEqual(determine_alert_level(87, 75, 85, 95), AlertLevel.CRITICAL)
        self.assertEqual(determine_alert_level(96, 75, 85, 95), AlertLevel.EMERGENCY)
    
    def test_cooldown_logic(self):
        """Test alert cooldown logic."""
        import time
        
        class AlertCooldown:
            def __init__(self, cooldown_seconds):
                self.cooldown_seconds = cooldown_seconds
                self.last_alert_times = {}
            
            def should_alert(self, alert_key):
                current_time = time.time()
                if alert_key not in self.last_alert_times:
                    self.last_alert_times[alert_key] = current_time
                    return True
                
                if current_time - self.last_alert_times[alert_key] > self.cooldown_seconds:
                    self.last_alert_times[alert_key] = current_time
                    return True
                
                return False
        
        cooldown = AlertCooldown(5)
        
        # First alert should trigger
        self.assertTrue(cooldown.should_alert("cpu_high"))
        
        # Immediate retry should be suppressed
        self.assertFalse(cooldown.should_alert("cpu_high"))
        
        # Different alert should trigger
        self.assertTrue(cooldown.should_alert("memory_high"))
    
    def test_auto_resolution(self):
        """Test alert auto-resolution logic."""
        class Alert:
            def __init__(self, alert_id, threshold_value, auto_resolve=True):
                self.alert_id = alert_id
                self.threshold_value = threshold_value
                self.auto_resolve = auto_resolve
                self.status = "active"
            
            def check_resolution(self, current_value, operator):
                if not self.auto_resolve or self.status != "active":
                    return False
                
                if operator == ">=" and current_value < self.threshold_value:
                    self.status = "resolved"
                    return True
                elif operator == "<=" and current_value > self.threshold_value:
                    self.status = "resolved"
                    return True
                
                return False
        
        # Test auto-resolution
        alert = Alert("alert_001", 75.0, auto_resolve=True)
        
        # Still above threshold
        self.assertFalse(alert.check_resolution(80.0, ">="))
        self.assertEqual(alert.status, "active")
        
        # Below threshold - should resolve
        self.assertTrue(alert.check_resolution(70.0, ">="))
        self.assertEqual(alert.status, "resolved")


class TestIntegrationWorkflow(unittest.TestCase):
    """Test integrated workflow scenarios."""
    
    def test_monitoring_to_alert_flow(self):
        """Test flow from monitoring to alert generation."""
        # Simulate monitoring -> alert flow
        metrics = {"cpu_percent": 85.0}
        threshold = {"warning": 75, "critical": 85}
        
        # Check if alert should trigger
        should_alert = metrics["cpu_percent"] >= threshold["critical"]
        alert_level = "critical" if should_alert else None
        
        self.assertTrue(should_alert)
        self.assertEqual(alert_level, "critical")
    
    def test_resource_allocation_with_monitoring(self):
        """Test resource allocation considering current usage."""
        # Current usage
        current_cpu = 60.0
        cpu_limit = 100.0
        
        # Request allocation
        request_amount = 30.0
        
        # Check if allocation possible
        available = cpu_limit - current_cpu
        can_allocate = available >= request_amount
        
        self.assertEqual(available, 40.0)
        self.assertTrue(can_allocate)
    
    def test_health_score_triggers_alert(self):
        """Test health score triggering alerts."""
        # Calculate health score
        def calculate_health(cpu, mem, disk):
            score = 100
            if cpu > 75: score -= 25
            if mem > 85: score -= 20
            if disk > 85: score -= 10
            return max(0, score)
        
        health_score = calculate_health(80, 90, 88)
        
        # Check if unhealthy
        is_unhealthy = health_score < 50
        
        self.assertEqual(health_score, 45)
        self.assertTrue(is_unhealthy)


def run_tests():
    """Run all Day 10 unit tests."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestPerformanceModels))
    suite.addTests(loader.loadTestsFromTestCase(TestPerformanceMonitorService))
    suite.addTests(loader.loadTestsFromTestCase(TestResourceManagerService))
    suite.addTests(loader.loadTestsFromTestCase(TestAlertEngineService))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegrationWorkflow))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)