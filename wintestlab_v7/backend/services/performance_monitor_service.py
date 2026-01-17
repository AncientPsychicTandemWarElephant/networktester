"""
Performance Monitor Service for WinTestLab v7.

Monitors system performance metrics including CPU, memory, disk, and network usage.
Collects metrics at both system and process levels for comprehensive monitoring.
"""

import asyncio
import logging
import psutil
import platform
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_, func
from sqlalchemy.orm import selectinload

from core.database import get_db_session, AsyncSessionLocal
from models.performance_models import (
    PerformanceMetric, ResourceUsage, SystemHealthSnapshot,
    ProcessMonitor, PerformanceTestResult, MetricType,
    ResourceType, SystemHealthStatus
)


logger = logging.getLogger(__name__)


@dataclass
class SystemMetrics:
    """Container for system performance metrics."""
    cpu_percent: float
    memory_percent: float
    memory_used: int
    memory_total: int
    disk_usage: Dict[str, Dict[str, Any]]
    network_io: Dict[str, int]
    load_average: Optional[Tuple[float, float, float]]
    boot_time: float
    uptime_seconds: int
    process_count: int
    temperature: Optional[float]


@dataclass
class ProcessMetrics:
    """Container for process-specific metrics."""
    pid: int
    name: str
    cmdline: List[str]
    cpu_percent: float
    memory_percent: float
    memory_rss: int
    memory_vms: int
    disk_io: Optional[Dict[str, int]]
    network_io: Optional[Dict[str, int]]
    threads: int
    file_descriptors: Optional[int]
    status: str
    parent_pid: Optional[int]
    create_time: float


class PerformanceMonitorService:
    """
    Service for monitoring system and process performance metrics.
    
    Provides real-time monitoring, historical data collection,
    and performance analysis capabilities.
    """
    
    def __init__(self):
        self.is_monitoring = False
        self.monitor_interval = 30  # seconds
        self.process_monitor_interval = 60  # seconds
        self.thread_pool = ThreadPoolExecutor(max_workers=4)
        self.last_network_io = None
        self.last_disk_io = None
        self.monitored_processes = set()  # PIDs to monitor specifically
        
    async def start_monitoring(self, interval: int = 30):
        """
        Start continuous performance monitoring.
        
        Args:
            interval: Monitoring interval in seconds
        """
        if self.is_monitoring:
            logger.warning("Performance monitoring is already running")
            return
            
        self.monitor_interval = interval
        self.is_monitoring = True
        
        logger.info(f"Starting performance monitoring with {interval}s interval")
        
        # Start monitoring tasks
        await asyncio.gather(
            self._monitor_system_metrics(),
            self._monitor_process_metrics(),
            return_exceptions=True
        )
    
    async def stop_monitoring(self):
        """Stop performance monitoring."""
        self.is_monitoring = False
        logger.info("Performance monitoring stopped")
    
    async def _monitor_system_metrics(self):
        """Continuously monitor system-level metrics."""
        while self.is_monitoring:
            try:
                # Collect metrics in thread pool to avoid blocking
                metrics = await asyncio.get_event_loop().run_in_executor(
                    self.thread_pool, self._collect_system_metrics
                )
                
                # Store metrics in database
                await self._store_system_metrics(metrics)
                
                # Create health snapshot
                await self._create_health_snapshot(metrics)
                
                await asyncio.sleep(self.monitor_interval)
                
            except Exception as e:
                logger.error(f"Error in system metrics monitoring: {e}")
                await asyncio.sleep(5)  # Brief pause before retry
    
    async def _monitor_process_metrics(self):
        """Continuously monitor process-level metrics."""
        while self.is_monitoring:
            try:
                # Collect process metrics in thread pool
                process_metrics = await asyncio.get_event_loop().run_in_executor(
                    self.thread_pool, self._collect_process_metrics
                )
                
                # Store process metrics
                await self._store_process_metrics(process_metrics)
                
                await asyncio.sleep(self.process_monitor_interval)
                
            except Exception as e:
                logger.error(f"Error in process metrics monitoring: {e}")
                await asyncio.sleep(5)
    
    def _collect_system_metrics(self) -> SystemMetrics:
        """
        Collect current system performance metrics.
        
        Returns:
            SystemMetrics: Current system metrics
        """
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory metrics
            memory = psutil.virtual_memory()
            
            # Disk metrics
            disk_usage = {}
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    disk_usage[partition.device] = {
                        'total': usage.total,
                        'used': usage.used,
                        'free': usage.free,
                        'percent': (usage.used / usage.total) * 100
                    }
                except (PermissionError, FileNotFoundError):
                    continue
            
            # Network metrics
            network_io = psutil.net_io_counters()._asdict() if psutil.net_io_counters() else {}
            
            # Calculate network rates
            if self.last_network_io:
                time_delta = time.time() - self.last_network_io['timestamp']
                if time_delta > 0:
                    for key in ['bytes_sent', 'bytes_recv']:
                        if key in network_io and key in self.last_network_io:
                            rate_key = f"{key}_per_sec"
                            network_io[rate_key] = (
                                network_io[key] - self.last_network_io[key]
                            ) / time_delta
            
            self.last_network_io = {**network_io, 'timestamp': time.time()}
            
            # Load average (Unix systems)
            load_average = None
            try:
                if hasattr(psutil, 'getloadavg'):
                    load_average = psutil.getloadavg()
            except (AttributeError, OSError):
                pass
            
            # System uptime
            boot_time = psutil.boot_time()
            uptime_seconds = int(time.time() - boot_time)
            
            # Process count
            process_count = len(psutil.pids())
            
            # Temperature (if available)
            temperature = None
            try:
                temps = psutil.sensors_temperatures()
                if temps:
                    # Get CPU temperature if available
                    for name, entries in temps.items():
                        if 'cpu' in name.lower() or 'core' in name.lower():
                            temperature = entries[0].current if entries else None
                            break
            except (AttributeError, OSError):
                pass
            
            return SystemMetrics(
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                memory_used=memory.used,
                memory_total=memory.total,
                disk_usage=disk_usage,
                network_io=network_io,
                load_average=load_average,
                boot_time=boot_time,
                uptime_seconds=uptime_seconds,
                process_count=process_count,
                temperature=temperature
            )
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            raise
    
    def _collect_process_metrics(self) -> List[ProcessMetrics]:
        """
        Collect metrics for all running processes.
        
        Returns:
            List[ProcessMetrics]: List of process metrics
        """
        process_metrics = []
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'status', 'ppid', 'create_time']):
                try:
                    # Skip if not monitoring this process and it's not interesting
                    if (proc.info['pid'] not in self.monitored_processes and 
                        not self._is_interesting_process(proc.info['name'])):
                        continue
                    
                    # Get process metrics
                    with proc.oneshot():
                        cpu_percent = proc.cpu_percent()
                        memory_info = proc.memory_info()
                        memory_percent = proc.memory_percent()
                        
                        # I/O metrics (may not be available on all systems)
                        disk_io = None
                        try:
                            io_counters = proc.io_counters()
                            disk_io = {
                                'read_bytes': io_counters.read_bytes,
                                'write_bytes': io_counters.write_bytes,
                                'read_count': io_counters.read_count,
                                'write_count': io_counters.write_count
                            }
                        except (psutil.AccessDenied, psutil.NoSuchProcess, AttributeError):
                            pass
                        
                        # Network I/O (not available per-process on most systems)
                        network_io = None
                        
                        # File descriptors (Unix systems)
                        file_descriptors = None
                        try:
                            file_descriptors = proc.num_fds()
                        except (psutil.AccessDenied, psutil.NoSuchProcess, AttributeError):
                            pass
                        
                        # Thread count
                        threads = proc.num_threads()
                        
                        process_metrics.append(ProcessMetrics(
                            pid=proc.info['pid'],
                            name=proc.info['name'],
                            cmdline=proc.info['cmdline'] or [],
                            cpu_percent=cpu_percent,
                            memory_percent=memory_percent,
                            memory_rss=memory_info.rss,
                            memory_vms=memory_info.vms,
                            disk_io=disk_io,
                            network_io=network_io,
                            threads=threads,
                            file_descriptors=file_descriptors,
                            status=proc.info['status'],
                            parent_pid=proc.info['ppid'],
                            create_time=proc.info['create_time']
                        ))
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
                    
        except Exception as e:
            logger.error(f"Error collecting process metrics: {e}")
        
        return process_metrics
    
    def _is_interesting_process(self, process_name: str) -> bool:
        """
        Determine if a process is interesting enough to monitor.
        
        Args:
            process_name: Name of the process
            
        Returns:
            bool: True if process should be monitored
        """
        interesting_patterns = [
            'python', 'node', 'java', 'chrome', 'firefox', 'edge',
            'test', 'pytest', 'selenium', 'browser', 'driver',
            'wintest', 'lab'
        ]
        
        name_lower = process_name.lower()
        return any(pattern in name_lower for pattern in interesting_patterns)
    
    async def _store_system_metrics(self, metrics: SystemMetrics):
        """
        Store system metrics in the database.
        
        Args:
            metrics: System metrics to store
        """
        async with AsyncSessionLocal() as session:
            try:
                timestamp = datetime.utcnow()
                
                # Store individual metrics
                metric_entries = [
                    PerformanceMetric(
                        metric_type=MetricType.CPU,
                        metric_name="cpu_usage_percent",
                        metric_value=metrics.cpu_percent,
                        metric_unit="percent",
                        source_component="system",
                        timestamp=timestamp
                    ),
                    PerformanceMetric(
                        metric_type=MetricType.MEMORY,
                        metric_name="memory_usage_percent",
                        metric_value=metrics.memory_percent,
                        metric_unit="percent",
                        source_component="system",
                        timestamp=timestamp
                    ),
                    PerformanceMetric(
                        metric_type=MetricType.MEMORY,
                        metric_name="memory_used_bytes",
                        metric_value=float(metrics.memory_used),
                        metric_unit="bytes",
                        source_component="system",
                        timestamp=timestamp
                    )
                ]
                
                # Add disk metrics
                for device, usage in metrics.disk_usage.items():
                    metric_entries.append(
                        PerformanceMetric(
                            metric_type=MetricType.DISK,
                            metric_name="disk_usage_percent",
                            metric_value=usage['percent'],
                            metric_unit="percent",
                            source_component=f"disk_{device}",
                            timestamp=timestamp,
                            metadata={"device": device, "total": usage['total']}
                        )
                    )
                
                # Add network metrics
                if metrics.network_io:
                    for key, value in metrics.network_io.items():
                        if isinstance(value, (int, float)) and not key.endswith('timestamp'):
                            metric_entries.append(
                                PerformanceMetric(
                                    metric_type=MetricType.NETWORK,
                                    metric_name=key,
                                    metric_value=float(value),
                                    metric_unit="bytes" if "bytes" in key else "count",
                                    source_component="network",
                                    timestamp=timestamp
                                )
                            )
                
                # Add system load if available
                if metrics.load_average:
                    for i, load in enumerate(metrics.load_average):
                        metric_entries.append(
                            PerformanceMetric(
                                metric_type=MetricType.CPU,
                                metric_name=f"load_average_{i+1}min",
                                metric_value=load,
                                metric_unit="load",
                                source_component="system",
                                timestamp=timestamp
                            )
                        )
                
                # Add temperature if available
                if metrics.temperature:
                    metric_entries.append(
                        PerformanceMetric(
                            metric_type=MetricType.CUSTOM,
                            metric_name="cpu_temperature",
                            metric_value=metrics.temperature,
                            metric_unit="celsius",
                            source_component="system",
                            timestamp=timestamp
                        )
                    )
                
                session.add_all(metric_entries)
                
                # Store resource usage entries
                resource_entries = [
                    ResourceUsage(
                        resource_type=ResourceType.CPU,
                        resource_name="cpu_total",
                        used_amount=metrics.cpu_percent,
                        total_amount=100.0,
                        usage_percentage=metrics.cpu_percent,
                        timestamp=timestamp
                    ),
                    ResourceUsage(
                        resource_type=ResourceType.MEMORY,
                        resource_name="memory_total",
                        used_amount=float(metrics.memory_used),
                        total_amount=float(metrics.memory_total),
                        usage_percentage=metrics.memory_percent,
                        timestamp=timestamp
                    )
                ]
                
                # Add disk resource usage
                for device, usage in metrics.disk_usage.items():
                    resource_entries.append(
                        ResourceUsage(
                            resource_type=ResourceType.DISK,
                            resource_name=f"disk_{device}",
                            used_amount=float(usage['used']),
                            total_amount=float(usage['total']),
                            usage_percentage=usage['percent'],
                            timestamp=timestamp,
                            details={"device": device}
                        )
                    )
                
                session.add_all(resource_entries)
                await session.commit()
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error storing system metrics: {e}")
                raise
    
    async def _store_process_metrics(self, process_metrics: List[ProcessMetrics]):
        """
        Store process metrics in the database.
        
        Args:
            process_metrics: List of process metrics to store
        """
        if not process_metrics:
            return
            
        async with AsyncSessionLocal() as session:
            try:
                timestamp = datetime.utcnow()
                
                monitor_entries = []
                for proc in process_metrics:
                    # Determine if this is a test process
                    is_test_process = self._is_test_related_process(proc.name, proc.cmdline)
                    
                    # Convert disk I/O to separate fields
                    disk_io_read = proc.disk_io.get('read_bytes') if proc.disk_io else None
                    disk_io_write = proc.disk_io.get('write_bytes') if proc.disk_io else None
                    
                    # Convert network I/O to separate fields
                    network_io_sent = proc.network_io.get('bytes_sent') if proc.network_io else None
                    network_io_recv = proc.network_io.get('bytes_recv') if proc.network_io else None
                    
                    monitor_entry = ProcessMonitor(
                        process_id=proc.pid,
                        process_name=proc.name,
                        command_line=' '.join(proc.cmdline),
                        cpu_percent=proc.cpu_percent,
                        memory_percent=proc.memory_percent,
                        memory_rss=proc.memory_rss,
                        memory_vms=proc.memory_vms,
                        disk_io_read=disk_io_read,
                        disk_io_write=disk_io_write,
                        network_io_sent=network_io_sent,
                        network_io_recv=network_io_recv,
                        thread_count=proc.threads,
                        file_descriptors=proc.file_descriptors,
                        status=proc.status,
                        parent_pid=proc.parent_pid,
                        started_at=datetime.fromtimestamp(proc.create_time),
                        monitored_at=timestamp,
                        is_test_process=is_test_process,
                        tags={"platform": platform.system()}
                    )
                    
                    monitor_entries.append(monitor_entry)
                
                session.add_all(monitor_entries)
                await session.commit()
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error storing process metrics: {e}")
                raise
    
    def _is_test_related_process(self, process_name: str, cmdline: List[str]) -> bool:
        """
        Determine if a process is related to test execution.
        
        Args:
            process_name: Name of the process
            cmdline: Command line arguments
            
        Returns:
            bool: True if process is test-related
        """
        test_indicators = [
            'pytest', 'test', 'selenium', 'webdriver', 'chrome', 'firefox',
            'edge', 'browser', 'driver', 'wintest'
        ]
        
        # Check process name
        name_lower = process_name.lower()
        if any(indicator in name_lower for indicator in test_indicators):
            return True
        
        # Check command line
        cmdline_str = ' '.join(cmdline).lower()
        if any(indicator in cmdline_str for indicator in test_indicators):
            return True
        
        return False
    
    async def _create_health_snapshot(self, metrics: SystemMetrics):
        """
        Create a system health snapshot.
        
        Args:
            metrics: Current system metrics
        """
        async with AsyncSessionLocal() as session:
            try:
                # Calculate health score based on resource usage
                health_score = self._calculate_health_score(metrics)
                
                # Determine overall status
                overall_status = self._determine_health_status(health_score, metrics)
                
                # Get average disk usage
                avg_disk_usage = 0.0
                if metrics.disk_usage:
                    avg_disk_usage = sum(
                        usage['percent'] for usage in metrics.disk_usage.values()
                    ) / len(metrics.disk_usage)
                
                # Network I/O rate (if available)
                network_io_rate = 0.0
                if metrics.network_io:
                    sent_rate = metrics.network_io.get('bytes_sent_per_sec', 0)
                    recv_rate = metrics.network_io.get('bytes_recv_per_sec', 0)
                    network_io_rate = sent_rate + recv_rate
                
                snapshot = SystemHealthSnapshot(
                    timestamp=datetime.utcnow(),
                    overall_status=overall_status,
                    cpu_usage=metrics.cpu_percent,
                    memory_usage=metrics.memory_percent,
                    disk_usage=avg_disk_usage,
                    network_io=network_io_rate,
                    active_processes=metrics.process_count,
                    test_executions_running=0,  # TODO: Query from test execution service
                    system_load=metrics.load_average[0] if metrics.load_average else None,
                    uptime_seconds=metrics.uptime_seconds,
                    temperature=metrics.temperature,
                    health_score=health_score,
                    details={
                        "disk_usage_by_device": metrics.disk_usage,
                        "network_io": metrics.network_io,
                        "load_average": metrics.load_average,
                        "platform": platform.system(),
                        "platform_version": platform.version()
                    }
                )
                
                session.add(snapshot)
                await session.commit()
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error creating health snapshot: {e}")
                raise
    
    def _calculate_health_score(self, metrics: SystemMetrics) -> float:
        """
        Calculate overall system health score (0-100).
        
        Args:
            metrics: Current system metrics
            
        Returns:
            float: Health score between 0 and 100
        """
        score = 100.0
        
        # CPU usage impact (0-40 points penalty)
        if metrics.cpu_percent > 90:
            score -= 40
        elif metrics.cpu_percent > 75:
            score -= 25
        elif metrics.cpu_percent > 50:
            score -= 10
        
        # Memory usage impact (0-30 points penalty)
        if metrics.memory_percent > 95:
            score -= 30
        elif metrics.memory_percent > 85:
            score -= 20
        elif metrics.memory_percent > 70:
            score -= 10
        
        # Disk usage impact (0-20 points penalty)
        if metrics.disk_usage:
            max_disk_usage = max(usage['percent'] for usage in metrics.disk_usage.values())
            if max_disk_usage > 95:
                score -= 20
            elif max_disk_usage > 85:
                score -= 10
            elif max_disk_usage > 75:
                score -= 5
        
        # Load average impact (0-10 points penalty)
        if metrics.load_average:
            load_1min = metrics.load_average[0]
            cpu_count = psutil.cpu_count()
            if cpu_count and load_1min > cpu_count * 2:
                score -= 10
            elif cpu_count and load_1min > cpu_count * 1.5:
                score -= 5
        
        return max(0.0, min(100.0, score))
    
    def _determine_health_status(self, health_score: float, metrics: SystemMetrics) -> SystemHealthStatus:
        """
        Determine system health status based on score and metrics.
        
        Args:
            health_score: Calculated health score
            metrics: Current system metrics
            
        Returns:
            SystemHealthStatus: Overall health status
        """
        if health_score >= 80:
            return SystemHealthStatus.HEALTHY
        elif health_score >= 60:
            return SystemHealthStatus.DEGRADED
        elif health_score >= 40:
            return SystemHealthStatus.UNHEALTHY
        else:
            return SystemHealthStatus.CRITICAL
    
    async def get_current_metrics(self) -> Dict[str, Any]:
        """
        Get current system performance metrics.
        
        Returns:
            Dict[str, Any]: Current metrics dictionary
        """
        try:
            metrics = await asyncio.get_event_loop().run_in_executor(
                self.thread_pool, self._collect_system_metrics
            )
            
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "cpu_percent": metrics.cpu_percent,
                "memory_percent": metrics.memory_percent,
                "memory_used_gb": round(metrics.memory_used / (1024**3), 2),
                "memory_total_gb": round(metrics.memory_total / (1024**3), 2),
                "disk_usage": metrics.disk_usage,
                "network_io": metrics.network_io,
                "load_average": metrics.load_average,
                "uptime_seconds": metrics.uptime_seconds,
                "process_count": metrics.process_count,
                "temperature": metrics.temperature,
                "health_score": self._calculate_health_score(metrics)
            }
            
        except Exception as e:
            logger.error(f"Error getting current metrics: {e}")
            raise
    
    async def get_metrics_history(
        self,
        metric_type: Optional[str] = None,
        hours: int = 24,
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """
        Get historical performance metrics.
        
        Args:
            metric_type: Filter by metric type
            hours: Number of hours to look back
            limit: Maximum number of records
            
        Returns:
            List[Dict[str, Any]]: Historical metrics
        """
        async with AsyncSessionLocal() as session:
            try:
                cutoff_time = datetime.utcnow() - timedelta(hours=hours)
                
                query = select(PerformanceMetric).where(
                    PerformanceMetric.timestamp >= cutoff_time
                ).order_by(desc(PerformanceMetric.timestamp)).limit(limit)
                
                if metric_type:
                    query = query.where(PerformanceMetric.metric_type == metric_type)
                
                result = await session.execute(query)
                metrics = result.scalars().all()
                
                return [
                    {
                        "id": metric.id,
                        "metric_type": metric.metric_type.value,
                        "metric_name": metric.metric_name,
                        "metric_value": metric.metric_value,
                        "metric_unit": metric.metric_unit,
                        "source_component": metric.source_component,
                        "timestamp": metric.timestamp.isoformat(),
                        "tags": metric.tags,
                        "metadata": metric.metadata
                    }
                    for metric in metrics
                ]
                
            except Exception as e:
                logger.error(f"Error getting metrics history: {e}")
                raise
    
    async def add_process_to_monitor(self, pid: int):
        """
        Add a specific process to monitoring.
        
        Args:
            pid: Process ID to monitor
        """
        self.monitored_processes.add(pid)
        logger.info(f"Added process {pid} to monitoring")
    
    async def remove_process_from_monitor(self, pid: int):
        """
        Remove a process from monitoring.
        
        Args:
            pid: Process ID to stop monitoring
        """
        self.monitored_processes.discard(pid)
        logger.info(f"Removed process {pid} from monitoring")
    
    async def cleanup_old_metrics(self, days: int = 30):
        """
        Clean up old performance metrics.
        
        Args:
            days: Number of days to keep
        """
        async with AsyncSessionLocal() as session:
            try:
                cutoff_time = datetime.utcnow() - timedelta(days=days)
                
                # Delete old metrics
                await session.execute(
                    "DELETE FROM performance_metrics WHERE timestamp < :cutoff",
                    {"cutoff": cutoff_time}
                )
                
                # Delete old resource usage
                await session.execute(
                    "DELETE FROM resource_usage WHERE timestamp < :cutoff",
                    {"cutoff": cutoff_time}
                )
                
                # Delete old process monitors
                await session.execute(
                    "DELETE FROM process_monitors WHERE monitored_at < :cutoff",
                    {"cutoff": cutoff_time}
                )
                
                # Delete old health snapshots
                await session.execute(
                    "DELETE FROM system_health_snapshots WHERE timestamp < :cutoff",
                    {"cutoff": cutoff_time}
                )
                
                await session.commit()
                logger.info(f"Cleaned up metrics older than {days} days")
                
            except Exception as e:
                await session.rollback()
                logger.error(f"Error cleaning up old metrics: {e}")
                raise


# Global performance monitor instance
performance_monitor = PerformanceMonitorService()