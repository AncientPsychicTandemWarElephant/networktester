"""
Unit tests for DatabaseManager - Core database operations testing
"""

import pytest
import sqlite3
import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path

from src.database.database_manager import DatabaseManager
from src.database.models import (
    User, Project, TestCase, Test, TestResult, TestStep,
    TestSuite, Environment, Defect, ValidationRule,
    UserRole, TestStatus, TestType, DefectSeverity, DefectStatus
)


@pytest.mark.unit
@pytest.mark.database
class TestDatabaseManager:
    """Test DatabaseManager core functionality."""

    async def test_initialization_success(self, temp_db_path):
        """Test successful database manager initialization."""
        db_manager = DatabaseManager(
            database_path=temp_db_path,
            enable_reliability=False
        )
        
        result = await db_manager.initialize()
        
        assert result is True
        assert db_manager.is_initialized is True
        assert db_manager.startup_time is not None
        assert os.path.exists(temp_db_path)
        
        await db_manager.shutdown()

    async def test_initialization_with_existing_database(self, temp_db_path):
        """Test initialization with existing database."""
        # Create initial database
        db_manager1 = DatabaseManager(temp_db_path, enable_reliability=False)
        await db_manager1.initialize()
        await db_manager1.shutdown()
        
        # Initialize with existing database
        db_manager2 = DatabaseManager(temp_db_path, enable_reliability=False)
        result = await db_manager2.initialize()
        
        assert result is True
        assert db_manager2.is_initialized is True
        
        await db_manager2.shutdown()

    async def test_initialization_failure(self):
        """Test initialization failure handling."""
        # Use invalid path to trigger failure
        invalid_path = "/invalid/path/database.db"
        db_manager = DatabaseManager(invalid_path, enable_reliability=False)
        
        with patch('src.database.schema_manager.SchemaManager.initialize_schema', return_value=False):
            result = await db_manager.initialize()
        
        assert result is False
        assert db_manager.is_initialized is False

    async def test_shutdown(self, database_manager):
        """Test database manager shutdown."""
        assert database_manager.is_initialized is True
        
        await database_manager.shutdown()
        
        assert database_manager.is_initialized is False

    async def test_get_connection_context_manager(self, database_manager):
        """Test connection context manager."""
        async with database_manager.get_connection() as conn:
            assert conn is not None
            assert conn.row_factory == sqlite3.Row
            
            # Test basic query
            cursor = conn.execute("SELECT 1 as test")
            result = cursor.fetchone()
            assert result['test'] == 1

    async def test_get_connection_when_not_initialized(self, temp_db_path):
        """Test get_connection raises error when not initialized."""
        db_manager = DatabaseManager(temp_db_path, enable_reliability=False)
        
        with pytest.raises(Exception, match="not initialized"):
            async with db_manager.get_connection():
                pass

    async def test_execute_query_select(self, database_manager):
        """Test execute_query with SELECT statement."""
        result = await database_manager.execute_query(
            "SELECT 1 as test_value", 
            fetch_one=True, 
            fetch_all=False
        )
        
        assert result is not None
        assert result['test_value'] == 1

    async def test_execute_query_insert(self, database_manager):
        """Test execute_query with INSERT statement."""
        query = """
            INSERT INTO users (username, email, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        params = (
            "test_user",
            "test@example.com", 
            "hash123",
            "user",
            1,
            datetime.now().isoformat()
        )
        
        result = await database_manager.execute_query(
            query, params, fetch_all=False
        )
        
        assert result == 1  # One row affected

    async def test_execute_many_batch_operations(self, database_manager):
        """Test execute_many for batch operations."""
        query = """
            INSERT INTO users (username, email, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        
        params_list = [
            ("user1", "user1@test.com", "hash1", "user", 1, datetime.now().isoformat()),
            ("user2", "user2@test.com", "hash2", "user", 1, datetime.now().isoformat()),
            ("user3", "user3@test.com", "hash3", "admin", 1, datetime.now().isoformat()),
        ]
        
        result = await database_manager.execute_many(query, params_list)
        
        assert result == 3  # Three rows affected

    async def test_execute_many_transaction_rollback(self, database_manager):
        """Test execute_many transaction rollback on error."""
        query = "INSERT INTO users (username, email) VALUES (?, ?)"
        
        # Second insert will fail due to missing required fields
        params_list = [
            ("valid_user", "valid@test.com"),
            ("invalid_user", None),  # This will cause constraint violation
        ]
        
        with pytest.raises(Exception):
            await database_manager.execute_many(query, params_list)

    async def test_create_user_success(self, database_manager, user_factory):
        """Test successful user creation."""
        user = user_factory(username="test_create_user")
        
        result = await database_manager.create_user(user)
        
        assert result is not None
        assert result.id is not None
        assert result.username == "test_create_user"
        assert result.created_at is not None
        assert result.updated_at is not None

    async def test_create_user_with_duplicate_username(self, database_manager, user_factory):
        """Test user creation with duplicate username."""
        user1 = user_factory(username="duplicate_user")
        user2 = user_factory(username="duplicate_user")
        
        await database_manager.create_user(user1)
        
        with pytest.raises(Exception):  # Should raise constraint violation
            await database_manager.create_user(user2)

    async def test_get_user_by_id(self, database_manager, user_factory):
        """Test getting user by ID."""
        user = user_factory()
        created_user = await database_manager.create_user(user)
        
        retrieved_user = await database_manager.get_user(user_id=created_user.id)
        
        assert retrieved_user is not None
        assert retrieved_user.id == created_user.id
        assert retrieved_user.username == created_user.username

    async def test_get_user_by_username(self, database_manager, user_factory):
        """Test getting user by username."""
        user = user_factory(username="find_by_username")
        await database_manager.create_user(user)
        
        retrieved_user = await database_manager.get_user(username="find_by_username")
        
        assert retrieved_user is not None
        assert retrieved_user.username == "find_by_username"

    async def test_get_user_not_found(self, database_manager):
        """Test getting non-existent user."""
        result_by_id = await database_manager.get_user(user_id=99999)
        result_by_username = await database_manager.get_user(username="nonexistent")
        
        assert result_by_id is None
        assert result_by_username is None

    async def test_get_user_no_parameters(self, database_manager):
        """Test get_user raises error with no parameters."""
        with pytest.raises(ValueError, match="Must provide either user_id or username"):
            await database_manager.get_user()

    async def test_create_project_success(self, database_manager, project_factory):
        """Test successful project creation."""
        project = project_factory(name="Test Project Creation")
        
        result = await database_manager.create_project(project)
        
        assert result is not None
        assert result.id is not None
        assert result.name == "Test Project Creation"
        assert result.created_at is not None
        assert result.updated_at is not None

    async def test_get_project_success(self, database_manager, project_factory):
        """Test successful project retrieval."""
        project = project_factory()
        created_project = await database_manager.create_project(project)
        
        retrieved_project = await database_manager.get_project(created_project.id)
        
        assert retrieved_project is not None
        assert retrieved_project.id == created_project.id
        assert retrieved_project.name == created_project.name

    async def test_get_project_not_found(self, database_manager):
        """Test getting non-existent project."""
        result = await database_manager.get_project(99999)
        assert result is None

    async def test_list_projects_all(self, database_manager, project_factory):
        """Test listing all projects."""
        # Create test projects
        projects = [
            project_factory(name=f"Project {i}", status=TestStatus.ACTIVE) 
            for i in range(5)
        ]
        
        for project in projects:
            await database_manager.create_project(project)
        
        result = await database_manager.list_projects()
        
        assert len(result) >= 5
        assert all(p.name.startswith("Project") for p in result[:5])

    async def test_list_projects_with_status_filter(self, database_manager, project_factory):
        """Test listing projects with status filter."""
        # Create projects with different statuses
        active_project = project_factory(status=TestStatus.ACTIVE)
        draft_project = project_factory(status=TestStatus.DRAFT)
        
        await database_manager.create_project(active_project)
        await database_manager.create_project(draft_project)
        
        active_results = await database_manager.list_projects(status="active")
        draft_results = await database_manager.list_projects(status="draft")
        
        assert len(active_results) >= 1
        assert len(draft_results) >= 1
        assert all(p.status == TestStatus.ACTIVE for p in active_results)
        assert all(p.status == TestStatus.DRAFT for p in draft_results)

    async def test_list_projects_with_pagination(self, database_manager, project_factory):
        """Test project listing with pagination."""
        # Create multiple projects
        projects = [project_factory(name=f"Paginated Project {i}") for i in range(10)]
        for project in projects:
            await database_manager.create_project(project)
        
        # Test first page
        page1 = await database_manager.list_projects(limit=3, offset=0)
        assert len(page1) == 3
        
        # Test second page
        page2 = await database_manager.list_projects(limit=3, offset=3)
        assert len(page2) == 3
        
        # Ensure different results
        page1_ids = {p.id for p in page1}
        page2_ids = {p.id for p in page2}
        assert page1_ids.isdisjoint(page2_ids)

    async def test_create_test_case_success(self, database_manager, test_case_factory, project_factory):
        """Test successful test case creation."""
        project = project_factory()
        created_project = await database_manager.create_project(project)
        
        test_case = test_case_factory(
            test_plan_id=created_project.id,
            name="Test Case Creation"
        )
        
        result = await database_manager.create_test_case(test_case)
        
        assert result is not None
        assert result.id is not None
        assert result.name == "Test Case Creation"
        assert result.test_plan_id == created_project.id

    async def test_get_test_cases_for_project(self, database_manager, project_factory, test_case_factory):
        """Test getting test cases for a project."""
        project = project_factory()
        created_project = await database_manager.create_project(project)
        
        # Create test cases
        test_cases = [
            test_case_factory(
                test_plan_id=created_project.id,
                name=f"Test Case {i}",
                priority=10-i  # Different priorities for ordering test
            ) for i in range(3)
        ]
        
        for tc in test_cases:
            await database_manager.create_test_case(tc)
        
        results = await database_manager.get_test_cases_for_project(created_project.id)
        
        assert len(results) == 3
        # Should be ordered by priority DESC, then created_at ASC
        assert results[0].priority >= results[1].priority >= results[2].priority

    async def test_create_test_execution_success(self, database_manager, test_execution_factory, project_factory):
        """Test successful test execution creation."""
        project = project_factory()
        created_project = await database_manager.create_project(project)
        
        test_execution = test_execution_factory(test_plan_id=created_project.id)
        
        result = await database_manager.create_test_execution(test_execution)
        
        assert result is not None
        assert result.id is not None
        assert result.test_plan_id == created_project.id
        assert result.status == TestStatus.PENDING

    async def test_get_test_execution(self, database_manager, test_execution_factory, project_factory):
        """Test getting test execution by ID."""
        project = project_factory()
        created_project = await database_manager.create_project(project)
        
        test_execution = test_execution_factory(test_plan_id=created_project.id)
        created_execution = await database_manager.create_test_execution(test_execution)
        
        result = await database_manager.get_test_execution(created_execution.id)
        
        assert result is not None
        assert result.id == created_execution.id
        assert result.test_plan_id == created_project.id

    async def test_update_test_execution_status(self, database_manager, test_execution_factory, project_factory):
        """Test updating test execution status."""
        project = project_factory()
        created_project = await database_manager.create_project(project)
        
        test_execution = test_execution_factory(test_plan_id=created_project.id)
        created_execution = await database_manager.create_test_execution(test_execution)
        
        completion_time = datetime.now()
        duration = 5000  # 5 seconds in ms
        
        result = await database_manager.update_test_execution_status(
            created_execution.id,
            TestStatus.COMPLETED,
            completed_at=completion_time,
            duration_ms=duration
        )
        
        assert result is True
        
        # Verify update
        updated_execution = await database_manager.get_test_execution(created_execution.id)
        assert updated_execution.status == TestStatus.COMPLETED
        assert updated_execution.duration_ms == duration

    async def test_create_test_result_success(self, database_manager, test_result_factory):
        """Test successful test result creation."""
        test_result = test_result_factory()
        
        result = await database_manager.create_test_result(test_result)
        
        assert result is not None
        assert result.id is not None
        assert result.execution_id == test_result.execution_id
        assert result.test_case_id == test_result.test_case_id

    async def test_get_test_results_by_execution(self, database_manager, test_result_factory):
        """Test getting test results by execution ID."""
        execution_id = 1
        
        # Create multiple test results
        test_results = [
            test_result_factory(
                execution_id=execution_id,
                test_case_id=i,
                status=TestStatus.PASSED if i % 2 == 0 else TestStatus.FAILED
            ) for i in range(1, 4)
        ]
        
        for tr in test_results:
            await database_manager.create_test_result(tr)
        
        results = await database_manager.get_test_results(execution_id=execution_id)
        
        assert len(results) >= 3
        assert all(r.execution_id == execution_id for r in results)

    async def test_get_test_results_with_filters(self, database_manager, test_result_factory):
        """Test getting test results with multiple filters."""
        # Create test results with different parameters
        test_results = [
            test_result_factory(execution_id=1, test_case_id=1, status=TestStatus.PASSED),
            test_result_factory(execution_id=1, test_case_id=2, status=TestStatus.FAILED),
            test_result_factory(execution_id=2, test_case_id=1, status=TestStatus.PASSED),
        ]
        
        for tr in test_results:
            await database_manager.create_test_result(tr)
        
        # Filter by execution and status
        passed_results = await database_manager.get_test_results(
            execution_id=1, 
            status="passed"
        )
        
        assert len(passed_results) >= 1
        assert all(r.execution_id == 1 and r.status == TestStatus.PASSED for r in passed_results)

    async def test_cleanup_old_data(self, database_manager, test_execution_factory, project_factory):
        """Test cleanup of old test data."""
        project = project_factory()
        created_project = await database_manager.create_project(project)
        
        # Create old test execution (simulate old date)
        old_execution = test_execution_factory(test_plan_id=created_project.id)
        old_execution.created_at = datetime.now() - timedelta(days=100)
        
        created_execution = await database_manager.create_test_execution(old_execution)
        
        # Run cleanup (keep data for 30 days)
        cleanup_stats = await database_manager.cleanup_old_data(days_to_keep=30)
        
        assert isinstance(cleanup_stats, dict)
        assert 'test_executions' in cleanup_stats

    async def test_backup_database(self, database_manager, temp_screenshot_dir):
        """Test database backup functionality."""
        backup_path = temp_screenshot_dir / "test_backup.db"
        
        result = await database_manager.backup_database(str(backup_path))
        
        assert result == str(backup_path)
        assert backup_path.exists()
        assert backup_path.stat().st_size > 0

    async def test_health_check_verification(self, database_manager):
        """Test database health check verification."""
        # Should not raise exception for healthy database
        await database_manager._verify_database_health()
        
        assert database_manager.last_health_check is not None

    async def test_get_health_status(self, database_manager):
        """Test getting comprehensive health status."""
        health_status = database_manager.get_health_status()
        
        assert isinstance(health_status, dict)
        assert 'database_manager' in health_status
        assert 'overall_health' in health_status
        assert health_status['database_manager']['initialized'] is True

    async def test_operation_metrics_tracking(self, database_manager):
        """Test that operation metrics are tracked correctly."""
        initial_ops = database_manager.metrics['total_operations']
        initial_success = database_manager.metrics['successful_operations']
        
        # Perform a successful operation
        await database_manager.execute_query("SELECT 1", fetch_one=True, fetch_all=False)
        
        assert database_manager.metrics['total_operations'] > initial_ops
        assert database_manager.metrics['successful_operations'] > initial_success

    async def test_database_statistics(self, database_manager, user_factory, project_factory):
        """Test getting database statistics."""
        # Create some test data
        user = user_factory()
        await database_manager.create_user(user)
        
        project = project_factory()
        await database_manager.create_project(project)
        
        stats = await database_manager.get_database_statistics()
        
        assert isinstance(stats, dict)
        assert 'users_count' in stats
        assert 'test_plans_count' in stats
        assert stats['users_count'] >= 1
        assert stats['test_plans_count'] >= 1

    async def test_defect_operations(self, database_manager, defect_factory):
        """Test defect CRUD operations."""
        # Create defect
        defect = defect_factory(title="Test Bug")
        created_defect = await database_manager.create_defect(defect)
        
        assert created_defect is not None
        assert created_defect.id is not None
        
        # Get defect
        retrieved_defect = await database_manager.get_defect(created_defect.id)
        assert retrieved_defect is not None
        assert retrieved_defect.title == "Test Bug"
        
        # List defects
        defects = await database_manager.list_defects()
        assert len(defects) >= 1
        
        # Update defect status
        result = await database_manager.update_defect_status(
            created_defect.id, 
            "resolved",
            resolution_notes="Fixed in latest build"
        )
        assert result is True

    async def test_reliability_system_integration(self, temp_db_path):
        """Test database manager with reliability system enabled."""
        db_manager = DatabaseManager(
            temp_db_path,
            enable_reliability=True,
            max_connections=2
        )
        
        result = await db_manager.initialize()
        assert result is True
        assert db_manager.error_handler is not None
        assert db_manager.retry_manager is not None
        assert db_manager.circuit_breaker is not None
        
        await db_manager.shutdown()


@pytest.mark.unit
@pytest.mark.database
class TestDatabaseManagerErrorHandling:
    """Test DatabaseManager error handling and edge cases."""

    async def test_connection_failure_handling(self, temp_db_path):
        """Test handling of connection failures."""
        db_manager = DatabaseManager(temp_db_path, enable_reliability=False)
        await db_manager.initialize()
        
        # Simulate database file corruption/unavailability
        os.remove(temp_db_path)
        
        with pytest.raises(Exception):
            async with db_manager.get_connection():
                pass
        
        # Metrics should track the failure
        assert db_manager.metrics['failed_operations'] > 0

    async def test_query_execution_failure(self, database_manager):
        """Test handling of query execution failures."""
        with pytest.raises(Exception):
            await database_manager.execute_query("INVALID SQL QUERY")
        
        assert database_manager.metrics['failed_operations'] > 0

    async def test_transaction_rollback_on_error(self, database_manager):
        """Test transaction rollback on batch operation errors."""
        invalid_queries = [
            ("INSERT INTO users (username) VALUES (?)", ("user1",)),
            ("INVALID SQL", ()),  # This will cause the transaction to rollback
        ]
        
        with pytest.raises(Exception):
            await database_manager.execute_many("", invalid_queries)

    async def test_model_validation_errors(self, database_manager):
        """Test handling of model validation errors."""
        # Create user with invalid data
        invalid_user = User(
            username="",  # Empty username should cause validation issues
            email="invalid-email",  # Invalid email format
        )
        
        # Depending on implementation, this might raise validation error or database constraint error
        with pytest.raises(Exception):
            await database_manager.create_user(invalid_user)

    async def test_concurrent_access_handling(self, database_manager):
        """Test concurrent database access handling."""
        import asyncio
        
        async def create_user(name):
            user = User(
                username=f"concurrent_{name}",
                email=f"concurrent_{name}@test.com",
                password_hash="hash123",
                role=UserRole.USER
            )
            return await database_manager.create_user(user)
        
        # Create multiple users concurrently
        tasks = [create_user(f"user_{i}") for i in range(10)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Most should succeed, some might fail due to timing
        successful_creates = [r for r in results if isinstance(r, User)]
        assert len(successful_creates) >= 5  # At least half should succeed

    async def test_database_corruption_recovery(self, database_manager, temp_db_path):
        """Test handling of database corruption scenarios."""
        # Simulate database corruption by writing invalid data
        await database_manager.shutdown()
        
        with open(temp_db_path, 'w') as f:
            f.write("corrupted database content")
        
        # Try to initialize with corrupted database
        new_db_manager = DatabaseManager(temp_db_path, enable_reliability=False)
        
        with pytest.raises(Exception):
            await new_db_manager.initialize()


@pytest.mark.unit
@pytest.mark.database 
class TestDatabaseManagerPerformance:
    """Performance tests for DatabaseManager."""

    @pytest.mark.slow
    async def test_large_batch_insert_performance(self, database_manager, performance_monitor):
        """Test performance of large batch inserts."""
        performance_monitor.start()
        
        # Create 1000 test users
        query = """
            INSERT INTO users (username, email, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        
        params_list = [
            (
                f"perf_user_{i}",
                f"perf_user_{i}@test.com",
                "hash123",
                "user",
                1,
                datetime.now().isoformat()
            ) for i in range(1000)
        ]
        
        result = await database_manager.execute_many(query, params_list)
        
        performance_monitor.stop()
        
        assert result == 1000
        assert performance_monitor.duration < 5.0  # Should complete within 5 seconds
        assert performance_monitor.memory_delta_mb < 50  # Memory usage should be reasonable

    @pytest.mark.slow
    async def test_complex_query_performance(self, database_manager, project_factory, test_case_factory):
        """Test performance of complex queries."""
        # Create test data
        project = project_factory()
        created_project = await database_manager.create_project(project)
        
        # Create many test cases
        for i in range(100):
            test_case = test_case_factory(test_plan_id=created_project.id)
            await database_manager.create_test_case(test_case)
        
        performance_monitor.start()
        
        # Execute complex query joining multiple tables
        query = """
            SELECT tc.*, tp.name as project_name
            FROM test_cases tc
            JOIN test_plans tp ON tc.test_plan_id = tp.id
            WHERE tp.status = ?
            ORDER BY tc.priority DESC, tc.created_at ASC
        """
        
        results = await database_manager.execute_query(query, ("active",))
        
        performance_monitor.stop()
        
        assert len(results) >= 100
        assert performance_monitor.duration < 1.0  # Should be fast even with joins

    async def test_concurrent_read_performance(self, database_manager):
        """Test performance of concurrent read operations."""
        import asyncio
        
        async def read_operation():
            return await database_manager.execute_query("SELECT COUNT(*) FROM users", fetch_one=True, fetch_all=False)
        
        performance_monitor.start()
        
        # Execute 50 concurrent reads
        tasks = [read_operation() for _ in range(50)]
        results = await asyncio.gather(*tasks)
        
        performance_monitor.stop()
        
        assert len(results) == 50
        assert all(r is not None for r in results)
        assert performance_monitor.duration < 2.0  # Should handle concurrent reads efficiently