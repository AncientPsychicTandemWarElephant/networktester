"""
Performance Monitor for WinTestLab v6.1.0+
Real-time performance monitoring, metrics collection, and alerting
"""

import asyncio
import logging
import time
import psutil
import threading
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, deque
import statistics
import json


class MetricType(Enum):
    """Types of performance metrics"""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"
    RATE = "rate"


class AlertSeverity(Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class PerformanceMetric:
    """Individual performance metric"""
    name: str
    metric_type: MetricType
    value: float
    timestamp: datetime
    tags: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AlertRule:
    """Performance alert rule"""
    name: str
    metric_name: str
    condition: str  # e.g., "> 80", "< 0.95", "!= 0"
    threshold: float
    severity: AlertSeverity
    window_size: int = 5  # Number of consecutive violations to trigger
    enabled: bool = True


@dataclass
class PerformanceAlert:
    """Performance alert instance"""
    rule_name: str
    metric_name: str
    current_value: float
    threshold: float
    severity: AlertSeverity
    message: str
    timestamp: datetime
    resolved: bool = False
    resolved_at: Optional[datetime] = None


class PerformanceMonitor:
    """Comprehensive performance monitoring system"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize performance monitor"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.PerformanceMonitor')
        
        # Configuration
        self.collection_interval = self.config.get('collection_interval', 10.0)  # seconds
        self.metrics_retention = self.config.get('metrics_retention', 3600)  # 1 hour
        self.enable_system_metrics = self.config.get('enable_system_metrics', True)
        self.enable_application_metrics = self.config.get('enable_application_metrics', True)
        self.enable_network_metrics = self.config.get('enable_network_metrics', True)
        self.alert_check_interval = self.config.get('alert_check_interval', 30.0)  # seconds
        
        # Metrics storage
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=self.metrics_retention))
        self.counters: Dict[str, float] = defaultdict(float)
        self.gauges: Dict[str, float] = defaultdict(float)
        self.histograms: Dict[str, List[float]] = defaultdict(list)
        self.timers: Dict[str, List[float]] = defaultdict(list)
        
        # Alert system
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        self.alert_history: deque = deque(maxlen=1000)
        self.alert_callbacks: List[Callable] = []
        
        # Monitoring tasks
        self.collection_task: Optional[asyncio.Task] = None
        self.alert_task: Optional[asyncio.Task] = None
        self.running = False
        
        # Performance tracking
        self.start_time = time.time()
        self.last_collection = time.time()
        
        # Thread safety
        self.metrics_lock = threading.Lock()
        
        # Initialize default alert rules
        self._setup_default_alert_rules()
    
    async def start(self):
        """Start performance monitoring"""
        self.running = True
        self.start_time = time.time()
        
        self.collection_task = asyncio.create_task(self._collection_loop())
        self.alert_task = asyncio.create_task(self._alert_loop())
        
        self.logger.info("Performance monitor started")
    
    async def stop(self):
        """Stop performance monitoring"""
        self.running = False
        
        if self.collection_task:
            self.collection_task.cancel()
            try:
                await self.collection_task
            except asyncio.CancelledError:
                pass
        
        if self.alert_task:
            self.alert_task.cancel()
            try:
                await self.alert_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Performance monitor stopped")
    
    def record_metric(self, name: str, value: float, metric_type: MetricType, 
                     tags: Dict[str, str] = None, metadata: Dict[str, Any] = None):
        """Record a performance metric"""
        with self.metrics_lock:
            metric = PerformanceMetric(
                name=name,
                metric_type=metric_type,
                value=value,
                timestamp=datetime.now(),
                tags=tags or {},
                metadata=metadata or {}
            )
            
            self.metrics[name].append(metric)
            
            # Update type-specific storage
            if metric_type == MetricType.COUNTER:
                self.counters[name] += value
            elif metric_type == MetricType.GAUGE:
                self.gauges[name] = value
            elif metric_type == MetricType.HISTOGRAM:
                self.histograms[name].append(value)
                # Keep histogram size manageable
                if len(self.histograms[name]) > 1000:
                    self.histograms[name] = self.histograms[name][-1000:]
            elif metric_type == MetricType.TIMER:
                self.timers[name].append(value)
                # Keep timer size manageable
                if len(self.timers[name]) > 1000:
                    self.timers[name] = self.timers[name][-1000:]
    
    def increment_counter(self, name: str, value: float = 1.0, tags: Dict[str, str] = None):
        """Increment a counter metric"""
        self.record_metric(name, value, MetricType.COUNTER, tags)
    
    def set_gauge(self, name: str, value: float, tags: Dict[str, str] = None):
        """Set a gauge metric"""
        self.record_metric(name, value, MetricType.GAUGE, tags)
    
    def record_histogram(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record a histogram value"""
        self.record_metric(name, value, MetricType.HISTOGRAM, tags)
    
    def record_timer(self, name: str, duration_ms: float, tags: Dict[str, str] = None):
        """Record a timer duration"""
        self.record_metric(name, duration_ms, MetricType.TIMER, tags)
    
    def time_function(self, name: str, tags: Dict[str, str] = None):
        """Decorator to time function execution"""
        def decorator(func):
            if asyncio.iscoroutinefunction(func):
                async def async_wrapper(*args, **kwargs):
                    start_time = time.time()
                    try:
                        result = await func(*args, **kwargs)
                        duration = (time.time() - start_time) * 1000
                        self.record_timer(name, duration, tags)
                        return result
                    except Exception as e:
                        duration = (time.time() - start_time) * 1000
                        error_tags = (tags or {}).copy()
                        error_tags['error'] = str(type(e).__name__)
                        self.record_timer(f"{name}.error", duration, error_tags)
                        raise
                return async_wrapper
            else:
                def sync_wrapper(*args, **kwargs):
                    start_time = time.time()
                    try:
                        result = func(*args, **kwargs)
                        duration = (time.time() - start_time) * 1000
                        self.record_timer(name, duration, tags)
                        return result
                    except Exception as e:
                        duration = (time.time() - start_time) * 1000
                        error_tags = (tags or {}).copy()
                        error_tags['error'] = str(type(e).__name__)
                        self.record_timer(f"{name}.error", duration, error_tags)
                        raise
                return sync_wrapper
        return decorator
    
    def add_alert_rule(self, rule: AlertRule):
        """Add a performance alert rule"""
        self.alert_rules[rule.name] = rule
        self.logger.info(f"Added alert rule: {rule.name}")
    
    def remove_alert_rule(self, rule_name: str):
        """Remove a performance alert rule"""
        if rule_name in self.alert_rules:
            del self.alert_rules[rule_name]
            # Resolve any active alerts for this rule
            if rule_name in self.active_alerts:
                self._resolve_alert(rule_name)
            self.logger.info(f"Removed alert rule: {rule_name}")
    
    def add_alert_callback(self, callback: Callable[[PerformanceAlert], None]):
        """Add alert notification callback"""
        self.alert_callbacks.append(callback)
    
    async def _collection_loop(self):
        """Background metrics collection loop"""
        while self.running:
            try:
                await asyncio.sleep(self.collection_interval)
                await self._collect_metrics()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Metrics collection error: {e}")
    
    async def _alert_loop(self):
        """Background alert checking loop"""
        while self.running:
            try:
                await asyncio.sleep(self.alert_check_interval)
                await self._check_alerts()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Alert checking error: {e}")
    
    async def _collect_metrics(self):
        """Collect system and application metrics"""
        collection_start = time.time()
        
        try:
            # System metrics
            if self.enable_system_metrics:
                await self._collect_system_metrics()
            
            # Application metrics
            if self.enable_application_metrics:
                await self._collect_application_metrics()
            
            # Network metrics
            if self.enable_network_metrics:
                await self._collect_network_metrics()
            
            # Collection timing
            collection_time = (time.time() - collection_start) * 1000
            self.record_timer("monitor.collection_time", collection_time)
            
            self.last_collection = time.time()
            
        except Exception as e:
            self.logger.error(f"Error collecting metrics: {e}")
            self.increment_counter("monitor.collection_errors")
    
    async def _collect_system_metrics(self):
        """Collect system performance metrics"""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=None)
            self.set_gauge("system.cpu.usage_percent", cpu_percent)
            
            cpu_count = psutil.cpu_count()
            self.set_gauge("system.cpu.count", cpu_count)
            
            # Memory metrics
            memory = psutil.virtual_memory()
            self.set_gauge("system.memory.total_bytes", memory.total)
            self.set_gauge("system.memory.available_bytes", memory.available)
            self.set_gauge("system.memory.used_bytes", memory.used)
            self.set_gauge("system.memory.usage_percent", memory.percent)
            
            # Disk metrics
            disk = psutil.disk_usage('/')
            self.set_gauge("system.disk.total_bytes", disk.total)
            self.set_gauge("system.disk.used_bytes", disk.used)
            self.set_gauge("system.disk.free_bytes", disk.free)
            self.set_gauge("system.disk.usage_percent", (disk.used / disk.total) * 100)
            
            # Process metrics
            process = psutil.Process()
            process_memory = process.memory_info()
            self.set_gauge("process.memory.rss_bytes", process_memory.rss)
            self.set_gauge("process.memory.vms_bytes", process_memory.vms)
            self.set_gauge("process.cpu.usage_percent", process.cpu_percent())
            self.set_gauge("process.threads.count", process.num_threads())
            
        except Exception as e:
            self.logger.debug(f"Error collecting system metrics: {e}")
    
    async def _collect_application_metrics(self):
        """Collect application-specific metrics"""
        try:
            # Runtime metrics
            uptime = time.time() - self.start_time
            self.set_gauge("application.uptime_seconds", uptime)
            
            # Collection metrics
            time_since_collection = time.time() - self.last_collection
            self.set_gauge("monitor.time_since_last_collection", time_since_collection)
            
            # Metrics count
            total_metrics = sum(len(metrics) for metrics in self.metrics.values())
            self.set_gauge("monitor.total_metrics_count", total_metrics)
            
            # Alert metrics
            self.set_gauge("monitor.active_alerts_count", len(self.active_alerts))
            self.set_gauge("monitor.alert_rules_count", len(self.alert_rules))
            
        except Exception as e:
            self.logger.debug(f"Error collecting application metrics: {e}")
    
    async def _collect_network_metrics(self):
        """Collect network performance metrics"""
        try:
            # Network I/O
            net_io = psutil.net_io_counters()
            if net_io:
                self.set_gauge("network.bytes_sent", net_io.bytes_sent)
                self.set_gauge("network.bytes_received", net_io.bytes_recv)
                self.set_gauge("network.packets_sent", net_io.packets_sent)
                self.set_gauge("network.packets_received", net_io.packets_recv)
                self.set_gauge("network.errors_in", net_io.errin)
                self.set_gauge("network.errors_out", net_io.errout)
                self.set_gauge("network.drops_in", net_io.dropin)
                self.set_gauge("network.drops_out", net_io.dropout)
            
            # Connection count
            connections = psutil.net_connections()
            self.set_gauge("network.connections.total", len(connections))
            
            connection_states = defaultdict(int)
            for conn in connections:
                connection_states[conn.status] += 1
            
            for state, count in connection_states.items():
                self.set_gauge(f"network.connections.{state.lower()}", count)
                
        except Exception as e:
            self.logger.debug(f"Error collecting network metrics: {e}")
    
    async def _check_alerts(self):
        """Check alert rules against current metrics"""
        for rule_name, rule in self.alert_rules.items():
            if not rule.enabled:
                continue
            
            try:
                await self._evaluate_alert_rule(rule)
            except Exception as e:
                self.logger.error(f"Error evaluating alert rule {rule_name}: {e}")
    
    async def _evaluate_alert_rule(self, rule: AlertRule):
        """Evaluate a single alert rule"""
        if rule.metric_name not in self.metrics:
            return
        
        # Get recent metric values
        recent_metrics = list(self.metrics[rule.metric_name])[-rule.window_size:]
        if len(recent_metrics) < rule.window_size:
            return
        
        # Check if all recent values violate the condition
        violations = 0
        for metric in recent_metrics:
            if self._evaluate_condition(metric.value, rule.condition, rule.threshold):
                violations += 1
        
        # Trigger alert if all values in window violate condition
        if violations >= rule.window_size:
            if rule.name not in self.active_alerts:
                await self._trigger_alert(rule, recent_metrics[-1].value)
        else:
            # Resolve alert if condition no longer violated
            if rule.name in self.active_alerts:
                self._resolve_alert(rule.name)
    
    def _evaluate_condition(self, value: float, condition: str, threshold: float) -> bool:
        """Evaluate alert condition"""
        condition = condition.strip()
        
        if condition.startswith('>'):
            if '=' in condition:
                return value >= threshold
            else:
                return value > threshold
        elif condition.startswith('<'):
            if '=' in condition:
                return value <= threshold
            else:
                return value < threshold
        elif condition.startswith('==') or condition.startswith('='):
            return abs(value - threshold) < 0.001  # Float equality
        elif condition.startswith('!='):
            return abs(value - threshold) >= 0.001
        else:
            # Default to greater than
            return value > threshold
    
    async def _trigger_alert(self, rule: AlertRule, current_value: float):
        """Trigger a performance alert"""
        alert = PerformanceAlert(
            rule_name=rule.name,
            metric_name=rule.metric_name,
            current_value=current_value,
            threshold=rule.threshold,
            severity=rule.severity,
            message=f"{rule.metric_name} {rule.condition} {rule.threshold} (current: {current_value})",
            timestamp=datetime.now()
        )
        
        self.active_alerts[rule.name] = alert
        self.alert_history.append(alert)
        
        self.logger.warning(f"Alert triggered: {alert.message}")
        self.increment_counter("monitor.alerts_triggered", tags={"severity": rule.severity.value})
        
        # Notify callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                self.logger.error(f"Alert callback error: {e}")
    
    def _resolve_alert(self, rule_name: str):
        """Resolve an active alert"""
        if rule_name in self.active_alerts:
            alert = self.active_alerts[rule_name]
            alert.resolved = True
            alert.resolved_at = datetime.now()
            
            del self.active_alerts[rule_name]
            
            self.logger.info(f"Alert resolved: {alert.message}")
            self.increment_counter("monitor.alerts_resolved", tags={"severity": alert.severity.value})
    
    def _setup_default_alert_rules(self):
        """Setup default performance alert rules"""
        default_rules = [
            AlertRule(
                name="high_cpu_usage",
                metric_name="system.cpu.usage_percent",
                condition="> 80",
                threshold=80.0,
                severity=AlertSeverity.WARNING,
                window_size=3
            ),
            AlertRule(
                name="critical_cpu_usage",
                metric_name="system.cpu.usage_percent",
                condition="> 95",
                threshold=95.0,
                severity=AlertSeverity.CRITICAL,
                window_size=2
            ),
            AlertRule(
                name="high_memory_usage",
                metric_name="system.memory.usage_percent",
                condition="> 85",
                threshold=85.0,
                severity=AlertSeverity.WARNING,
                window_size=3
            ),
            AlertRule(
                name="critical_memory_usage",
                metric_name="system.memory.usage_percent",
                condition="> 95",
                threshold=95.0,
                severity=AlertSeverity.CRITICAL,
                window_size=2
            ),
            AlertRule(
                name="high_disk_usage",
                metric_name="system.disk.usage_percent",
                condition="> 90",
                threshold=90.0,
                severity=AlertSeverity.WARNING,
                window_size=1
            ),
            AlertRule(
                name="many_network_errors",
                metric_name="network.errors_in",
                condition="> 10",
                threshold=10.0,
                severity=AlertSeverity.ERROR,
                window_size=2
            )
        ]
        
        for rule in default_rules:
            self.alert_rules[rule.name] = rule
    
    def get_metric_summary(self, metric_name: str, 
                          duration_seconds: int = 300) -> Dict[str, Any]:
        """Get summary statistics for a metric"""
        if metric_name not in self.metrics:
            return {}
        
        cutoff_time = datetime.now() - timedelta(seconds=duration_seconds)
        recent_metrics = [
            m for m in self.metrics[metric_name] 
            if m.timestamp >= cutoff_time
        ]
        
        if not recent_metrics:
            return {}
        
        values = [m.value for m in recent_metrics]
        
        return {
            "metric_name": metric_name,
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "std_dev": statistics.stdev(values) if len(values) > 1 else 0.0,
            "percentiles": {
                "p50": statistics.median(values),
                "p90": values[int(len(values) * 0.9)] if len(values) >= 10 else max(values),
                "p95": values[int(len(values) * 0.95)] if len(values) >= 20 else max(values),
                "p99": values[int(len(values) * 0.99)] if len(values) >= 100 else max(values)
            },
            "duration_seconds": duration_seconds,
            "rate_per_second": len(values) / duration_seconds
        }
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """Get current values of all metrics"""
        with self.metrics_lock:
            return {
                "counters": dict(self.counters),
                "gauges": dict(self.gauges),
                "histograms": {
                    name: {
                        "count": len(values),
                        "min": min(values) if values else 0,
                        "max": max(values) if values else 0,
                        "mean": statistics.mean(values) if values else 0,
                        "median": statistics.median(values) if values else 0
                    }
                    for name, values in self.histograms.items()
                },
                "timers": {
                    name: {
                        "count": len(values),
                        "min_ms": min(values) if values else 0,
                        "max_ms": max(values) if values else 0,
                        "mean_ms": statistics.mean(values) if values else 0,
                        "median_ms": statistics.median(values) if values else 0
                    }
                    for name, values in self.timers.items()
                }
            }
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report"""
        return {
            "uptime_seconds": time.time() - self.start_time,
            "last_collection": datetime.fromtimestamp(self.last_collection).isoformat(),
            "metrics_count": {
                "total": sum(len(metrics) for metrics in self.metrics.values()),
                "by_type": {
                    "counters": len(self.counters),
                    "gauges": len(self.gauges),
                    "histograms": len(self.histograms),
                    "timers": len(self.timers)
                }
            },
            "alerts": {
                "active_count": len(self.active_alerts),
                "total_rules": len(self.alert_rules),
                "history_count": len(self.alert_history),
                "active_alerts": [
                    {
                        "rule_name": alert.rule_name,
                        "metric_name": alert.metric_name,
                        "severity": alert.severity.value,
                        "current_value": alert.current_value,
                        "threshold": alert.threshold,
                        "message": alert.message,
                        "triggered_at": alert.timestamp.isoformat()
                    }
                    for alert in self.active_alerts.values()
                ]
            },
            "current_metrics": self.get_all_metrics()
        }