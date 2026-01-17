#!/usr/bin/env python3
"""
Resource Guardian Module for WinTestLab v4.3
Ultimate resource protection and leak prevention system
"""

import asyncio
import logging
import psutil
import gc
import sys
import os
import time
import weakref
from typing import Dict, List, Optional, Set, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)

class AlertLevel(Enum):
    """Resource alert levels"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

class ResourceType(Enum):
    """Types of resources being monitored"""
    MEMORY = "memory"
    PROCESSES = "processes"
    FILE_HANDLES = "file_handles"
    NETWORK_CONNECTIONS = "network_connections"
    DISK_SPACE = "disk_space"
    CPU = "cpu"

@dataclass
class ResourceLimit:
    """Resource limit configuration"""
    resource_type: ResourceType
    soft_limit: float
    hard_limit: float
    emergency_limit: float
    unit: str
    check_interval: float = 5.0

@dataclass
class ResourceAlert:
    """Resource alert information"""
    timestamp: datetime
    resource_type: ResourceType
    level: AlertLevel
    current_value: float
    limit_value: float
    message: str

@dataclass
class MemorySnapshot:
    """Memory usage snapshot"""
    timestamp: datetime
    total_memory_mb: int
    available_memory_mb: int
    used_memory_mb: int
    browser_memory_mb: int
    python_memory_mb: int
    swap_memory_mb: int

class ResourceGuardian:
    """
    Ultimate resource protection system for preventing memory leaks
    and ensuring system stability under all conditions
    """
    
    def __init__(self):
        """Initialize resource guardian with default limits"""
        
        # Default resource limits (can be overridden)
        self.resource_limits = {
            ResourceType.MEMORY: ResourceLimit(
                resource_type=ResourceType.MEMORY,
                soft_limit=2048,  # 2GB
                hard_limit=4096,  # 4GB
                emergency_limit=6144,  # 6GB
                unit="MB"
            ),
            ResourceType.PROCESSES: ResourceLimit(
                resource_type=ResourceType.PROCESSES,
                soft_limit=10,
                hard_limit=20,
                emergency_limit=30,
                unit="count"
            ),
            ResourceType.FILE_HANDLES: ResourceLimit(
                resource_type=ResourceType.FILE_HANDLES,
                soft_limit=500,
                hard_limit=1000,
                emergency_limit=1500,
                unit="count"
            ),
            ResourceType.CPU: ResourceLimit(
                resource_type=ResourceType.CPU,
                soft_limit=70.0,
                hard_limit=85.0,
                emergency_limit=95.0,
                unit="%"
            )
        }
        
        # Guardian state
        self.monitoring = False
        self.monitor_task: Optional[asyncio.Task] = None
        self.check_interval = 5.0  # seconds
        
        # Alert system
        self.alerts: List[ResourceAlert] = []
        self.max_alerts = 1000
        self.alert_callbacks: List[Callable[[ResourceAlert], None]] = []
        
        # Memory tracking
        self.memory_snapshots: List[MemorySnapshot] = []
        self.max_snapshots = 100
        self.baseline_memory_mb = 0
        
        # Emergency actions
        self.emergency_actions: Dict[ResourceType, Callable] = {
            ResourceType.MEMORY: self._emergency_memory_cleanup,
            ResourceType.PROCESSES: self._emergency_process_cleanup,
            ResourceType.FILE_HANDLES: self._emergency_handle_cleanup,
            ResourceType.CPU: self._emergency_cpu_cleanup
        }
        
        # Statistics
        self.stats = {
            'alerts_generated': 0,
            'emergency_cleanups': 0,
            'memory_leaks_detected': 0,
            'processes_killed': 0,
            'memory_freed_mb': 0,
            'uptime_seconds': 0
        }
        
        # Leak detection
        self.leak_detection_enabled = True
        self.memory_growth_threshold_mb = 100  # MB growth per hour
        self.process_growth_threshold = 5  # processes per hour
        
        # Dependencies
        self.process_monitor = None
        self.browser_manager = None
        
        # Start time
        self.start_time = datetime.now()
    
    async def start_guardian(self):
        """Start the resource guardian monitoring"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.start_time = datetime.now()
        
        # Take baseline memory snapshot
        await self._take_memory_snapshot()
        if self.memory_snapshots:
            self.baseline_memory_mb = self.memory_snapshots[0].used_memory_mb
        
        # Start monitoring task
        self.monitor_task = asyncio.create_task(self._guardian_loop())
        
        logger.info("Resource Guardian started - protecting system resources")
    
    async def stop_guardian(self):
        """Stop the resource guardian"""
        self.monitoring = False
        
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Resource Guardian stopped")
    
    def set_dependencies(self, process_monitor=None, browser_manager=None):
        """Set dependencies for enhanced monitoring"""
        self.process_monitor = process_monitor
        self.browser_manager = browser_manager
    
    def update_limits(self, resource_limits: Dict[ResourceType, ResourceLimit]):
        """Update resource limits"""
        self.resource_limits.update(resource_limits)
        logger.info("Resource limits updated")
    
    def add_alert_callback(self, callback: Callable[[ResourceAlert], None]):
        """Add callback for resource alerts"""
        self.alert_callbacks.append(callback)
    
    async def _guardian_loop(self):
        """Main guardian monitoring loop"""
        while self.monitoring:
            try:
                # Update uptime
                self.stats['uptime_seconds'] = (datetime.now() - self.start_time).total_seconds()
                
                # Check all resource limits
                await self._check_memory_limits()
                await self._check_process_limits()
                await self._check_file_handle_limits()
                await self._check_cpu_limits()
                
                # Leak detection
                if self.leak_detection_enabled:
                    await self._detect_memory_leaks()
                    await self._detect_process_leaks()
                
                # Take periodic memory snapshot
                await self._take_memory_snapshot()
                
                # Cleanup old data
                await self._cleanup_old_data()
                
                await asyncio.sleep(self.check_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in guardian loop: {e}")
                await asyncio.sleep(self.check_interval)
    
    async def _check_memory_limits(self):
        """Check memory usage against limits"""
        try:
            memory = psutil.virtual_memory()
            used_memory_mb = (memory.total - memory.available) // 1024 // 1024
            
            limits = self.resource_limits[ResourceType.MEMORY]
            
            # Check limits in order of severity
            if used_memory_mb >= limits.emergency_limit:
                await self._trigger_alert(
                    ResourceType.MEMORY, AlertLevel.EMERGENCY,
                    used_memory_mb, limits.emergency_limit,
                    f"EMERGENCY: Memory usage {used_memory_mb}MB exceeds emergency limit"
                )
                await self._emergency_memory_cleanup()
                
            elif used_memory_mb >= limits.hard_limit:
                await self._trigger_alert(
                    ResourceType.MEMORY, AlertLevel.CRITICAL,
                    used_memory_mb, limits.hard_limit,
                    f"CRITICAL: Memory usage {used_memory_mb}MB exceeds hard limit"
                )
                await self._aggressive_memory_cleanup()
                
            elif used_memory_mb >= limits.soft_limit:
                await self._trigger_alert(
                    ResourceType.MEMORY, AlertLevel.WARNING,
                    used_memory_mb, limits.soft_limit,
                    f"WARNING: Memory usage {used_memory_mb}MB exceeds soft limit"
                )
                await self._gentle_memory_cleanup()
        
        except Exception as e:
            logger.error(f"Error checking memory limits: {e}")
    
    async def _check_process_limits(self):
        """Check process count against limits"""
        try:
            # Count browser-related processes
            browser_processes = 0
            for proc in psutil.process_iter(['name']):
                try:
                    name = proc.info['name'].lower()
                    if any(browser in name for browser in ['chrome', 'chromium', 'firefox', 'edge']):
                        browser_processes += 1
                except:
                    continue
            
            limits = self.resource_limits[ResourceType.PROCESSES]
            
            if browser_processes >= limits.emergency_limit:
                await self._trigger_alert(
                    ResourceType.PROCESSES, AlertLevel.EMERGENCY,
                    browser_processes, limits.emergency_limit,
                    f"EMERGENCY: {browser_processes} browser processes exceed emergency limit"
                )
                await self._emergency_process_cleanup()
                
            elif browser_processes >= limits.hard_limit:
                await self._trigger_alert(
                    ResourceType.PROCESSES, AlertLevel.CRITICAL,
                    browser_processes, limits.hard_limit,
                    f"CRITICAL: {browser_processes} browser processes exceed hard limit"
                )
                await self._aggressive_process_cleanup()
                
            elif browser_processes >= limits.soft_limit:
                await self._trigger_alert(
                    ResourceType.PROCESSES, AlertLevel.WARNING,
                    browser_processes, limits.soft_limit,
                    f"WARNING: {browser_processes} browser processes exceed soft limit"
                )
        
        except Exception as e:
            logger.error(f"Error checking process limits: {e}")
    
    async def _check_file_handle_limits(self):
        """Check file handle usage"""
        try:
            # Get current process file handle count
            current_process = psutil.Process()
            handle_count = current_process.num_fds() if hasattr(current_process, 'num_fds') else 0
            
            # On Windows, use num_handles instead
            if sys.platform == 'win32' and hasattr(current_process, 'num_handles'):
                handle_count = current_process.num_handles()
            
            limits = self.resource_limits[ResourceType.FILE_HANDLES]
            
            if handle_count >= limits.emergency_limit:
                await self._trigger_alert(
                    ResourceType.FILE_HANDLES, AlertLevel.EMERGENCY,
                    handle_count, limits.emergency_limit,
                    f"EMERGENCY: {handle_count} file handles exceed emergency limit"
                )
                await self._emergency_handle_cleanup()
                
            elif handle_count >= limits.hard_limit:
                await self._trigger_alert(
                    ResourceType.FILE_HANDLES, AlertLevel.CRITICAL,
                    handle_count, limits.hard_limit,
                    f"CRITICAL: {handle_count} file handles exceed hard limit"
                )
                
            elif handle_count >= limits.soft_limit:
                await self._trigger_alert(
                    ResourceType.FILE_HANDLES, AlertLevel.WARNING,
                    handle_count, limits.soft_limit,
                    f"WARNING: {handle_count} file handles exceed soft limit"
                )
        
        except Exception as e:
            logger.error(f"Error checking file handle limits: {e}")
    
    async def _check_cpu_limits(self):
        """Check CPU usage limits"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            limits = self.resource_limits[ResourceType.CPU]
            
            if cpu_percent >= limits.emergency_limit:
                await self._trigger_alert(
                    ResourceType.CPU, AlertLevel.EMERGENCY,
                    cpu_percent, limits.emergency_limit,
                    f"EMERGENCY: CPU usage {cpu_percent}% exceeds emergency limit"
                )
                await self._emergency_cpu_cleanup()
                
            elif cpu_percent >= limits.hard_limit:
                await self._trigger_alert(
                    ResourceType.CPU, AlertLevel.CRITICAL,
                    cpu_percent, limits.hard_limit,
                    f"CRITICAL: CPU usage {cpu_percent}% exceeds hard limit"
                )
                
            elif cpu_percent >= limits.soft_limit:
                await self._trigger_alert(
                    ResourceType.CPU, AlertLevel.WARNING,
                    cpu_percent, limits.soft_limit,
                    f"WARNING: CPU usage {cpu_percent}% exceeds soft limit"
                )
        
        except Exception as e:
            logger.error(f"Error checking CPU limits: {e}")
    
    async def _detect_memory_leaks(self):
        """Detect potential memory leaks"""
        if len(self.memory_snapshots) < 2:
            return
        
        try:
            # Get recent snapshots (last hour)
            recent_snapshots = [
                snapshot for snapshot in self.memory_snapshots
                if (datetime.now() - snapshot.timestamp).total_seconds() <= 3600
            ]
            
            if len(recent_snapshots) < 2:
                return
            
            # Calculate memory growth rate
            oldest = recent_snapshots[0]
            newest = recent_snapshots[-1]
            time_diff_hours = (newest.timestamp - oldest.timestamp).total_seconds() / 3600
            
            if time_diff_hours > 0:
                memory_growth_mb = newest.used_memory_mb - oldest.memory_mb
                growth_rate_mb_per_hour = memory_growth_mb / time_diff_hours
                
                if growth_rate_mb_per_hour > self.memory_growth_threshold_mb:
                    self.stats['memory_leaks_detected'] += 1
                    
                    await self._trigger_alert(
                        ResourceType.MEMORY, AlertLevel.WARNING,
                        growth_rate_mb_per_hour, self.memory_growth_threshold_mb,
                        f"LEAK DETECTED: Memory growing at {growth_rate_mb_per_hour:.1f}MB/hour"
                    )
                    
                    # Trigger cleanup
                    await self._gentle_memory_cleanup()
        
        except Exception as e:
            logger.error(f"Error detecting memory leaks: {e}")
    
    async def _detect_process_leaks(self):
        """Detect process proliferation"""
        if not self.process_monitor:
            return
        
        try:
            browser_processes = self.process_monitor.get_browser_processes()
            current_count = len(browser_processes)
            
            # Check if process count is growing abnormally
            if current_count > self.process_growth_threshold:
                # Check for old processes that should have been cleaned up
                old_processes = [
                    proc for proc in browser_processes
                    if (datetime.now() - proc.created_at).total_seconds() > 3600  # 1 hour old
                ]
                
                if len(old_processes) > 5:
                    await self._trigger_alert(
                        ResourceType.PROCESSES, AlertLevel.WARNING,
                        len(old_processes), 5,
                        f"PROCESS LEAK: {len(old_processes)} old browser processes detected"
                    )
                    
                    # Kill old processes
                    for proc in old_processes:
                        await self.process_monitor.force_kill_process(proc.pid)
        
        except Exception as e:
            logger.error(f"Error detecting process leaks: {e}")
    
    async def _trigger_alert(self, resource_type: ResourceType, level: AlertLevel,
                           current_value: float, limit_value: float, message: str):
        """Trigger a resource alert"""
        alert = ResourceAlert(
            timestamp=datetime.now(),
            resource_type=resource_type,
            level=level,
            current_value=current_value,
            limit_value=limit_value,
            message=message
        )
        
        self.alerts.append(alert)
        self.stats['alerts_generated'] += 1
        
        # Log alert
        log_func = {
            AlertLevel.INFO: logger.info,
            AlertLevel.WARNING: logger.warning,
            AlertLevel.CRITICAL: logger.error,
            AlertLevel.EMERGENCY: logger.critical
        }[level]
        
        log_func(f"RESOURCE ALERT [{level.value.upper()}]: {message}")
        
        # Call alert callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")
        
        # Cleanup old alerts
        if len(self.alerts) > self.max_alerts:
            self.alerts = self.alerts[-self.max_alerts:]
    
    async def _gentle_memory_cleanup(self):
        """Gentle memory cleanup actions"""
        logger.info("Performing gentle memory cleanup")
        
        # Force garbage collection
        collected = gc.collect()
        logger.debug(f"Garbage collection freed {collected} objects")
        
        # Clear weak references
        try:
            import weakref
            weakref.WeakSet()._data.clear()
        except:
            pass
    
    async def _aggressive_memory_cleanup(self):
        """Aggressive memory cleanup actions"""
        logger.warning("Performing aggressive memory cleanup")
        
        # Do gentle cleanup first
        await self._gentle_memory_cleanup()
        
        # Close oldest browser instances if available
        if self.browser_manager:
            try:
                await self.browser_manager._emergency_cleanup_oldest()
            except:
                pass
        
        # Kill old browser processes via process monitor
        if self.process_monitor:
            try:
                browser_processes = self.process_monitor.get_browser_processes()
                old_processes = sorted(browser_processes, key=lambda p: p.created_at)[:3]
                
                for proc in old_processes:
                    await self.process_monitor.force_kill_process(proc.pid)
            except:
                pass
    
    async def _emergency_memory_cleanup(self):
        """Emergency memory cleanup - most aggressive"""
        logger.critical("EMERGENCY MEMORY CLEANUP INITIATED")
        self.stats['emergency_cleanups'] += 1
        
        # All aggressive cleanup first
        await self._aggressive_memory_cleanup()
        
        # Kill ALL browser processes
        if self.process_monitor:
            killed = await self.process_monitor.kill_all_browsers()
            self.stats['processes_killed'] += killed
        
        # Force Python garbage collection multiple times
        for _ in range(3):
            collected = gc.collect()
            logger.debug(f"Emergency GC freed {collected} objects")
        
        # Clear all caches we can find
        try:
            import functools
            functools.lru_cache.cache_clear = lambda self: self.clear()
        except:
            pass
        
        logger.critical("Emergency memory cleanup completed")
    
    async def _aggressive_process_cleanup(self):
        """Aggressive process cleanup"""
        logger.warning("Performing aggressive process cleanup")
        
        if self.process_monitor:
            # Kill processes exceeding memory threshold
            browser_processes = self.process_monitor.get_browser_processes()
            high_memory_processes = [
                proc for proc in browser_processes
                if proc.memory_mb > 200  # 200MB threshold
            ]
            
            for proc in high_memory_processes:
                await self.process_monitor.force_kill_process(proc.pid)
                self.stats['processes_killed'] += 1
    
    async def _emergency_process_cleanup(self):
        """Emergency process cleanup"""
        logger.critical("EMERGENCY PROCESS CLEANUP INITIATED")
        self.stats['emergency_cleanups'] += 1
        
        if self.process_monitor:
            killed = await self.process_monitor.kill_all_browsers()
            self.stats['processes_killed'] += killed
    
    async def _emergency_handle_cleanup(self):
        """Emergency file handle cleanup"""
        logger.critical("EMERGENCY HANDLE CLEANUP INITIATED")
        
        # Force close browser instances to free handles
        if self.browser_manager:
            await self.browser_manager.emergency_cleanup_all()
        
        # Kill processes to free handles
        await self._emergency_process_cleanup()
    
    async def _emergency_cpu_cleanup(self):
        """Emergency CPU usage cleanup"""
        logger.critical("EMERGENCY CPU CLEANUP INITIATED")
        
        # Kill high CPU processes
        if self.process_monitor:
            browser_processes = self.process_monitor.get_browser_processes()
            high_cpu_processes = [
                proc for proc in browser_processes
                if proc.cpu_percent > 50.0
            ]
            
            for proc in high_cpu_processes:
                await self.process_monitor.force_kill_process(proc.pid)
    
    async def _take_memory_snapshot(self):
        """Take a memory usage snapshot"""
        try:
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Calculate browser memory usage
            browser_memory_mb = 0
            if self.process_monitor:
                browser_processes = self.process_monitor.get_browser_processes()
                browser_memory_mb = sum(proc.memory_mb for proc in browser_processes)
            
            # Calculate Python process memory
            current_process = psutil.Process()
            python_memory_mb = current_process.memory_info().rss // 1024 // 1024
            
            snapshot = MemorySnapshot(
                timestamp=datetime.now(),
                total_memory_mb=memory.total // 1024 // 1024,
                available_memory_mb=memory.available // 1024 // 1024,
                used_memory_mb=(memory.total - memory.available) // 1024 // 1024,
                browser_memory_mb=browser_memory_mb,
                python_memory_mb=python_memory_mb,
                swap_memory_mb=swap.used // 1024 // 1024
            )
            
            self.memory_snapshots.append(snapshot)
            
            # Keep only recent snapshots
            if len(self.memory_snapshots) > self.max_snapshots:
                self.memory_snapshots = self.memory_snapshots[-self.max_snapshots:]
        
        except Exception as e:
            logger.error(f"Error taking memory snapshot: {e}")
    
    async def _cleanup_old_data(self):
        """Cleanup old monitoring data"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        # Clean old alerts
        self.alerts = [alert for alert in self.alerts if alert.timestamp > cutoff_time]
        
        # Clean old memory snapshots
        self.memory_snapshots = [
            snapshot for snapshot in self.memory_snapshots 
            if snapshot.timestamp > cutoff_time
        ]
    
    def get_current_usage(self) -> Dict:
        """Get current resource usage"""
        try:
            memory = psutil.virtual_memory()
            current_process = psutil.Process()
            
            # Count browser processes
            browser_count = 0
            browser_memory_mb = 0
            
            for proc in psutil.process_iter(['name', 'memory_info']):
                try:
                    name = proc.info['name'].lower()
                    if any(browser in name for browser in ['chrome', 'chromium', 'firefox', 'edge']):
                        browser_count += 1
                        browser_memory_mb += proc.info['memory_info'].rss // 1024 // 1024
                except:
                    continue
            
            # File handles
            handle_count = 0
            if hasattr(current_process, 'num_fds'):
                handle_count = current_process.num_fds()
            elif hasattr(current_process, 'num_handles'):
                handle_count = current_process.num_handles()
            
            return {
                'memory': {
                    'used_mb': (memory.total - memory.available) // 1024 // 1024,
                    'available_mb': memory.available // 1024 // 1024,
                    'browser_mb': browser_memory_mb,
                    'python_mb': current_process.memory_info().rss // 1024 // 1024
                },
                'processes': {
                    'browser_count': browser_count,
                    'python_pid': current_process.pid
                },
                'handles': {
                    'count': handle_count
                },
                'cpu': {
                    'percent': psutil.cpu_percent(interval=0.1)
                }
            }
        
        except Exception as e:
            logger.error(f"Error getting current usage: {e}")
            return {}
    
    def get_alerts(self, level: Optional[AlertLevel] = None, 
                  hours: int = 24) -> List[ResourceAlert]:
        """Get recent alerts"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        alerts = [alert for alert in self.alerts if alert.timestamp > cutoff_time]
        
        if level:
            alerts = [alert for alert in alerts if alert.level == level]
        
        return sorted(alerts, key=lambda a: a.timestamp, reverse=True)
    
    def get_memory_trend(self, hours: int = 24) -> List[MemorySnapshot]:
        """Get memory usage trend"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [
            snapshot for snapshot in self.memory_snapshots
            if snapshot.timestamp > cutoff_time
        ]
    
    def get_stats(self) -> Dict:
        """Get resource guardian statistics"""
        current_usage = self.get_current_usage()
        recent_alerts = self.get_alerts(hours=24)
        
        return {
            'monitoring': self.monitoring,
            'uptime_seconds': self.stats['uptime_seconds'],
            'current_usage': current_usage,
            'limits': {
                resource_type.value: {
                    'soft_limit': limit.soft_limit,
                    'hard_limit': limit.hard_limit,
                    'emergency_limit': limit.emergency_limit,
                    'unit': limit.unit
                }
                for resource_type, limit in self.resource_limits.items()
            },
            'alerts': {
                'total_generated': self.stats['alerts_generated'],
                'recent_count': len(recent_alerts),
                'by_level': {
                    level.value: len([a for a in recent_alerts if a.level == level])
                    for level in AlertLevel
                }
            },
            'memory': {
                'baseline_mb': self.baseline_memory_mb,
                'snapshots_count': len(self.memory_snapshots),
                'leaks_detected': self.stats['memory_leaks_detected']
            },
            'emergency_stats': {
                'cleanups_performed': self.stats['emergency_cleanups'],
                'processes_killed': self.stats['processes_killed'],
                'memory_freed_mb': self.stats['memory_freed_mb']
            }
        }

# Global resource guardian instance
_resource_guardian: Optional[ResourceGuardian] = None

async def get_resource_guardian() -> ResourceGuardian:
    """Get global resource guardian instance"""
    global _resource_guardian
    if _resource_guardian is None:
        _resource_guardian = ResourceGuardian()
        await _resource_guardian.start_guardian()
    return _resource_guardian

async def shutdown_resource_guardian():
    """Shutdown global resource guardian"""
    global _resource_guardian
    if _resource_guardian:
        await _resource_guardian.stop_guardian()
        _resource_guardian = None