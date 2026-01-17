"""
Test Manager for WinTestLab
Handles test execution, scheduling, and result management
"""

import asyncio
import logging
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import sqlite3
from contextlib import asynccontextmanager

class TestStatus(Enum):
    """Test execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"

class TestPriority(Enum):
    """Test priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4

@dataclass
class TestRequest:
    """Test execution request"""
    test_id: str
    client_id: str
    test_type: str
    test_data: Dict[str, Any]
    priority: TestPriority = TestPriority.NORMAL
    timeout: int = 300  # 5 minutes default
    created_at: datetime = field(default_factory=datetime.utcnow)
    scheduled_at: Optional[datetime] = None
    max_retries: int = 3
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass 
class TestResult:
    """Test execution result"""
    test_id: str
    client_id: str
    status: TestStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    duration: Optional[float] = None
    result_data: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    screenshots: List[str] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)
    performance_data: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if self.end_time and self.duration is None:
            self.duration = (self.end_time - self.start_time).total_seconds()

class TestManager:
    """
    Centralized test management for WinTestLab
    Handles test queuing, execution coordination, and result storage
    """
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.logger = logging.getLogger('WinTestLab.TestManager')
        
        # Test queues and state
        self.pending_tests: Dict[str, TestRequest] = {}
        self.running_tests: Dict[str, TestRequest] = {}
        self.completed_tests: Dict[str, TestResult] = {}
        
        # Configuration
        self.max_concurrent_tests = self.config.get('test_manager.max_concurrent', 5)
        self.default_timeout = self.config.get('test_manager.default_timeout', 300)
        self.result_retention_days = self.config.get('test_manager.result_retention_days', 30)
        
        # Database setup
        self.db_path = self.config.get('test_manager.database_path', 'wintestlab_tests.db')
        
        # Event callbacks
        self.test_started_callbacks: List[Callable] = []
        self.test_completed_callbacks: List[Callable] = []
        self.test_failed_callbacks: List[Callable] = []
        
        # Background tasks
        self._cleanup_task: Optional[asyncio.Task] = None
        self._queue_processor_task: Optional[asyncio.Task] = None
        
        self.logger.info("TestManager initialized")
    
    async def initialize(self):
        """Initialize test manager database and background tasks"""
        await self._initialize_database()
        await self._start_background_tasks()
    
    async def _initialize_database(self):
        """Initialize SQLite database for test storage"""
        try:
            # Create database directory if needed
            db_dir = Path(self.db_path).parent
            db_dir.mkdir(parents=True, exist_ok=True)
            
            # Create tables
            async with self._get_db_connection() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS test_requests (
                        test_id TEXT PRIMARY KEY,
                        client_id TEXT NOT NULL,
                        test_type TEXT NOT NULL,
                        test_data TEXT NOT NULL,
                        priority INTEGER NOT NULL,
                        timeout INTEGER NOT NULL,
                        created_at TIMESTAMP NOT NULL,
                        scheduled_at TIMESTAMP,
                        max_retries INTEGER DEFAULT 3,
                        retry_count INTEGER DEFAULT 0,
                        metadata TEXT
                    )
                """)
                
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS test_results (
                        test_id TEXT PRIMARY KEY,
                        client_id TEXT NOT NULL,
                        status TEXT NOT NULL,
                        start_time TIMESTAMP NOT NULL,
                        end_time TIMESTAMP,
                        duration REAL,
                        result_data TEXT,
                        error_message TEXT,
                        screenshots TEXT,
                        logs TEXT,
                        performance_data TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_test_requests_client 
                    ON test_requests(client_id)
                """)
                
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_test_results_client 
                    ON test_results(client_id)
                """)
                
                await conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_test_results_status 
                    ON test_results(status)
                """)
                
                await conn.commit()
            
            self.logger.info(f"Database initialized: {self.db_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise
    
    @asynccontextmanager
    async def _get_db_connection(self):
        """Get database connection context manager"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    async def _start_background_tasks(self):
        """Start background processing tasks"""
        self._queue_processor_task = asyncio.create_task(self._process_test_queue())
        self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
    
    async def submit_test(self, test_request: TestRequest) -> str:
        """
        Submit a test request for execution
        
        Args:
            test_request: Test request to execute
            
        Returns:
            Test ID for tracking
        """
        
        # Validate test request
        if not test_request.test_id:
            test_request.test_id = str(uuid.uuid4())
        
        if not test_request.client_id:
            raise ValueError("Client ID is required")
        
        if not test_request.test_type:
            raise ValueError("Test type is required")
        
        # Store in pending queue
        self.pending_tests[test_request.test_id] = test_request
        
        # Persist to database
        try:
            async with self._get_db_connection() as conn:
                await conn.execute("""
                    INSERT OR REPLACE INTO test_requests 
                    (test_id, client_id, test_type, test_data, priority, timeout,
                     created_at, scheduled_at, max_retries, retry_count, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    test_request.test_id,
                    test_request.client_id,
                    test_request.test_type,
                    json.dumps(test_request.test_data),
                    test_request.priority.value,
                    test_request.timeout,
                    test_request.created_at,
                    test_request.scheduled_at,
                    test_request.max_retries,
                    test_request.retry_count,
                    json.dumps(test_request.metadata)
                ))
                await conn.commit()
                
        except Exception as e:
            self.logger.error(f"Failed to persist test request: {e}")
            # Remove from memory if database write failed
            if test_request.test_id in self.pending_tests:
                del self.pending_tests[test_request.test_id]
            raise
        
        self.logger.info(f"Test submitted: {test_request.test_id} from {test_request.client_id}")
        return test_request.test_id
    
    async def _process_test_queue(self):
        """Background task to process pending tests"""
        while True:
            try:
                # Check if we can start more tests
                if len(self.running_tests) < self.max_concurrent_tests and self.pending_tests:
                    # Get highest priority test
                    next_test = self._get_next_test()
                    if next_test:
                        await self._start_test_execution(next_test)
                
                # Check for test timeouts
                await self._check_test_timeouts()
                
                # Sleep before next iteration
                await asyncio.sleep(1)
                
            except Exception as e:
                self.logger.error(f"Error in test queue processor: {e}")
                await asyncio.sleep(5)
    
    def _get_next_test(self) -> Optional[TestRequest]:
        """Get the next test to execute based on priority and scheduling"""
        if not self.pending_tests:
            return None
        
        # Filter tests that are ready to run
        now = datetime.utcnow()
        ready_tests = [
            test for test in self.pending_tests.values()
            if test.scheduled_at is None or test.scheduled_at <= now
        ]
        
        if not ready_tests:
            return None
        
        # Sort by priority (descending) then by creation time (ascending)
        ready_tests.sort(key=lambda t: (-t.priority.value, t.created_at))
        
        return ready_tests[0]
    
    async def _start_test_execution(self, test_request: TestRequest):
        """Start executing a test request"""
        test_id = test_request.test_id
        
        # Move from pending to running
        if test_id in self.pending_tests:
            del self.pending_tests[test_id]
        
        self.running_tests[test_id] = test_request
        
        # Create initial test result
        result = TestResult(
            test_id=test_id,
            client_id=test_request.client_id,
            status=TestStatus.RUNNING,
            start_time=datetime.utcnow()
        )
        
        self.logger.info(f"Starting test execution: {test_id}")
        
        # Notify callbacks
        for callback in self.test_started_callbacks:
            try:
                await callback(test_request, result)
            except Exception as e:
                self.logger.error(f"Error in test started callback: {e}")
        
        # For this stub implementation, simulate test execution
        asyncio.create_task(self._simulate_test_execution(test_request, result))
    
    async def _simulate_test_execution(self, test_request: TestRequest, result: TestResult):
        """
        Simulate test execution (stub implementation)
        In real implementation, this would coordinate with actual test runners
        """
        try:
            # Simulate test duration
            duration = min(test_request.timeout, 30)  # Max 30 seconds for simulation
            await asyncio.sleep(duration)
            
            # Simulate test completion
            result.status = TestStatus.COMPLETED
            result.end_time = datetime.utcnow()
            result.duration = (result.end_time - result.start_time).total_seconds()
            result.result_data = {
                'simulated': True,
                'test_type': test_request.test_type,
                'success': True,
                'message': 'Test executed successfully (simulated)'
            }
            
            await self._complete_test(test_request, result)
            
        except Exception as e:
            result.status = TestStatus.FAILED
            result.end_time = datetime.utcnow()
            result.error_message = str(e)
            
            await self._complete_test(test_request, result)
    
    async def _complete_test(self, test_request: TestRequest, result: TestResult):
        """Complete test execution and store results"""
        test_id = test_request.test_id
        
        # Move from running to completed
        if test_id in self.running_tests:
            del self.running_tests[test_id]
        
        self.completed_tests[test_id] = result
        
        # Persist result to database
        try:
            async with self._get_db_connection() as conn:
                await conn.execute("""
                    INSERT OR REPLACE INTO test_results 
                    (test_id, client_id, status, start_time, end_time, duration,
                     result_data, error_message, screenshots, logs, performance_data)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    result.test_id,
                    result.client_id,
                    result.status.value,
                    result.start_time,
                    result.end_time,
                    result.duration,
                    json.dumps(result.result_data),
                    result.error_message,
                    json.dumps(result.screenshots),
                    json.dumps(result.logs),
                    json.dumps(result.performance_data)
                ))
                await conn.commit()
                
        except Exception as e:
            self.logger.error(f"Failed to persist test result: {e}")
        
        self.logger.info(f"Test completed: {test_id} - {result.status.value}")
        
        # Notify callbacks
        callbacks = (self.test_completed_callbacks if result.status == TestStatus.COMPLETED 
                    else self.test_failed_callbacks)
        
        for callback in callbacks:
            try:
                await callback(test_request, result)
            except Exception as e:
                self.logger.error(f"Error in test completion callback: {e}")
    
    async def _check_test_timeouts(self):
        """Check for and handle test timeouts"""
        now = datetime.utcnow()
        
        timed_out_tests = []
        for test_id, test_request in self.running_tests.items():
            if test_id in self.completed_tests:
                continue
                
            # Check if test has exceeded timeout
            result = self.completed_tests.get(test_id)
            if not result:
                # Create a result entry to track start time
                continue
            
            if (now - result.start_time).total_seconds() > test_request.timeout:
                timed_out_tests.append((test_request, result))
        
        # Handle timeouts
        for test_request, result in timed_out_tests:
            self.logger.warning(f"Test timeout: {test_request.test_id}")
            result.status = TestStatus.TIMEOUT
            result.end_time = now
            result.error_message = "Test execution timed out"
            await self._complete_test(test_request, result)
    
    async def get_test_status(self, test_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a test"""
        if test_id in self.pending_tests:
            return {
                'test_id': test_id,
                'status': 'pending',
                'test_request': self.pending_tests[test_id].__dict__
            }
        
        if test_id in self.running_tests:
            return {
                'test_id': test_id,
                'status': 'running',
                'test_request': self.running_tests[test_id].__dict__
            }
        
        if test_id in self.completed_tests:
            return {
                'test_id': test_id,
                'status': self.completed_tests[test_id].status.value,
                'result': self.completed_tests[test_id].__dict__
            }
        
        return None
    
    async def get_client_tests(self, client_id: str) -> List[Dict[str, Any]]:
        """Get all tests for a specific client"""
        tests = []
        
        # Add pending tests
        for test in self.pending_tests.values():
            if test.client_id == client_id:
                tests.append({
                    'test_id': test.test_id,
                    'status': 'pending',
                    'created_at': test.created_at.isoformat(),
                    'test_type': test.test_type
                })
        
        # Add running tests
        for test in self.running_tests.values():
            if test.client_id == client_id:
                tests.append({
                    'test_id': test.test_id,
                    'status': 'running',
                    'created_at': test.created_at.isoformat(),
                    'test_type': test.test_type
                })
        
        # Add completed tests
        for result in self.completed_tests.values():
            if result.client_id == client_id:
                tests.append({
                    'test_id': result.test_id,
                    'status': result.status.value,
                    'start_time': result.start_time.isoformat(),
                    'end_time': result.end_time.isoformat() if result.end_time else None,
                    'duration': result.duration
                })
        
        return tests
    
    async def cancel_test(self, test_id: str) -> bool:
        """Cancel a pending or running test"""
        if test_id in self.pending_tests:
            del self.pending_tests[test_id]
            self.logger.info(f"Cancelled pending test: {test_id}")
            return True
        
        if test_id in self.running_tests:
            # For running tests, mark as cancelled
            test_request = self.running_tests[test_id]
            result = TestResult(
                test_id=test_id,
                client_id=test_request.client_id,
                status=TestStatus.CANCELLED,
                start_time=datetime.utcnow(),
                end_time=datetime.utcnow()
            )
            await self._complete_test(test_request, result)
            self.logger.info(f"Cancelled running test: {test_id}")
            return True
        
        return False
    
    def add_test_started_callback(self, callback: Callable):
        """Add callback for test started events"""
        self.test_started_callbacks.append(callback)
    
    def add_test_completed_callback(self, callback: Callable):
        """Add callback for test completed events"""
        self.test_completed_callbacks.append(callback)
    
    def add_test_failed_callback(self, callback: Callable):
        """Add callback for test failed events"""
        self.test_failed_callbacks.append(callback)
    
    async def _periodic_cleanup(self):
        """Periodic cleanup of old test data"""
        while True:
            try:
                await self.cleanup_old_results()
                await asyncio.sleep(3600)  # Run every hour
            except Exception as e:
                self.logger.error(f"Error in periodic cleanup: {e}")
                await asyncio.sleep(600)  # Retry in 10 minutes
    
    async def cleanup_old_results(self):
        """Clean up old test results"""
        cutoff_date = datetime.utcnow() - timedelta(days=self.result_retention_days)
        
        # Remove from memory
        old_tests = [
            test_id for test_id, result in self.completed_tests.items()
            if result.start_time < cutoff_date
        ]
        
        for test_id in old_tests:
            del self.completed_tests[test_id]
        
        # Clean database
        try:
            async with self._get_db_connection() as conn:
                await conn.execute("""
                    DELETE FROM test_results 
                    WHERE start_time < ?
                """, (cutoff_date,))
                
                await conn.execute("""
                    DELETE FROM test_requests 
                    WHERE created_at < ?
                """, (cutoff_date,))
                
                await conn.commit()
            
            if old_tests:
                self.logger.info(f"Cleaned up {len(old_tests)} old test results")
                
        except Exception as e:
            self.logger.error(f"Failed to cleanup database: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get test manager statistics"""
        return {
            'pending_tests': len(self.pending_tests),
            'running_tests': len(self.running_tests),
            'completed_tests': len(self.completed_tests),
            'max_concurrent_tests': self.max_concurrent_tests,
            'default_timeout': self.default_timeout
        }
    
    async def shutdown(self):
        """Shutdown test manager and cleanup resources"""
        self.logger.info("Shutting down TestManager")
        
        # Cancel background tasks
        if self._queue_processor_task:
            self._queue_processor_task.cancel()
        
        if self._cleanup_task:
            self._cleanup_task.cancel()
        
        # Cancel all running tests
        running_test_ids = list(self.running_tests.keys())
        for test_id in running_test_ids:
            await self.cancel_test(test_id)