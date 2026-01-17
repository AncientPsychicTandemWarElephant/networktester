"""
WinTestLab v7 - Browser Pool Management Service
Manages browser instances using Playwright for browser automation
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from concurrent.futures import ThreadPoolExecutor
import structlog

from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import selectinload

from ..models.browser_models import (
    BrowserType, SessionStatus, BrowserPoolConfigCreate, BrowserPoolConfigUpdate,
    BrowserSessionCreate, BrowserSessionUpdate, BrowserPoolStatus
)
from ..core.database import get_db_session, Base
from ..core.config import settings


logger = structlog.get_logger(__name__)


class BrowserInstance:
    """Represents a single browser instance"""
    
    def __init__(
        self,
        browser: Browser,
        browser_type: BrowserType,
        pool_config: Dict[str, Any],
        instance_id: str = None
    ):
        self.browser = browser
        self.browser_type = browser_type
        self.pool_config = pool_config
        self.instance_id = instance_id or str(uuid.uuid4())
        self.created_at = datetime.utcnow()
        self.last_used = datetime.utcnow()
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.is_busy = False
        self.error_count = 0
        self.last_error = None
        self.session_id = None
        
    async def create_context(self, context_options: Dict[str, Any] = None) -> BrowserContext:
        """Create a new browser context"""
        try:
            options = context_options or {}
            self.context = await self.browser.new_context(**options)
            return self.context
        except Exception as e:
            logger.error("Failed to create browser context", error=str(e), instance_id=self.instance_id)
            self.error_count += 1
            self.last_error = str(e)
            raise
    
    async def create_page(self) -> Page:
        """Create a new page in the current context"""
        try:
            if not self.context:
                await self.create_context()
            
            self.page = await self.context.new_page()
            return self.page
        except Exception as e:
            logger.error("Failed to create page", error=str(e), instance_id=self.instance_id)
            self.error_count += 1
            self.last_error = str(e)
            raise
    
    async def close_context(self):
        """Close the current browser context"""
        try:
            if self.context:
                await self.context.close()
                self.context = None
                self.page = None
        except Exception as e:
            logger.warning("Error closing browser context", error=str(e), instance_id=self.instance_id)
    
    async def close(self):
        """Close the browser instance"""
        try:
            await self.close_context()
            if self.browser:
                await self.browser.close()
                logger.info("Browser instance closed", instance_id=self.instance_id)
        except Exception as e:
            logger.warning("Error closing browser", error=str(e), instance_id=self.instance_id)
    
    def mark_busy(self, session_id: str = None):
        """Mark instance as busy"""
        self.is_busy = True
        self.last_used = datetime.utcnow()
        self.session_id = session_id
    
    def mark_idle(self):
        """Mark instance as idle"""
        self.is_busy = False
        self.session_id = None
    
    def is_idle_timeout(self, timeout_ms: int) -> bool:
        """Check if instance has exceeded idle timeout"""
        if self.is_busy:
            return False
        
        timeout_seconds = timeout_ms / 1000
        idle_duration = (datetime.utcnow() - self.last_used).total_seconds()
        return idle_duration > timeout_seconds
    
    @property
    def status(self) -> SessionStatus:
        """Get current status"""
        if self.error_count > 3:
            return SessionStatus.ERROR
        elif self.is_busy:
            return SessionStatus.BUSY
        else:
            return SessionStatus.IDLE


class BrowserPool:
    """Manages a pool of browser instances for a specific browser type"""
    
    def __init__(
        self,
        pool_config: Dict[str, Any],
        playwright_instance: Playwright
    ):
        self.pool_config = pool_config
        self.playwright = playwright_instance
        self.pool_name = pool_config.get('pool_name')
        self.browser_type = pool_config.get('browser_type')
        self.max_instances = pool_config.get('max_instances', 5)
        self.launch_options = pool_config.get('launch_options', {})
        self.idle_timeout_ms = pool_config.get('idle_timeout_ms', 60000)
        
        self.instances: Dict[str, BrowserInstance] = {}
        self.instance_lock = asyncio.Lock()
        self.is_healthy = True
        self.last_health_check = datetime.utcnow()
        
        logger.info(
            "Browser pool initialized",
            pool_name=self.pool_name,
            browser_type=self.browser_type,
            max_instances=self.max_instances
        )
    
    async def _launch_browser(self) -> Browser:
        """Launch a new browser instance"""
        try:
            browser_launcher = getattr(self.playwright, self.browser_type)
            if not browser_launcher:
                raise ValueError(f"Unsupported browser type: {self.browser_type}")
            
            # Parse launch options from JSON if it's a string
            launch_options = self.launch_options
            if isinstance(launch_options, str):
                launch_options = json.loads(launch_options)
            
            browser = await browser_launcher.launch(**launch_options)
            logger.info("Browser launched successfully", browser_type=self.browser_type)
            return browser
            
        except Exception as e:
            logger.error("Failed to launch browser", error=str(e), browser_type=self.browser_type)
            raise
    
    async def get_instance(self, session_id: str = None) -> Optional[BrowserInstance]:
        """Get an available browser instance or create a new one"""
        async with self.instance_lock:
            # First, try to find an idle instance
            for instance in self.instances.values():
                if not instance.is_busy and instance.error_count < 3:
                    instance.mark_busy(session_id)
                    logger.info("Reused existing browser instance", instance_id=instance.instance_id)
                    return instance
            
            # Check if we can create a new instance
            if len(self.instances) >= self.max_instances:
                logger.warning("Browser pool at capacity", pool_name=self.pool_name, max_instances=self.max_instances)
                return None
            
            # Create new instance
            try:
                browser = await self._launch_browser()
                instance = BrowserInstance(
                    browser=browser,
                    browser_type=BrowserType(self.browser_type),
                    pool_config=self.pool_config
                )
                
                self.instances[instance.instance_id] = instance
                instance.mark_busy(session_id)
                
                logger.info("New browser instance created", instance_id=instance.instance_id)
                return instance
                
            except Exception as e:
                logger.error("Failed to create browser instance", error=str(e))
                return None
    
    async def release_instance(self, instance_id: str):
        """Release a browser instance back to the pool"""
        async with self.instance_lock:
            if instance_id in self.instances:
                instance = self.instances[instance_id]
                await instance.close_context()  # Clean up the context
                instance.mark_idle()
                logger.info("Browser instance released", instance_id=instance_id)
    
    async def remove_instance(self, instance_id: str):
        """Remove and close a browser instance"""
        async with self.instance_lock:
            if instance_id in self.instances:
                instance = self.instances.pop(instance_id)
                await instance.close()
                logger.info("Browser instance removed", instance_id=instance_id)
    
    async def cleanup_idle_instances(self):
        """Remove instances that have exceeded idle timeout"""
        async with self.instance_lock:
            instances_to_remove = []
            
            for instance_id, instance in self.instances.items():
                if instance.is_idle_timeout(self.idle_timeout_ms):
                    instances_to_remove.append(instance_id)
            
            for instance_id in instances_to_remove:
                await self.remove_instance(instance_id)
                logger.info("Removed idle browser instance", instance_id=instance_id)
    
    async def health_check(self) -> bool:
        """Perform health check on the pool"""
        try:
            healthy_instances = 0
            total_instances = len(self.instances)
            
            for instance in self.instances.values():
                if instance.error_count < 3:
                    healthy_instances += 1
            
            # Pool is healthy if more than 50% of instances are healthy or if it can create new ones
            self.is_healthy = (
                (healthy_instances / max(total_instances, 1)) > 0.5 or 
                total_instances < self.max_instances
            )
            
            self.last_health_check = datetime.utcnow()
            
            logger.info(
                "Pool health check completed",
                pool_name=self.pool_name,
                healthy_instances=healthy_instances,
                total_instances=total_instances,
                is_healthy=self.is_healthy
            )
            
            return self.is_healthy
            
        except Exception as e:
            logger.error("Health check failed", error=str(e), pool_name=self.pool_name)
            self.is_healthy = False
            return False
    
    def get_status(self) -> BrowserPoolStatus:
        """Get current pool status"""
        active_instances = len(self.instances)
        idle_instances = sum(1 for i in self.instances.values() if not i.is_busy and i.error_count < 3)
        busy_instances = sum(1 for i in self.instances.values() if i.is_busy)
        error_instances = sum(1 for i in self.instances.values() if i.error_count >= 3)
        
        return BrowserPoolStatus(
            pool_id=self.pool_config.get('id', 0),
            pool_name=self.pool_name,
            browser_type=BrowserType(self.browser_type),
            max_instances=self.max_instances,
            active_instances=active_instances,
            idle_instances=idle_instances,
            busy_instances=busy_instances,
            error_instances=error_instances,
            is_healthy=self.is_healthy,
            last_health_check=self.last_health_check,
            resource_usage={
                "total_instances": active_instances,
                "capacity_used_percent": (active_instances / self.max_instances) * 100,
                "average_error_count": sum(i.error_count for i in self.instances.values()) / max(active_instances, 1)
            }
        )
    
    async def close(self):
        """Close all browser instances in the pool"""
        async with self.instance_lock:
            for instance in self.instances.values():
                await instance.close()
            
            self.instances.clear()
            logger.info("Browser pool closed", pool_name=self.pool_name)


class BrowserPoolService:
    """Main browser pool management service"""
    
    def __init__(self):
        self.playwright_instance: Optional[Playwright] = None
        self.pools: Dict[int, BrowserPool] = {}  # pool_id -> BrowserPool
        self.pool_configs: Dict[int, Dict[str, Any]] = {}
        self.cleanup_task: Optional[asyncio.Task] = None
        self.health_check_task: Optional[asyncio.Task] = None
        self.is_initialized = False
        
        logger.info("BrowserPoolService initialized")
    
    async def initialize(self):
        """Initialize the browser pool service"""
        try:
            if self.is_initialized:
                return
                
            # Initialize Playwright
            self.playwright_instance = await async_playwright().start()
            
            # Load pool configurations from database
            async with get_db_session() as db:
                await self._load_pool_configurations(db)
            
            # Start background tasks
            self.cleanup_task = asyncio.create_task(self._cleanup_loop())
            self.health_check_task = asyncio.create_task(self._health_check_loop())
            
            self.is_initialized = True
            logger.info("BrowserPoolService initialized successfully")
            
        except Exception as e:
            logger.error("Failed to initialize BrowserPoolService", error=str(e))
            raise
    
    async def _load_pool_configurations(self, db: AsyncSession):
        """Load browser pool configurations from database"""
        try:
            # This assumes we have a table for browser_pool_config
            # We'll need to create the SQLAlchemy models for this
            # For now, create default configurations
            
            default_configs = [
                {
                    'id': 1,
                    'pool_name': 'chrome-headless-pool',
                    'browser_type': 'chromium',
                    'max_instances': 3,
                    'launch_options': {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]},
                    'idle_timeout_ms': 60000,
                    'is_active': True
                },
                {
                    'id': 2,
                    'pool_name': 'firefox-pool',
                    'browser_type': 'firefox',
                    'max_instances': 2,
                    'launch_options': {"headless": True},
                    'idle_timeout_ms': 60000,
                    'is_active': True
                },
                {
                    'id': 3,
                    'pool_name': 'webkit-pool',
                    'browser_type': 'webkit',
                    'max_instances': 2,
                    'launch_options': {"headless": True},
                    'idle_timeout_ms': 60000,
                    'is_active': True
                }
            ]
            
            for config in default_configs:
                if config['is_active']:
                    self.pool_configs[config['id']] = config
                    # Create the pool
                    pool = BrowserPool(config, self.playwright_instance)
                    self.pools[config['id']] = pool
                    
            logger.info("Loaded browser pool configurations", pool_count=len(self.pools))
            
        except Exception as e:
            logger.error("Failed to load pool configurations", error=str(e))
            raise
    
    async def get_browser_instance(
        self,
        pool_id: int = None,
        browser_type: BrowserType = None,
        session_id: str = None
    ) -> Tuple[Optional[BrowserInstance], Optional[int]]:
        """Get a browser instance from the specified pool or best available pool"""
        try:
            if not self.is_initialized:
                await self.initialize()
            
            target_pools = []
            
            if pool_id and pool_id in self.pools:
                target_pools = [self.pools[pool_id]]
            elif browser_type:
                # Find pools matching the browser type
                target_pools = [
                    pool for pool in self.pools.values()
                    if pool.browser_type == browser_type.value
                ]
            else:
                # Use any available pool
                target_pools = list(self.pools.values())
            
            # Try to get an instance from target pools
            for pool in target_pools:
                instance = await pool.get_instance(session_id)
                if instance:
                    return instance, pool.pool_config['id']
            
            logger.warning("No browser instances available", pool_id=pool_id, browser_type=browser_type)
            return None, None
            
        except Exception as e:
            logger.error("Failed to get browser instance", error=str(e))
            return None, None
    
    async def release_browser_instance(self, pool_id: int, instance_id: str):
        """Release a browser instance back to its pool"""
        try:
            if pool_id in self.pools:
                await self.pools[pool_id].release_instance(instance_id)
        except Exception as e:
            logger.error("Failed to release browser instance", error=str(e), pool_id=pool_id, instance_id=instance_id)
    
    async def remove_browser_instance(self, pool_id: int, instance_id: str):
        """Remove a browser instance from its pool"""
        try:
            if pool_id in self.pools:
                await self.pools[pool_id].remove_instance(instance_id)
        except Exception as e:
            logger.error("Failed to remove browser instance", error=str(e), pool_id=pool_id, instance_id=instance_id)
    
    async def get_pool_status(self, pool_id: int = None) -> List[BrowserPoolStatus]:
        """Get status of one or all pools"""
        try:
            if pool_id:
                if pool_id in self.pools:
                    return [self.pools[pool_id].get_status()]
                else:
                    return []
            else:
                return [pool.get_status() for pool in self.pools.values()]
                
        except Exception as e:
            logger.error("Failed to get pool status", error=str(e))
            return []
    
    async def create_pool(self, config: BrowserPoolConfigCreate) -> int:
        """Create a new browser pool"""
        try:
            # In a real implementation, this would save to database first
            pool_id = max(self.pool_configs.keys(), default=0) + 1
            
            pool_config = {
                'id': pool_id,
                'pool_name': config.pool_name,
                'browser_type': config.browser_type.value,
                'max_instances': config.max_instances,
                'launch_options': config.launch_options or {},
                'idle_timeout_ms': config.idle_timeout_ms,
                'is_active': config.is_active
            }
            
            if config.is_active:
                pool = BrowserPool(pool_config, self.playwright_instance)
                self.pools[pool_id] = pool
            
            self.pool_configs[pool_id] = pool_config
            
            logger.info("Browser pool created", pool_id=pool_id, pool_name=config.pool_name)
            return pool_id
            
        except Exception as e:
            logger.error("Failed to create browser pool", error=str(e))
            raise
    
    async def update_pool(self, pool_id: int, config: BrowserPoolConfigUpdate) -> bool:
        """Update an existing browser pool"""
        try:
            if pool_id not in self.pool_configs:
                return False
            
            # Update configuration
            pool_config = self.pool_configs[pool_id]
            update_data = config.dict(exclude_unset=True)
            
            for key, value in update_data.items():
                if key in pool_config:
                    pool_config[key] = value
            
            # If pool exists and is being deactivated, close it
            if pool_id in self.pools and not config.is_active:
                await self.pools[pool_id].close()
                del self.pools[pool_id]
            
            # If pool doesn't exist and is being activated, create it
            elif pool_id not in self.pools and config.is_active:
                pool = BrowserPool(pool_config, self.playwright_instance)
                self.pools[pool_id] = pool
            
            logger.info("Browser pool updated", pool_id=pool_id)
            return True
            
        except Exception as e:
            logger.error("Failed to update browser pool", error=str(e))
            return False
    
    async def delete_pool(self, pool_id: int) -> bool:
        """Delete a browser pool"""
        try:
            if pool_id in self.pools:
                await self.pools[pool_id].close()
                del self.pools[pool_id]
            
            if pool_id in self.pool_configs:
                del self.pool_configs[pool_id]
            
            logger.info("Browser pool deleted", pool_id=pool_id)
            return True
            
        except Exception as e:
            logger.error("Failed to delete browser pool", error=str(e))
            return False
    
    async def _cleanup_loop(self):
        """Background task to cleanup idle instances"""
        while True:
            try:
                for pool in self.pools.values():
                    await pool.cleanup_idle_instances()
                
                # Wait for next cleanup cycle (5 minutes)
                await asyncio.sleep(300)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in cleanup loop", error=str(e))
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def _health_check_loop(self):
        """Background task to perform health checks"""
        while True:
            try:
                for pool in self.pools.values():
                    await pool.health_check()
                
                # Wait for next health check cycle (1 minute)
                await asyncio.sleep(60)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in health check loop", error=str(e))
                await asyncio.sleep(30)  # Wait 30 seconds before retrying
    
    async def shutdown(self):
        """Shutdown the browser pool service"""
        try:
            # Cancel background tasks
            if self.cleanup_task:
                self.cleanup_task.cancel()
            
            if self.health_check_task:
                self.health_check_task.cancel()
            
            # Close all pools
            for pool in self.pools.values():
                await pool.close()
            
            # Close Playwright
            if self.playwright_instance:
                await self.playwright_instance.stop()
            
            self.is_initialized = False
            logger.info("BrowserPoolService shutdown completed")
            
        except Exception as e:
            logger.error("Error during shutdown", error=str(e))


# Global instance
browser_pool_service = BrowserPoolService()


async def get_browser_pool_service() -> BrowserPoolService:
    """Dependency to get browser pool service"""
    if not browser_pool_service.is_initialized:
        await browser_pool_service.initialize()
    return browser_pool_service