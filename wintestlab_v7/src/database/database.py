"""
WinTestLab v7.0 - Database Module Entry Point
Main entry point for database operations with convenience functions
"""

import asyncio
import logging
from typing import Optional, Dict, Any
from pathlib import Path
import os

from .database_manager import DatabaseManager
from .models import *
from .utils import DatabaseUtils
from .schema_manager import SchemaManager

logger = logging.getLogger(__name__)

# Global database manager instance
_db_manager: Optional[DatabaseManager] = None

async def initialize_database(database_path: str = None, **kwargs) -> bool:
    """Initialize the global database manager"""
    global _db_manager
    
    try:
        if _db_manager is not None:
            logger.warning("Database already initialized")
            return True
        
        _db_manager = DatabaseManager(database_path=database_path, **kwargs)
        success = await _db_manager.initialize()
        
        if success:
            logger.info("Database initialized successfully")
        else:
            logger.error("Database initialization failed")
        
        return success
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return False

async def shutdown_database():
    """Shutdown the global database manager"""
    global _db_manager
    
    if _db_manager is not None:
        await _db_manager.shutdown()
        _db_manager = None
        logger.info("Database shutdown completed")

def get_database_manager() -> DatabaseManager:
    """Get the global database manager instance"""
    if _db_manager is None:
        raise RuntimeError("Database not initialized. Call initialize_database() first.")
    return _db_manager

def is_database_initialized() -> bool:
    """Check if database is initialized"""
    return _db_manager is not None and _db_manager.is_initialized

# Convenience functions for common operations

async def create_user(user: User) -> Optional[User]:
    """Create a new user"""
    return await get_database_manager().create_user(user)

async def get_user(user_id: int = None, username: str = None) -> Optional[User]:
    """Get user by ID or username"""
    return await get_database_manager().get_user(user_id, username)

async def create_project(project: Project) -> Optional[Project]:
    """Create a new project"""
    return await get_database_manager().create_project(project)

async def get_project(project_id: int) -> Optional[Project]:
    """Get project by ID"""
    return await get_database_manager().get_project(project_id)

async def list_projects(status: str = None, limit: int = 100, offset: int = 0) -> List[Project]:
    """List projects with optional filtering"""
    return await get_database_manager().list_projects(status, limit, offset)

async def create_test_case(test_case: TestCase) -> Optional[TestCase]:
    """Create a new test case"""
    return await get_database_manager().create_test_case(test_case)

async def get_test_cases_for_project(project_id: int) -> List[TestCase]:
    """Get all test cases for a project"""
    return await get_database_manager().get_test_cases_for_project(project_id)

async def create_test_execution(test: Test) -> Optional[Test]:
    """Create a new test execution"""
    return await get_database_manager().create_test_execution(test)

async def get_test_results(execution_id: int = None, test_case_id: int = None, 
                          status: str = None, limit: int = 100) -> List[TestResult]:
    """Get test results with filtering"""
    return await get_database_manager().get_test_results(execution_id, test_case_id, status, limit)

async def get_execution_summary(execution_id: int) -> Optional[Dict[str, Any]]:
    """Get execution summary"""
    return await get_database_manager().get_execution_summary(execution_id)

def get_database_health() -> Dict[str, Any]:
    """Get database health status"""
    return get_database_manager().get_health_status()

async def backup_database(backup_path: str = None) -> str:
    """Create database backup"""
    return await get_database_manager().backup_database(backup_path)

async def cleanup_old_data(days_to_keep: int = 90) -> Dict[str, int]:
    """Clean up old test data"""
    return await get_database_manager().cleanup_old_data(days_to_keep)

# Database utilities access
def get_database_utils() -> DatabaseUtils:
    """Get database utilities instance"""
    db_path = get_database_manager().database_path
    return DatabaseUtils(db_path)

def get_schema_manager() -> SchemaManager:
    """Get schema manager instance"""
    db_path = get_database_manager().database_path
    return SchemaManager(db_path)

# Context manager for database operations
class DatabaseContext:
    """Context manager for database operations"""
    
    def __init__(self, database_path: str = None, **kwargs):
        self.database_path = database_path
        self.kwargs = kwargs
        self.was_initialized = False
    
    async def __aenter__(self):
        global _db_manager
        
        if _db_manager is None:
            await initialize_database(self.database_path, **self.kwargs)
            self.was_initialized = True
        
        return get_database_manager()
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.was_initialized:
            await shutdown_database()

# Quick database setup for testing
async def setup_test_database(database_path: str = None) -> DatabaseManager:
    """Quick setup for test database"""
    import tempfile
    
    if database_path is None:
        temp_dir = tempfile.mkdtemp(prefix="wintestlab_test_")
        database_path = os.path.join(temp_dir, "test.db")
    
    await initialize_database(
        database_path=database_path,
        enable_reliability=True,
        max_connections=3
    )
    
    return get_database_manager()

# New convenience functions for additional models

async def create_test_step(test_step: TestStep) -> Optional[TestStep]:
    """Create a new test step"""
    return await get_database_manager().create_test_step(test_step)

async def get_test_steps(test_result_id: int) -> List[TestStep]:
    """Get test steps for a test result"""
    return await get_database_manager().get_test_steps(test_result_id)

async def create_defect(defect: Defect) -> Optional[Defect]:
    """Create a new defect"""
    return await get_database_manager().create_defect(defect)

async def get_defect(defect_id: int) -> Optional[Defect]:
    """Get defect by ID"""
    return await get_database_manager().get_defect(defect_id)

async def list_defects(status: str = None, severity: str = None, 
                      assigned_to: int = None, limit: int = 100, offset: int = 0) -> List[Defect]:
    """List defects with filtering"""
    return await get_database_manager().list_defects(status, severity, assigned_to, limit, offset)

async def update_defect_status(defect_id: int, status: str, 
                             assigned_to: int = None, resolution_notes: str = None) -> bool:
    """Update defect status"""
    return await get_database_manager().update_defect_status(defect_id, status, assigned_to, resolution_notes)

async def get_defects_for_test_result(test_result_id: int) -> List[Defect]:
    """Get defects for a test result"""
    return await get_database_manager().get_defects_for_test_result(test_result_id)

async def get_defects_for_test_case(test_case_id: int) -> List[Defect]:
    """Get defects for a test case"""
    return await get_database_manager().get_defects_for_test_case(test_case_id)

async def create_test_suite(test_suite: TestSuite) -> Optional[TestSuite]:
    """Create a new test suite"""
    return await get_database_manager().create_test_suite(test_suite)

async def get_test_suite(suite_id: int) -> Optional[TestSuite]:
    """Get test suite by ID"""
    return await get_database_manager().get_test_suite(suite_id)

async def list_test_suites(active_only: bool = True) -> List[TestSuite]:
    """List test suites"""
    return await get_database_manager().list_test_suites(active_only)

async def apply_migration(migration_file: str) -> bool:
    """Apply database migration"""
    return await get_database_manager().apply_migration(migration_file)

async def check_migration_status(migration_key: str) -> bool:
    """Check migration status"""
    return await get_database_manager().check_migration_status(migration_key)

async def get_database_statistics() -> Dict[str, Any]:
    """Get database statistics"""
    return await get_database_manager().get_database_statistics()

# Database status and info
def get_database_info() -> Dict[str, Any]:
    """Get comprehensive database information"""
    if not is_database_initialized():
        return {"status": "not_initialized"}
    
    try:
        health = get_database_health()
        utils = get_database_utils()
        size_info = utils.get_database_size()
        
        return {
            "status": "initialized",
            "database_path": get_database_manager().database_path,
            "health": health.get('overall_health', 'unknown'),
            "size_mb": size_info.get('size_mb', 0),
            "uptime_seconds": (
                (health.get('database_manager', {}).get('startup_time') and
                 (health.get('timestamp') and 
                  (health['timestamp'] - health['database_manager']['startup_time']).total_seconds())) or 0
            ),
            "total_operations": health.get('database_manager', {}).get('metrics', {}).get('total_operations', 0),
            "success_rate": health.get('database_manager', {}).get('metrics', {}).get('success_rate_percent', 0)
        }
        
    except Exception as e:
        logger.error(f"Failed to get database info: {e}")
        return {"status": "error", "error": str(e)}

# Export main classes and functions
__all__ = [
    # Core classes
    'DatabaseManager',
    'User', 'Project', 'TestSuite', 'TestCase', 'Test', 'TestResult', 'TestStep', 'Defect',
    'UserRole', 'TestType', 'TestStatus', 'DefectSeverity', 'DefectStatus',
    
    # Initialization functions
    'initialize_database',
    'shutdown_database',
    'get_database_manager',
    'is_database_initialized',
    
    # Core CRUD functions
    'create_user', 'get_user',
    'create_project', 'get_project', 'list_projects',
    'create_test_case', 'get_test_cases_for_project',
    'create_test_execution', 'get_test_results', 'get_execution_summary',
    
    # Extended CRUD functions
    'create_test_step', 'get_test_steps',
    'create_defect', 'get_defect', 'list_defects', 'update_defect_status',
    'get_defects_for_test_result', 'get_defects_for_test_case',
    'create_test_suite', 'get_test_suite', 'list_test_suites',
    
    # Migration and maintenance functions
    'apply_migration', 'check_migration_status',
    'get_database_statistics',
    
    # Utility functions
    'get_database_health', 'backup_database', 'cleanup_old_data',
    'get_database_utils', 'get_schema_manager',
    'get_database_info',
    
    # Context manager
    'DatabaseContext',
    'setup_test_database'
]