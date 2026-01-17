#!/usr/bin/env python3
"""
Test script for performance monitoring services.
"""

import asyncio
import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_performance_monitor():
    """Test the performance monitor service."""
    print("Testing Performance Monitor Service...")
    
    try:
        from services.performance_monitor_service import performance_monitor
        
        # Get current metrics
        print("Getting current metrics...")
        metrics = await performance_monitor.get_current_metrics()
        
        print(f"CPU Usage: {metrics['cpu_percent']:.2f}%")
        print(f"Memory Usage: {metrics['memory_percent']:.2f}% ({metrics['memory_used_gb']:.2f}GB / {metrics['memory_total_gb']:.2f}GB)")
        print(f"Process Count: {metrics['process_count']}")
        print(f"Health Score: {metrics['health_score']:.2f}")
        print(f"Uptime: {metrics['uptime_seconds']} seconds")
        
        if metrics['load_average']:
            print(f"Load Average: {metrics['load_average']}")
        
        if metrics['temperature']:
            print(f"Temperature: {metrics['temperature']:.1f}°C")
        
        print("✅ Performance Monitor Service working correctly\n")
        
    except Exception as e:
        print(f"❌ Performance Monitor Service failed: {e}\n")
        import traceback
        traceback.print_exc()


async def test_resource_manager():
    """Test the resource manager service."""
    print("Testing Resource Manager Service...")
    
    try:
        from services.resource_manager_service import resource_manager
        
        # Get resource usage
        print("Getting resource usage...")
        usage = await resource_manager.get_resource_usage()
        
        print(f"Timestamp: {usage['timestamp']}")
        print("Resource Pools:")
        
        for pool_name, pool_info in usage['pools'].items():
            print(f"  {pool_name}:")
            print(f"    Type: {pool_info['resource_type']}")
            print(f"    Total: {pool_info['total_capacity']} {pool_info['unit']}")
            print(f"    Used: {pool_info['allocated']:.2f} {pool_info['unit']}")
            print(f"    Utilization: {pool_info['utilization_percent']:.2f}%")
        
        print(f"Active Reservations: {len(usage['active_reservations'])}")
        
        print("✅ Resource Manager Service working correctly\n")
        
    except Exception as e:
        print(f"❌ Resource Manager Service failed: {e}\n")
        import traceback
        traceback.print_exc()


async def test_alert_engine():
    """Test the alert engine service."""
    print("Testing Alert Engine Service...")
    
    try:
        from services.alert_engine_service import alert_engine
        from models.performance_models import MetricType
        
        # Get active alerts
        print("Getting active alerts...")
        alerts = await alert_engine.get_active_alerts(limit=5)
        
        print(f"Active Alerts: {len(alerts)}")
        
        if alerts:
            for alert in alerts:
                print(f"  Alert: {alert['title']}")
                print(f"    Level: {alert['alert_level']}")
                print(f"    Status: {alert['status']}")
                print(f"    Value: {alert['metric_value']}")
        else:
            print("  No active alerts")
        
        # Test creating a threshold (this would be for testing only)
        print("Testing threshold creation...")
        threshold_id = await alert_engine.create_threshold(
            threshold_name="test_cpu_threshold",
            metric_type=MetricType.CPU,
            metric_name="cpu_usage_percent",
            warning_threshold=80.0,
            critical_threshold=90.0,
            operator=">=",
            cooldown_minutes=1,
            notification_channels={"console": {"enabled": True}}
        )
        
        print(f"Created test threshold with ID: {threshold_id}")
        
        print("✅ Alert Engine Service working correctly\n")
        
    except Exception as e:
        print(f"❌ Alert Engine Service failed: {e}\n")
        import traceback
        traceback.print_exc()


async def test_database_models():
    """Test the database models."""
    print("Testing Database Models...")
    
    try:
        from core.database import AsyncSessionLocal
        from models.performance_models import PerformanceMetric, MetricType
        import datetime
        
        async with AsyncSessionLocal() as session:
            # Create a test metric
            test_metric = PerformanceMetric(
                metric_type=MetricType.CPU,
                metric_name="test_metric",
                metric_value=50.0,
                metric_unit="percent",
                source_component="test",
                timestamp=datetime.datetime.utcnow()
            )
            
            session.add(test_metric)
            await session.commit()
            
            print(f"Created test metric with ID: {test_metric.id}")
            
            # Clean up
            await session.delete(test_metric)
            await session.commit()
            
        print("✅ Database Models working correctly\n")
        
    except Exception as e:
        print(f"❌ Database Models failed: {e}\n")
        import traceback
        traceback.print_exc()


async def main():
    """Run all tests."""
    print("🔬 Testing Performance Monitoring Services for WinTestLab v7\n")
    
    # Test individual components
    await test_performance_monitor()
    await test_resource_manager()
    await test_alert_engine()
    await test_database_models()
    
    print("🎉 Performance monitoring services testing completed!")


if __name__ == "__main__":
    asyncio.run(main())