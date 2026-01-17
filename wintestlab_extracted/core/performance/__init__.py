"""
WinTestLab v6.1.0+ Performance & Network Package
Advanced performance optimization, connection pooling, and resource management
"""

try:
    from .connection_pool import ConnectionPoolManager
    from .load_balancer import AdvancedLoadBalancer  
    from .performance_monitor import PerformanceMonitor
    from .resource_manager import ResourceManager
    from .network_optimizer import NetworkOptimizer
    from .retry_manager import AdvancedRetryManager
    from .performance_suite import PerformanceSuite, PerformanceConfig
    
    # Create alias for LoadBalancer to match import expectations
    LoadBalancer = AdvancedLoadBalancer
    
except ImportError:
    ConnectionPoolManager = None
    AdvancedLoadBalancer = None
    LoadBalancer = None
    PerformanceMonitor = None
    ResourceManager = None
    NetworkOptimizer = None
    AdvancedRetryManager = None
    PerformanceSuite = None
    PerformanceConfig = None

__all__ = [
    "ConnectionPoolManager",
    "AdvancedLoadBalancer", 
    "LoadBalancer",  # Added alias
    "PerformanceMonitor",
    "ResourceManager",
    "NetworkOptimizer",
    "AdvancedRetryManager",
    "PerformanceSuite",
    "PerformanceConfig"
]