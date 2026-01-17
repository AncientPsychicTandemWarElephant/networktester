#!/usr/bin/env python3
"""
Thread Manager Module for WinTestLab v4.2
Provides thread-safe operations and concurrent execution control
"""

import asyncio
import threading
import time
import logging
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from collections import deque
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

@dataclass
class QueueItem:
    """Represents an item in a thread-safe queue"""
    id: str
    data: Dict[str, Any]
    queued_at: float = field(default_factory=time.time)
    status: str = 'queued'
    priority: int = 0  # Higher number = higher priority

class ThreadSafeQueue:
    """
    Thread-safe queue implementation with priority support
    """
    
    def __init__(self, max_size: int = 100):
        """
        Initialize thread-safe queue
        
        Args:
            max_size: Maximum queue size
        """
        self.max_size = max_size
        self._queue = deque()
        self._lock = threading.RLock()  # Reentrant lock
        self._condition = threading.Condition(self._lock)
        self._closed = False
    
    def put(self, item: QueueItem, block: bool = True, timeout: Optional[float] = None) -> bool:
        """
        Put item in queue
        
        Args:
            item: Item to add
            block: Whether to block if queue is full
            timeout: Timeout for blocking
            
        Returns:
            bool: True if item was added, False if queue full
            
        Raises:
            RuntimeError: If queue is closed
        """
        with self._condition:
            if self._closed:
                raise RuntimeError("Queue is closed")
            
            if len(self._queue) >= self.max_size:
                if not block:
                    return False
                
                # Wait for space with timeout
                if timeout is None:
                    # Block indefinitely
                    while len(self._queue) >= self.max_size:
                        self._condition.wait()
                else:
                    # Block with timeout
                    end_time = time.time() + timeout
                    while len(self._queue) >= self.max_size and time.time() < end_time:
                        remaining = end_time - time.time()
                        if remaining <= 0:
                            return False
                        self._condition.wait(remaining)
                
                if len(self._queue) >= self.max_size:
                    return False
            
            # Insert item based on priority
            inserted = False
            for i, existing_item in enumerate(self._queue):
                if item.priority > existing_item.priority:
                    self._queue.insert(i, item)
                    inserted = True
                    break
            
            if not inserted:
                self._queue.append(item)
            
            self._condition.notify()
            logger.debug(f"Added item {item.id} to queue (size: {len(self._queue)})")
            return True
    
    def get(self, block: bool = True, timeout: Optional[float] = None) -> Optional[QueueItem]:
        """
        Get item from queue
        
        Args:
            block: Whether to block if queue is empty
            timeout: Timeout for blocking
            
        Returns:
            QueueItem or None if empty/timeout
        """
        with self._condition:
            if not self._queue and not block:
                return None
            
            if timeout is None:
                # Block indefinitely
                while not self._queue and not self._closed:
                    self._condition.wait()
            else:
                # Block with timeout
                end_time = time.time() + timeout
                while not self._queue and not self._closed and time.time() < end_time:
                    remaining = end_time - time.time()
                    if remaining <= 0:
                        return None
                    self._condition.wait(remaining)
            
            if self._queue:
                item = self._queue.popleft()
                self._condition.notify()
                logger.debug(f"Retrieved item {item.id} from queue (size: {len(self._queue)})")
                return item
            
            return None
    
    def peek(self) -> Optional[QueueItem]:
        """Peek at next item without removing it"""
        with self._lock:
            return self._queue[0] if self._queue else None
    
    def remove(self, item_id: str) -> bool:
        """
        Remove specific item from queue
        
        Args:
            item_id: ID of item to remove
            
        Returns:
            bool: True if item was removed
        """
        with self._condition:
            for i, item in enumerate(self._queue):
                if item.id == item_id:
                    del self._queue[i]
                    self._condition.notify()
                    logger.debug(f"Removed item {item_id} from queue")
                    return True
            return False
    
    def size(self) -> int:
        """Get current queue size"""
        with self._lock:
            return len(self._queue)
    
    def is_full(self) -> bool:
        """Check if queue is full"""
        with self._lock:
            return len(self._queue) >= self.max_size
    
    def is_empty(self) -> bool:
        """Check if queue is empty"""
        with self._lock:
            return len(self._queue) == 0
    
    def clear(self):
        """Clear all items from queue"""
        with self._condition:
            self._queue.clear()
            self._condition.notify_all()
            logger.info("Queue cleared")
    
    def close(self):
        """Close the queue"""
        with self._condition:
            self._closed = True
            self._condition.notify_all()
            logger.info("Queue closed")
    
    def get_all_items(self) -> List[QueueItem]:
        """Get copy of all items in queue"""
        with self._lock:
            return list(self._queue)

class ThreadSafeDict:
    """
    Thread-safe dictionary implementation
    """
    
    def __init__(self):
        self._dict = {}
        self._lock = threading.RLock()
    
    def __getitem__(self, key):
        with self._lock:
            return self._dict[key]
    
    def __setitem__(self, key, value):
        with self._lock:
            self._dict[key] = value
    
    def __delitem__(self, key):
        with self._lock:
            del self._dict[key]
    
    def __contains__(self, key):
        with self._lock:
            return key in self._dict
    
    def __len__(self):
        with self._lock:
            return len(self._dict)
    
    def get(self, key, default=None):
        with self._lock:
            return self._dict.get(key, default)
    
    def pop(self, key, default=None):
        with self._lock:
            return self._dict.pop(key, default)
    
    def keys(self):
        with self._lock:
            return list(self._dict.keys())
    
    def values(self):
        with self._lock:
            return list(self._dict.values())
    
    def items(self):
        with self._lock:
            return list(self._dict.items())
    
    def update(self, other):
        with self._lock:
            self._dict.update(other)
    
    def clear(self):
        with self._lock:
            self._dict.clear()
    
    def copy(self):
        with self._lock:
            return self._dict.copy()

class AsyncTaskManager:
    """
    Manages async tasks with proper cleanup and cancellation
    """
    
    def __init__(self, max_concurrent_tasks: int = 10):
        """
        Initialize task manager
        
        Args:
            max_concurrent_tasks: Maximum concurrent tasks
        """
        self.max_concurrent_tasks = max_concurrent_tasks
        self._tasks: Dict[str, asyncio.Task] = {}
        self._lock = asyncio.Lock()
        self._shutdown = False
    
    async def create_task(self, coro, task_id: str = None) -> str:
        """
        Create and track an async task
        
        Args:
            coro: Coroutine to execute
            task_id: Optional task ID
            
        Returns:
            str: Task ID
            
        Raises:
            RuntimeError: If too many tasks or shutting down
        """
        async with self._lock:
            if self._shutdown:
                raise RuntimeError("Task manager is shutting down")
            
            if len(self._tasks) >= self.max_concurrent_tasks:
                raise RuntimeError(f"Too many concurrent tasks ({self.max_concurrent_tasks})")
            
            if task_id is None:
                task_id = f"task_{int(time.time() * 1000)}"
            
            if task_id in self._tasks:
                raise RuntimeError(f"Task {task_id} already exists")
            
            task = asyncio.create_task(coro)
            self._tasks[task_id] = task
            
            # Add done callback to clean up completed tasks
            task.add_done_callback(lambda t: asyncio.create_task(self._cleanup_task(task_id)))
            
            logger.debug(f"Created task {task_id}")
            return task_id
    
    async def _cleanup_task(self, task_id: str):
        """Clean up completed task"""
        async with self._lock:
            if task_id in self._tasks:
                task = self._tasks.pop(task_id)
                if task.done():
                    try:
                        # Retrieve result or exception to prevent warnings
                        if task.exception() is None:
                            task.result()
                    except Exception as e:
                        logger.error(f"Task {task_id} failed: {e}")
                logger.debug(f"Cleaned up task {task_id}")
    
    async def cancel_task(self, task_id: str) -> bool:
        """
        Cancel a specific task
        
        Args:
            task_id: Task ID to cancel
            
        Returns:
            bool: True if task was cancelled
        """
        async with self._lock:
            if task_id in self._tasks:
                task = self._tasks[task_id]
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                del self._tasks[task_id]
                logger.info(f"Cancelled task {task_id}")
                return True
            return False
    
    async def wait_for_task(self, task_id: str, timeout: Optional[float] = None):
        """
        Wait for a specific task to complete
        
        Args:
            task_id: Task ID to wait for
            timeout: Optional timeout
            
        Returns:
            Task result
            
        Raises:
            asyncio.TimeoutError: If timeout exceeded
            KeyError: If task not found
        """
        task = None
        async with self._lock:
            if task_id not in self._tasks:
                raise KeyError(f"Task {task_id} not found")
            task = self._tasks[task_id]
        
        if timeout:
            return await asyncio.wait_for(task, timeout=timeout)
        else:
            return await task
    
    async def cancel_all_tasks(self):
        """Cancel all running tasks"""
        async with self._lock:
            task_ids = list(self._tasks.keys())
        
        for task_id in task_ids:
            await self.cancel_task(task_id)
        
        logger.info("Cancelled all tasks")
    
    async def shutdown(self):
        """Shutdown task manager"""
        self._shutdown = True
        await self.cancel_all_tasks()
        logger.info("Task manager shut down")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get task manager statistics"""
        return {
            'total_tasks': len(self._tasks),
            'max_concurrent': self.max_concurrent_tasks,
            'task_ids': list(self._tasks.keys()),
            'shutdown': self._shutdown
        }

class WorkerPool:
    """
    Thread pool for CPU-bound tasks
    """
    
    def __init__(self, max_workers: int = 4):
        """
        Initialize worker pool
        
        Args:
            max_workers: Maximum number of worker threads
        """
        self.max_workers = max_workers
        self._executor: Optional[ThreadPoolExecutor] = None
        self._shutdown = False
    
    def start(self):
        """Start the worker pool"""
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=self.max_workers)
            logger.info(f"Started worker pool with {self.max_workers} workers")
    
    def submit(self, fn: Callable, *args, **kwargs):
        """
        Submit a function to be executed in the thread pool
        
        Args:
            fn: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Future object
        """
        if self._shutdown:
            raise RuntimeError("Worker pool is shut down")
        
        if self._executor is None:
            self.start()
        
        return self._executor.submit(fn, *args, **kwargs)
    
    def shutdown(self, wait: bool = True):
        """
        Shutdown the worker pool
        
        Args:
            wait: Whether to wait for tasks to complete
        """
        self._shutdown = True
        if self._executor:
            self._executor.shutdown(wait=wait)
            self._executor = None
            logger.info("Worker pool shut down")

# Global instances
_task_manager: Optional[AsyncTaskManager] = None
_worker_pool: Optional[WorkerPool] = None

def get_task_manager() -> AsyncTaskManager:
    """Get global task manager"""
    global _task_manager
    if _task_manager is None:
        _task_manager = AsyncTaskManager()
    return _task_manager

def get_worker_pool() -> WorkerPool:
    """Get global worker pool"""
    global _worker_pool
    if _worker_pool is None:
        _worker_pool = WorkerPool()
    return _worker_pool

async def shutdown_managers():
    """Shutdown all managers"""
    global _task_manager, _worker_pool
    
    if _task_manager:
        await _task_manager.shutdown()
        _task_manager = None
    
    if _worker_pool:
        _worker_pool.shutdown()
        _worker_pool = None