#!/usr/bin/env python3
"""
Process Monitor Module for WinTestLab v4.3
Low-level process management and monitoring for bulletproof resource cleanup
"""

import asyncio
import logging
import psutil
import sys
import os
import signal
import time
from typing import Dict, Set, List, Optional, NamedTuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

# Windows-specific imports
if sys.platform == 'win32':
    import ctypes
    import ctypes.wintypes
    import subprocess

logger = logging.getLogger(__name__)

class ProcessStatus(Enum):
    """Process status enumeration"""
    RUNNING = "running"
    SLEEPING = "sleeping"
    DISK_SLEEP = "disk-sleep"
    STOPPED = "stopped"
    TRACING_STOP = "tracing-stop"
    ZOMBIE = "zombie"
    DEAD = "dead"
    WAKE_KILL = "wake-kill"
    WAKING = "waking"
    IDLE = "idle"
    LOCKED = "locked"
    WAITING = "waiting"

@dataclass
class ProcessInfo:
    """Detailed process information"""
    pid: int
    name: str
    status: ProcessStatus
    cpu_percent: float
    memory_mb: int
    created_at: datetime
    last_check: datetime
    parent_pid: int
    children_pids: Set[int] = field(default_factory=set)
    is_browser_related: bool = False
    kill_attempts: int = 0
    max_memory_mb: int = 0

class WindowsProcessUtils:
    """Windows-specific process utilities"""
    
    def __init__(self):
        if sys.platform == 'win32':
            self.kernel32 = ctypes.windll.kernel32
            self.psapi = ctypes.windll.psapi
            
            # Process access rights
            self.PROCESS_TERMINATE = 0x0001
            self.PROCESS_QUERY_INFORMATION = 0x0400
            self.PROCESS_VM_READ = 0x0010
            
            # Process creation flags
            self.CREATE_NEW_PROCESS_GROUP = 0x00000200
            self.DETACHED_PROCESS = 0x00000008
    
    def force_kill_process(self, pid: int) -> bool:
        """Force kill a Windows process using WinAPI"""
        if sys.platform != 'win32':
            return False
        
        try:
            # Open process handle
            handle = self.kernel32.OpenProcess(
                self.PROCESS_TERMINATE, False, pid
            )
            
            if handle:
                # Terminate process
                result = self.kernel32.TerminateProcess(handle, -1)
                
                # Close handle
                self.kernel32.CloseHandle(handle)
                
                return bool(result)
                
        except Exception as e:
            logger.error(f"Windows force kill failed for PID {pid}: {e}")
        
        return False
    
    def get_process_handles(self, pid: int) -> int:
        """Get number of open handles for process"""
        if sys.platform != 'win32':
            return 0
        
        try:
            # This would require more complex WinAPI calls
            # For now, use psutil as fallback
            process = psutil.Process(pid)
            return process.num_handles() if hasattr(process, 'num_handles') else 0
        except:
            return 0
    
    def kill_process_tree_windows(self, pid: int) -> bool:
        """Kill process tree using Windows taskkill"""
        try:
            # Use taskkill to kill process tree
            result = subprocess.run([
                'taskkill', '/F', '/T', '/PID', str(pid)
            ], capture_output=True, text=True)
            
            return result.returncode == 0
            
        except Exception as e:
            logger.error(f"Windows taskkill failed for PID {pid}: {e}")
            return False

class ProcessMonitor:
    """
    Advanced process monitor for tracking and managing all spawned processes
    Provides bulletproof process cleanup and resource monitoring
    """
    
    def __init__(self, memory_threshold_mb: int = 500, cpu_threshold: float = 90.0):
        """
        Initialize process monitor
        
        Args:
            memory_threshold_mb: Memory threshold in MB for process intervention
            cpu_threshold: CPU usage threshold for process intervention
        """
        self.memory_threshold_mb = memory_threshold_mb
        self.cpu_threshold = cpu_threshold
        
        # Process tracking
        self.tracked_processes: Dict[int, ProcessInfo] = {}
        self.browser_keywords = [
            'chrome', 'chromium', 'firefox', 'webkit', 'msedge', 
            'edge', 'opera', 'brave', 'safari'
        ]
        
        # Monitoring state
        self.monitoring = False
        self.monitor_task: Optional[asyncio.Task] = None
        self.monitor_interval = 5.0  # seconds
        
        # Platform-specific utilities
        self.windows_utils = WindowsProcessUtils() if sys.platform == 'win32' else None
        
        # Statistics
        self.stats = {
            'processes_tracked': 0,
            'browsers_killed': 0,
            'memory_violations': 0,
            'cpu_violations': 0,
            'zombies_eliminated': 0,
            'total_memory_freed_mb': 0
        }
        
        # Emergency thresholds
        self.emergency_memory_threshold_mb = memory_threshold_mb * 3
        self.emergency_process_count = 20
    
    async def start_monitoring(self):
        """Start continuous process monitoring"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.monitor_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Process monitor started")
    
    async def stop_monitoring(self):
        """Stop process monitoring"""
        self.monitoring = False
        
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Process monitor stopped")
    
    def track_process(self, pid: int) -> bool:
        """
        Add process to tracking list
        
        Args:
            pid: Process ID to track
            
        Returns:
            bool: True if successfully added to tracking
        """
        try:
            process = psutil.Process(pid)
            
            process_info = ProcessInfo(
                pid=pid,
                name=process.name(),
                status=ProcessStatus(process.status()),
                cpu_percent=0.0,
                memory_mb=process.memory_info().rss // 1024 // 1024,
                created_at=datetime.fromtimestamp(process.create_time()),
                last_check=datetime.now(),
                parent_pid=process.ppid(),
                is_browser_related=self._is_browser_process(process.name())
            )
            
            self.tracked_processes[pid] = process_info
            self.stats['processes_tracked'] += 1
            
            logger.debug(f"Now tracking process {pid} ({process.name()})")
            return True
            
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            logger.warning(f"Failed to track process {pid}: {e}")
            return False
    
    def untrack_process(self, pid: int):
        """Remove process from tracking"""
        if pid in self.tracked_processes:
            del self.tracked_processes[pid]
            logger.debug(f"Stopped tracking process {pid}")
    
    async def force_kill_process(self, pid: int, timeout: float = 10.0) -> bool:
        """
        Force kill process with multiple methods
        
        Args:
            pid: Process ID to kill
            timeout: Maximum time to wait for process death
            
        Returns:
            bool: True if process was successfully killed
        """
        if not psutil.pid_exists(pid):
            return True  # Already dead
        
        process_info = self.tracked_processes.get(pid)
        if process_info:
            process_info.kill_attempts += 1
        
        try:
            process = psutil.Process(pid)
            initial_memory = process.memory_info().rss // 1024 // 1024
            
            # Method 1: Graceful termination
            logger.debug(f"Attempting graceful termination of PID {pid}")
            process.terminate()
            
            # Wait for graceful termination
            try:
                await asyncio.wait_for(
                    asyncio.to_thread(process.wait),
                    timeout=timeout / 2
                )
                logger.debug(f"Process {pid} terminated gracefully")
                self.stats['total_memory_freed_mb'] += initial_memory
                return True
                
            except asyncio.TimeoutError:
                logger.debug(f"Graceful termination timeout for PID {pid}")
            
            # Method 2: Force kill (platform-specific)
            logger.debug(f"Force killing PID {pid}")
            
            if sys.platform == 'win32' and self.windows_utils:
                # Try Windows-specific kill first
                if self.windows_utils.force_kill_process(pid):
                    logger.debug(f"Windows force kill successful for PID {pid}")
                    self.stats['total_memory_freed_mb'] += initial_memory
                    return True
                
                # Try taskkill as fallback
                if self.windows_utils.kill_process_tree_windows(pid):
                    logger.debug(f"Windows taskkill successful for PID {pid}")
                    self.stats['total_memory_freed_mb'] += initial_memory
                    return True
            
            # Universal kill method
            process.kill()
            
            # Wait for force kill
            await asyncio.wait_for(
                asyncio.to_thread(process.wait),
                timeout=timeout / 2
            )
            
            logger.debug(f"Process {pid} force killed successfully")
            self.stats['total_memory_freed_mb'] += initial_memory
            return True
            
        except psutil.NoSuchProcess:
            logger.debug(f"Process {pid} already terminated")
            return True
            
        except Exception as e:
            logger.error(f"Failed to kill process {pid}: {e}")
            return False
    
    async def kill_process_tree(self, root_pid: int) -> int:
        """
        Kill entire process tree starting from root process
        
        Args:
            root_pid: Root process ID
            
        Returns:
            int: Number of processes killed
        """
        killed_count = 0
        
        try:
            root_process = psutil.Process(root_pid)
            
            # Get all descendants
            descendants = root_process.children(recursive=True)
            all_processes = descendants + [root_process]
            
            logger.debug(f"Killing process tree for PID {root_pid} ({len(all_processes)} processes)")
            
            # Kill children first (bottom-up approach)
            for process in reversed(descendants):
                try:
                    if await self.force_kill_process(process.pid):
                        killed_count += 1
                except:
                    pass  # Continue with other processes
            
            # Kill root process last
            if await self.force_kill_process(root_pid):
                killed_count += 1
            
            logger.info(f"Killed process tree: {killed_count} processes")
            return killed_count
            
        except psutil.NoSuchProcess:
            logger.debug(f"Root process {root_pid} already terminated")
            return 0
        except Exception as e:
            logger.error(f"Failed to kill process tree {root_pid}: {e}")
            return 0
    
    async def eliminate_zombies(self) -> int:
        """
        Find and eliminate all zombie processes
        
        Returns:
            int: Number of zombies eliminated
        """
        zombies_killed = 0
        
        for proc in psutil.process_iter(['pid', 'status', 'name']):
            try:
                if proc.info['status'] == psutil.STATUS_ZOMBIE:
                    pid = proc.info['pid']
                    
                    logger.debug(f"Found zombie process {pid} ({proc.info['name']})")
                    
                    if await self.force_kill_process(pid):
                        zombies_killed += 1
                        
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        if zombies_killed > 0:
            self.stats['zombies_eliminated'] += zombies_killed
            logger.info(f"Eliminated {zombies_killed} zombie processes")
        
        return zombies_killed
    
    async def kill_all_browsers(self) -> int:
        """
        Emergency function to kill ALL browser processes
        
        Returns:
            int: Number of browser processes killed
        """
        logger.warning("EMERGENCY: Killing ALL browser processes")
        browsers_killed = 0
        
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                process_name = proc.info['name'].lower()
                
                if self._is_browser_process(process_name):
                    pid = proc.info['pid']
                    
                    logger.debug(f"Emergency killing browser process {pid} ({proc.info['name']})")
                    
                    if await self.force_kill_process(pid):
                        browsers_killed += 1
                        
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        if browsers_killed > 0:
            self.stats['browsers_killed'] += browsers_killed
            logger.warning(f"Emergency killed {browsers_killed} browser processes")
        
        return browsers_killed
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring:
            try:
                await self._update_process_info()
                await self._check_thresholds()
                await self._cleanup_dead_processes()
                
                # Check for emergency conditions
                await self._check_emergency_conditions()
                
                await asyncio.sleep(self.monitor_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(self.monitor_interval)
    
    async def _update_process_info(self):
        """Update information for all tracked processes"""
        current_time = datetime.now()
        dead_pids = []
        
        for pid, process_info in self.tracked_processes.items():
            try:
                process = psutil.Process(pid)
                
                # Update CPU usage
                cpu_percent = process.cpu_percent(interval=None)
                process_info.cpu_percent = cpu_percent
                
                # Update memory usage
                memory_info = process.memory_info()
                memory_mb = memory_info.rss // 1024 // 1024
                process_info.memory_mb = memory_mb
                process_info.max_memory_mb = max(process_info.max_memory_mb, memory_mb)
                
                # Update status
                try:
                    process_info.status = ProcessStatus(process.status())
                except ValueError:
                    process_info.status = ProcessStatus.RUNNING
                
                # Update children
                try:
                    children = process.children()
                    process_info.children_pids = {child.pid for child in children}
                except:
                    process_info.children_pids.clear()
                
                process_info.last_check = current_time
                
            except psutil.NoSuchProcess:
                dead_pids.append(pid)
            except psutil.AccessDenied:
                # Process exists but we can't access it
                process_info.last_check = current_time
            except Exception as e:
                logger.debug(f"Error updating process {pid}: {e}")
        
        # Remove dead processes
        for pid in dead_pids:
            del self.tracked_processes[pid]
    
    async def _check_thresholds(self):
        """Check processes against resource thresholds"""
        for pid, process_info in list(self.tracked_processes.items()):
            # Check memory threshold
            if process_info.memory_mb > self.memory_threshold_mb:
                logger.warning(
                    f"Process {pid} ({process_info.name}) exceeds memory threshold: "
                    f"{process_info.memory_mb}MB > {self.memory_threshold_mb}MB"
                )
                self.stats['memory_violations'] += 1
                
                await self._handle_excessive_memory(pid, process_info)
            
            # Check CPU threshold
            if process_info.cpu_percent > self.cpu_threshold:
                logger.warning(
                    f"Process {pid} ({process_info.name}) high CPU usage: "
                    f"{process_info.cpu_percent}%"
                )
                self.stats['cpu_violations'] += 1
                
                await self._handle_high_cpu(pid, process_info)
    
    async def _handle_excessive_memory(self, pid: int, process_info: ProcessInfo):
        """Handle process with excessive memory usage"""
        # For browser processes, be more aggressive
        if process_info.is_browser_related:
            logger.warning(f"Killing browser process {pid} due to excessive memory")
            await self.force_kill_process(pid)
        else:
            # For other processes, just log for now
            logger.info(f"Process {pid} using excessive memory but not browser-related")
    
    async def _handle_high_cpu(self, pid: int, process_info: ProcessInfo):
        """Handle process with high CPU usage"""
        # Log high CPU usage but don't kill unless it's sustained
        if process_info.cpu_percent > 95.0 and process_info.is_browser_related:
            logger.warning(f"Killing runaway browser process {pid}")
            await self.force_kill_process(pid)
    
    async def _cleanup_dead_processes(self):
        """Clean up tracking for dead processes"""
        # This is handled in _update_process_info
        pass
    
    async def _check_emergency_conditions(self):
        """Check for emergency conditions requiring immediate action"""
        # Check total memory usage
        total_memory_mb = sum(
            info.memory_mb for info in self.tracked_processes.values()
        )
        
        if total_memory_mb > self.emergency_memory_threshold_mb:
            logger.critical(f"EMERGENCY: Total memory usage {total_memory_mb}MB exceeds threshold")
            await self.kill_all_browsers()
        
        # Check total process count
        browser_count = sum(
            1 for info in self.tracked_processes.values() 
            if info.is_browser_related
        )
        
        if browser_count > self.emergency_process_count:
            logger.critical(f"EMERGENCY: Too many browser processes ({browser_count})")
            await self.kill_all_browsers()
        
        # Eliminate zombies periodically
        await self.eliminate_zombies()
    
    def _is_browser_process(self, process_name: str) -> bool:
        """Check if process name indicates a browser process"""
        process_name_lower = process_name.lower()
        return any(keyword in process_name_lower for keyword in self.browser_keywords)
    
    def get_tracked_processes(self) -> List[ProcessInfo]:
        """Get list of currently tracked processes"""
        return list(self.tracked_processes.values())
    
    def get_browser_processes(self) -> List[ProcessInfo]:
        """Get list of tracked browser processes"""
        return [
            info for info in self.tracked_processes.values()
            if info.is_browser_related
        ]
    
    def get_stats(self) -> Dict:
        """Get process monitor statistics"""
        browser_processes = self.get_browser_processes()
        
        return {
            'total_tracked': len(self.tracked_processes),
            'browser_processes': len(browser_processes),
            'total_memory_mb': sum(info.memory_mb for info in self.tracked_processes.values()),
            'browser_memory_mb': sum(info.memory_mb for info in browser_processes),
            'high_memory_processes': len([
                info for info in self.tracked_processes.values()
                if info.memory_mb > self.memory_threshold_mb
            ]),
            'high_cpu_processes': len([
                info for info in self.tracked_processes.values()
                if info.cpu_percent > self.cpu_threshold
            ]),
            'monitoring': self.monitoring,
            'thresholds': {
                'memory_mb': self.memory_threshold_mb,
                'cpu_percent': self.cpu_threshold,
                'emergency_memory_mb': self.emergency_memory_threshold_mb,
                'emergency_process_count': self.emergency_process_count
            },
            'lifetime_stats': self.stats.copy()
        }

# Global process monitor instance
_process_monitor: Optional[ProcessMonitor] = None

async def get_process_monitor() -> ProcessMonitor:
    """Get global process monitor instance"""
    global _process_monitor
    if _process_monitor is None:
        _process_monitor = ProcessMonitor()
        await _process_monitor.start_monitoring()
    return _process_monitor

async def shutdown_process_monitor():
    """Shutdown global process monitor"""
    global _process_monitor
    if _process_monitor:
        await _process_monitor.stop_monitoring()
        _process_monitor = None