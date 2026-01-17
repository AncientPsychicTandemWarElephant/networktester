"""
Resource Manager for WinTestLab v6.1.0+
Advanced resource cleanup, memory management, and lifecycle tracking
"""

import asyncio
import logging
import gc
import weakref
import psutil
import threading
import time
from typing import Dict, List, Optional, Any, Callable, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
from collections import defaultdict, deque
import traceback


class ResourceType(Enum):
    """Types of managed resources"""
    BROWSER = "browser"
    PAGE = "page"
    CONTEXT = "context"
    WEBSOCKET = "websocket"
    THREAD = "thread"
    PROCESS = "process"
    FILE_HANDLE = "file_handle"
    MEMORY_BLOCK = "memory_block"
    CUSTOM = "custom"


class ResourceStatus(Enum):
    """Resource lifecycle status"""
    CREATED = "created"
    ACTIVE = "active"
    IDLE = "idle"
    CLOSING = "closing"
    CLOSED = "closed"
    ERROR = "error"
    LEAKED = "leaked"


@dataclass
class ResourceInfo:
    """Information about managed resource"""
    resource_id: str
    resource_type: ResourceType
    resource_ref: weakref.ref
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    status: ResourceStatus = ResourceStatus.CREATED
    memory_usage: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    cleanup_handlers: List[Callable] = field(default_factory=list)
    parent_id: Optional[str] = None
    children_ids: Set[str] = field(default_factory=set)
    
    @property
    def age_seconds(self) -> float:
        """Get resource age in seconds"""
        return (datetime.now() - self.created_at).total_seconds()
    
    @property
    def idle_seconds(self) -> float:
        """Get idle time in seconds"""
        return (datetime.now() - self.last_accessed).total_seconds()
    
    @property
    def is_alive(self) -> bool:
        """Check if resource is still alive"""
        return self.resource_ref() is not None


@dataclass
class MemorySnapshot:
    """Memory usage snapshot"""
    timestamp: datetime
    process_memory_mb: float
    system_memory_mb: float
    managed_resources_count: int
    gc_objects_count: int
    gc_collected: int = 0


class ResourceManager:
    """Advanced resource lifecycle management"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize resource manager"""
        self.config = config or {}
        self.logger = logging.getLogger('WinTestLab.ResourceManager')
        
        # Configuration
        self.max_idle_time = self.config.get('max_idle_time', 300.0)  # 5 minutes
        self.cleanup_interval = self.config.get('cleanup_interval', 60.0)  # 1 minute
        self.gc_interval = self.config.get('gc_interval', 120.0)  # 2 minutes
        self.memory_check_interval = self.config.get('memory_check_interval', 30.0)  # 30 seconds
        self.max_memory_mb = self.config.get('max_memory_mb', 1024)  # 1GB
        self.memory_warning_threshold = self.config.get('memory_warning_threshold', 0.8)
        self.enable_memory_monitoring = self.config.get('enable_memory_monitoring', True)
        self.enable_leak_detection = self.config.get('enable_leak_detection', True)
        
        # Resource tracking
        self.resources: Dict[str, ResourceInfo] = {}
        self.resources_by_type: Dict[ResourceType, Set[str]] = defaultdict(set)
        self.resource_hierarchy: Dict[str, Set[str]] = defaultdict(set)  # parent -> children
        
        # Memory monitoring
        self.memory_snapshots: deque = deque(maxlen=100)
        self.memory_warnings: deque = deque(maxlen=50)
        
        # Statistics
        self.stats = {
            'total_created': 0,
            'total_cleaned': 0,
            'total_leaked': 0,
            'gc_collections': 0,
            'memory_warnings': 0,
            'cleanup_errors': 0
        }
        
        # Background tasks
        self.cleanup_task: Optional[asyncio.Task] = None
        self.gc_task: Optional[asyncio.Task] = None
        self.memory_task: Optional[asyncio.Task] = None
        self.running = False
        
        # Thread safety
        self.resource_lock = asyncio.Lock()
        
        # Cleanup callbacks
        self.cleanup_callbacks: List[Callable] = []
        
        # Process reference for monitoring
        self.process = psutil.Process()
    
    async def start(self):
        """Start resource manager"""
        self.running = True
        
        # Start background tasks
        self.cleanup_task = asyncio.create_task(self._cleanup_loop())
        self.gc_task = asyncio.create_task(self._gc_loop())
        
        if self.enable_memory_monitoring:
            self.memory_task = asyncio.create_task(self._memory_monitoring_loop())
        
        self.logger.info("Resource manager started")
    
    async def stop(self):
        """Stop resource manager and cleanup all resources"""
        self.running = False
        
        # Cancel background tasks
        for task in [self.cleanup_task, self.gc_task, self.memory_task]:
            if task:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        
        # Cleanup all remaining resources
        await self.cleanup_all_resources()
        
        self.logger.info("Resource manager stopped")
    
    async def register_resource(self, 
                               resource: Any,
                               resource_type: ResourceType,
                               resource_id: Optional[str] = None,
                               parent_id: Optional[str] = None,
                               cleanup_handler: Optional[Callable] = None,
                               **metadata) -> str:
        """Register resource for lifecycle management"""
        
        if resource_id is None:
            resource_id = f"{resource_type.value}_{id(resource)}_{int(time.time() * 1000)}"
        
        async with self.resource_lock:
            # Create weak reference to avoid circular references
            resource_ref = weakref.ref(resource, self._resource_finalized)
            
            # Create resource info
            resource_info = ResourceInfo(
                resource_id=resource_id,
                resource_type=resource_type,
                resource_ref=resource_ref,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                status=ResourceStatus.CREATED,
                parent_id=parent_id,
                metadata=metadata
            )
            
            # Add cleanup handler if provided
            if cleanup_handler:
                resource_info.cleanup_handlers.append(cleanup_handler)
            
            # Calculate memory usage
            try:
                resource_info.memory_usage = self._estimate_memory_usage(resource)
            except Exception as e:
                self.logger.debug(f"Failed to estimate memory usage: {e}")
            
            # Store resource info
            self.resources[resource_id] = resource_info
            self.resources_by_type[resource_type].add(resource_id)
            
            # Handle parent-child relationship
            if parent_id and parent_id in self.resources:
                self.resources[parent_id].children_ids.add(resource_id)
                self.resource_hierarchy[parent_id].add(resource_id)
            
            self.stats['total_created'] += 1
            
            self.logger.debug(f"Registered {resource_type.value} resource: {resource_id}")
            
            return resource_id
    
    async def unregister_resource(self, resource_id: str) -> bool:
        """Unregister and cleanup resource"""
        async with self.resource_lock:
            if resource_id not in self.resources:
                return False
            
            resource_info = self.resources[resource_id]
            
            # Cleanup children first
            for child_id in list(resource_info.children_ids):
                await self.unregister_resource(child_id)
            
            # Execute cleanup handlers
            await self._cleanup_resource(resource_info)
            
            # Remove from tracking
            self._remove_resource_from_tracking(resource_id)
            
            return True
    
    async def access_resource(self, resource_id: str) -> bool:
        """Mark resource as accessed"""
        async with self.resource_lock:
            if resource_id in self.resources:
                resource_info = self.resources[resource_id]
                resource_info.last_accessed = datetime.now()
                resource_info.access_count += 1
                
                if resource_info.status == ResourceStatus.IDLE:
                    resource_info.status = ResourceStatus.ACTIVE
                
                return True
            return False
    
    async def set_resource_status(self, resource_id: str, status: ResourceStatus):
        """Update resource status"""
        async with self.resource_lock:
            if resource_id in self.resources:
                self.resources[resource_id].status = status
    
    async def add_cleanup_handler(self, resource_id: str, handler: Callable):
        """Add cleanup handler to resource"""
        async with self.resource_lock:
            if resource_id in self.resources:
                self.resources[resource_id].cleanup_handlers.append(handler)
    
    async def cleanup_idle_resources(self, max_idle_time: Optional[float] = None) -> int:
        """Cleanup idle resources"""
        if max_idle_time is None:
            max_idle_time = self.max_idle_time
        
        cleaned_count = 0
        now = datetime.now()
        
        async with self.resource_lock:
            idle_resources = [
                resource_id for resource_id, resource_info in self.resources.items()
                if (resource_info.status == ResourceStatus.IDLE and
                    (now - resource_info.last_accessed).total_seconds() > max_idle_time)
            ]
        
        # Cleanup idle resources (outside lock to avoid deadlock)
        for resource_id in idle_resources:
            if await self.unregister_resource(resource_id):
                cleaned_count += 1
        
        if cleaned_count > 0:
            self.logger.info(f"Cleaned up {cleaned_count} idle resources")
        
        return cleaned_count
    
    async def cleanup_resources_by_type(self, resource_type: ResourceType) -> int:
        """Cleanup all resources of specific type"""
        async with self.resource_lock:
            resource_ids = list(self.resources_by_type[resource_type])
        
        cleaned_count = 0
        for resource_id in resource_ids:
            if await self.unregister_resource(resource_id):
                cleaned_count += 1
        
        return cleaned_count
    
    async def cleanup_all_resources(self) -> int:
        """Cleanup all managed resources"""
        async with self.resource_lock:
            resource_ids = list(self.resources.keys())
        
        cleaned_count = 0
        for resource_id in resource_ids:
            try:
                if await self.unregister_resource(resource_id):
                    cleaned_count += 1
            except Exception as e:
                self.logger.error(f"Error cleaning up resource {resource_id}: {e}")
        
        self.logger.info(f"Cleaned up {cleaned_count} resources")
        return cleaned_count
    
    async def force_garbage_collection(self) -> Dict[str, int]:
        """Force garbage collection and return statistics"""
        gc_before = {
            'objects': len(gc.get_objects()),
            'garbage': len(gc.garbage)
        }
        
        # Force garbage collection
        collected = gc.collect()
        
        gc_after = {
            'objects': len(gc.get_objects()),
            'garbage': len(gc.garbage)
        }
        
        self.stats['gc_collections'] += 1
        
        gc_stats = {
            'collected': collected,
            'objects_before': gc_before['objects'],
            'objects_after': gc_after['objects'],
            'objects_freed': gc_before['objects'] - gc_after['objects'],
            'garbage_before': gc_before['garbage'],
            'garbage_after': gc_after['garbage']
        }
        
        self.logger.debug(f"Garbage collection: {gc_stats}")
        return gc_stats
    
    async def detect_leaks(self) -> List[str]:
        """Detect potential resource leaks"""
        if not self.enable_leak_detection:
            return []
        
        leaks = []
        now = datetime.now()
        leak_threshold = timedelta(hours=1)  # Resources older than 1 hour
        
        async with self.resource_lock:
            for resource_id, resource_info in self.resources.items():
                # Check if resource reference is dead but still tracked
                if not resource_info.is_alive:
                    if resource_info.status != ResourceStatus.CLOSED:
                        resource_info.status = ResourceStatus.LEAKED
                        leaks.append(resource_id)
                        self.stats['total_leaked'] += 1
                        continue
                
                # Check for very old resources
                if now - resource_info.created_at > leak_threshold:
                    if resource_info.access_count == 0:  # Never accessed
                        leaks.append(resource_id)
                        self.logger.warning(
                            f"Potential leak detected: {resource_id} "
                            f"({resource_info.resource_type.value}) "
                            f"age: {resource_info.age_seconds:.1f}s"
                        )
        
        return leaks
    
    def add_cleanup_callback(self, callback: Callable):
        """Add global cleanup callback"""
        self.cleanup_callbacks.append(callback)
    
    async def _cleanup_loop(self):
        """Background cleanup loop"""
        while self.running:
            try:
                await asyncio.sleep(self.cleanup_interval)
                
                # Cleanup idle resources
                await self.cleanup_idle_resources()
                
                # Detect and report leaks
                leaks = await self.detect_leaks()
                if leaks:
                    self.logger.warning(f"Detected {len(leaks)} potential resource leaks")
                
                # Execute global cleanup callbacks
                for callback in self.cleanup_callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback()
                        else:
                            callback()
                    except Exception as e:
                        self.logger.error(f"Cleanup callback error: {e}")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Cleanup loop error: {e}")
    
    async def _gc_loop(self):
        """Background garbage collection loop"""
        while self.running:
            try:
                await asyncio.sleep(self.gc_interval)
                await self.force_garbage_collection()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"GC loop error: {e}")
    
    async def _memory_monitoring_loop(self):
        """Background memory monitoring loop"""
        while self.running:
            try:
                await asyncio.sleep(self.memory_check_interval)
                await self._check_memory_usage()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Memory monitoring error: {e}")
    
    async def _check_memory_usage(self):
        """Check memory usage and alert if necessary"""
        try:
            # Get memory info
            memory_info = self.process.memory_info()
            process_memory_mb = memory_info.rss / (1024 * 1024)  # Convert to MB
            
            system_memory = psutil.virtual_memory()
            system_memory_mb = system_memory.used / (1024 * 1024)
            
            # Create memory snapshot
            snapshot = MemorySnapshot(
                timestamp=datetime.now(),
                process_memory_mb=process_memory_mb,
                system_memory_mb=system_memory_mb,
                managed_resources_count=len(self.resources),
                gc_objects_count=len(gc.get_objects())
            )
            
            self.memory_snapshots.append(snapshot)
            
            # Check for memory warnings
            if process_memory_mb > self.max_memory_mb * self.memory_warning_threshold:
                warning_msg = (
                    f"High memory usage: {process_memory_mb:.1f}MB "
                    f"(threshold: {self.max_memory_mb * self.memory_warning_threshold:.1f}MB)"
                )
                
                self.memory_warnings.append({
                    'timestamp': datetime.now(),
                    'message': warning_msg,
                    'memory_mb': process_memory_mb,
                    'resources_count': len(self.resources)
                })
                
                self.stats['memory_warnings'] += 1
                self.logger.warning(warning_msg)
                
                # Trigger cleanup if memory usage is critical
                if process_memory_mb > self.max_memory_mb:
                    self.logger.warning("Critical memory usage - triggering emergency cleanup")
                    await self.cleanup_idle_resources(max_idle_time=60.0)  # Cleanup after 1 minute
                    await self.force_garbage_collection()
                    
        except Exception as e:
            self.logger.error(f"Memory check error: {e}")
    
    async def _cleanup_resource(self, resource_info: ResourceInfo):
        """Execute cleanup for specific resource"""
        resource_info.status = ResourceStatus.CLOSING
        
        try:
            # Execute cleanup handlers
            for handler in resource_info.cleanup_handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler()
                    else:
                        handler()
                except Exception as e:
                    self.logger.error(f"Cleanup handler error for {resource_info.resource_id}: {e}")
                    self.stats['cleanup_errors'] += 1
            
            resource_info.status = ResourceStatus.CLOSED
            self.stats['total_cleaned'] += 1
            
        except Exception as e:
            resource_info.status = ResourceStatus.ERROR
            self.logger.error(f"Resource cleanup error for {resource_info.resource_id}: {e}")
            self.stats['cleanup_errors'] += 1
    
    def _remove_resource_from_tracking(self, resource_id: str):
        """Remove resource from all tracking structures"""
        if resource_id in self.resources:
            resource_info = self.resources[resource_id]
            
            # Remove from type tracking
            self.resources_by_type[resource_info.resource_type].discard(resource_id)
            
            # Remove from parent's children
            if resource_info.parent_id:
                parent_info = self.resources.get(resource_info.parent_id)
                if parent_info:
                    parent_info.children_ids.discard(resource_id)
                self.resource_hierarchy[resource_info.parent_id].discard(resource_id)
            
            # Remove from hierarchy
            if resource_id in self.resource_hierarchy:
                del self.resource_hierarchy[resource_id]
            
            # Remove from main tracking
            del self.resources[resource_id]
    
    def _resource_finalized(self, ref):
        """Called when a resource is finalized by garbage collector"""
        # Find resource by weak reference
        for resource_id, resource_info in list(self.resources.items()):
            if resource_info.resource_ref is ref:
                resource_info.status = ResourceStatus.CLOSED
                self.logger.debug(f"Resource finalized by GC: {resource_id}")
                break
    
    def _estimate_memory_usage(self, resource: Any) -> int:
        """Estimate memory usage of resource"""
        try:
            import sys
            
            # Basic size estimation
            if hasattr(resource, '__sizeof__'):
                return resource.__sizeof__()
            else:
                return sys.getsizeof(resource)
        except Exception:
            return 0
    
    def get_resource_stats(self) -> Dict[str, Any]:
        """Get comprehensive resource statistics"""
        now = datetime.now()
        
        # Resource counts by type
        resources_by_type = {
            resource_type.value: len(resource_ids)
            for resource_type, resource_ids in self.resources_by_type.items()
            if resource_ids
        }
        
        # Resource counts by status
        resources_by_status = defaultdict(int)
        total_memory = 0
        oldest_resource = None
        most_accessed = None
        
        for resource_info in self.resources.values():
            resources_by_status[resource_info.status.value] += 1
            total_memory += resource_info.memory_usage
            
            if oldest_resource is None or resource_info.created_at < oldest_resource.created_at:
                oldest_resource = resource_info
            
            if most_accessed is None or resource_info.access_count > most_accessed.access_count:
                most_accessed = resource_info
        
        # Memory statistics
        memory_stats = {}
        if self.memory_snapshots:
            latest_snapshot = self.memory_snapshots[-1]
            memory_stats = {
                'current_process_mb': latest_snapshot.process_memory_mb,
                'current_system_mb': latest_snapshot.system_memory_mb,
                'managed_memory_mb': total_memory / (1024 * 1024),
                'last_check': latest_snapshot.timestamp.isoformat()
            }
        
        return {
            'total_resources': len(self.resources),
            'resources_by_type': resources_by_type,
            'resources_by_status': dict(resources_by_status),
            'statistics': self.stats,
            'memory': memory_stats,
            'oldest_resource': {
                'id': oldest_resource.resource_id,
                'type': oldest_resource.resource_type.value,
                'age_seconds': oldest_resource.age_seconds
            } if oldest_resource else None,
            'most_accessed_resource': {
                'id': most_accessed.resource_id,
                'type': most_accessed.resource_type.value,
                'access_count': most_accessed.access_count
            } if most_accessed else None,
            'memory_warnings_count': len(self.memory_warnings),
            'last_gc_time': datetime.now().isoformat()  # Placeholder
        }
    
    def get_resource_details(self, resource_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about specific resource"""
        if resource_id not in self.resources:
            return None
        
        resource_info = self.resources[resource_id]
        
        return {
            'resource_id': resource_info.resource_id,
            'resource_type': resource_info.resource_type.value,
            'status': resource_info.status.value,
            'created_at': resource_info.created_at.isoformat(),
            'last_accessed': resource_info.last_accessed.isoformat(),
            'age_seconds': resource_info.age_seconds,
            'idle_seconds': resource_info.idle_seconds,
            'access_count': resource_info.access_count,
            'memory_usage': resource_info.memory_usage,
            'is_alive': resource_info.is_alive,
            'parent_id': resource_info.parent_id,
            'children_count': len(resource_info.children_ids),
            'cleanup_handlers_count': len(resource_info.cleanup_handlers),
            'metadata': resource_info.metadata
        }