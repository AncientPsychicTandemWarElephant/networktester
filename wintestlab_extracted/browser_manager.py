#!/usr/bin/env python3
"""
Browser Manager Module for WinTestLab v4.3
Manages browser lifecycle, resource pooling, and automatic cleanup
Now with configuration system integration
"""

import asyncio
import logging
import time
import weakref
import sys
import os
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

# Configuration system
from config_manager import get_config

# Windows compatibility imports
if sys.platform == 'win32':
    try:
        from windows_config import get_windows_config, is_windows
    except ImportError:
        def get_windows_config(): return None
        def is_windows(): return False
else:
    def get_windows_config(): return None
    def is_windows(): return False

logger = logging.getLogger(__name__)

@dataclass
class BrowserInstance:
    """Represents a managed browser instance"""
    browser: Browser
    created_at: float = field(default_factory=time.time)
    last_used: float = field(default_factory=time.time)
    contexts: Set[BrowserContext] = field(default_factory=set)
    is_closed: bool = False
    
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

class BrowserManager:
    """
    Manages browser instances with resource pooling and automatic cleanup
    Ensures no memory leaks and proper resource management
    """
    
    def __init__(self, max_browsers: int = 5, max_age_seconds: int = 300, 
                 max_idle_seconds: int = 60, cleanup_interval: int = 30):
        """
        Initialize browser manager
        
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
        
        self.browsers: Dict[str, BrowserInstance] = {}
        self.playwright_instance = None
        self.cleanup_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self._shutdown = False
        
        # Keep weak references to contexts and pages for tracking
        self._all_contexts: Set[BrowserContext] = weakref.WeakSet()
        self._all_pages: Set[Page] = weakref.WeakSet()
    
    async def start(self):
        """Start the browser manager and cleanup task"""
        if self.cleanup_task is None:
            self.cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info("Browser manager started")
    
    async def stop(self):
        """Stop the browser manager and cleanup all resources"""
        self._shutdown = True
        
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        await self.cleanup_all_browsers()
        
        if self.playwright_instance:
            await self.playwright_instance.stop()
            self.playwright_instance = None
        
        logger.info("Browser manager stopped")
    
    async def _ensure_playwright(self):
        """Ensure playwright instance is available"""
        if self.playwright_instance is None:
            self.playwright_instance = await async_playwright().start()
    
    @asynccontextmanager
    async def get_browser_context(self, viewport: Dict[str, int] = None, 
                                fullscreen: bool = False):
        """
        Get a managed browser context
        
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
            if context and browser_instance:
                try:
                    await context.close()
                    browser_instance.contexts.discard(context)
                    logger.debug(f"Closed browser context for browser {id(browser_instance)}")
                except Exception as e:
                    logger.error(f"Error closing context: {e}")
    
    @asynccontextmanager
    async def get_page(self, viewport: Dict[str, int] = None, fullscreen: bool = False):
        """
        Get a managed page within a browser context
        
        Args:
            viewport: Viewport configuration
            fullscreen: Whether to use fullscreen mode
            
        Yields:
            Page: Managed page
        """
        async with self.get_browser_context(viewport, fullscreen) as context:
            page = await context.new_page()
            self._all_pages.add(page)
            
            try:
                logger.debug(f"Created page in context {id(context)}")
                yield page
            finally:
                try:
                    await page.close()
                    logger.debug(f"Closed page in context {id(context)}")
                except Exception as e:
                    logger.error(f"Error closing page: {e}")
    
    async def _get_or_create_browser(self, fullscreen: bool = False) -> BrowserInstance:
        """
        Get existing browser or create new one
        
        Args:
            fullscreen: Whether browser should be fullscreen
            
        Returns:
            BrowserInstance: Available browser instance
        """
        await self._ensure_playwright()
        
        # Try to reuse existing browser
        for browser_id, browser_instance in self.browsers.items():
            if not browser_instance.is_closed and len(browser_instance.contexts) < 3:
                browser_instance.update_last_used()
                return browser_instance
        
        # Check if we can create a new browser
        if len(self.browsers) >= self.max_browsers:
            # Try to clean up old browsers first
            await self._cleanup_old_browsers()
            
            if len(self.browsers) >= self.max_browsers:
                raise RuntimeError(f"Maximum number of browsers ({self.max_browsers}) reached")
        
        # Get Windows-specific browser configuration
        browser_type = 'chromium'
        browser_args = [
            '--disable-blink-features=AutomationControlled',
            '--disable-extensions',
            '--disable-plugins',
            '--disable-dev-shm-usage',
            '--no-sandbox',
        ]
        
        # Windows-specific browser setup
        if is_windows():
            windows_config = get_windows_config()
            if windows_config:
                # Get Windows-specific browser arguments
                windows_args = windows_config.get_browser_args('chrome', fullscreen)
                browser_args = windows_args
                
                # Try to use preferred browser
                preferred_browser = windows_config.get_preferred_browser()
                if preferred_browser:
                    if 'edge' in preferred_browser.name.lower():
                        browser_type = 'chromium'  # Edge uses Chromium engine
                        # Set executable path for Edge
                        if os.path.exists(preferred_browser.path):
                            browser_args.append(f'--executable-path={preferred_browser.path}')
            
            # Windows-specific arguments
            browser_args.extend([
                '--disable-gpu-sandbox',
                '--disable-software-rasterizer',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding',
                '--disable-features=TranslateUI',
                '--disable-ipc-flooding-protection'
            ])
        
        if fullscreen:
            browser_args.extend([
                '--start-fullscreen',
                '--kiosk'
            ])
        
        # Launch browser with Windows compatibility
        try:
            if browser_type == 'chromium':
                browser = await self.playwright_instance.chromium.launch(
                    headless=False,
                    args=browser_args
                )
            else:
                # Fallback to chromium
                browser = await self.playwright_instance.chromium.launch(
                    headless=False,
                    args=browser_args
                )
        except Exception as e:
            logger.error(f"Failed to launch browser with preferred settings: {e}")
            # Fallback to basic configuration
            basic_args = [
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-dev-shm-usage'
            ]
            browser = await self.playwright_instance.chromium.launch(
                headless=False,
                args=basic_args
            )
        
        browser_instance = BrowserInstance(browser=browser)
        browser_id = str(id(browser_instance))
        self.browsers[browser_id] = browser_instance
        
        logger.info(f"Created new browser instance {browser_id} on {sys.platform}")
        return browser_instance
    
    async def _cleanup_loop(self):
        """Background cleanup loop"""
        while not self._shutdown:
            try:
                await asyncio.sleep(self.cleanup_interval)
                if not self._shutdown:
                    await self._cleanup_old_browsers()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
    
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
                     len(browser_instance.contexts) == 0)
                )
                
                if should_cleanup:
                    browsers_to_remove.append(browser_id)
        
        for browser_id in browsers_to_remove:
            await self._close_browser(browser_id)
    
    async def _close_browser(self, browser_id: str):
        """Close a specific browser instance"""
        browser_instance = self.browsers.get(browser_id)
        if not browser_instance:
            return
        
        try:
            # Close all contexts first
            for context in list(browser_instance.contexts):
                try:
                    await context.close()
                except Exception as e:
                    logger.error(f"Error closing context: {e}")
            
            # Close browser
            if not browser_instance.is_closed:
                await browser_instance.browser.close()
                browser_instance.is_closed = True
            
            # Remove from tracking
            del self.browsers[browser_id]
            
            logger.info(f"Closed browser instance {browser_id}")
            
        except Exception as e:
            logger.error(f"Error closing browser {browser_id}: {e}")
    
    async def cleanup_all_browsers(self):
        """Force cleanup of all browsers"""
        browser_ids = list(self.browsers.keys())
        for browser_id in browser_ids:
            await self._close_browser(browser_id)
    
    def get_stats(self) -> Dict:
        """Get browser manager statistics"""
        stats = {
            'total_browsers': len(self.browsers),
            'max_browsers': self.max_browsers,
            'total_contexts': len(self._all_contexts),
            'total_pages': len(self._all_pages),
            'platform': sys.platform,
            'browser_details': [
                {
                    'id': browser_id,
                    'age': instance.age,
                    'idle_time': instance.idle_time,
                    'contexts': len(instance.contexts),
                    'is_closed': instance.is_closed
                }
                for browser_id, instance in self.browsers.items()
            ]
        }
        
        # Add Windows-specific stats
        if is_windows():
            windows_config = get_windows_config()
            if windows_config:
                preferred_browser = windows_config.get_preferred_browser()
                stats['windows_info'] = {
                    'preferred_browser': preferred_browser.name if preferred_browser else 'None',
                    'browsers_available': len(windows_config.browsers),
                    'long_path_support': windows_config.system_info.long_path_support,
                    'admin_privileges': windows_config.system_info.user_has_admin
                }
        
        return stats

# Global browser manager instance
_browser_manager: Optional[BrowserManager] = None

async def get_browser_manager() -> BrowserManager:
    """Get the global browser manager instance"""
    global _browser_manager
    if _browser_manager is None:
        _browser_manager = BrowserManager()
        await _browser_manager.start()
    return _browser_manager

async def shutdown_browser_manager():
    """Shutdown the global browser manager"""
    global _browser_manager
    if _browser_manager:
        await _browser_manager.stop()
        _browser_manager = None