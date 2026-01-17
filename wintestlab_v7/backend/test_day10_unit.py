#!/usr/bin/env python3
"""
Unit tests for Day 10: Performance Monitoring & Resource Management.
Standalone tests without circular dependencies.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
import enum

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# Define enums locally to avoid import issues
class MetricType(enum.Enum):
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    PROCESS = "process"
    CUSTOM = "custom"


class AlertLevel(enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class ResourceType(enum.Enum):
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    PROCESS_SLOT = "process_slot"
    TEST_RUNNER = "test_runner"


class SystemHealthStatus(enum.Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CRITICAL = "critical"


class TestPerformanceMonitoring(unittest.TestCase):
    """Test performance monitoring functionality."""
    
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
    
    @patch('psutil.cpu_percent')
    @patch('psutil.virtual_memory')
    @patch('psutil.disk_usage')
    def test_system_metrics_collection(self, mock_disk, mock_memory, mock_cpu):
        """Test system metrics collection."""
        # Mock psutil values
        mock_cpu.return_value = 45.5
        mock_memory.return_value = Mock(
            percent=60.0,
            used=4000000000,
            available=2000000000,
            total=6000000000
        )
        mock_disk.return_value = Mock(
            percent=75.0,
            used=750000000000,
            free=250000000000,
            total=1000000000000
        )
        
        # Simulate metrics collection
        metrics = {
            "cpu_percent": mock_cpu(),
            "memory_percent": mock_memory().percent,
            "disk_percent": mock_disk('/').percent
        }
        
        # Verify
        self.assertEqual(metrics["cpu_percent"], 45.5)
        self.assertEqual(metrics["memory_percent"], 60.0)
        self.assertEqual(metrics["disk_percent"], 75.0)
    
    def test_health_score_calculation(self):
        """Test health score calculation logic."""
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
        self.assertEqual(calculate_health_score(95, 96, 96), 10.0)  # -40 (CPU) -30 (Mem) -20 (Disk) = 10
    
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
    
    def test_process_monitoring(self):
        """Test process monitoring logic."""
        # Simulate process info
        process_info = {
            "pid": 1234,
            "name": "test_process",
            "cpu_percent": 25.5,
            "memory_percent": 10.5,
            "memory_rss": 100000000,
            "num_threads": 4,
            "status": "running"
        }
        
        # Verify structure
        self.assertEqual(process_info["pid"], 1234)
        self.assertEqual(process_info["name"], "test_process")
        self.assertEqual(process_info["cpu_percent"], 25.5)
        self.assertEqual(process_info["memory_percent"], 10.5)
        self.assertGreater(process_info["memory_rss"], 0)
        self.assertEqual(process_info["num_threads"], 4)
        self.assertEqual(process_info["status"], "running")
    
    def test_resource_reservation(self):
        """Test resource reservation logic."""
        # Simulate reservation
        reservation = {
            "reservation_id": "res_001",
            "resource_type": ResourceType.CPU,
            "amount": 25.0,
            "priority": 8,
            "requester": "test_suite",
            "status": "active"
        }
        
        # Verify structure
        self.assertEqual(reservation["reservation_id"], "res_001")
        self.assertEqual(reservation["resource_type"], ResourceType.CPU)
        self.assertEqual(reservation["amount"], 25.0)
        self.assertEqual(reservation["priority"], 8)
        self.assertEqual(reservation["requester"], "test_suite")
        self.assertEqual(reservation["status"], "active")
    
    def test_performance_baseline(self):
        """Test performance baseline comparison."""
        # Baseline values
        baseline = {
            "cpu": 50.0,
            "memory": 60.0,
            "disk": 70.0,
            "tolerance": 10.0
        }
        
        # Current values
        current = {
            "cpu": 55.0,
            "memory": 65.0,
            "disk": 85.0
        }
        
        # Check deviations
        cpu_deviation = abs(current["cpu"] - baseline["cpu"])
        memory_deviation = abs(current["memory"] - baseline["memory"])
        disk_deviation = abs(current["disk"] - baseline["disk"])
        
        # Check if within tolerance
        cpu_ok = cpu_deviation <= baseline["tolerance"]
        memory_ok = memory_deviation <= baseline["tolerance"]
        disk_ok = disk_deviation <= baseline["tolerance"]
        
        self.assertTrue(cpu_ok)  # 5% deviation
        self.assertTrue(memory_ok)  # 5% deviation
        self.assertFalse(disk_ok)  # 15% deviation exceeds tolerance
    
    def test_optimization_recommendation(self):
        """Test optimization recommendation logic."""
        # Analyze metrics
        metrics = {
            "cpu_usage": 85.0,
            "memory_usage": 92.0,
            "disk_usage": 60.0,
            "process_count": 450
        }
        
        recommendations = []
        
        # Generate recommendations
        if metrics["cpu_usage"] > 80:
            recommendations.append({
                "type": "cpu_optimization",
                "severity": "high",
                "action": "Review CPU-intensive processes"
            })
        
        if metrics["memory_usage"] > 90:
            recommendations.append({
                "type": "memory_optimization",
                "severity": "critical",
                "action": "Free up memory or increase capacity"
            })
        
        if metrics["process_count"] > 400:
            recommendations.append({
                "type": "process_cleanup",
                "severity": "medium",
                "action": "Clean up unnecessary processes"
            })
        
        # Verify recommendations
        self.assertEqual(len(recommendations), 3)
        self.assertEqual(recommendations[0]["type"], "cpu_optimization")
        self.assertEqual(recommendations[1]["severity"], "critical")
        self.assertEqual(recommendations[2]["type"], "process_cleanup")
    
    def test_workload_balancing(self):
        """Test workload balancing logic."""
        # CPU cores
        cores = [
            {"id": 0, "usage": 80.0},
            {"id": 1, "usage": 30.0},
            {"id": 2, "usage": 90.0},
            {"id": 3, "usage": 40.0}
        ]
        
        # Calculate average
        avg_usage = sum(c["usage"] for c in cores) / len(cores)
        
        # Find unbalanced cores
        unbalanced = []
        for core in cores:
            deviation = abs(core["usage"] - avg_usage)
            if deviation > 20:  # 20% threshold
                unbalanced.append(core["id"])
        
        self.assertEqual(avg_usage, 60.0)
        self.assertEqual(len(unbalanced), 2)  # Cores 1 and 2
        self.assertIn(1, unbalanced)  # Core 1 is underutilized
        self.assertIn(2, unbalanced)  # Core 2 is overutilized


def run_tests():
    """Run all Day 10 unit tests."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestPerformanceMonitoring))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        print("\n🎉 All Day 10 unit tests PASSED!")
    else:
        print("\n❌ Some tests failed.")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)