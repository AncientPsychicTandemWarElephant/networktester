"""
Performance Suite Integration for WinTestLab v6.1.0+
Unified performance management combining all performance components
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from datetime import datetime

from .connection_pool import ConnectionPoolManager
from .load_balancer import AdvancedLoadBalancer
from .performance_monitor import PerformanceMonitor
from .network_optimizer import NetworkOptimizer
from .resource_manager import ResourceManager
from .retry_manager import AdvancedRetryManager


@dataclass
class PerformanceConfig:
    """Unified performance configuration"""
    # Connection pooling
    max_websocket_connections: int = 5
    max_browser_instances: int = 3
    max_pages_per_browser: int = 10
    connection_timeout: float = 30.0
    idle_timeout: float = 300.0
    
    # Load balancing
    load_balancing_strategy: str = "adaptive"
    health_check_interval: float = 30.0
    overload_threshold: float = 0.8
    
    # Performance monitoring
    enable_performance_monitoring: bool = True
    metrics_collection_interval: float = 10.0
    enable_alerting: bool = True
    
    # Network optimization
    enable_caching: bool = True
    enable_compression: bool = True
    max_cache_size_mb: int = 100
    compression_threshold: int = 1024
    
    # Resource management
    enable_resource_tracking: bool = True
    max_idle_time: float = 300.0
    enable_memory_monitoring: bool = True
    max_memory_mb: int = 1024
    
    # Retry and timeouts
    enable_advanced_retries: bool = True
    default_max_attempts: int = 3
    adaptive_timeout: bool = True
    circuit_breaker_enabled: bool = True


class PerformanceSuite:
    """Unified performance management suite"""
    
    def __init__(self, config: Optional[PerformanceConfig] = None):
        """Initialize performance suite"""
        self.config = config or PerformanceConfig()
        self.logger = logging.getLogger('WinTestLab.PerformanceSuite')
        
        # Initialize performance components
        self._init_components()
        
        # Component status tracking
        self.started = False
        self.components_status: Dict[str, bool] = {}
        
        # Performance callbacks
        self.performance_callbacks: List[Callable] = []
        
    def _init_components(self):
        """Initialize all performance components"""
        
        # Connection Pool Manager
        self.connection_pool = ConnectionPoolManager({
            'max_websocket_connections': self.config.max_websocket_connections,
            'max_browser_instances': self.config.max_browser_instances,
            'max_pages_per_browser': self.config.max_pages_per_browser,
            'connection_timeout': self.config.connection_timeout,
            'idle_timeout': self.config.idle_timeout
        })
        
        # Load Balancer
        self.load_balancer = AdvancedLoadBalancer({
            'strategy': self.config.load_balancing_strategy,
            'health_check_interval': self.config.health_check_interval,
            'overload_threshold': self.config.overload_threshold
        })
        
        # Performance Monitor
        if self.config.enable_performance_monitoring:
            self.performance_monitor = PerformanceMonitor({
                'collection_interval': self.config.metrics_collection_interval,
                'enable_system_metrics': True,
                'enable_application_metrics': True,
                'enable_network_metrics': True,
                'alert_check_interval': 30.0
            })
        else:
            self.performance_monitor = None
        
        # Network Optimizer
        self.network_optimizer = NetworkOptimizer({
            'max_cache_size': self.config.max_cache_size_mb * 1024 * 1024,
            'enable_compression': self.config.enable_compression,
            'compression_threshold': self.config.compression_threshold,
            'enable_keepalive': True
        })
        
        # Resource Manager
        if self.config.enable_resource_tracking:
            self.resource_manager = ResourceManager({
                'max_idle_time': self.config.max_idle_time,
                'enable_memory_monitoring': self.config.enable_memory_monitoring,
                'max_memory_mb': self.config.max_memory_mb
            })
        else:
            self.resource_manager = None
        
        # Retry Manager
        if self.config.enable_advanced_retries:
            self.retry_manager = AdvancedRetryManager({
                'default_max_attempts': self.config.default_max_attempts,
                'adaptive_timeout': self.config.adaptive_timeout,
                'circuit_breaker': {
                    'enabled': self.config.circuit_breaker_enabled,
                    'failure_threshold': 5,
                    'recovery_timeout': 60.0
                }
            })
        else:
            self.retry_manager = None
    
    async def start(self):
        """Start all performance components"""
        if self.started:
            self.logger.warning("Performance suite already started")
            return
        
        self.logger.info("Starting performance suite...")
        
        # Start components in order
        components = [
            ('connection_pool', self.connection_pool),
            ('load_balancer', self.load_balancer),
            ('performance_monitor', self.performance_monitor),
            ('network_optimizer', self.network_optimizer),
            ('resource_manager', self.resource_manager),
            ('retry_manager', self.retry_manager)
        ]
        
        for name, component in components:
            if component:
                try:
                    # Check if component has a start method
                    if hasattr(component, 'start') and callable(getattr(component, 'start')):
                        await component.start()
                        self.components_status[name] = True
                        self.logger.debug(f"Started {name}")
                    else:
                        # Component doesn't require starting
                        self.components_status[name] = True
                        self.logger.debug(f"Component {name} ready (no start required)")
                except Exception as e:
                    self.logger.error(f"Failed to start {name}: {e}")
                    self.components_status[name] = False
            else:
                self.components_status[name] = False
        
        # Setup integration between components
        await self._setup_integration()
        
        self.started = True
        self.logger.info("Performance suite started successfully")
    
    async def stop(self):
        """Stop all performance components"""
        if not self.started:
            return
        
        self.logger.info("Stopping performance suite...")
        
        # Stop components in reverse order
        components = [
            ('retry_manager', self.retry_manager),
            ('resource_manager', self.resource_manager),
            ('network_optimizer', self.network_optimizer),
            ('performance_monitor', self.performance_monitor),
            ('load_balancer', self.load_balancer),
            ('connection_pool', self.connection_pool)
        ]
        
        for name, component in components:
            if component:
                try:
                    # Check if component has a stop method
                    if hasattr(component, 'stop') and callable(getattr(component, 'stop')):
                        await component.stop()
                        self.components_status[name] = False
                        self.logger.debug(f"Stopped {name}")
                    else:
                        # Component doesn't require stopping
                        self.components_status[name] = False
                        self.logger.debug(f"Component {name} stopped (no stop required)")
                except Exception as e:
                    self.logger.error(f"Error stopping {name}: {e}")
        
        self.started = False
        self.logger.info("Performance suite stopped")
    
    async def _setup_integration(self):
        """Setup integration between performance components"""
        
        # Performance monitor alerts for resource cleanup
        if self.performance_monitor and self.resource_manager:
            def memory_alert_callback(alert):
                if 'memory' in alert.metric_name and alert.severity.value in ['error', 'critical']:
                    asyncio.create_task(self.resource_manager.cleanup_idle_resources(max_idle_time=60.0))
            
            self.performance_monitor.add_alert_callback(memory_alert_callback)
        
        # Resource manager cleanup callbacks
        if self.resource_manager:
            # Add cleanup callback for connection pool
            if self.connection_pool:
                async def connection_cleanup():
                    pool_stats = self.connection_pool.get_pool_stats()
                    # Cleanup if too many idle connections
                    for pool_name, pool_info in pool_stats.items():
                        if pool_info.get('size', 0) > pool_info.get('max_size', 0) * 0.8:
                            self.logger.info(f"Triggering cleanup for {pool_name} pool")
                
                self.resource_manager.add_cleanup_callback(connection_cleanup)
        
        # Load balancer worker updates from performance monitor
        if self.load_balancer and self.performance_monitor:
            # This would be implemented with actual worker health metrics
            pass
    
    async def get_websocket_connection(self, host: str, port: int, **kwargs):
        """Get optimized WebSocket connection"""
        if not self.connection_pool:
            raise RuntimeError("Connection pool not available")
        
        return await self.connection_pool.get_websocket_connection(host, port, **kwargs)
    
    async def get_browser_instance(self, browser_type: str = "chromium", **launch_options):
        """Get optimized browser instance"""
        if not self.connection_pool:
            raise RuntimeError("Connection pool not available")
        
        return await self.connection_pool.get_browser_instance(browser_type, **launch_options)
    
    async def get_page(self, browser, context_options: Optional[Dict] = None):
        """Get optimized page instance"""
        if not self.connection_pool:
            raise RuntimeError("Connection pool not available")
        
        return await self.connection_pool.get_page(browser, context_options)
    
    async def select_worker(self, test_requirements: Dict[str, Any] = None):
        """Select optimal worker for test execution"""
        if not self.load_balancer:
            raise RuntimeError("Load balancer not available")
        
        return await self.load_balancer.select_worker(test_requirements)
    
    async def cache_get(self, key: str):
        """Get cached data with optimization"""
        if not self.network_optimizer:
            return None
        
        return await self.network_optimizer.get_cached(key)
    
    async def cache_set(self, key: str, value: Any, ttl_seconds: Optional[float] = None):
        """Set cached data with optimization"""
        if not self.network_optimizer:
            return False
        
        return await self.network_optimizer.set_cached(key, value, ttl_seconds)
    
    async def register_resource(self, resource, resource_type, **kwargs):
        """Register resource for lifecycle management"""
        if not self.resource_manager:
            return None
        
        from .resource_manager import ResourceType
        return await self.resource_manager.register_resource(
            resource, ResourceType(resource_type), **kwargs
        )
    
    async def retry_operation(self, operation: Callable, operation_name: str = None, **kwargs):
        """Execute operation with intelligent retry logic"""
        if not self.retry_manager:
            # Fallback to simple execution
            if asyncio.iscoroutinefunction(operation):
                return await operation()
            else:
                return operation()
        
        return await self.retry_manager.retry_operation(operation, operation_name, **kwargs)
    
    def record_metric(self, name: str, value: float, metric_type: str = "gauge", **kwargs):
        """Record performance metric"""
        if not self.performance_monitor:
            return
        
        from .performance_monitor import MetricType
        self.performance_monitor.record_metric(
            name, value, MetricType(metric_type), **kwargs
        )
    
    def add_performance_callback(self, callback: Callable):
        """Add performance event callback"""
        self.performance_callbacks.append(callback)
    
    async def optimize_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize network request"""
        if not self.network_optimizer:
            return request_data
        
        return await self.network_optimizer.optimize_request(request_data)
    
    async def optimize_response(self, response_data: bytes, content_type: str = None):
        """Optimize network response"""
        if not self.network_optimizer:
            return response_data, {}
        
        return await self.network_optimizer.optimize_response(response_data, content_type)
    
    def get_performance_dashboard(self) -> Dict[str, Any]:
        """Get comprehensive performance dashboard"""
        dashboard = {
            'suite_status': {
                'started': self.started,
                'components': self.components_status,
                'timestamp': datetime.now().isoformat()
            },
            'components': {}
        }
        
        # Connection pool stats
        if self.connection_pool:
            try:
                dashboard['components']['connection_pool'] = self.connection_pool.get_pool_stats()
            except Exception as e:
                dashboard['components']['connection_pool'] = {'error': str(e)}
        
        # Load balancer stats
        if self.load_balancer:
            try:
                dashboard['components']['load_balancer'] = self.load_balancer.get_load_balancer_stats()
            except Exception as e:
                dashboard['components']['load_balancer'] = {'error': str(e)}
        
        # Performance monitor stats
        if self.performance_monitor:
            try:
                dashboard['components']['performance_monitor'] = self.performance_monitor.get_performance_report()
            except Exception as e:
                dashboard['components']['performance_monitor'] = {'error': str(e)}
        
        # Network optimizer stats
        if self.network_optimizer:
            try:
                dashboard['components']['network_optimizer'] = self.network_optimizer.get_optimization_report()
            except Exception as e:
                dashboard['components']['network_optimizer'] = {'error': str(e)}
        
        # Resource manager stats
        if self.resource_manager:
            try:
                dashboard['components']['resource_manager'] = self.resource_manager.get_resource_stats()
            except Exception as e:
                dashboard['components']['resource_manager'] = {'error': str(e)}
        
        # Retry manager stats
        if self.retry_manager:
            try:
                dashboard['components']['retry_manager'] = self.retry_manager.get_retry_stats()
            except Exception as e:
                dashboard['components']['retry_manager'] = {'error': str(e)}
        
        return dashboard
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary with key metrics"""
        try:
            dashboard = self.get_performance_dashboard()
            
            # Extract key metrics
            summary = {
                'overall_health': 'healthy',  # Will be calculated
                'active_connections': 0,
                'cache_hit_rate': 0.0,
                'memory_usage_mb': 0.0,
                'active_resources': 0,
                'retry_success_rate': 0.0,
                'recommendations': []
            }
            
            # Connection pool metrics
            if 'connection_pool' in dashboard['components']:
                pool_data = dashboard['components']['connection_pool']
                for pool_name, pool_info in pool_data.items():
                    if isinstance(pool_info, dict) and 'size' in pool_info:
                        summary['active_connections'] += pool_info.get('size', 0)
            
            # Network optimizer metrics
            if 'network_optimizer' in dashboard['components']:
                net_data = dashboard['components']['network_optimizer']
                if 'cache' in net_data:
                    summary['cache_hit_rate'] = net_data['cache'].get('hit_rate', 0.0)
            
            # Resource manager metrics
            if 'resource_manager' in dashboard['components']:
                res_data = dashboard['components']['resource_manager']
                if 'memory' in res_data:
                    summary['memory_usage_mb'] = res_data['memory'].get('current_process_mb', 0.0)
                summary['active_resources'] = res_data.get('total_resources', 0)
            
            # Retry manager metrics
            if 'retry_manager' in dashboard['components']:
                retry_data = dashboard['components']['retry_manager']
                if 'global_stats' in retry_data:
                    stats = retry_data['global_stats']
                    total_ops = stats.get('successful_operations', 0) + stats.get('failed_operations', 0)
                    if total_ops > 0:
                        summary['retry_success_rate'] = stats.get('successful_operations', 0) / total_ops
            
            # Determine overall health
            health_factors = []
            
            if summary['memory_usage_mb'] > self.config.max_memory_mb * 0.9:
                health_factors.append('high_memory')
                summary['recommendations'].append('High memory usage detected - consider cleanup')
            
            if summary['cache_hit_rate'] < 0.3:
                health_factors.append('low_cache_hit_rate')
                summary['recommendations'].append('Low cache hit rate - consider tuning cache settings')
            
            if summary['retry_success_rate'] < 0.8:
                health_factors.append('high_retry_failures')
                summary['recommendations'].append('High retry failure rate - check service stability')
            
            if len(health_factors) == 0:
                summary['overall_health'] = 'healthy'
            elif len(health_factors) <= 1:
                summary['overall_health'] = 'warning'
            else:
                summary['overall_health'] = 'critical'
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error generating performance summary: {e}")
            return {
                'overall_health': 'error',
                'error': str(e),
                'recommendations': ['Unable to assess performance - check component status']
            }