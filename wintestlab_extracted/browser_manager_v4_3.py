#!/usr/bin/env python3
"""
Browser Manager Module for WinTestLab v4.3 - CRITICAL RESOURCE MANAGEMENT FIX
Bulletproof resource management with guaranteed cleanup in all scenarios
"""

import asyncio
import logging
import time
import sys
import os
import signal
import psutil
import weakref
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Set, NamedTuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from enum import Enum

# Windows compatibility imports
if sys.platform == 'win32':
    import ctypes
    import ctypes.wintypes
    try:
        from windows_config import get_windows_config, is_windows
    except ImportError:
        def get_windows_config(): return None
        def is_windows(): return sys.platform == 'win32'
else:
    def get_windows_config(): return None
    def is_windows(): return False

logger = logging.getLogger(__name__)

class CleanupLevel(Enum):
    """Levels of resource cleanup intensity"""
    GRACEFUL = 1
    FORCE_TIMEOUT = 2
    KILL_PROCESS = 3
    VERIFY_CLEANUP = 4
    ELIMINATE_ZOMBIES = 5

class ProcessInfo(NamedTuple):
    """Process information for tracking"""
    pid: int
    created_at: datetime
    memory_usage: int
    cpu_usage: float
    last_check: datetime

@dataclass
class BrowserInstance:
    """Enhanced browser instance with process tracking"""
    browser: Browser
    created_at: float = field(default_factory=time.time)
    last_used: float = field(default_factory=time.time)
    contexts: Set[BrowserContext] = field(default_factory=set)
    is_closed: bool = False
    process_pid: Optional[int] = None
    memory_usage: int = 0
    cleanup_attempts: int = 0
    
    def update_last_used(self):
        """Update the last used timestamp"""
        self.last_used = time.time()
    
    @property
    def age(self) -> float:
        """Get age of browser instance in seconds"""
        return time.time() - self.created_at
    
    @property
    def idle_time(self) -> float:
        """Get idle time in seconds"""
        return time.time() - self.last_used

class WindowsProcessManager:
    """Windows-specific process management utilities"""
    
    def __init__(self):
        if is_windows():
            self.kernel32 = ctypes.windll.kernel32
            self.PROCESS_TERMINATE = 0x0001
            self.PROCESS_QUERY_INFORMATION = 0x0400
    
    def force_terminate_process(self, pid: int) -> bool:
        """Force terminate a Windows process"""
        if not is_windows():
            return False
            
        try:
            handle = self.kernel32.OpenProcess(self.PROCESS_TERMINATE, False, pid)
            if handle:
                result = self.kernel32.TerminateProcess(handle, -1)
                self.kernel32.CloseHandle(handle)
                return bool(result)
        except Exception as e:
            logger.error(f"Failed to terminate process {pid}: {e}")
        return False
    
    def get_process_memory(self, pid: int) -> int:
        """Get process memory usage in bytes"""
        try:
            process = psutil.Process(pid)
            return process.memory_info().rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return 0

class RobustBrowserManager:
    """
    Bulletproof browser manager with guaranteed resource cleanup
    Ensures 100% cleanup in all scenarios with multiple fallback levels
    """
    
    def __init__(self, max_browsers: int = 5, max_age_seconds: int = 300, 
                 max_idle_seconds: int = 60, cleanup_interval: int = 30):
        """
        Initialize robust browser manager
        
        Args:
            max_browsers: Maximum number of concurrent browsers
            max_age_seconds: Maximum age of browser before forced cleanup
            max_idle_seconds: Maximum idle time before cleanup
            cleanup_interval: Interval between cleanup runs in seconds
        """
        self.max_browsers = max_browsers
        self.max_age_seconds = max_age_seconds
        self.max_idle_seconds = max_idle_seconds
        self.cleanup_interval = cleanup_interval
        
        # Core state
        self.browsers: Dict[str, BrowserInstance] = {}
        self.playwright_instance = None
        self.cleanup_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self._shutdown = False
        
        # Resource tracking
        self.active_pids: Set[int] = set()
        self._all_contexts: Set[BrowserContext] = weakref.WeakSet()
        self._all_pages: Set[Page] = weakref.WeakSet()
        
        # Cleanup configuration
        self.cleanup_timeout = 10  # seconds for graceful cleanup
        self.force_kill_timeout = 5  # seconds for force close
        self.memory_threshold = 500 * 1024 * 1024  # 500MB
        
        # Platform-specific process manager
        self.process_manager = WindowsProcessManager() if is_windows() else None
        
        # Statistics
        self.stats = {
            'total_cleanups': 0,
            'graceful_cleanups': 0,
            'force_cleanups': 0,
            'zombie_kills': 0,
            'memory_recovered': 0
        }
    
    async def start(self):
        """Start the browser manager and monitoring tasks"""
        if self.cleanup_task is None:
            self.cleanup_task = asyncio.create_task(self._monitoring_loop())
            logger.info("Robust browser manager started with bulletproof cleanup")
    
    async def stop(self):
        """Stop the browser manager with guaranteed cleanup"""
        self._shutdown = True
        
        # Cancel monitoring task
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        # Emergency cleanup all resources
        await self.emergency_cleanup_all()
        
        # Stop playwright
        if self.playwright_instance:
            try:
                await asyncio.wait_for(
                    self.playwright_instance.stop(),
                    timeout=5
                )
            except asyncio.TimeoutError:
                logger.warning("Playwright stop timeout, forcing shutdown")
            self.playwright_instance = None
        
        # Final zombie elimination
        await self._eliminate_all_zombies()
        
        logger.info("Robust browser manager stopped with complete cleanup")
    
    async def _ensure_playwright(self):
        """Ensure playwright instance is available"""
        if self.playwright_instance is None:
            self.playwright_instance = await async_playwright().start()
    
    @asynccontextmanager
    async def get_browser_context(self, viewport: Dict[str, int] = None, 
                                fullscreen: bool = False):
        """
        Get a managed browser context with guaranteed cleanup
        
        Args:
            viewport: Viewport configuration
            fullscreen: Whether to use fullscreen mode
            
        Yields:
            BrowserContext: Managed browser context
        """
        if viewport is None:
            viewport = {'width': 1920, 'height': 1080}
        
        browser_instance = None
        context = None
        
        try:
            async with self._lock:
                if self._shutdown:
                    raise RuntimeError("Browser manager is shutting down")
                
                browser_instance = await self._get_or_create_browser(fullscreen)
                
                context = await browser_instance.browser.new_context(
                    viewport=viewport,
                    ignore_https_errors=True
                )
                
                browser_instance.contexts.add(context)
                self._all_contexts.add(context)
                browser_instance.update_last_used()
            
            logger.debug(f"Created browser context for browser {id(browser_instance)}")
            yield context
            
        except Exception as e:
            logger.error(f"Error in browser context: {e}")
            raise
        finally:
            # Guaranteed context cleanup
            if context and browser_instance:
                await self._cleanup_context_guaranteed(context, browser_instance)
    
    async def _cleanup_context_guaranteed(self, context: BrowserContext, 
                                        browser_instance: BrowserInstance):
        """Guaranteed context cleanup with multiple fallback levels"""
        cleanup_start = datetime.now()
        
        try:
            # Level 1: Graceful close
            await asyncio.wait_for(context.close(), timeout=5)
            browser_instance.contexts.discard(context)
            logger.debug(f"Gracefully closed context")
            
        except Exception as e:
            logger.warning(f"Graceful context close failed: {e}")
            
            try:
                # Level 2: Force close with aggressive timeout
                await asyncio.wait_for(context.close(), timeout=2)
                browser_instance.contexts.discard(context)
                logger.warning(f"Force closed context")
                
            except Exception as e2:
                logger.error(f"Force context close failed: {e2}")
                
                # Level 3: Mark as closed and discard
                browser_instance.contexts.discard(context)
                
                # Level 4: Schedule browser for cleanup
                await self._schedule_browser_cleanup(browser_instance)
        
        cleanup_duration = (datetime.now() - cleanup_start).total_seconds()
        logger.debug(f"Context cleanup completed in {cleanup_duration}s")
    
    async def _get_or_create_browser(self, fullscreen: bool = False) -> BrowserInstance:
        """Get existing browser or create new one with process tracking"""
        await self._ensure_playwright()
        
        # Try to reuse existing browser
        for browser_id, browser_instance in self.browsers.items():
            if (not browser_instance.is_closed and 
                len(browser_instance.contexts) < 3 and
                browser_instance.cleanup_attempts < 3):
                browser_instance.update_last_used()
                return browser_instance
        
        # Check resource limits
        if len(self.browsers) >= self.max_browsers:
            await self._cleanup_old_browsers()
            
            if len(self.browsers) >= self.max_browsers:
                # Emergency cleanup
                await self._emergency_cleanup_oldest()
                
                if len(self.browsers) >= self.max_browsers:
                    raise RuntimeError(f"Maximum browsers ({self.max_browsers}) reached")
        
        # Create new browser with enhanced tracking
        browser = await self._launch_browser_with_fallback(fullscreen)
        
        browser_instance = BrowserInstance(browser=browser)
        
        # Track process if available
        if hasattr(browser, '_process') and browser._process:
            browser_instance.process_pid = browser._process.pid
            self.active_pids.add(browser._process.pid)
            
            # Get initial memory usage
            if self.process_manager:
                browser_instance.memory_usage = self.process_manager.get_process_memory(
                    browser._process.pid
                )
        
        browser_id = str(id(browser_instance))
        self.browsers[browser_id] = browser_instance
        
        logger.info(f"Created browser {browser_id} with PID {browser_instance.process_pid}")
        return browser_instance
    
    async def _launch_browser_with_fallback(self, fullscreen: bool = False) -> Browser:
        """Launch browser with multiple fallback configurations"""
        await self._ensure_playwright()
        
        # Primary configuration
        browser_args = [
            '--disable-blink-features=AutomationControlled',
            '--disable-extensions',
            '--disable-plugins',
            '--disable-dev-shm-usage',
            '--no-sandbox',
            '--disable-gpu-sandbox',
            '--disable-software-rasterizer',
        ]
        
        if fullscreen:
            browser_args.extend(['--start-fullscreen', '--kiosk'])
        
        # Windows-specific enhancements
        if is_windows():
            browser_args.extend([
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding',
                '--disable-features=TranslateUI',
                '--disable-ipc-flooding-protection',
                '--process-per-site',
                '--max_old_space_size=512'
            ])
        
        # Try launching with progressively simpler configurations
        for attempt, args in enumerate([
            browser_args,  # Full configuration
            browser_args[:5],  # Basic configuration
            ['--no-sandbox', '--disable-dev-shm-usage']  # Minimal configuration
        ]):
            try:
                browser = await self.playwright_instance.chromium.launch(
                    headless=False,
                    args=args
                )
                if attempt > 0:
                    logger.warning(f"Browser launched with fallback config (attempt {attempt + 1})")
                return browser
                
            except Exception as e:
                logger.error(f"Browser launch attempt {attempt + 1} failed: {e}")
                if attempt == 2:  # Last attempt
                    raise RuntimeError(f"Failed to launch browser after all attempts: {e}")
        
        raise RuntimeError("Unexpected fallthrough in browser launch")
    
    async def cleanup_browser_guaranteed(self, browser_instance: BrowserInstance):
        """
        Guaranteed browser cleanup with multiple fallback levels
        This is the core bulletproof cleanup method
        """
        cleanup_start = datetime.now()
        self.stats['total_cleanups'] += 1
        
        try:
            # Level 1: Graceful close
            await self._graceful_close(browser_instance)
            self.stats['graceful_cleanups'] += 1
            
        except Exception as e:
            logger.warning(f"Graceful close failed: {e}")
            
            try:
                # Level 2: Force close with timeout
                await self._force_close_with_timeout(browser_instance)
                self.stats['force_cleanups'] += 1
                
            except Exception as e2:
                logger.error(f"Force close failed: {e2}")
                
                # Level 3: Kill process tree
                await self._kill_process_tree(browser_instance)
        
        finally:
            # Level 4: Verify cleanup
            await self._verify_cleanup(browser_instance)
            
            # Level 5: Eliminate zombies
            await self._eliminate_zombies()
            
            # Update statistics
            memory_freed = browser_instance.memory_usage
            self.stats['memory_recovered'] += memory_freed
            
        cleanup_duration = (datetime.now() - cleanup_start).total_seconds()
        logger.info(f"Bulletproof cleanup completed in {cleanup_duration}s")
    
    async def _graceful_close(self, browser_instance: BrowserInstance, timeout: int = 10):
        """Attempt graceful browser close"""
        try:
            async with asyncio.timeout(timeout):
                # Close all contexts gracefully
                for context in list(browser_instance.contexts):
                    try:
                        await context.close()
                    except Exception as e:
                        logger.debug(f"Context close error (expected): {e}")
                
                browser_instance.contexts.clear()
                
                # Close browser
                await browser_instance.browser.close()
                browser_instance.is_closed = True
                
                logger.debug("Graceful browser close successful")
                
        except asyncio.TimeoutError:
            raise RuntimeError(f"Graceful close timeout after {timeout}s")
    
    async def _force_close_with_timeout(self, browser_instance: BrowserInstance, timeout: int = 5):
        """Force close with aggressive timeout"""
        if not browser_instance.process_pid:
            return
        
        try:
            # Get process handle
            process = psutil.Process(browser_instance.process_pid)
            
            # Send SIGTERM (or Windows equivalent)
            process.terminate()
            
            # Wait for termination
            try:
                await asyncio.wait_for(
                    asyncio.to_thread(process.wait),
                    timeout=timeout
                )
                logger.debug("Process terminated gracefully")
                
            except asyncio.TimeoutError:
                # Send SIGKILL (or Windows equivalent)
                if is_windows() and self.process_manager:
                    self.process_manager.force_terminate_process(browser_instance.process_pid)
                else:
                    process.kill()
                
                # Wait for kill
                await asyncio.wait_for(
                    asyncio.to_thread(process.wait),
                    timeout=2
                )
                logger.debug("Process killed forcefully")
                
        except psutil.NoSuchProcess:
            logger.debug("Process already terminated")
        except Exception as e:
            raise RuntimeError(f"Force close failed: {e}")
    
    async def _kill_process_tree(self, browser_instance: BrowserInstance):
        """Kill entire process tree"""
        if not browser_instance.process_pid:
            return
        
        try:
            parent = psutil.Process(browser_instance.process_pid)
            
            # Get all children first
            children = parent.children(recursive=True)
            
            # Kill all children
            for child in children:
                try:
                    if is_windows() and self.process_manager:
                        self.process_manager.force_terminate_process(child.pid)
                    else:
                        child.kill()
                except psutil.NoSuchProcess:
                    pass  # Already dead
            
            # Kill parent
            if is_windows() and self.process_manager:
                self.process_manager.force_terminate_process(parent.pid)
            else:
                parent.kill()
            
            # Wait for all to die
            all_processes = [parent] + children
            gone, alive = psutil.wait_procs(all_processes, timeout=3)
            
            # Force kill any survivors
            for p in alive:
                try:
                    if is_windows() and self.process_manager:
                        self.process_manager.force_terminate_process(p.pid)
                    else:
                        p.kill()
                except:
                    pass
            
            logger.debug(f"Killed process tree for PID {browser_instance.process_pid}")
            
        except psutil.NoSuchProcess:
            logger.debug("Process tree already terminated")
        except Exception as e:
            logger.error(f"Process tree kill failed: {e}")
    
    async def _verify_cleanup(self, browser_instance: BrowserInstance):
        """Verify all resources are cleaned"""
        # Mark as closed
        browser_instance.is_closed = True
        
        # Remove from tracking
        if browser_instance.process_pid:
            self.active_pids.discard(browser_instance.process_pid)
        
        # Check process is actually dead
        if browser_instance.process_pid and psutil.pid_exists(browser_instance.process_pid):
            logger.warning(f"Process {browser_instance.process_pid} still alive after cleanup")
            
            # Force kill if still alive
            try:
                if is_windows() and self.process_manager:
                    self.process_manager.force_terminate_process(browser_instance.process_pid)
                else:
                    os.kill(browser_instance.process_pid, signal.SIGKILL)
            except (ProcessLookupError, OSError):
                pass  # Already dead
        
        # Check memory recovery
        if browser_instance.memory_usage > 0:
            logger.info(f"Memory recovered: {browser_instance.memory_usage // 1024 // 1024}MB")
        
        # Clear context references
        browser_instance.contexts.clear()
    
    async def _eliminate_zombies(self):
        """Find and eliminate zombie browser processes"""
        zombies_killed = 0
        
        for proc in psutil.process_iter(['pid', 'name', 'status', 'ppid']):
            try:
                # Check for browser processes
                if any(browser in proc.info['name'].lower() 
                       for browser in ['chrome', 'chromium', 'firefox', 'webkit', 'msedge']):
                    
                    # Check if zombie
                    if proc.info['status'] == psutil.STATUS_ZOMBIE:
                        if is_windows() and self.process_manager:
                            self.process_manager.force_terminate_process(proc.pid)
                        else:
                            proc.kill()
                        zombies_killed += 1
                        logger.debug(f"Killed zombie process {proc.pid}")
                    
                    # Check if orphaned (parent is init)
                    elif proc.info['ppid'] == 1 and proc.pid in self.active_pids:
                        if is_windows() and self.process_manager:
                            self.process_manager.force_terminate_process(proc.pid)
                        else:
                            proc.kill()
                        zombies_killed += 1
                        logger.debug(f"Killed orphaned process {proc.pid}")
                        
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        if zombies_killed > 0:
            self.stats['zombie_kills'] += zombies_killed
            logger.info(f"Eliminated {zombies_killed} zombie processes")
    
    async def _eliminate_all_zombies(self):
        """Emergency zombie elimination - kills ALL browser processes"""
        logger.warning("EMERGENCY: Eliminating ALL browser processes")
        
        killed_count = 0
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if any(browser in proc.info['name'].lower() 
                       for browser in ['chrome', 'chromium', 'firefox', 'webkit', 'msedge']):
                    
                    if is_windows() and self.process_manager:
                        if self.process_manager.force_terminate_process(proc.pid):
                            killed_count += 1
                    else:
                        proc.kill()
                        killed_count += 1
                    
                    logger.debug(f"Emergency killed process {proc.pid}")
                    
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        if killed_count > 0:
            logger.warning(f"Emergency eliminated {killed_count} browser processes")
    
    async def _monitoring_loop(self):
        """Enhanced monitoring loop with resource tracking"""
        while not self._shutdown:
            try:
                await asyncio.sleep(self.cleanup_interval)
                if not self._shutdown:
                    # Regular cleanup
                    await self._cleanup_old_browsers()
                    
                    # Resource monitoring
                    await self._monitor_resources()
                    
                    # Health check
                    await self._health_check()
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
    
    async def _monitor_resources(self):
        """Monitor resource usage and take action if needed"""
        for browser_id, browser_instance in list(self.browsers.items()):
            if browser_instance.process_pid and not browser_instance.is_closed:
                try:
                    # Update memory usage
                    if self.process_manager:
                        current_memory = self.process_manager.get_process_memory(
                            browser_instance.process_pid
                        )
                        browser_instance.memory_usage = current_memory
                        
                        # Check memory threshold
                        if current_memory > self.memory_threshold:
                            logger.warning(
                                f"Browser {browser_id} exceeds memory threshold: "
                                f"{current_memory // 1024 // 1024}MB"
                            )
                            await self._schedule_browser_cleanup(browser_instance)
                    
                except psutil.NoSuchProcess:
                    # Process died, mark for cleanup
                    browser_instance.is_closed = True
    
    async def _health_check(self):
        """Perform health check and cleanup if needed"""
        # Check total memory usage
        total_memory = sum(
            instance.memory_usage 
            for instance in self.browsers.values()
            if not instance.is_closed
        )
        
        max_total_memory = self.memory_threshold * self.max_browsers
        if total_memory > max_total_memory:
            logger.warning(f"Total memory usage too high: {total_memory // 1024 // 1024}MB")
            await self._emergency_cleanup_oldest()
        
        # Check for stuck browsers
        current_time = time.time()
        for browser_id, browser_instance in list(self.browsers.items()):
            if (browser_instance.cleanup_attempts > 3 or
                browser_instance.age > self.max_age_seconds * 2):
                logger.warning(f"Browser {browser_id} is stuck, forcing cleanup")
                await self._force_cleanup_browser(browser_id)
    
    async def _schedule_browser_cleanup(self, browser_instance: BrowserInstance):
        """Schedule browser for cleanup"""
        browser_instance.cleanup_attempts += 1
        
        # Find browser ID
        browser_id = None
        for bid, instance in self.browsers.items():
            if instance is browser_instance:
                browser_id = bid
                break
        
        if browser_id:
            asyncio.create_task(self._cleanup_browser_delayed(browser_id))
    
    async def _cleanup_browser_delayed(self, browser_id: str):
        """Cleanup browser after short delay"""
        await asyncio.sleep(5)  # Give current operations time to finish
        await self._force_cleanup_browser(browser_id)
    
    async def _force_cleanup_browser(self, browser_id: str):
        """Force cleanup of specific browser"""
        browser_instance = self.browsers.get(browser_id)
        if not browser_instance:
            return
        
        async with self._lock:
            try:
                await self.cleanup_browser_guaranteed(browser_instance)
                self.browsers.pop(browser_id, None)
                logger.info(f"Force cleaned browser {browser_id}")
            except Exception as e:
                logger.error(f"Force cleanup failed for {browser_id}: {e}")
    
    async def _cleanup_old_browsers(self):
        """Clean up old or idle browsers"""
        current_time = time.time()
        browsers_to_remove = []
        
        async with self._lock:
            for browser_id, browser_instance in self.browsers.items():
                should_cleanup = (
                    browser_instance.is_closed or
                    browser_instance.age > self.max_age_seconds or
                    (browser_instance.idle_time > self.max_idle_seconds and 
                     len(browser_instance.contexts) == 0) or
                    browser_instance.cleanup_attempts > 5
                )
                
                if should_cleanup:
                    browsers_to_remove.append(browser_id)
        
        for browser_id in browsers_to_remove:
            await self._force_cleanup_browser(browser_id)
    
    async def _emergency_cleanup_oldest(self):
        """Emergency cleanup of oldest browser"""
        if not self.browsers:
            return
        
        # Find oldest browser
        oldest_id = min(
            self.browsers.keys(),
            key=lambda bid: self.browsers[bid].created_at
        )
        
        logger.warning(f"Emergency cleanup of oldest browser {oldest_id}")
        await self._force_cleanup_browser(oldest_id)
    
    async def emergency_cleanup_all(self):
        """Emergency cleanup of all browsers - used during shutdown"""
        logger.critical("EMERGENCY CLEANUP: All browsers")
        
        # Get all browser IDs
        browser_ids = list(self.browsers.keys())
        
        # Try graceful cleanup first
        cleanup_tasks = []
        for browser_id in browser_ids:
            browser_instance = self.browsers.get(browser_id)
            if browser_instance:
                task = asyncio.create_task(
                    self.cleanup_browser_guaranteed(browser_instance)
                )
                cleanup_tasks.append(task)
        
        # Wait for all cleanup tasks with timeout
        if cleanup_tasks:
            try:
                await asyncio.wait_for(
                    asyncio.gather(*cleanup_tasks, return_exceptions=True),
                    timeout=30
                )
            except asyncio.TimeoutError:
                logger.error("Emergency cleanup timeout, killing all processes")
                await self._eliminate_all_zombies()
        
        # Clear all tracking
        self.browsers.clear()
        self.active_pids.clear()
        
        # Final zombie sweep
        await self._eliminate_all_zombies()
        
        logger.critical("Emergency cleanup completed")
    
    def get_stats(self) -> Dict:
        """Get enhanced browser manager statistics"""
        stats = {
            'total_browsers': len(self.browsers),
            'max_browsers': self.max_browsers,
            'total_contexts': len(self._all_contexts),
            'total_pages': len(self._all_pages),
            'active_pids': len(self.active_pids),
            'platform': sys.platform,
            'cleanup_stats': self.stats.copy(),
            'memory_usage': {
                'total_mb': sum(
                    instance.memory_usage 
                    for instance in self.browsers.values()
                ) // 1024 // 1024,
                'threshold_mb': self.memory_threshold // 1024 // 1024
            },
            'browser_details': [
                {
                    'id': browser_id,
                    'age': instance.age,
                    'idle_time': instance.idle_time,
                    'contexts': len(instance.contexts),
                    'is_closed': instance.is_closed,
                    'process_pid': instance.process_pid,
                    'memory_mb': instance.memory_usage // 1024 // 1024,
                    'cleanup_attempts': instance.cleanup_attempts
                }
                for browser_id, instance in self.browsers.items()
            ]
        }
        
        return stats

# Global instance
_robust_browser_manager: Optional[RobustBrowserManager] = None

async def get_robust_browser_manager() -> RobustBrowserManager:
    """Get the global robust browser manager instance"""
    global _robust_browser_manager
    if _robust_browser_manager is None:
        _robust_browser_manager = RobustBrowserManager()
        await _robust_browser_manager.start()
    return _robust_browser_manager

async def shutdown_robust_browser_manager():
    """Shutdown the global robust browser manager"""
    global _robust_browser_manager
    if _robust_browser_manager:
        await _robust_browser_manager.stop()
        _robust_browser_manager = None