"""
WinTestLab v7.0 - Desktop Connection Manager Module
Adapted from v6 distributed WebSocket connection manager for local desktop SQLite and file operations
Focused on local database connections, file handles, and desktop process management
"""

import asyncio
import logging
import time
import sqlite3
import os
import psutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple, Any, Union
from enum import Enum
from dataclasses import dataclass, field
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import json
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

class ConnectionState(Enum):
    """Connection states for desktop resource tracking"""
    INITIALIZING = "initializing"
    CONNECTED = "connected" 
    IDLE = "idle"
    ACTIVE = "active"
    CLOSING = "closing"
    CLOSED = "closed"
    FAILED = "failed"
    RECONNECTING = "reconnecting"

class ResourceType(Enum):
    """Types of desktop resources being managed"""
    DATABASE = "database"
    FILE_HANDLE = "file_handle"
    PROCESS = "process"
    TEMP_FILE = "temp_file"
    MEMORY_CACHE = "memory_cache"

class HealthStatus(Enum):
    """Health check statuses for desktop resources"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"

@dataclass
class ConnectionMetrics:
    """Metrics for desktop connection monitoring"""
    total_connections: int = 0
    active_database_connections: int = 0
    active_file_handles: int = 0
    active_processes: int = 0
    failed_connections: int = 0
    reconnection_attempts: int = 0
    successful_reconnections: int = 0
    average_connection_time: float = 0.0
    connection_success_rate: float = 100.0
    last_failure_time: Optional[datetime] = None
    database_query_failures: int = 0
    file_operation_failures: int = 0
    connection_pool_hits: int = 0
    connection_pool_misses: int = 0
    
@dataclass
class ResourceInfo:
    """Information about a desktop resource connection"""
    id: str
    resource_type: ResourceType
    state: ConnectionState
    created_at: datetime
    last_activity: datetime
    resource_path: str
    connection_object: Optional[Any] = None  # SQLite connection, file handle, etc.
    operation_count: int = 0
    error_count: int = 0
    health_status: HealthStatus = HealthStatus.UNKNOWN
    metadata: Dict[str, Any] = field(default_factory=dict)
    lock: Optional[threading.Lock] = field(default_factory=threading.Lock)

class SQLiteConnectionPool:
    """SQLite connection pool optimized for desktop single-user application"""
    
    def __init__(self, database_path: str, max_connections: int = 5, 
                 connection_timeout: int = 30, check_same_thread: bool = False):
        self.database_path = database_path
        self.max_connections = max_connections
        self.connection_timeout = connection_timeout
        self.check_same_thread = check_same_thread
        
        # Connection pool
        self.available_connections: deque = deque()
        self.active_connections: Dict[str, sqlite3.Connection] = {}
        self.connection_info: Dict[str, ResourceInfo] = {}
        
        # Pool management
        self.pool_lock = threading.Lock()
        self.total_created = 0
        self.total_closed = 0
        
        # Ensure database directory exists
        os.makedirs(os.path.dirname(database_path) if os.path.dirname(database_path) else ".", exist_ok=True)
        
    def _create_connection(self) -> sqlite3.Connection:
        """Create a new SQLite connection with optimized settings"""
        conn = sqlite3.connect(
            self.database_path, 
            timeout=self.connection_timeout,
            check_same_thread=self.check_same_thread,
            isolation_level=None  # Autocommit mode for better concurrency
        )
        
        # Optimize SQLite for desktop application
        conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
        conn.execute("PRAGMA synchronous=NORMAL")  # Balance safety and performance
        conn.execute("PRAGMA cache_size=10000")  # 10MB cache
        conn.execute("PRAGMA temp_store=MEMORY")  # Store temp data in memory
        conn.execute("PRAGMA mmap_size=268435456")  # 256MB memory map
        
        self.total_created += 1
        return conn
        
    @asynccontextmanager
    async def get_connection(self):
        """Get a connection from the pool (async context manager)"""
        connection_id = f"sqlite_{int(time.time() * 1000)}_{threading.current_thread().ident}"
        conn = None
        
        try:
            with self.pool_lock:
                # Try to get from available pool first
                if self.available_connections:
                    conn = self.available_connections.popleft()
                    logger.debug("Retrieved connection from pool")
                # Create new connection if pool has capacity
                elif len(self.active_connections) < self.max_connections:
                    conn = self._create_connection()
                    logger.debug("Created new database connection")
                else:
                    raise Exception(f"Database connection pool exhausted (max: {self.max_connections})")
                
                # Move to active connections
                self.active_connections[connection_id] = conn
                
                # Create resource info
                self.connection_info[connection_id] = ResourceInfo(
                    id=connection_id,
                    resource_type=ResourceType.DATABASE,
                    state=ConnectionState.CONNECTED,
                    created_at=datetime.now(),
                    last_activity=datetime.now(),
                    resource_path=self.database_path,
                    connection_object=conn,
                    health_status=HealthStatus.HEALTHY
                )
            
            # Test connection health
            try:
                conn.execute("SELECT 1").fetchone()
                yield conn
                
            except sqlite3.Error as e:
                logger.error(f"Database connection health check failed: {e}")
                # Connection is bad, don't return to pool
                conn = None
                raise
                
        finally:
            # Return connection to pool or close it
            with self.pool_lock:
                if connection_id in self.active_connections:
                    del self.active_connections[connection_id]
                    
                if connection_id in self.connection_info:
                    # Update last activity
                    self.connection_info[connection_id].last_activity = datetime.now()
                    self.connection_info[connection_id].state = ConnectionState.IDLE
                
                if conn:
                    # Return healthy connection to pool
                    if len(self.available_connections) < self.max_connections:
                        self.available_connections.append(conn)
                    else:
                        # Pool full, close connection
                        conn.close()
                        self.total_closed += 1
                        
    def close_all_connections(self):
        """Close all connections in the pool"""
        with self.pool_lock:
            # Close active connections
            for conn in self.active_connections.values():
                try:
                    conn.close()
                    self.total_closed += 1
                except Exception as e:
                    logger.warning(f"Error closing active connection: {e}")
                    
            # Close available connections
            while self.available_connections:
                conn = self.available_connections.popleft()
                try:
                    conn.close()
                    self.total_closed += 1
                except Exception as e:
                    logger.warning(f"Error closing pooled connection: {e}")
                    
            self.active_connections.clear()
            self.connection_info.clear()
            
        logger.info(f"Closed all database connections (created: {self.total_created}, closed: {self.total_closed})")
            
    def get_pool_stats(self) -> Dict:
        """Get connection pool statistics"""
        with self.pool_lock:
            return {
                'database_path': self.database_path,
                'max_connections': self.max_connections,
                'available_connections': len(self.available_connections),
                'active_connections': len(self.active_connections),
                'total_created': self.total_created,
                'total_closed': self.total_closed,
                'pool_utilization': (len(self.active_connections) / self.max_connections) * 100,
                'connection_info': {cid: {
                    'state': info.state.value,
                    'last_activity': info.last_activity.isoformat(),
                    'operation_count': info.operation_count,
                    'health_status': info.health_status.value
                } for cid, info in self.connection_info.items()}
            }

class FileHandleManager:
    """Manage file handles with automatic cleanup and monitoring"""
    
    def __init__(self, max_open_files: int = 50):
        self.max_open_files = max_open_files
        self.open_files: Dict[str, ResourceInfo] = {}
        self.file_lock = threading.Lock()
        
    @asynccontextmanager
    async def open_file(self, file_path: str, mode: str = 'r', **kwargs):
        """Open file with automatic resource management"""
        file_id = f"file_{int(time.time() * 1000)}_{hash(file_path)}"
        file_handle = None
        
        try:
            with self.file_lock:
                # Check file handle limit
                if len(self.open_files) >= self.max_open_files:
                    # Try to close idle files
                    self._cleanup_idle_files()
                    
                    if len(self.open_files) >= self.max_open_files:
                        raise Exception(f"Too many open files (max: {self.max_open_files})")
                
                # Ensure directory exists for write operations
                if 'w' in mode or 'a' in mode:
                    os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)
                
                # Open file
                file_handle = open(file_path, mode, **kwargs)
                
                # Track file handle
                self.open_files[file_id] = ResourceInfo(
                    id=file_id,
                    resource_type=ResourceType.FILE_HANDLE,
                    state=ConnectionState.CONNECTED,
                    created_at=datetime.now(),
                    last_activity=datetime.now(),
                    resource_path=file_path,
                    connection_object=file_handle,
                    health_status=HealthStatus.HEALTHY,
                    metadata={'mode': mode, 'size': self._get_file_size(file_path)}
                )
                
            yield file_handle
            
        except Exception as e:
            logger.error(f"File operation failed for {file_path}: {e}")
            raise
            
        finally:
            # Cleanup file handle
            with self.file_lock:
                if file_id in self.open_files:
                    info = self.open_files[file_id]
                    info.last_activity = datetime.now()
                    info.state = ConnectionState.CLOSING
                    del self.open_files[file_id]
                    
                if file_handle:
                    try:
                        file_handle.close()
                    except Exception as e:
                        logger.warning(f"Error closing file handle for {file_path}: {e}")
                        
    def _cleanup_idle_files(self):
        """Close idle file handles to free resources"""
        now = datetime.now()
        idle_threshold = timedelta(minutes=5)  # Close files idle for 5 minutes
        
        files_to_close = []
        for file_id, info in self.open_files.items():
            if now - info.last_activity > idle_threshold:
                files_to_close.append(file_id)
                
        for file_id in files_to_close:
            info = self.open_files[file_id]
            try:
                if info.connection_object:
                    info.connection_object.close()
                del self.open_files[file_id]
                logger.debug(f"Closed idle file: {info.resource_path}")
            except Exception as e:
                logger.warning(f"Error closing idle file {info.resource_path}: {e}")
                
    def _get_file_size(self, file_path: str) -> int:
        """Get file size safely"""
        try:
            return os.path.getsize(file_path)
        except (OSError, FileNotFoundError):
            return 0
            
    def get_file_stats(self) -> Dict:
        """Get file handle statistics"""
        with self.file_lock:
            return {
                'max_open_files': self.max_open_files,
                'current_open_files': len(self.open_files),
                'file_utilization': (len(self.open_files) / self.max_open_files) * 100,
                'open_files': {fid: {
                    'path': info.resource_path,
                    'mode': info.metadata.get('mode', 'unknown'),
                    'size': info.metadata.get('size', 0),
                    'created_at': info.created_at.isoformat(),
                    'last_activity': info.last_activity.isoformat(),
                    'state': info.state.value
                } for fid, info in self.open_files.items()}
            }

class ProcessManager:
    """Manage child processes and external tool interactions"""
    
    def __init__(self, max_processes: int = 10):
        self.max_processes = max_processes
        self.active_processes: Dict[str, ResourceInfo] = {}
        self.process_lock = threading.Lock()
        
    def start_process(self, command: List[str], **kwargs) -> str:
        """Start a managed subprocess"""
        process_id = f"proc_{int(time.time() * 1000)}"
        
        with self.process_lock:
            if len(self.active_processes) >= self.max_processes:
                raise Exception(f"Too many active processes (max: {self.max_processes})")
            
            try:
                # Start process
                import subprocess
                process = subprocess.Popen(command, **kwargs)
                
                # Track process
                self.active_processes[process_id] = ResourceInfo(
                    id=process_id,
                    resource_type=ResourceType.PROCESS,
                    state=ConnectionState.ACTIVE,
                    created_at=datetime.now(),
                    last_activity=datetime.now(),
                    resource_path=" ".join(command),
                    connection_object=process,
                    health_status=HealthStatus.HEALTHY,
                    metadata={'pid': process.pid, 'command': command}
                )
                
                logger.info(f"Started process {process_id}: {' '.join(command)} (PID: {process.pid})")
                return process_id
                
            except Exception as e:
                logger.error(f"Failed to start process: {e}")
                raise
                
    def get_process(self, process_id: str) -> Optional[ResourceInfo]:
        """Get process information"""
        with self.process_lock:
            return self.active_processes.get(process_id)
            
    def terminate_process(self, process_id: str, timeout: int = 5) -> bool:
        """Terminate a managed process"""
        with self.process_lock:
            if process_id not in self.active_processes:
                return False
                
            info = self.active_processes[process_id]
            process = info.connection_object
            
            try:
                if process and process.poll() is None:  # Process is still running
                    process.terminate()
                    
                    # Wait for graceful termination
                    try:
                        process.wait(timeout=timeout)
                    except subprocess.TimeoutExpired:
                        # Force kill if graceful termination failed
                        process.kill()
                        process.wait()
                        
                info.state = ConnectionState.CLOSED
                del self.active_processes[process_id]
                logger.info(f"Terminated process {process_id}")
                return True
                
            except Exception as e:
                logger.error(f"Error terminating process {process_id}: {e}")
                return False
                
    def cleanup_finished_processes(self):
        """Clean up finished processes"""
        with self.process_lock:
            finished_processes = []
            
            for process_id, info in self.active_processes.items():
                process = info.connection_object
                if process and process.poll() is not None:  # Process finished
                    finished_processes.append(process_id)
                    
            for process_id in finished_processes:
                info = self.active_processes[process_id]
                info.state = ConnectionState.CLOSED
                del self.active_processes[process_id]
                logger.debug(f"Cleaned up finished process {process_id}")
                
    def get_process_stats(self) -> Dict:
        """Get process management statistics"""
        with self.process_lock:
            return {
                'max_processes': self.max_processes,
                'active_processes': len(self.active_processes),
                'process_utilization': (len(self.active_processes) / self.max_processes) * 100,
                'processes': {pid: {
                    'command': info.resource_path,
                    'pid': info.metadata.get('pid'),
                    'state': info.state.value,
                    'created_at': info.created_at.isoformat(),
                    'last_activity': info.last_activity.isoformat(),
                    'running_time': (datetime.now() - info.created_at).total_seconds()
                } for pid, info in self.active_processes.items()}
            }

class DesktopConnectionManager:
    """Main connection manager for desktop application resources"""
    
    def __init__(self, database_path: str = None, max_db_connections: int = 5,
                 max_file_handles: int = 50, max_processes: int = 10,
                 enable_auto_cleanup: bool = True, cleanup_interval: int = 300):
        
        # Default database path in user's AppData
        if database_path is None:
            app_data = os.path.join(os.path.expanduser("~"), "AppData", "Local", "WinTestLab")
            database_path = os.path.join(app_data, "wintestlab.db")
            
        self.database_path = database_path
        self.enable_auto_cleanup = enable_auto_cleanup
        self.cleanup_interval = cleanup_interval
        
        # Resource managers
        self.sqlite_pool = SQLiteConnectionPool(database_path, max_db_connections)
        self.file_manager = FileHandleManager(max_file_handles)
        self.process_manager = ProcessManager(max_processes)
        
        # Monitoring and metrics
        self.metrics = ConnectionMetrics()
        self.resource_history: deque = deque(maxlen=1000)
        
        # Background tasks
        self.cleanup_task = None
        self.health_monitor_task = None
        
        # Temporary file tracking
        self.temp_files: Set[str] = set()
        self.temp_file_lock = threading.Lock()
        
    async def start(self):
        """Start desktop connection manager with monitoring"""
        logger.info(f"Starting Desktop Connection Manager")
        logger.info(f"Database path: {self.database_path}")
        
        if self.enable_auto_cleanup:
            self.cleanup_task = asyncio.create_task(self._cleanup_monitor())
            self.health_monitor_task = asyncio.create_task(self._health_monitor())
            
        # Initialize database schema if needed
        await self._initialize_database()
        
    async def stop(self):
        """Stop connection manager gracefully"""
        logger.info("Stopping Desktop Connection Manager")
        
        # Cancel background tasks
        for task in [self.cleanup_task, self.health_monitor_task]:
            if task and not task.cancelled():
                task.cancel()
                
        # Close all connections
        self.sqlite_pool.close_all_connections()
        
        # Terminate processes
        for process_id in list(self.process_manager.active_processes.keys()):
            self.process_manager.terminate_process(process_id)
            
        # Clean up temp files
        await self._cleanup_temp_files()
        
    async def _initialize_database(self):
        """Initialize database schema for the application"""
        try:
            async with self.get_database_connection() as conn:
                # Create basic application tables if they don't exist
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS app_metadata (
                        key TEXT PRIMARY KEY,
                        value TEXT,
                        created_at TEXT,
                        updated_at TEXT
                    )
                """)
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS error_log (
                        id TEXT PRIMARY KEY,
                        timestamp TEXT,
                        component TEXT,
                        error_type TEXT,
                        message TEXT,
                        severity TEXT,
                        resolved INTEGER DEFAULT 0
                    )
                """)
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS resource_usage (
                        timestamp TEXT,
                        resource_type TEXT,
                        resource_count INTEGER,
                        utilization_percent REAL
                    )
                """)
                
                # Set schema version
                conn.execute("""
                    INSERT OR REPLACE INTO app_metadata (key, value, created_at, updated_at)
                    VALUES ('schema_version', '1.0', ?, ?)
                """, (datetime.now().isoformat(), datetime.now().isoformat()))
                
                logger.info("Database schema initialized successfully")
                
        except Exception as e:
            logger.error(f"Failed to initialize database schema: {e}")
            raise
            
    @asynccontextmanager
    async def get_database_connection(self):
        """Get a managed database connection"""
        async with self.sqlite_pool.get_connection() as conn:
            try:
                self.metrics.connection_pool_hits += 1
                yield conn
            except Exception as e:
                self.metrics.database_query_failures += 1
                logger.error(f"Database operation failed: {e}")
                raise
                
    @asynccontextmanager
    async def open_file(self, file_path: str, mode: str = 'r', **kwargs):
        """Get a managed file handle"""
        async with self.file_manager.open_file(file_path, mode, **kwargs) as f:
            try:
                yield f
            except Exception as e:
                self.metrics.file_operation_failures += 1
                logger.error(f"File operation failed for {file_path}: {e}")
                raise
                
    def start_process(self, command: List[str], **kwargs) -> str:
        """Start a managed subprocess"""
        return self.process_manager.start_process(command, **kwargs)
        
    def get_process(self, process_id: str) -> Optional[ResourceInfo]:
        """Get process information"""
        return self.process_manager.get_process(process_id)
        
    def terminate_process(self, process_id: str) -> bool:
        """Terminate a managed process"""
        return self.process_manager.terminate_process(process_id)
        
    def create_temp_file(self, suffix: str = "", prefix: str = "wtl_") -> str:
        """Create a tracked temporary file"""
        import tempfile
        
        with self.temp_file_lock:
            fd, temp_path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
            os.close(fd)  # Close file descriptor, we'll manage the file ourselves
            
            self.temp_files.add(temp_path)
            logger.debug(f"Created temporary file: {temp_path}")
            return temp_path
            
    def cleanup_temp_file(self, temp_path: str):
        """Clean up a specific temporary file"""
        with self.temp_file_lock:
            if temp_path in self.temp_files:
                try:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                    self.temp_files.remove(temp_path)
                    logger.debug(f"Cleaned up temporary file: {temp_path}")
                except Exception as e:
                    logger.warning(f"Failed to cleanup temp file {temp_path}: {e}")
                    
    async def _cleanup_temp_files(self):
        """Clean up all temporary files"""
        with self.temp_file_lock:
            for temp_path in list(self.temp_files):
                try:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                    logger.debug(f"Cleaned up temp file: {temp_path}")
                except Exception as e:
                    logger.warning(f"Failed to cleanup temp file {temp_path}: {e}")
                    
            cleaned_count = len(self.temp_files)
            self.temp_files.clear()
            
            if cleaned_count > 0:
                logger.info(f"Cleaned up {cleaned_count} temporary files")
                
    async def _cleanup_monitor(self):
        """Monitor and cleanup resources periodically"""
        while True:
            try:
                await asyncio.sleep(self.cleanup_interval)
                
                # Cleanup finished processes
                self.process_manager.cleanup_finished_processes()
                
                # Cleanup idle file handles
                self.file_manager._cleanup_idle_files()
                
                # Clean up old temporary files (older than 1 hour)
                current_time = time.time()
                with self.temp_file_lock:
                    old_temp_files = []
                    for temp_path in self.temp_files:
                        try:
                            if os.path.exists(temp_path):
                                file_age = current_time - os.path.getctime(temp_path)
                                if file_age > 3600:  # 1 hour
                                    old_temp_files.append(temp_path)
                        except Exception:
                            # File might not exist, add to cleanup list
                            old_temp_files.append(temp_path)
                            
                    for temp_path in old_temp_files:
                        self.cleanup_temp_file(temp_path)
                        
                logger.debug("Completed resource cleanup cycle")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup monitor: {e}")
                
    async def _health_monitor(self):
        """Monitor resource health and log metrics"""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Update metrics
                db_stats = self.sqlite_pool.get_pool_stats()
                file_stats = self.file_manager.get_file_stats()
                proc_stats = self.process_manager.get_process_stats()
                
                self.metrics.active_database_connections = db_stats['active_connections']
                self.metrics.active_file_handles = file_stats['current_open_files']
                self.metrics.active_processes = proc_stats['active_processes']
                
                # Log resource usage to database
                try:
                    async with self.get_database_connection() as conn:
                        timestamp = datetime.now().isoformat()
                        
                        # Log database connections
                        conn.execute("""
                            INSERT INTO resource_usage (timestamp, resource_type, resource_count, utilization_percent)
                            VALUES (?, ?, ?, ?)
                        """, (timestamp, 'database', self.metrics.active_database_connections, db_stats['pool_utilization']))
                        
                        # Log file handles
                        conn.execute("""
                            INSERT INTO resource_usage (timestamp, resource_type, resource_count, utilization_percent)
                            VALUES (?, ?, ?, ?)
                        """, (timestamp, 'files', self.metrics.active_file_handles, file_stats['file_utilization']))
                        
                        # Log processes
                        conn.execute("""
                            INSERT INTO resource_usage (timestamp, resource_type, resource_count, utilization_percent)
                            VALUES (?, ?, ?, ?)
                        """, (timestamp, 'processes', self.metrics.active_processes, proc_stats['process_utilization']))
                        
                except Exception as e:
                    logger.warning(f"Failed to log resource usage: {e}")
                
                # Check for resource warnings
                if db_stats['pool_utilization'] > 80:
                    logger.warning(f"High database connection pool utilization: {db_stats['pool_utilization']:.1f}%")
                    
                if file_stats['file_utilization'] > 80:
                    logger.warning(f"High file handle utilization: {file_stats['file_utilization']:.1f}%")
                    
                if proc_stats['process_utilization'] > 80:
                    logger.warning(f"High process utilization: {proc_stats['process_utilization']:.1f}%")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health monitor: {e}")
                
    def get_comprehensive_status(self) -> Dict:
        """Get comprehensive status of all managed resources"""
        db_stats = self.sqlite_pool.get_pool_stats()
        file_stats = self.file_manager.get_file_stats()
        proc_stats = self.process_manager.get_process_stats()
        
        # System resource info
        try:
            memory_info = psutil.virtual_memory()
            disk_info = psutil.disk_usage(os.path.dirname(self.database_path))
            system_info = {
                'memory_percent': memory_info.percent,
                'memory_available_gb': memory_info.available / (1024**3),
                'disk_free_gb': disk_info.free / (1024**3),
                'disk_percent': (disk_info.used / disk_info.total) * 100
            }
        except Exception:
            system_info = {}
            
        return {
            'database': db_stats,
            'files': file_stats,
            'processes': proc_stats,
            'metrics': {
                'total_connections': self.metrics.total_connections,
                'active_database_connections': self.metrics.active_database_connections,
                'active_file_handles': self.metrics.active_file_handles,
                'active_processes': self.metrics.active_processes,
                'failed_connections': self.metrics.failed_connections,
                'database_query_failures': self.metrics.database_query_failures,
                'file_operation_failures': self.metrics.file_operation_failures,
                'connection_pool_hits': self.metrics.connection_pool_hits,
                'connection_pool_misses': self.metrics.connection_pool_misses,
                'connection_success_rate': self.metrics.connection_success_rate
            },
            'temporary_files': {
                'count': len(self.temp_files),
                'files': list(self.temp_files)
            },
            'system': system_info,
            'health_summary': self._calculate_overall_health(db_stats, file_stats, proc_stats),
            'timestamp': datetime.now().isoformat()
        }
        
    def _calculate_overall_health(self, db_stats: Dict, file_stats: Dict, proc_stats: Dict) -> str:
        """Calculate overall connection manager health"""
        db_util = db_stats.get('pool_utilization', 0)
        file_util = file_stats.get('file_utilization', 0)
        proc_util = proc_stats.get('process_utilization', 0)
        
        max_util = max(db_util, file_util, proc_util)
        
        if max_util > 90 or self.metrics.failed_connections > 10:
            return "unhealthy"
        elif max_util > 75 or self.metrics.failed_connections > 5:
            return "degraded"
        else:
            return "healthy"