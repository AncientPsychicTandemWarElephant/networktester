"""
Connection Pool Manager for WinTestLab v6.1.0+
Manages WebSocket connections, browser instances, and resource pooling
"""

import asyncio
import logging
import time
import weakref
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import json

try:
    import websockets
    from playwright.async_api import Browser, BrowserContext, Page
except ImportError:
    websockets = None
    Browser = BrowserContext = Page = None


class ConnectionStatus(Enum):
    """Connection status states"""
    IDLE = "idle"
    ACTIVE = "active"
    BUSY = "busy"
    ERROR = "error"
    CLOSED = "closed"


@dataclass
class ConnectionStats:
    """Statistics for a connection"""
    created_at: datetime
    last_used: datetime
    total_requests: int = 0
    total_errors: int = 0
    average_response_time: float = 0.0
    current_load: int = 0
    max_load: int = 10


@dataclass
class PooledConnection:
    """Pooled connection wrapper"""
    connection_id: str
    connection_type: str  # 'websocket', 'browser', 'page'
    connection: Any
    status: ConnectionStatus
    stats: ConnectionStats
    metadata: Dict[str, Any]
    
    def update_stats(self, response_time: float, success: bool = True):
        """Update connection statistics"""
        self.stats.last_used = datetime.now()
        self.stats.total_requests += 1
        
        if not success:
            self.stats.total_errors += 1
        
        # Update average response time
        if self.stats.total_requests == 1:
            self.stats.average_response_time = response_time
        else:
            # Exponential moving average
            alpha = 0.1
            self.stats.average_response_time = (
                alpha * response_time + 
                (1 - alpha) * self.stats.average_response_time
            )


class ConnectionPoolManager:
    """Advanced connection pool management"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize connection pool manager"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.ConnectionPool')
        
        # Pool configuration
        self.max_websocket_connections = self.config.get('max_websocket_connections', 5)
        self.max_browser_instances = self.config.get('max_browser_instances', 3)
        self.max_pages_per_browser = self.config.get('max_pages_per_browser', 10)
        self.connection_timeout = self.config.get('connection_timeout', 30.0)
        self.idle_timeout = self.config.get('idle_timeout', 300.0)  # 5 minutes
        self.cleanup_interval = self.config.get('cleanup_interval', 60.0)  # 1 minute
        
        # Connection pools
        self.websocket_pool: Dict[str, PooledConnection] = {}
        self.browser_pool: Dict[str, PooledConnection] = {}
        self.page_pool: Dict[str, PooledConnection] = {}
        
        # Pool locks for thread safety
        self.websocket_lock = asyncio.Lock()
        self.browser_lock = asyncio.Lock()
        self.page_lock = asyncio.Lock()
        
        # Cleanup task
        self.cleanup_task: Optional[asyncio.Task] = None
        self.running = False
        
    async def start(self):
        """Start the connection pool manager"""
        self.running = True
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        self.logger.info("Connection pool manager started")
    
    async def stop(self):
        """Stop the connection pool manager and clean up all connections"""
        self.running = False
        
        if self.cleanup_task:
            self.cleanup_task.cancel()
            try:
                await self.cleanup_task
            except asyncio.CancelledError:
                pass
        
        # Close all connections
        await self._close_all_connections()
        self.logger.info("Connection pool manager stopped")
    
    async def get_websocket_connection(self, host: str, port: int, **kwargs) -> Optional[Any]:
        """Get or create a WebSocket connection"""
        async with self.websocket_lock:
            connection_key = f"{host}:{port}"
            
            # Check for existing healthy connection
            if connection_key in self.websocket_pool:
                pooled_conn = self.websocket_pool[connection_key]
                if await self._is_connection_healthy(pooled_conn):
                    pooled_conn.status = ConnectionStatus.ACTIVE
                    return pooled_conn.connection
                else:
                    # Remove unhealthy connection
                    await self._close_connection(pooled_conn)
                    del self.websocket_pool[connection_key]
            
            # Create new connection if under limit
            if len(self.websocket_pool) < self.max_websocket_connections:
                try:
                    if websockets:
                        websocket = await asyncio.wait_for(
                            websockets.connect(f"ws://{host}:{port}", **kwargs),
                            timeout=self.connection_timeout
                        )
                        
                        # Create pooled connection
                        pooled_conn = PooledConnection(
                            connection_id=connection_key,
                            connection_type="websocket",
                            connection=websocket,
                            status=ConnectionStatus.ACTIVE,
                            stats=ConnectionStats(
                                created_at=datetime.now(),
                                last_used=datetime.now()
                            ),
                            metadata={"host": host, "port": port}
                        )
                        
                        self.websocket_pool[connection_key] = pooled_conn
                        self.logger.info(f"Created new WebSocket connection: {connection_key}")
                        return websocket
                    
                except Exception as e:
                    self.logger.error(f"Failed to create WebSocket connection to {connection_key}: {e}")
                    return None
            
            self.logger.warning(f"WebSocket pool at capacity ({self.max_websocket_connections})")
            return None
    
    async def get_browser_instance(self, browser_type: str = "chromium", **launch_options) -> Optional[Any]:
        """Get or create a browser instance"""
        async with self.browser_lock:
            browser_key = f"{browser_type}_{hash(str(sorted(launch_options.items())))}"
            
            # Check for existing healthy browser
            if browser_key in self.browser_pool:
                pooled_conn = self.browser_pool[browser_key]
                if await self._is_connection_healthy(pooled_conn):
                    pooled_conn.status = ConnectionStatus.ACTIVE
                    return pooled_conn.connection
                else:
                    # Remove unhealthy browser
                    await self._close_connection(pooled_conn)
                    del self.browser_pool[browser_key]
            
            # Create new browser if under limit
            if len(self.browser_pool) < self.max_browser_instances:
                try:
                    from playwright.async_api import async_playwright
                    
                    # Use existing playwright instance if available
                    if not hasattr(self, '_playwright'):
                        self._playwright = await async_playwright().start()
                    
                    # Launch browser based on type
                    if browser_type == "chromium":
                        browser = await self._playwright.chromium.launch(**launch_options)
                    elif browser_type == "firefox":
                        browser = await self._playwright.firefox.launch(**launch_options)
                    elif browser_type == "webkit":
                        browser = await self._playwright.webkit.launch(**launch_options)
                    else:
                        raise ValueError(f"Unsupported browser type: {browser_type}")
                    
                    # Create pooled connection
                    pooled_conn = PooledConnection(
                        connection_id=browser_key,
                        connection_type="browser",
                        connection=browser,
                        status=ConnectionStatus.ACTIVE,
                        stats=ConnectionStats(
                            created_at=datetime.now(),
                            last_used=datetime.now()
                        ),
                        metadata={"browser_type": browser_type, "launch_options": launch_options}
                    )
                    
                    self.browser_pool[browser_key] = pooled_conn
                    self.logger.info(f"Created new browser instance: {browser_key}")
                    return browser
                    
                except Exception as e:
                    self.logger.error(f"Failed to create browser instance {browser_key}: {e}")
                    return None
            
            self.logger.warning(f"Browser pool at capacity ({self.max_browser_instances})")
            return None
    
    async def get_page(self, browser: Any, context_options: Optional[Dict] = None) -> Optional[Any]:
        """Get or create a page from browser"""
        async with self.page_lock:
            browser_id = str(id(browser))
            page_key = f"{browser_id}_{hash(str(sorted((context_options or {}).items())))}"
            
            # Check for existing page
            if page_key in self.page_pool:
                pooled_conn = self.page_pool[page_key]
                if await self._is_connection_healthy(pooled_conn):
                    # Check if page is not busy
                    if pooled_conn.stats.current_load < pooled_conn.stats.max_load:
                        pooled_conn.status = ConnectionStatus.ACTIVE
                        pooled_conn.stats.current_load += 1
                        return pooled_conn.connection
                else:
                    # Remove unhealthy page
                    await self._close_connection(pooled_conn)
                    del self.page_pool[page_key]
            
            # Count pages for this browser
            browser_pages = [p for p in self.page_pool.values() 
                           if p.metadata.get("browser_id") == browser_id]
            
            # Create new page if under limit
            if len(browser_pages) < self.max_pages_per_browser:
                try:
                    # Create browser context
                    if context_options:
                        context = await browser.new_context(**context_options)
                    else:
                        context = await browser.new_context()
                    
                    page = await context.new_page()
                    
                    # Create pooled connection
                    pooled_conn = PooledConnection(
                        connection_id=page_key,
                        connection_type="page",
                        connection=page,
                        status=ConnectionStatus.ACTIVE,
                        stats=ConnectionStats(
                            created_at=datetime.now(),
                            last_used=datetime.now(),
                            current_load=1
                        ),
                        metadata={
                            "browser_id": browser_id,
                            "context_options": context_options or {}
                        }
                    )
                    
                    self.page_pool[page_key] = pooled_conn
                    self.logger.info(f"Created new page: {page_key}")
                    return page
                    
                except Exception as e:
                    self.logger.error(f"Failed to create page {page_key}: {e}")
                    return None
            
            self.logger.warning(f"Page pool at capacity for browser {browser_id}")
            return None
    
    async def release_connection(self, connection: Any, connection_type: str, success: bool = True, response_time: float = 0.0):
        """Release connection back to pool"""
        pool_map = {
            "websocket": (self.websocket_pool, self.websocket_lock),
            "browser": (self.browser_pool, self.browser_lock),
            "page": (self.page_pool, self.page_lock)
        }
        
        if connection_type not in pool_map:
            return
        
        pool, lock = pool_map[connection_type]
        
        async with lock:
            # Find the connection in the pool
            for pooled_conn in pool.values():
                if pooled_conn.connection == connection:
                    pooled_conn.status = ConnectionStatus.IDLE
                    pooled_conn.update_stats(response_time, success)
                    
                    if connection_type == "page":
                        pooled_conn.stats.current_load = max(0, pooled_conn.stats.current_load - 1)
                    
                    break
    
    async def _is_connection_healthy(self, pooled_conn: PooledConnection) -> bool:
        """Check if connection is healthy"""
        if pooled_conn.status == ConnectionStatus.CLOSED:
            return False
        
        try:
            if pooled_conn.connection_type == "websocket":
                # Check if WebSocket is still open
                return not pooled_conn.connection.closed
            
            elif pooled_conn.connection_type == "browser":
                # Check if browser is still connected
                return pooled_conn.connection.is_connected()
            
            elif pooled_conn.connection_type == "page":
                # Check if page is still alive
                return not pooled_conn.connection.is_closed()
            
            return True
            
        except Exception as e:
            self.logger.debug(f"Connection health check failed: {e}")
            return False
    
    async def _close_connection(self, pooled_conn: PooledConnection):
        """Close a pooled connection"""
        try:
            if pooled_conn.connection_type == "websocket":
                await pooled_conn.connection.close()
            
            elif pooled_conn.connection_type == "browser":
                await pooled_conn.connection.close()
            
            elif pooled_conn.connection_type == "page":
                await pooled_conn.connection.close()
            
            pooled_conn.status = ConnectionStatus.CLOSED
            
        except Exception as e:
            self.logger.debug(f"Error closing connection: {e}")
    
    async def _cleanup_loop(self):
        """Background cleanup of idle/stale connections"""
        while self.running:
            try:
                await asyncio.sleep(self.cleanup_interval)
                await self._cleanup_idle_connections()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Cleanup loop error: {e}")
    
    async def _cleanup_idle_connections(self):
        """Clean up idle connections that have exceeded timeout"""
        now = datetime.now()
        idle_threshold = timedelta(seconds=self.idle_timeout)
        
        # Check all pools
        pools = [
            (self.websocket_pool, self.websocket_lock, "websocket"),
            (self.browser_pool, self.browser_lock, "browser"), 
            (self.page_pool, self.page_lock, "page")
        ]
        
        for pool, lock, pool_type in pools:
            async with lock:
                to_remove = []
                
                for conn_id, pooled_conn in pool.items():
                    # Check if connection is idle and stale
                    if (pooled_conn.status == ConnectionStatus.IDLE and 
                        now - pooled_conn.stats.last_used > idle_threshold):
                        
                        # Verify connection is still healthy before closing
                        if not await self._is_connection_healthy(pooled_conn):
                            to_remove.append(conn_id)
                            continue
                        
                        # Close idle connection
                        await self._close_connection(pooled_conn)
                        to_remove.append(conn_id)
                        self.logger.info(f"Cleaned up idle {pool_type} connection: {conn_id}")
                
                # Remove from pool
                for conn_id in to_remove:
                    del pool[conn_id]
    
    async def _close_all_connections(self):
        """Close all pooled connections"""
        pools = [
            (self.websocket_pool, self.websocket_lock),
            (self.browser_pool, self.browser_lock),
            (self.page_pool, self.page_lock)
        ]
        
        for pool, lock in pools:
            async with lock:
                for pooled_conn in pool.values():
                    await self._close_connection(pooled_conn)
                pool.clear()
        
        # Close playwright instance if exists
        if hasattr(self, '_playwright'):
            try:
                await self._playwright.stop()
            except Exception as e:
                self.logger.debug(f"Error closing playwright: {e}")
    
    def get_pool_stats(self) -> Dict[str, Any]:
        """Get current pool statistics"""
        return {
            "websocket_pool": {
                "size": len(self.websocket_pool),
                "max_size": self.max_websocket_connections,
                "connections": [
                    {
                        "id": conn.connection_id,
                        "status": conn.status.value,
                        "requests": conn.stats.total_requests,
                        "errors": conn.stats.total_errors,
                        "avg_response_time": conn.stats.average_response_time,
                        "last_used": conn.stats.last_used.isoformat()
                    }
                    for conn in self.websocket_pool.values()
                ]
            },
            "browser_pool": {
                "size": len(self.browser_pool),
                "max_size": self.max_browser_instances,
                "browsers": [
                    {
                        "id": conn.connection_id,
                        "status": conn.status.value,
                        "browser_type": conn.metadata.get("browser_type", "unknown"),
                        "requests": conn.stats.total_requests,
                        "errors": conn.stats.total_errors,
                        "last_used": conn.stats.last_used.isoformat()
                    }
                    for conn in self.browser_pool.values()
                ]
            },
            "page_pool": {
                "size": len(self.page_pool),
                "max_size": self.max_pages_per_browser * self.max_browser_instances,
                "pages": [
                    {
                        "id": conn.connection_id,
                        "status": conn.status.value,
                        "current_load": conn.stats.current_load,
                        "max_load": conn.stats.max_load,
                        "requests": conn.stats.total_requests,
                        "errors": conn.stats.total_errors,
                        "last_used": conn.stats.last_used.isoformat()
                    }
                    for conn in self.page_pool.values()
                ]
            }
        }