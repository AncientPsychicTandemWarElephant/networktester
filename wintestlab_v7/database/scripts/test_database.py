#!/usr/bin/env python3
"""
WinTestLab v7.0 - Database Test Script
Comprehensive testing of database functionality and reliability
"""

import sys
import os
import asyncio
import logging
import tempfile
from pathlib import Path

# Add src to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src"))

from database.database_manager import DatabaseManager
from database.models import *
from database.utils import DatabaseUtils
from database.query_builder import QueryBuilder

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

class DatabaseTest:
    """Comprehensive database test suite"""
    
    def __init__(self):
        self.test_db_path = None
        self.db_manager = None
        self.test_results = {
            'passed': 0,
            'failed': 0,
            'errors': []
        }
    
    async def setup_test_database(self):
        """Set up temporary test database"""
        try:
            # Create temporary database
            temp_dir = tempfile.mkdtemp(prefix="wintestlab_test_")
            self.test_db_path = os.path.join(temp_dir, "test.db")
            
            logger.info(f"Creating test database: {self.test_db_path}")
            
            # Initialize database manager
            self.db_manager = DatabaseManager(
                database_path=self.test_db_path,
                enable_reliability=True
            )
            
            success = await self.db_manager.initialize()
            if not success:
                raise Exception("Failed to initialize test database")
            
            logger.info("Test database setup completed")
            return True
            
        except Exception as e:
            logger.error(f"Test database setup failed: {e}")
            return False
    
    async def cleanup_test_database(self):
        """Clean up test database"""
        try:
            if self.db_manager:
                await self.db_manager.shutdown()
            
            if self.test_db_path and os.path.exists(self.test_db_path):
                os.remove(self.test_db_path)
                
            logger.info("Test database cleanup completed")
            
        except Exception as e:
            logger.warning(f"Test database cleanup warning: {e}")
    
    def assert_test(self, condition: bool, test_name: str, error_msg: str = None):
        """Assert test condition and track results"""
        if condition:
            self.test_results['passed'] += 1
            logger.info(f"✓ {test_name}")
        else:
            self.test_results['failed'] += 1
            error_msg = error_msg or f"Test failed: {test_name}"
            self.test_results['errors'].append(error_msg)
            logger.error(f"✗ {test_name}: {error_msg}")
    
    async def test_basic_connectivity(self):
        """Test basic database connectivity"""
        logger.info("Testing basic connectivity...")
        
        try:
            # Test connection
            async with self.db_manager.get_connection() as conn:
                cursor = conn.execute("SELECT 1")
                result = cursor.fetchone()
                self.assert_test(result[0] == 1, "Basic connectivity test")
            
            # Test health status
            health = self.db_manager.get_health_status()
            self.assert_test(
                health.get('overall_health') == 'healthy',
                "Health status check"
            )
            
        except Exception as e:
            self.assert_test(False, "Basic connectivity test", str(e))
    
    async def test_user_operations(self):
        """Test user CRUD operations"""
        logger.info("Testing user operations...")
        
        try:
            # Create user
            test_user = User(
                username="test_user",
                email="test@example.com",
                full_name="Test User",
                role=UserRole.USER
            )
            
            created_user = await self.db_manager.create_user(test_user)
            self.assert_test(
                created_user is not None and created_user.id is not None,
                "User creation"
            )
            
            # Read user
            retrieved_user = await self.db_manager.get_user(created_user.id)
            self.assert_test(
                retrieved_user is not None and retrieved_user.username == "test_user",
                "User retrieval by ID"
            )
            
            # Read user by username
            retrieved_user_by_name = await self.db_manager.get_user(username="test_user")
            self.assert_test(
                retrieved_user_by_name is not None and retrieved_user_by_name.id == created_user.id,
                "User retrieval by username"
            )
            
        except Exception as e:
            self.assert_test(False, "User operations", str(e))
    
    async def test_project_operations(self):
        """Test project CRUD operations"""
        logger.info("Testing project operations...")
        
        try:
            # Create project
            test_project = Project(
                name="Test Project",
                description="A test project for database testing",
                test_type=TestType.E2E,
                status=TestStatus.ACTIVE,
                tags=["test", "database"],
                created_by=1
            )
            
            created_project = await self.db_manager.create_project(test_project)
            self.assert_test(
                created_project is not None and created_project.id is not None,
                "Project creation"
            )
            
            # Read project
            retrieved_project = await self.db_manager.get_project(created_project.id)
            self.assert_test(
                retrieved_project is not None and retrieved_project.name == "Test Project",
                "Project retrieval"
            )
            
            # List projects
            projects = await self.db_manager.list_projects(status="active")
            self.assert_test(
                len(projects) > 0 and any(p.id == created_project.id for p in projects),
                "Project listing"
            )
            
        except Exception as e:
            self.assert_test(False, "Project operations", str(e))
    
    async def test_test_case_operations(self):
        """Test test case operations"""
        logger.info("Testing test case operations...")
        
        try:
            # First create a project
            project = Project(
                name="Test Case Project",
                test_type=TestType.UNIT,
                created_by=1
            )
            created_project = await self.db_manager.create_project(project)
            
            # Create test case
            test_case = TestCase(
                test_plan_id=created_project.id,
                name="Sample Test Case",
                description="A sample test case",
                priority=8,
                steps=[
                    {"step": 1, "action": "open browser", "expected": "browser opens"},
                    {"step": 2, "action": "navigate to site", "expected": "site loads"}
                ],
                expected_results={"page_loaded": True},
                tags=["sample", "test"],
                is_automated=True,
                created_by=1
            )
            
            created_case = await self.db_manager.create_test_case(test_case)
            self.assert_test(
                created_case is not None and created_case.id is not None,
                "Test case creation"
            )
            
            # Get test cases for project
            test_cases = await self.db_manager.get_test_cases_for_project(created_project.id)
            self.assert_test(
                len(test_cases) == 1 and test_cases[0].name == "Sample Test Case",
                "Test case retrieval for project"
            )
            
        except Exception as e:
            self.assert_test(False, "Test case operations", str(e))
    
    async def test_test_execution_operations(self):
        """Test test execution operations"""
        logger.info("Testing test execution operations...")
        
        try:
            # Create test execution
            test_execution = Test(
                test_plan_id=1,  # Assuming project with ID 1 exists from previous test
                status=TestStatus.PENDING,
                trigger_type="manual",
                executed_by=1
            )
            
            created_execution = await self.db_manager.create_test_execution(test_execution)
            self.assert_test(
                created_execution is not None and created_execution.id is not None,
                "Test execution creation"
            )
            
            # Update execution status
            from datetime import datetime
            success = await self.db_manager.update_test_execution_status(
                created_execution.id,
                TestStatus.RUNNING,
                completed_at=datetime.now(),
                duration_ms=1500
            )
            self.assert_test(success, "Test execution status update")
            
        except Exception as e:
            self.assert_test(False, "Test execution operations", str(e))
    
    async def test_query_builder(self):
        """Test query builder functionality"""
        logger.info("Testing query builder...")
        
        try:
            qb = QueryBuilder()
            
            # Test SELECT query
            select_query = qb.build_select(
                "users", 
                columns=["id", "username"], 
                where={"role": "admin"},
                limit=10
            )
            self.assert_test(
                "SELECT id, username FROM users" in select_query['sql'] and
                "WHERE role = ?" in select_query['sql'],
                "Query builder SELECT"
            )
            
            # Test INSERT query
            insert_query = qb.build_insert("users", {
                "username": "test",
                "email": "test@test.com"
            })
            self.assert_test(
                "INSERT INTO users" in insert_query['sql'] and
                len(insert_query['params']) == 2,
                "Query builder INSERT"
            )
            
            # Test complex WHERE conditions
            complex_query = qb.build_select(
                "test_results",
                where={
                    "status": {"in": ["passed", "failed"]},
                    "duration_ms": {"gt": 1000}
                }
            )
            self.assert_test(
                "status IN" in complex_query['sql'] and
                "duration_ms >" in complex_query['sql'],
                "Query builder complex WHERE"
            )
            
        except Exception as e:
            self.assert_test(False, "Query builder", str(e))
    
    async def test_database_utilities(self):
        """Test database utility functions"""
        logger.info("Testing database utilities...")
        
        try:
            db_utils = DatabaseUtils(self.test_db_path)
            
            # Test database size calculation
            size_info = db_utils.get_database_size()
            self.assert_test(
                'size_mb' in size_info and size_info['size_mb'] > 0,
                "Database size calculation"
            )
            
            # Test database analysis
            analysis = db_utils.analyze_database()
            self.assert_test(
                'tables' in analysis and len(analysis['tables']) > 0,
                "Database analysis"
            )
            
            # Test integrity check
            integrity = db_utils.verify_database_integrity()
            self.assert_test(
                integrity.get('overall_status') is True,
                "Database integrity check"
            )
            
        except Exception as e:
            self.assert_test(False, "Database utilities", str(e))
    
    async def test_error_handling(self):
        """Test database error handling and reliability"""
        logger.info("Testing error handling...")
        
        try:
            # Test invalid query handling
            try:
                await self.db_manager.execute_query("INVALID SQL QUERY")
                self.assert_test(False, "Error handling - should have failed")
            except Exception:
                self.assert_test(True, "Error handling - invalid query caught")
            
            # Test constraint violation
            try:
                # Try to create user with duplicate username
                duplicate_user = User(username="admin", role=UserRole.USER)  # admin already exists
                await self.db_manager.create_user(duplicate_user)
                self.assert_test(False, "Error handling - duplicate should fail")
            except Exception:
                self.assert_test(True, "Error handling - constraint violation caught")
            
        except Exception as e:
            self.assert_test(False, "Error handling tests", str(e))
    
    async def test_performance(self):
        """Test database performance with bulk operations"""
        logger.info("Testing performance...")
        
        try:
            import time
            
            # Test bulk user creation
            start_time = time.time()
            
            users_to_create = []
            for i in range(50):  # Create 50 test users
                user = User(
                    username=f"perf_test_user_{i}",
                    email=f"perf{i}@test.com",
                    full_name=f"Performance Test User {i}",
                    role=UserRole.USER
                )
                users_to_create.append(user)
            
            # Create users sequentially (could be optimized with batch insert)
            for user in users_to_create:
                await self.db_manager.create_user(user)
            
            creation_time = time.time() - start_time
            
            self.assert_test(
                creation_time < 5.0,  # Should complete in less than 5 seconds
                f"Bulk user creation performance ({creation_time:.2f}s)"
            )
            
            # Test bulk query performance
            start_time = time.time()
            
            all_users = await self.db_manager.execute_query(
                "SELECT * FROM users WHERE username LIKE ?",
                ("perf_test_user_%",)
            )
            
            query_time = time.time() - start_time
            
            self.assert_test(
                len(all_users) == 50 and query_time < 1.0,
                f"Bulk query performance ({query_time:.3f}s, {len(all_users)} records)"
            )
            
        except Exception as e:
            self.assert_test(False, "Performance tests", str(e))
    
    async def run_all_tests(self):
        """Run all database tests"""
        logger.info("Starting comprehensive database test suite...")
        
        try:
            # Setup
            if not await self.setup_test_database():
                logger.error("Failed to setup test database")
                return False
            
            # Run all tests
            await self.test_basic_connectivity()
            await self.test_user_operations()
            await self.test_project_operations()
            await self.test_test_case_operations()
            await self.test_test_execution_operations()
            await self.test_query_builder()
            await self.test_database_utilities()
            await self.test_error_handling()
            await self.test_performance()
            
            # Results
            total_tests = self.test_results['passed'] + self.test_results['failed']
            success_rate = (self.test_results['passed'] / total_tests * 100) if total_tests > 0 else 0
            
            logger.info(f"\n{'='*50}")
            logger.info(f"DATABASE TEST RESULTS")
            logger.info(f"{'='*50}")
            logger.info(f"Total Tests: {total_tests}")
            logger.info(f"Passed: {self.test_results['passed']}")
            logger.info(f"Failed: {self.test_results['failed']}")
            logger.info(f"Success Rate: {success_rate:.1f}%")
            
            if self.test_results['errors']:
                logger.info(f"\nERRORS:")
                for error in self.test_results['errors']:
                    logger.error(f"  - {error}")
            
            return self.test_results['failed'] == 0
            
        except Exception as e:
            logger.error(f"Test suite failed: {e}")
            return False
            
        finally:
            await self.cleanup_test_database()

async def main():
    """Main test runner"""
    test_runner = DatabaseTest()
    success = await test_runner.run_all_tests()
    
    if success:
        print("\n✓ All database tests passed successfully!")
        sys.exit(0)
    else:
        print("\n✗ Some database tests failed!")
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())