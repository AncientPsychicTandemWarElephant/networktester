"""
WinTestLab v7.0 - Database Manager
Main database interface with integrated reliability and connection management
"""

import os
import sqlite3
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from contextlib import asynccontextmanager
import json
import threading
from pathlib import Path

from ..core.reliability import DesktopErrorHandler, ErrorSeverity, RetryManager, CircuitBreaker
from ..core.connection_manager import DesktopConnectionManager, SQLiteConnectionPool
from .models import *
from .schema_manager import SchemaManager
from .query_builder import QueryBuilder

logger = logging.getLogger(__name__)

class DatabaseManager:
    """
    Main database manager with integrated reliability, connection management, 
    and Windows desktop optimizations
    """
    
    def __init__(self, database_path: str = None, enable_wal: bool = True,
                 enable_reliability: bool = True, max_connections: int = 5):
        
        # Set default database path in Windows AppData
        if database_path is None:
            app_data = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab")
            os.makedirs(app_data, exist_ok=True)
            database_path = os.path.join(app_data, "wintestlab.db")
        
        self.database_path = database_path
        self.enable_wal = enable_wal
        self.enable_reliability = enable_reliability
        self.max_connections = max_connections
        
        # Initialize components
        self.schema_manager = SchemaManager(database_path)
        self.query_builder = QueryBuilder()
        
        # Connection management
        self.connection_manager = DesktopConnectionManager(
            database_path=database_path,
            max_db_connections=max_connections
        )
        
        # Reliability system integration
        if enable_reliability:
            self.error_handler = DesktopErrorHandler()
            self.retry_manager = None
            self.circuit_breaker = None
        else:
            self.error_handler = None
            self.retry_manager = None
            self.circuit_breaker = None
        
        # Internal state
        self.is_initialized = False
        self.startup_time = None
        self.operation_count = 0
        self.last_health_check = None
        self._lock = threading.Lock()
        
        # Performance metrics
        self.metrics = {
            'total_operations': 0,
            'successful_operations': 0,
            'failed_operations': 0,
            'avg_query_time_ms': 0.0,
            'total_query_time_ms': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'last_backup_time': None,
            'database_size_mb': 0.0
        }
    
    async def initialize(self) -> bool:
        """Initialize database with schema and reliability systems"""
        try:
            logger.info(f"Initializing WinTestLab Database Manager")
            logger.info(f"Database path: {self.database_path}")
            
            # Start reliability system first
            if self.enable_reliability and self.error_handler:
                await self.error_handler.start()
                
                # Register database-specific circuit breaker and retry manager
                self.circuit_breaker = self.error_handler.register_circuit_breaker(
                    "database",
                    failure_threshold=5,
                    recovery_timeout=60,
                    expected_exception=sqlite3.Error
                )
                
                self.retry_manager = self.error_handler.register_retry_manager(
                    "database",
                    max_retries=3,
                    base_delay=1.0,
                    max_delay=10.0
                )
                
                logger.info("Database reliability systems activated")
            
            # Start connection manager
            await self.connection_manager.start()
            
            # Initialize or validate schema
            if not os.path.exists(self.database_path):
                logger.info("Database does not exist, creating new database")
                success = self.schema_manager.initialize_schema()
                if not success:
                    raise Exception("Failed to initialize database schema")
            else:
                logger.info("Database exists, validating schema")
                if not self.schema_manager.validate_schema():
                    logger.warning("Schema validation failed, attempting to fix")
                    # Could implement migration logic here
            
            # Verify database is operational
            await self._verify_database_health()
            
            self.is_initialized = True
            self.startup_time = datetime.now()
            
            logger.info("Database Manager initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Database Manager: {e}")
            if self.error_handler:
                await self.error_handler.handle_error(
                    e, "database_manager", ErrorSeverity.CRITICAL,
                    {"operation": "initialize", "database_path": self.database_path}
                )
            return False
    
    async def shutdown(self):
        """Gracefully shutdown database manager"""
        logger.info("Shutting down Database Manager")
        
        try:
            # Stop connection manager
            if self.connection_manager:
                await self.connection_manager.stop()
            
            # Stop reliability system
            if self.error_handler:
                await self.error_handler.stop()
            
            self.is_initialized = False
            logger.info("Database Manager shutdown completed")
            
        except Exception as e:
            logger.error(f"Error during database shutdown: {e}")
    
    @asynccontextmanager
    async def get_connection(self):
        """Get a managed database connection with reliability features"""
        if not self.is_initialized:
            raise Exception("Database Manager not initialized")
        
        operation_start = datetime.now()
        
        try:
            # Use circuit breaker if enabled
            if self.circuit_breaker:
                async with self.connection_manager.get_database_connection() as conn:
                    # Configure connection for row factory
                    conn.row_factory = sqlite3.Row
                    
                    # Track successful operation
                    operation_time = (datetime.now() - operation_start).total_seconds() * 1000
                    await self._track_operation_success(operation_time)
                    
                    yield conn
            else:
                async with self.connection_manager.get_database_connection() as conn:
                    conn.row_factory = sqlite3.Row
                    yield conn
                    
        except Exception as e:
            # Track failed operation
            await self._track_operation_failure(e, "get_connection")
            
            # Handle error through reliability system
            if self.error_handler:
                await self.error_handler.handle_error(
                    e, "database_connection", ErrorSeverity.HIGH,
                    {"operation": "get_connection", "database_path": self.database_path}
                )
            raise
    
    async def execute_query(self, query: str, params: tuple = None, 
                          fetch_one: bool = False, fetch_all: bool = True) -> Any:
        """Execute a database query with reliability features"""
        
        async def _execute():
            async with self.get_connection() as conn:
                cursor = conn.execute(query, params or ())
                
                if fetch_one:
                    return cursor.fetchone()
                elif fetch_all:
                    return cursor.fetchall()
                else:
                    return cursor.rowcount
        
        try:
            # Use retry manager if enabled
            if self.retry_manager:
                return await self.retry_manager.retry_with_backoff(_execute)
            else:
                return await _execute()
                
        except Exception as e:
            await self._track_operation_failure(e, "execute_query")
            logger.error(f"Query execution failed: {query[:100]}...")
            raise
    
    async def execute_many(self, query: str, params_list: List[tuple]) -> int:
        """Execute multiple queries in a batch with transaction support"""
        
        async def _execute_batch():
            async with self.get_connection() as conn:
                try:
                    conn.execute("BEGIN TRANSACTION")
                    
                    total_affected = 0
                    for params in params_list:
                        cursor = conn.execute(query, params)
                        total_affected += cursor.rowcount
                    
                    conn.execute("COMMIT")
                    return total_affected
                    
                except Exception as e:
                    conn.execute("ROLLBACK")
                    raise
        
        try:
            if self.retry_manager:
                return await self.retry_manager.retry_with_backoff(_execute_batch)
            else:
                return await _execute_batch()
                
        except Exception as e:
            await self._track_operation_failure(e, "execute_many")
            logger.error(f"Batch execution failed: {len(params_list)} operations")
            raise
    
    # Model-specific operations
    async def create_user(self, user: User) -> Optional[User]:
        """Create a new user with validation and error handling"""
        try:
            if not user.created_at:
                user.created_at = datetime.now()
            if not user.updated_at:
                user.updated_at = datetime.now()
            
            user_data = user.to_dict()
            del user_data['id']  # Remove ID for INSERT
            
            query = self.query_builder.build_insert('users', user_data)
            
            async with self.get_connection() as conn:
                cursor = conn.execute(query['sql'], query['params'])
                user.id = cursor.lastrowid
                
            logger.info(f"Created user: {user.username} (ID: {user.id})")
            return user
            
        except Exception as e:
            await self._track_operation_failure(e, "create_user")
            logger.error(f"Failed to create user {user.username}: {e}")
            raise
    
    async def get_user(self, user_id: int = None, username: str = None) -> Optional[User]:
        """Get user by ID or username"""
        try:
            if user_id:
                query = "SELECT * FROM users WHERE id = ?"
                params = (user_id,)
            elif username:
                query = "SELECT * FROM users WHERE username = ?"
                params = (username,)
            else:
                raise ValueError("Must provide either user_id or username")
            
            row = await self.execute_query(query, params, fetch_one=True, fetch_all=False)
            
            if row:
                return User.from_row(row)
            return None
            
        except Exception as e:
            await self._track_operation_failure(e, "get_user")
            raise
    
    async def create_project(self, project: Project) -> Optional[Project]:
        """Create a new test project (test plan)"""
        try:
            if not project.created_at:
                project.created_at = datetime.now()
            if not project.updated_at:
                project.updated_at = datetime.now()
            
            project_data = project.to_dict()
            del project_data['id']
            
            query = self.query_builder.build_insert('test_plans', project_data)
            
            async with self.get_connection() as conn:
                cursor = conn.execute(query['sql'], query['params'])
                project.id = cursor.lastrowid
            
            logger.info(f"Created project: {project.name} (ID: {project.id})")
            return project
            
        except Exception as e:
            await self._track_operation_failure(e, "create_project")
            logger.error(f"Failed to create project {project.name}: {e}")
            raise
    
    async def get_project(self, project_id: int) -> Optional[Project]:
        """Get project by ID"""
        try:
            query = "SELECT * FROM test_plans WHERE id = ? AND deleted_at IS NULL"
            row = await self.execute_query(query, (project_id,), fetch_one=True, fetch_all=False)
            
            if row:
                return Project.from_row(row)
            return None
            
        except Exception as e:
            await self._track_operation_failure(e, "get_project")
            raise
    
    async def list_projects(self, status: str = None, limit: int = 100, offset: int = 0) -> List[Project]:
        """List projects with optional filtering"""
        try:
            where_clauses = ["deleted_at IS NULL"]
            params = []
            
            if status:
                where_clauses.append("status = ?")
                params.append(status)
            
            where_clause = " AND ".join(where_clauses)
            query = f"""
                SELECT * FROM test_plans 
                WHERE {where_clause}
                ORDER BY updated_at DESC
                LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])
            
            rows = await self.execute_query(query, tuple(params))
            return [Project.from_row(row) for row in rows]
            
        except Exception as e:
            await self._track_operation_failure(e, "list_projects")
            raise
    
    async def create_test_case(self, test_case: TestCase) -> Optional[TestCase]:
        """Create a new test case"""
        try:
            if not test_case.created_at:
                test_case.created_at = datetime.now()
            if not test_case.updated_at:
                test_case.updated_at = datetime.now()
            
            case_data = test_case.to_dict()
            del case_data['id']
            
            query = self.query_builder.build_insert('test_cases', case_data)
            
            async with self.get_connection() as conn:
                cursor = conn.execute(query['sql'], query['params'])
                test_case.id = cursor.lastrowid
            
            logger.info(f"Created test case: {test_case.name} (ID: {test_case.id})")
            return test_case
            
        except Exception as e:
            await self._track_operation_failure(e, "create_test_case")
            logger.error(f"Failed to create test case {test_case.name}: {e}")
            raise
    
    async def get_test_cases_for_project(self, project_id: int) -> List[TestCase]:
        """Get all test cases for a project"""
        try:
            query = """
                SELECT * FROM test_cases 
                WHERE test_plan_id = ?
                ORDER BY priority DESC, created_at ASC
            """
            rows = await self.execute_query(query, (project_id,))
            return [TestCase.from_row(row) for row in rows]
            
        except Exception as e:
            await self._track_operation_failure(e, "get_test_cases_for_project")
            raise
    
    async def create_test_execution(self, test: Test) -> Optional[Test]:
        """Create a new test execution"""
        try:
            if not test.created_at:
                test.created_at = datetime.now()
            
            test_data = test.to_dict()
            del test_data['id']
            
            query = self.query_builder.build_insert('test_executions', test_data)
            
            async with self.get_connection() as conn:
                cursor = conn.execute(query['sql'], query['params'])
                test.id = cursor.lastrowid
            
            logger.info(f"Created test execution: {test.id}")
            return test
            
        except Exception as e:
            await self._track_operation_failure(e, "create_test_execution")
            raise
    
    async def get_test_execution(self, execution_id: int) -> Optional[Test]:
        """Get test execution by ID"""
        try:
            query = "SELECT * FROM test_executions WHERE id = ?"
            row = await self.execute_query(query, (execution_id,), fetch_one=True, fetch_all=False)
            
            if row:
                return Test.from_row(row)
            return None
            
        except Exception as e:
            await self._track_operation_failure(e, "get_test_execution")
            raise
    
    async def update_test_execution_status(self, execution_id: int, status: TestStatus,
                                         completed_at: datetime = None, duration_ms: int = None) -> bool:
        """Update test execution status and completion info"""
        try:
            updates = {'status': status.value}
            
            if completed_at:
                updates['completed_at'] = completed_at.isoformat()
            if duration_ms is not None:
                updates['duration_ms'] = duration_ms
            
            query = self.query_builder.build_update('test_executions', updates, {'id': execution_id})
            
            result = await self.execute_query(query['sql'], query['params'], fetch_all=False)
            return result > 0
            
        except Exception as e:
            await self._track_operation_failure(e, "update_test_execution_status")
            raise
    
    async def create_test_result(self, test_result: TestResult) -> Optional[TestResult]:
        """Create a new test result"""
        try:
            result_data = test_result.to_dict()
            del result_data['id']
            
            query = self.query_builder.build_insert('test_results', result_data)
            
            async with self.get_connection() as conn:
                cursor = conn.execute(query['sql'], query['params'])
                test_result.id = cursor.lastrowid
            
            return test_result
            
        except Exception as e:
            await self._track_operation_failure(e, "create_test_result")
            raise
    
    async def get_test_results(self, execution_id: int = None, 
                             test_case_id: int = None, status: str = None,
                             limit: int = 100) -> List[TestResult]:
        """Get test results with filtering options"""
        try:
            where_clauses = []
            params = []
            
            if execution_id:
                where_clauses.append("execution_id = ?")
                params.append(execution_id)
            
            if test_case_id:
                where_clauses.append("test_case_id = ?")
                params.append(test_case_id)
            
            if status:
                where_clauses.append("status = ?")
                params.append(status)
            
            where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"
            
            query = f"""
                SELECT * FROM test_results 
                WHERE {where_clause}
                ORDER BY completed_at DESC
                LIMIT ?
            """
            params.append(limit)
            
            rows = await self.execute_query(query, tuple(params))
            return [TestResult.from_row(row) for row in rows]
            
        except Exception as e:
            await self._track_operation_failure(e, "get_test_results")
            raise
    
    async def get_execution_summary(self, execution_id: int) -> Optional[Dict[str, Any]]:
        """Get comprehensive execution summary using view"""
        try:
            query = "SELECT * FROM execution_summary WHERE id = ?"
            row = await self.execute_query(query, (execution_id,), fetch_one=True, fetch_all=False)
            
            if row:
                return dict(row)
            return None
            
        except Exception as e:
            await self._track_operation_failure(e, "get_execution_summary")
            raise
    
    async def cleanup_old_data(self, days_to_keep: int = 90) -> Dict[str, int]:
        """Clean up old test data based on retention policy"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            cutoff_str = cutoff_date.isoformat()
            
            cleanup_stats = {}
            
            # Clean up old test executions and related data
            async with self.get_connection() as conn:
                conn.execute("BEGIN TRANSACTION")
                
                try:
                    # Get execution IDs to delete
                    executions_cursor = conn.execute("""
                        SELECT id FROM test_executions 
                        WHERE created_at < ?
                    """, (cutoff_str,))
                    
                    execution_ids = [row[0] for row in executions_cursor.fetchall()]
                    
                    if execution_ids:
                        id_placeholders = ','.join(['?' for _ in execution_ids])
                        
                        # Delete related test results (cascade will handle step results)
                        results_cursor = conn.execute(f"""
                            DELETE FROM test_results 
                            WHERE execution_id IN ({id_placeholders})
                        """, execution_ids)
                        cleanup_stats['test_results'] = results_cursor.rowcount
                        
                        # Delete test executions
                        executions_cursor = conn.execute(f"""
                            DELETE FROM test_executions 
                            WHERE id IN ({id_placeholders})
                        """, execution_ids)
                        cleanup_stats['test_executions'] = executions_cursor.rowcount
                    
                    # Clean up old artifacts
                    artifacts_cursor = conn.execute("""
                        DELETE FROM test_artifacts 
                        WHERE created_at < ?
                    """, (cutoff_str,))
                    cleanup_stats['test_artifacts'] = artifacts_cursor.rowcount
                    
                    # Clean up old audit logs
                    audit_cursor = conn.execute("""
                        DELETE FROM audit_logs 
                        WHERE created_at < ?
                    """, (cutoff_str,))
                    cleanup_stats['audit_logs'] = audit_cursor.rowcount
                    
                    conn.execute("COMMIT")
                    
                    # Vacuum database to reclaim space
                    conn.execute("VACUUM")
                    
                except Exception as tx_error:
                    conn.execute("ROLLBACK")
                    raise tx_error
                    
            logger.info(f"Cleaned up old data: {cleanup_stats}")
            return cleanup_stats
            
        except Exception as e:
            await self._track_operation_failure(e, "cleanup_old_data")
            logger.error(f"Failed to cleanup old data: {e}")
            raise
    
    async def backup_database(self, backup_path: str = None) -> str:
        """Create a backup of the database"""
        try:
            if not backup_path:
                app_data = os.path.dirname(self.database_path)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = os.path.join(app_data, f"wintestlab_backup_{timestamp}.db")
            
            # Use SQLite backup API for hot backup
            async with self.get_connection() as source:
                backup_conn = sqlite3.connect(backup_path)
                try:
                    source.backup(backup_conn)
                    backup_conn.close()
                    
                    # Update backup metrics
                    self.metrics['last_backup_time'] = datetime.now().isoformat()
                    
                    # Store backup info in system_config
                    await self.execute_query("""
                        INSERT OR REPLACE INTO system_config (key, value, description, updated_at)
                        VALUES ('last_backup', ?, 'Last database backup info', ?)
                    """, (
                        json.dumps({
                            'backup_path': backup_path,
                            'created_at': self.metrics['last_backup_time'],
                            'size_mb': round(os.path.getsize(backup_path) / (1024*1024), 2)
                        }),
                        datetime.now().isoformat()
                    ))
                    
                    logger.info(f"Database backup created: {backup_path}")
                    return backup_path
                    
                except Exception as e:
                    if os.path.exists(backup_path):
                        os.remove(backup_path)
                    raise
                    
        except Exception as e:
            await self._track_operation_failure(e, "backup_database")
            logger.error(f"Database backup failed: {e}")
            raise
    
    async def _verify_database_health(self):
        """Verify database is healthy and accessible"""
        try:
            # Test basic connectivity
            await self.execute_query("SELECT 1", fetch_one=True, fetch_all=False)
            
            # Test write capability
            test_id = f"health_check_{int(datetime.now().timestamp())}"
            await self.execute_query("""
                INSERT INTO system_config (key, value, description, updated_at)
                VALUES (?, 'test', 'Health check test entry', ?)
            """, (test_id, datetime.now().isoformat()))
            
            # Clean up test entry
            await self.execute_query("DELETE FROM system_config WHERE key = ?", (test_id,))
            
            self.last_health_check = datetime.now()
            logger.debug("Database health check passed")
            
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            raise
    
    async def _track_operation_success(self, operation_time_ms: float):
        """Track successful database operation metrics"""
        with self._lock:
            self.metrics['total_operations'] += 1
            self.metrics['successful_operations'] += 1
            self.metrics['total_query_time_ms'] += operation_time_ms
            self.metrics['avg_query_time_ms'] = (
                self.metrics['total_query_time_ms'] / self.metrics['total_operations']
            )
    
    async def _track_operation_failure(self, error: Exception, operation: str):
        """Track failed database operation metrics"""
        with self._lock:
            self.metrics['total_operations'] += 1
            self.metrics['failed_operations'] += 1
        
        # Log error through reliability system
        if self.error_handler:
            await self.error_handler.handle_error(
                error, "database_operation", ErrorSeverity.MEDIUM,
                {
                    "operation": operation,
                    "database_path": self.database_path,
                    "operation_count": self.metrics['total_operations']
                }
            )
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get comprehensive database health status"""
        try:
            connection_status = self.connection_manager.get_comprehensive_status()
            schema_stats = self.schema_manager.get_database_stats()
            
            # Calculate database file size
            db_size_mb = 0.0
            if os.path.exists(self.database_path):
                db_size_mb = round(os.path.getsize(self.database_path) / (1024*1024), 2)
            
            self.metrics['database_size_mb'] = db_size_mb
            
            # Calculate success rate
            success_rate = 0.0
            if self.metrics['total_operations'] > 0:
                success_rate = (
                    self.metrics['successful_operations'] / self.metrics['total_operations']
                ) * 100
            
            status = {
                'database_manager': {
                    'initialized': self.is_initialized,
                    'startup_time': self.startup_time.isoformat() if self.startup_time else None,
                    'last_health_check': self.last_health_check.isoformat() if self.last_health_check else None,
                    'database_path': self.database_path,
                    'database_size_mb': db_size_mb,
                    'enable_reliability': self.enable_reliability,
                    'metrics': {
                        **self.metrics,
                        'success_rate_percent': round(success_rate, 2)
                    }
                },
                'connection_manager': connection_status,
                'schema_info': schema_stats,
                'reliability': self.error_handler.get_health_status() if self.error_handler else None,
                'overall_health': 'healthy',  # This would be calculated based on various factors
                'timestamp': datetime.now().isoformat()
            }
            
            # Determine overall health
            if self.metrics['failed_operations'] > 10 or success_rate < 90:
                status['overall_health'] = 'degraded'
            if not self.is_initialized or success_rate < 75:
                status['overall_health'] = 'unhealthy'
            
            return status
            
        except Exception as e:
            logger.error(f"Failed to get health status: {e}")
            return {
                'error': str(e),
                'overall_health': 'unhealthy',
                'timestamp': datetime.now().isoformat()
            }
    
    # ========================================================================
    # NEW OPERATIONS FOR REMAINING CORE TABLES
    # ========================================================================
    
    async def create_test_step(self, test_step: TestStep) -> Optional[TestStep]:
        """Create a new test step result"""
        try:
            if not test_step.created_at:
                test_step.created_at = datetime.now()
            
            step_data = test_step.to_dict()
            del step_data['id']
            
            query = self.query_builder.build_insert('test_step_results', step_data)
            
            async with self.get_connection() as conn:
                cursor = conn.execute(query['sql'], query['params'])
                test_step.id = cursor.lastrowid
            
            logger.info(f"Created test step: {test_step.step_name} (ID: {test_step.id})")
            return test_step
            
        except Exception as e:
            await self._track_operation_failure(e, "create_test_step")
            logger.error(f"Failed to create test step: {e}")
            raise
    
    async def get_test_steps(self, test_result_id: int) -> List[TestStep]:
        """Get all test steps for a test result"""
        try:
            query = """
                SELECT * FROM test_step_results 
                WHERE test_result_id = ?
                ORDER BY step_index ASC
            """
            rows = await self.execute_query(query, (test_result_id,))
            return [TestStep.from_row(row) for row in rows]
            
        except Exception as e:
            await self._track_operation_failure(e, "get_test_steps")
            raise
    
    async def create_defect(self, defect: Defect) -> Optional[Defect]:
        """Create a new defect/bug report"""
        try:
            if not defect.created_at:
                defect.created_at = datetime.now()
            if not defect.updated_at:
                defect.updated_at = datetime.now()
            
            defect_data = defect.to_dict()
            del defect_data['id']
            
            query = self.query_builder.build_insert('defects', defect_data)
            
            async with self.get_connection() as conn:
                cursor = conn.execute(query['sql'], query['params'])
                defect.id = cursor.lastrowid
            
            logger.info(f"Created defect: {defect.title} (ID: {defect.id})")
            return defect
            
        except Exception as e:
            await self._track_operation_failure(e, "create_defect")
            logger.error(f"Failed to create defect {defect.title}: {e}")
            raise
    
    async def get_defect(self, defect_id: int) -> Optional[Defect]:
        """Get defect by ID"""
        try:
            query = "SELECT * FROM defects WHERE id = ?"
            row = await self.execute_query(query, (defect_id,), fetch_one=True, fetch_all=False)
            
            if row:
                return Defect.from_row(row)
            return None
            
        except Exception as e:
            await self._track_operation_failure(e, "get_defect")
            raise
    
    async def list_defects(self, status: str = None, severity: str = None, 
                          assigned_to: int = None, limit: int = 100, offset: int = 0) -> List[Defect]:
        """List defects with optional filtering"""
        try:
            where_clauses = []
            params = []
            
            if status:
                where_clauses.append("status = ?")
                params.append(status)
            
            if severity:
                where_clauses.append("severity = ?")
                params.append(severity)
            
            if assigned_to:
                where_clauses.append("assigned_to = ?")
                params.append(assigned_to)
            
            where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"
            
            query = f"""
                SELECT * FROM defects 
                WHERE {where_clause}
                ORDER BY 
                    CASE severity 
                        WHEN 'critical' THEN 1
                        WHEN 'high' THEN 2
                        WHEN 'medium' THEN 3
                        WHEN 'low' THEN 4
                    END,
                    created_at DESC
                LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])
            
            rows = await self.execute_query(query, tuple(params))
            return [Defect.from_row(row) for row in rows]
            
        except Exception as e:
            await self._track_operation_failure(e, "list_defects")
            raise
    
    async def update_defect_status(self, defect_id: int, status: str, 
                                 assigned_to: int = None, resolution_notes: str = None) -> bool:
        """Update defect status and assignment"""
        try:
            updates = {
                'status': status,
                'updated_at': datetime.now().isoformat()
            }
            
            if assigned_to is not None:
                updates['assigned_to'] = assigned_to
            
            # Add resolution notes to description if provided
            if resolution_notes and status in ['resolved', 'closed']:
                # Get current defect to append resolution notes
                current_defect = await self.get_defect(defect_id)
                if current_defect:
                    updated_description = f"{current_defect.description}\n\n--- Resolution Notes ---\n{resolution_notes}"
                    updates['description'] = updated_description
            
            query = self.query_builder.build_update('defects', updates, {'id': defect_id})
            
            result = await self.execute_query(query['sql'], query['params'], fetch_all=False)
            return result > 0
            
        except Exception as e:
            await self._track_operation_failure(e, "update_defect_status")
            raise
    
    async def get_defects_for_test_result(self, test_result_id: int) -> List[Defect]:
        """Get all defects associated with a test result"""
        try:
            query = """
                SELECT * FROM defects 
                WHERE test_result_id = ?
                ORDER BY severity, created_at DESC
            """
            rows = await self.execute_query(query, (test_result_id,))
            return [Defect.from_row(row) for row in rows]
            
        except Exception as e:
            await self._track_operation_failure(e, "get_defects_for_test_result")
            raise
    
    async def get_defects_for_test_case(self, test_case_id: int) -> List[Defect]:
        """Get all defects associated with a test case"""
        try:
            query = """
                SELECT * FROM defects 
                WHERE test_case_id = ?
                ORDER BY severity, created_at DESC
            """
            rows = await self.execute_query(query, (test_case_id,))
            return [Defect.from_row(row) for row in rows]
            
        except Exception as e:
            await self._track_operation_failure(e, "get_defects_for_test_case")
            raise
    
    async def get_test_suite(self, suite_id: int) -> Optional[TestSuite]:
        """Get test suite by ID (from environments table)"""
        try:
            query = "SELECT * FROM environments WHERE id = ?"
            row = await self.execute_query(query, (suite_id,), fetch_one=True, fetch_all=False)
            
            if row:
                return TestSuite.from_row(row)
            return None
            
        except Exception as e:
            await self._track_operation_failure(e, "get_test_suite")
            raise
    
    async def list_test_suites(self, active_only: bool = True) -> List[TestSuite]:
        """List test suites (environments)"""
        try:
            query = "SELECT * FROM environments"
            params = []
            
            if active_only:
                query += " WHERE is_active = 1"
            
            query += " ORDER BY name ASC"
            
            rows = await self.execute_query(query, tuple(params))
            return [TestSuite.from_row(row) for row in rows]
            
        except Exception as e:
            await self._track_operation_failure(e, "list_test_suites")
            raise
    
    async def create_test_suite(self, test_suite: TestSuite) -> Optional[TestSuite]:
        """Create a new test suite (environment)"""
        try:
            if not test_suite.created_at:
                test_suite.created_at = datetime.now()
            
            suite_data = test_suite.to_dict()
            del suite_data['id']
            
            query = self.query_builder.build_insert('environments', suite_data)
            
            async with self.get_connection() as conn:
                cursor = conn.execute(query['sql'], query['params'])
                test_suite.id = cursor.lastrowid
            
            logger.info(f"Created test suite: {test_suite.name} (ID: {test_suite.id})")
            return test_suite
            
        except Exception as e:
            await self._track_operation_failure(e, "create_test_suite")
            logger.error(f"Failed to create test suite {test_suite.name}: {e}")
            raise
    
    # ========================================================================
    # MIGRATION AND SCHEMA OPERATIONS
    # ========================================================================
    
    async def apply_migration(self, migration_file: str) -> bool:
        """Apply a database migration from file"""
        try:
            logger.info(f"Applying migration: {migration_file}")
            
            if not os.path.exists(migration_file):
                raise FileNotFoundError(f"Migration file not found: {migration_file}")
            
            with open(migration_file, 'r') as f:
                migration_sql = f.read()
            
            async with self.get_connection() as conn:
                conn.executescript(migration_sql)
            
            logger.info(f"Migration {migration_file} applied successfully")
            return True
            
        except Exception as e:
            await self._track_operation_failure(e, "apply_migration")
            logger.error(f"Failed to apply migration {migration_file}: {e}")
            raise
    
    async def check_migration_status(self, migration_key: str) -> bool:
        """Check if a migration has been applied"""
        try:
            query = "SELECT value FROM system_config WHERE key = ?"
            row = await self.execute_query(query, (migration_key,), fetch_one=True, fetch_all=False)
            
            return row and row['value'] == 'true'
            
        except Exception as e:
            await self._track_operation_failure(e, "check_migration_status")
            return False
    
    async def get_database_statistics(self) -> Dict[str, Any]:
        """Get comprehensive database statistics"""
        try:
            stats = {}
            
            # Table counts
            table_queries = {
                'users': 'SELECT COUNT(*) as count FROM users',
                'test_plans': 'SELECT COUNT(*) as count FROM test_plans WHERE deleted_at IS NULL',
                'test_cases': 'SELECT COUNT(*) as count FROM test_cases',
                'test_executions': 'SELECT COUNT(*) as count FROM test_executions',
                'test_results': 'SELECT COUNT(*) as count FROM test_results',
                'test_step_results': 'SELECT COUNT(*) as count FROM test_step_results',
                'defects': 'SELECT COUNT(*) as count FROM defects',
                'environments': 'SELECT COUNT(*) as count FROM environments',
                'artifacts': 'SELECT COUNT(*) as count FROM test_artifacts'
            }
            
            for table_name, query in table_queries.items():
                try:
                    row = await self.execute_query(query, fetch_one=True, fetch_all=False)
                    stats[f'{table_name}_count'] = row['count'] if row else 0
                except Exception:
                    stats[f'{table_name}_count'] = 0
            
            # Defect statistics
            try:
                defect_stats_query = """
                    SELECT 
                        status,
                        severity,
                        COUNT(*) as count
                    FROM defects 
                    GROUP BY status, severity
                    ORDER BY severity, status
                """
                defect_rows = await self.execute_query(defect_stats_query)
                stats['defect_breakdown'] = [dict(row) for row in defect_rows]
                
                # Active defects count
                active_defects_query = "SELECT COUNT(*) as count FROM defects WHERE status NOT IN ('resolved', 'closed')"
                active_row = await self.execute_query(active_defects_query, fetch_one=True, fetch_all=False)
                stats['active_defects_count'] = active_row['count'] if active_row else 0
                
            except Exception:
                stats['defect_breakdown'] = []
                stats['active_defects_count'] = 0
            
            # Recent activity
            try:
                recent_executions_query = """
                    SELECT COUNT(*) as count 
                    FROM test_executions 
                    WHERE created_at > datetime('now', '-7 days')
                """
                recent_row = await self.execute_query(recent_executions_query, fetch_one=True, fetch_all=False)
                stats['recent_executions_count'] = recent_row['count'] if recent_row else 0
                
            except Exception:
                stats['recent_executions_count'] = 0
            
            # Database size
            stats['database_size_mb'] = self.metrics.get('database_size_mb', 0.0)
            stats['last_updated'] = datetime.now().isoformat()
            
            return stats
            
        except Exception as e:
            await self._track_operation_failure(e, "get_database_statistics")
            logger.error(f"Failed to get database statistics: {e}")
            return {'error': str(e), 'last_updated': datetime.now().isoformat()}