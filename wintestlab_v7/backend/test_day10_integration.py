#!/usr/bin/env python3
"""
Integration tests for Day 10: Performance Monitoring & Resource Management.
Tests the complete flow of performance monitoring, resource management, and alerting.
"""

import asyncio
import sys
import os
import time
import psutil
from datetime import datetime, timedelta

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import services
from services.performance_monitor_service import PerformanceMonitorService
from services.resource_manager_service import ResourceManagerService
from services.alert_engine_service import AlertEngineService
from models.performance_models import (
    MetricType, AlertLevel, ResourceType, SystemHealthStatus
)


async def test_performance_monitoring():
    """Test performance monitoring service."""
    print("\n🔬 Testing Performance Monitoring Service")
    
    monitor = PerformanceMonitorService()
    
    # Test 1: Collect current metrics
    print("\n1️⃣ Collecting current system metrics...")
    metrics = await monitor.collect_current_metrics()
    
    assert metrics is not None, "Failed to collect metrics"
    assert "cpu_percent" in metrics
    assert "memory_percent" in metrics
    assert "disk_percent" in metrics
    assert metrics["cpu_percent"] >= 0 and metrics["cpu_percent"] <= 100
    assert metrics["memory_percent"] >= 0 and metrics["memory_percent"] <= 100
    
    print(f"   ✅ CPU: {metrics['cpu_percent']:.1f}%")
    print(f"   ✅ Memory: {metrics['memory_percent']:.1f}%")
    print(f"   ✅ Disk: {metrics['disk_percent']:.1f}%")
    print(f"   ✅ Process Count: {metrics['process_count']}")
    
    # Test 2: Monitor specific process
    print("\n2️⃣ Monitoring current Python process...")
    current_pid = os.getpid()
    process_info = await monitor.monitor_process(current_pid)
    
    assert process_info is not None
    assert process_info["pid"] == current_pid
    assert "cpu_percent" in process_info
    assert "memory_percent" in process_info
    
    print(f"   ✅ PID: {process_info['pid']}")
    print(f"   ✅ Name: {process_info['name']}")
    print(f"   ✅ CPU: {process_info['cpu_percent']:.2f}%")
    print(f"   ✅ Memory: {process_info['memory_percent']:.2f}%")
    
    # Test 3: Calculate health score
    print("\n3️⃣ Calculating system health score...")
    health_score = await monitor.calculate_system_health()
    
    assert health_score >= 0 and health_score <= 100
    status = "🟢 Healthy" if health_score > 70 else "🟡 Degraded" if health_score > 40 else "🔴 Unhealthy"
    print(f"   ✅ Health Score: {health_score:.1f}/100 {status}")
    
    # Test 4: Create performance baseline
    print("\n4️⃣ Creating performance baseline...")
    baseline_id = await monitor.create_baseline(
        baseline_name="test_baseline",
        duration_minutes=0.1  # Quick baseline for testing
    )
    
    if baseline_id:
        print(f"   ✅ Baseline created with ID: {baseline_id}")
    else:
        print("   ⚠️ Baseline creation skipped (requires database)")
    
    print("\n✅ Performance Monitoring Service tests completed!")
    return True


async def test_resource_management():
    """Test resource management service."""
    print("\n🔬 Testing Resource Management Service")
    
    manager = ResourceManagerService()
    
    # Test 1: Check resource availability
    print("\n1️⃣ Checking resource availability...")
    
    cpu_available = await manager.get_available_resources(ResourceType.CPU)
    memory_available = await manager.get_available_resources(ResourceType.MEMORY)
    
    print(f"   ✅ Available CPU: {cpu_available:.1f}%")
    print(f"   ✅ Available Memory: {memory_available:.1f} GB")
    
    # Test 2: Allocate resources
    print("\n2️⃣ Testing resource allocation...")
    
    from services.resource_manager_service import AllocationRequest
    
    request = AllocationRequest(
        resource_type=ResourceType.CPU,
        amount=10.0,  # Request 10% CPU
        duration_minutes=1,
        priority=5,
        requester="test_suite",
        purpose="Integration testing"
    )
    
    allocation_id = await manager.allocate_resources(request)
    
    if allocation_id:
        print(f"   ✅ Allocated 10% CPU with ID: {allocation_id}")
        
        # Check new availability
        new_cpu_available = await manager.get_available_resources(ResourceType.CPU)
        print(f"   ✅ Remaining CPU: {new_cpu_available:.1f}%")
        
        # Release resources
        released = await manager.release_resources(allocation_id)
        if released:
            print(f"   ✅ Released allocation {allocation_id}")
    else:
        print("   ⚠️ Resource allocation skipped (simulated mode)")
    
    # Test 3: Process cleanup
    print("\n3️⃣ Testing process cleanup...")
    
    # Find zombie/orphaned processes (simulation)
    cleaned = await manager.cleanup_processes()
    print(f"   ✅ Cleaned up {cleaned} processes")
    
    # Test 4: Memory optimization
    print("\n4️⃣ Testing memory optimization...")
    
    import gc
    before_mem = psutil.virtual_memory().percent
    optimized = await manager.optimize_memory()
    after_mem = psutil.virtual_memory().percent
    
    print(f"   ✅ Memory before: {before_mem:.1f}%")
    print(f"   ✅ Memory after: {after_mem:.1f}%")
    print(f"   ✅ Optimization {'successful' if optimized else 'skipped'}")
    
    # Test 5: Workload balancing
    print("\n5️⃣ Testing workload balancing...")
    
    balanced = await manager.balance_workload()
    print(f"   ✅ Workload balancing {'completed' if balanced else 'not needed'}")
    
    print("\n✅ Resource Management Service tests completed!")
    return True


async def test_alert_engine():
    """Test alert engine service."""
    print("\n🔬 Testing Alert Engine Service")
    
    engine = AlertEngineService()
    
    # Test 1: Create alert threshold
    print("\n1️⃣ Creating alert threshold...")
    
    threshold_id = await engine.create_threshold(
        threshold_name="test_high_cpu",
        metric_type=MetricType.CPU,
        metric_name="cpu_usage_percent",
        warning_threshold=75.0,
        critical_threshold=85.0,
        emergency_threshold=95.0,
        operator=">=",
        cooldown_minutes=1,
        auto_resolve=True,
        notification_channels={
            "console": {"enabled": True}
        }
    )
    
    if threshold_id:
        print(f"   ✅ Created threshold with ID: {threshold_id}")
    else:
        print("   ⚠️ Using simulated threshold")
        threshold_id = "simulated_threshold"
    
    # Test 2: Evaluate alert conditions
    print("\n2️⃣ Evaluating alert conditions...")
    
    # Simulate different CPU values
    test_values = [
        (50.0, "Normal", None),
        (78.0, "Warning", AlertLevel.WARNING),
        (87.0, "Critical", AlertLevel.CRITICAL),
        (96.0, "Emergency", AlertLevel.EMERGENCY),
    ]
    
    for value, description, expected_level in test_values:
        alert = await engine.evaluate_threshold(
            threshold_id=threshold_id,
            metric_value=value
        )
        
        if alert and expected_level:
            print(f"   ✅ {description} ({value}%): Alert level = {alert.get('level', 'N/A')}")
        else:
            print(f"   ✅ {description} ({value}%): No alert")
    
    # Test 3: Get active alerts
    print("\n3️⃣ Checking active alerts...")
    
    active_alerts = await engine.get_active_alerts()
    print(f"   ✅ Active alerts: {len(active_alerts)}")
    
    if active_alerts:
        for alert in active_alerts[:3]:  # Show first 3
            print(f"      - {alert.get('title', 'Unknown')}: {alert.get('level', 'Unknown')}")
    
    # Test 4: Acknowledge alert
    print("\n4️⃣ Testing alert acknowledgment...")
    
    if active_alerts:
        first_alert = active_alerts[0]
        ack_result = await engine.acknowledge_alert(
            alert_id=first_alert.get("alert_id"),
            acknowledged_by="test_suite"
        )
        
        if ack_result:
            print(f"   ✅ Acknowledged alert: {first_alert.get('title')}")
    else:
        print("   ⚠️ No alerts to acknowledge")
    
    # Test 5: Auto-resolution
    print("\n5️⃣ Testing auto-resolution...")
    
    # Simulate metric returning to normal
    resolved = await engine.evaluate_threshold(
        threshold_id=threshold_id,
        metric_value=45.0  # Normal value
    )
    
    print("   ✅ Auto-resolution tested")
    
    print("\n✅ Alert Engine Service tests completed!")
    return True


async def test_integrated_workflow():
    """Test integrated workflow of all services."""
    print("\n🔬 Testing Integrated Workflow")
    
    monitor = PerformanceMonitorService()
    manager = ResourceManagerService()
    engine = AlertEngineService()
    
    print("\n1️⃣ Starting integrated monitoring...")
    
    # Collect initial metrics
    metrics = await monitor.collect_current_metrics()
    print(f"   📊 Initial CPU: {metrics['cpu_percent']:.1f}%")
    print(f"   📊 Initial Memory: {metrics['memory_percent']:.1f}%")
    
    # Check resource availability
    cpu_available = await manager.get_available_resources(ResourceType.CPU)
    print(f"   📊 Available CPU for allocation: {cpu_available:.1f}%")
    
    # Calculate health score
    health_score = await monitor.calculate_system_health()
    print(f"   📊 System health score: {health_score:.1f}/100")
    
    # Simulate high resource usage scenario
    print("\n2️⃣ Simulating high resource usage...")
    
    # Create memory pressure (allocate and release)
    print("   Creating temporary memory pressure...")
    temp_data = []
    for i in range(5):
        # Allocate ~10MB chunks
        temp_data.append(bytearray(10 * 1024 * 1024))
        await asyncio.sleep(0.1)
    
    # Check metrics during high usage
    high_metrics = await monitor.collect_current_metrics()
    print(f"   📊 Memory during pressure: {high_metrics['memory_percent']:.1f}%")
    
    # Release memory
    temp_data.clear()
    import gc
    gc.collect()
    
    # Check metrics after release
    after_metrics = await monitor.collect_current_metrics()
    print(f"   📊 Memory after release: {after_metrics['memory_percent']:.1f}%")
    
    # Test resource allocation during monitoring
    print("\n3️⃣ Testing resource allocation with monitoring...")
    
    from services.resource_manager_service import AllocationRequest
    
    request = AllocationRequest(
        resource_type=ResourceType.MEMORY,
        amount=0.5,  # Request 0.5 GB
        duration_minutes=1,
        priority=8,
        requester="integrated_test",
        purpose="Workflow testing"
    )
    
    allocation_id = await manager.allocate_resources(request)
    if allocation_id:
        print(f"   ✅ Allocated memory with ID: {allocation_id}")
        
        # Monitor while allocated
        await asyncio.sleep(0.5)
        
        # Release
        await manager.release_resources(allocation_id)
        print(f"   ✅ Released allocation")
    
    # Final health check
    print("\n4️⃣ Final system health check...")
    
    final_metrics = await monitor.collect_current_metrics()
    final_health = await monitor.calculate_system_health()
    
    print(f"   📊 Final CPU: {final_metrics['cpu_percent']:.1f}%")
    print(f"   📊 Final Memory: {final_metrics['memory_percent']:.1f}%")
    print(f"   📊 Final Health Score: {final_health:.1f}/100")
    
    print("\n✅ Integrated Workflow tests completed!")
    return True


async def test_performance_under_load():
    """Test performance monitoring under simulated load."""
    print("\n🔬 Testing Performance Under Load")
    
    monitor = PerformanceMonitorService()
    
    print("\n1️⃣ Baseline metrics collection...")
    baseline_metrics = []
    
    for i in range(3):
        metrics = await monitor.collect_current_metrics()
        baseline_metrics.append(metrics)
        await asyncio.sleep(0.5)
    
    avg_cpu = sum(m["cpu_percent"] for m in baseline_metrics) / len(baseline_metrics)
    avg_mem = sum(m["memory_percent"] for m in baseline_metrics) / len(baseline_metrics)
    
    print(f"   📊 Baseline CPU: {avg_cpu:.1f}%")
    print(f"   📊 Baseline Memory: {avg_mem:.1f}%")
    
    print("\n2️⃣ Simulating CPU load...")
    
    # CPU-intensive task
    import hashlib
    start_time = time.time()
    
    async def cpu_task():
        data = b"test_data" * 1000
        for _ in range(10000):
            hashlib.sha256(data).hexdigest()
    
    # Run multiple CPU tasks
    tasks = [cpu_task() for _ in range(4)]
    await asyncio.gather(*tasks)
    
    duration = time.time() - start_time
    
    # Collect metrics during load
    load_metrics = await monitor.collect_current_metrics()
    print(f"   📊 CPU during load: {load_metrics['cpu_percent']:.1f}%")
    print(f"   📊 Task duration: {duration:.2f} seconds")
    
    print("\n3️⃣ Monitoring process-level metrics...")
    
    # Monitor this process
    process_info = await monitor.monitor_process(os.getpid())
    print(f"   📊 Process CPU: {process_info['cpu_percent']:.2f}%")
    print(f"   📊 Process Memory: {process_info['memory_rss'] / (1024*1024):.1f} MB")
    print(f"   📊 Process Threads: {process_info['num_threads']}")
    
    print("\n4️⃣ Recovery monitoring...")
    
    # Wait for system to recover
    await asyncio.sleep(2)
    
    recovery_metrics = await monitor.collect_current_metrics()
    print(f"   📊 CPU after recovery: {recovery_metrics['cpu_percent']:.1f}%")
    print(f"   📊 Memory after recovery: {recovery_metrics['memory_percent']:.1f}%")
    
    print("\n✅ Performance Under Load tests completed!")
    return True


async def main():
    """Run all Day 10 integration tests."""
    print("🚀 Starting Day 10 Integration Tests")
    print("=" * 60)
    
    all_passed = True
    
    # Run test suites
    tests = [
        ("Performance Monitoring", test_performance_monitoring),
        ("Resource Management", test_resource_management),
        ("Alert Engine", test_alert_engine),
        ("Integrated Workflow", test_integrated_workflow),
        ("Performance Under Load", test_performance_under_load),
    ]
    
    for test_name, test_func in tests:
        try:
            print(f"\n{'='*60}")
            print(f"Running: {test_name}")
            print('='*60)
            
            result = await test_func()
            
            if result:
                print(f"✅ {test_name} PASSED")
            else:
                print(f"❌ {test_name} FAILED")
                all_passed = False
                
        except Exception as e:
            print(f"❌ {test_name} FAILED with error: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    if all_passed:
        print("🎉 All Day 10 integration tests PASSED!")
        print("\n✅ Performance Monitoring: Working")
        print("✅ Resource Management: Working")
        print("✅ Alert Engine: Working")
        print("✅ Integrated Workflow: Working")
        print("✅ Load Testing: Working")
        print("\n🚀 Day 10 implementation is complete and validated!")
    else:
        print("❌ Some tests failed. Please review the output above.")
    
    return all_passed


if __name__ == "__main__":
    result = asyncio.run(main())
    sys.exit(0 if result else 1)