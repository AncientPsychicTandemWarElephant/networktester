"""
WinTestLab v7 - Test Configuration and Fixtures
Common test fixtures, configurations, and utilities
"""

import pytest
import asyncio
import tempfile
import shutil
import os
import sqlite3
from pathlib import Path
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, Generator, AsyncGenerator
from httpx import AsyncClient
from faker import Faker

# Import project modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.database.database_manager import DatabaseManager
from src.database.models import (
    User, Project, TestCase, Test, TestResult, TestStep,
    TestSuite, Environment, Defect, ValidationRule, ScreenshotArtifact,
    UserRole, TestStatus, TestType, DefectSeverity, DefectStatus
)
from src.services.auth_service import AuthService
from src.services.desktop_service import DesktopService
from src.core.reliability import DesktopErrorHandler
from src.core.connection_manager import DesktopConnectionManager
from src.api.main import create_app

# Initialize faker for test data generation
fake = Faker()

# ========================================================================
# PYTEST CONFIGURATION
# ========================================================================

@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(autouse=True)
def isolate_tests():
    """Ensure tests are isolated from each other."""
    # Clean up any global state that might leak between tests
    yield
    # Add cleanup code here if needed

# ========================================================================
# DATABASE FIXTURES
# ========================================================================

@pytest.fixture
def temp_db_path() -> Generator[str, None, None]:
    """Create a temporary database file path."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp:
        db_path = tmp.name
    
    yield db_path
    
    # Cleanup
    if os.path.exists(db_path):
        os.unlink(db_path)

@pytest.fixture
async def database_manager(temp_db_path: str) -> AsyncGenerator[DatabaseManager, None]:
    """Create a test database manager with temporary database."""
    db_manager = DatabaseManager(
        database_path=temp_db_path,
        enable_reliability=False,  # Disable for faster tests
        max_connections=2
    )
    
    await db_manager.initialize()
    
    yield db_manager
    
    await db_manager.shutdown()

@pytest.fixture
async def populated_database(database_manager: DatabaseManager) -> DatabaseManager:
    """Database manager populated with test data."""
    # Create test users
    admin_user = User(
        username="admin_test",
        email="admin@test.com",
        full_name="Test Administrator",
        password_hash="$2b$12$test_hash",
        role=UserRole.ADMIN,
        is_active=True,
        created_at=datetime.now()
    )
    
    regular_user = User(
        username="user_test",
        email="user@test.com", 
        full_name="Test User",
        password_hash="$2b$12$test_hash",
        role=UserRole.USER,
        is_active=True,
        created_at=datetime.now()
    )
    
    admin_user = await database_manager.create_user(admin_user)
    regular_user = await database_manager.create_user(regular_user)
    
    # Create test project
    test_project = Project(
        name="Test Project 1",
        description="Test project for unit testing",
        test_type=TestType.UNIT,
        status=TestStatus.ACTIVE,
        created_by=admin_user.id,
        created_at=datetime.now()
    )
    
    test_project = await database_manager.create_project(test_project)
    
    # Create test cases
    test_case_1 = TestCase(
        test_plan_id=test_project.id,
        name="Test Case 1",
        description="First test case",
        priority=8,
        estimated_duration=300,
        is_automated=True,
        created_by=admin_user.id,
        created_at=datetime.now()
    )
    
    test_case_2 = TestCase(
        test_plan_id=test_project.id,
        name="Test Case 2", 
        description="Second test case",
        priority=5,
        estimated_duration=600,
        is_automated=False,
        created_by=regular_user.id,
        created_at=datetime.now()
    )
    
    await database_manager.create_test_case(test_case_1)
    await database_manager.create_test_case(test_case_2)
    
    # Create test environment
    test_env = TestSuite(
        name="Test Environment",
        suite_type="development",
        base_url="http://localhost:3000",
        is_active=True,
        created_at=datetime.now()
    )
    
    await database_manager.create_test_suite(test_env)
    
    return database_manager

@pytest.fixture
def mock_connection_manager():
    """Mock connection manager for isolated unit tests."""
    mock_manager = MagicMock()
    mock_manager.start = AsyncMock()
    mock_manager.stop = AsyncMock()
    mock_manager.get_database_connection = MagicMock()
    return mock_manager

@pytest.fixture
def mock_error_handler():
    """Mock error handler for isolated unit tests."""
    mock_handler = MagicMock()
    mock_handler.start = AsyncMock()
    mock_handler.stop = AsyncMock()
    mock_handler.handle_error = AsyncMock()
    mock_handler.register_circuit_breaker = MagicMock()
    mock_handler.register_retry_manager = MagicMock()
    return mock_handler

# ========================================================================
# SERVICE FIXTURES
# ========================================================================

@pytest.fixture
async def auth_service(database_manager: DatabaseManager) -> AsyncGenerator[AuthService, None]:
    """Create auth service with test database."""
    service = AuthService(db=database_manager)
    yield service

@pytest.fixture 
def mock_desktop_service():
    """Mock desktop service for isolated tests."""
    service = MagicMock()
    service.start = AsyncMock()
    service.stop = AsyncMock()
    service.capture_screenshot = AsyncMock(return_value="/fake/screenshot.png")
    service.get_window_info = AsyncMock(return_value={"title": "Test Window"})
    return service

# ========================================================================
# API FIXTURES  
# ========================================================================

@pytest.fixture
async def test_app(database_manager: DatabaseManager):
    """Create test FastAPI application."""
    app = create_app()
    
    # Override dependencies with test versions
    from src.api.dependencies import get_database_manager
    
    async def get_test_db():
        return database_manager
    
    app.dependency_overrides[get_database_manager] = get_test_db
    
    yield app
    
    # Clean up overrides
    app.dependency_overrides.clear()

@pytest.fixture
async def async_client(test_app) -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client for API testing."""
    async with AsyncClient(
        app=test_app,
        base_url="http://localhost:3000"
    ) as client:
        yield client

@pytest.fixture
async def authenticated_client(async_client: AsyncClient, populated_database: DatabaseManager) -> AsyncClient:
    """Async client with authentication token."""
    # Login to get token
    login_response = await async_client.post("/api/v1/auth/login", json={
        "username": "admin_test",
        "password": "test_password"
    })
    
    if login_response.status_code == 200:
        token = login_response.json()["data"]["token"]
        async_client.headers.update({"Authorization": f"Bearer {token}"})
    
    return async_client

# ========================================================================
# DATA FACTORY FIXTURES
# ========================================================================

@pytest.fixture
def user_factory():
    """Factory for creating test users."""
    def create_user(**kwargs) -> User:
        defaults = {
            "username": fake.user_name(),
            "email": fake.email(),
            "full_name": fake.name(),
            "password_hash": "$2b$12$test_hash",
            "role": UserRole.USER,
            "is_active": True,
            "created_at": datetime.now()
        }
        defaults.update(kwargs)
        return User(**defaults)
    
    return create_user

@pytest.fixture
def project_factory():
    """Factory for creating test projects."""
    def create_project(**kwargs) -> Project:
        defaults = {
            "name": fake.sentence(nb_words=3),
            "description": fake.text(max_nb_chars=200),
            "test_type": TestType.UNIT,
            "status": TestStatus.ACTIVE,
            "created_by": 1,
            "created_at": datetime.now()
        }
        defaults.update(kwargs)
        return Project(**defaults)
    
    return create_project

@pytest.fixture
def test_case_factory():
    """Factory for creating test cases."""
    def create_test_case(**kwargs) -> TestCase:
        defaults = {
            "test_plan_id": 1,
            "name": fake.sentence(nb_words=4),
            "description": fake.text(max_nb_chars=300),
            "priority": fake.random_int(min=1, max=10),
            "estimated_duration": fake.random_int(min=60, max=3600),
            "is_automated": fake.boolean(),
            "created_by": 1,
            "created_at": datetime.now()
        }
        defaults.update(kwargs)
        return TestCase(**defaults)
    
    return create_test_case

@pytest.fixture
def test_execution_factory():
    """Factory for creating test executions."""
    def create_test_execution(**kwargs) -> Test:
        defaults = {
            "test_plan_id": 1,
            "status": TestStatus.PENDING,
            "trigger_type": "manual",
            "executed_by": 1,
            "created_at": datetime.now()
        }
        defaults.update(kwargs)
        return Test(**defaults)
    
    return create_test_execution

@pytest.fixture
def test_result_factory():
    """Factory for creating test results."""
    def create_test_result(**kwargs) -> TestResult:
        defaults = {
            "execution_id": 1,
            "test_case_id": 1,
            "status": TestStatus.PENDING,
            "attempts": 1,
            "started_at": datetime.now()
        }
        defaults.update(kwargs)
        return TestResult(**defaults)
    
    return create_test_result

@pytest.fixture
def defect_factory():
    """Factory for creating defects."""
    def create_defect(**kwargs) -> Defect:
        defaults = {
            "title": fake.sentence(nb_words=6),
            "description": fake.text(max_nb_chars=500),
            "severity": DefectSeverity.MEDIUM,
            "status": DefectStatus.OPEN,
            "reported_by": 1,
            "created_at": datetime.now()
        }
        defaults.update(kwargs)
        return Defect(**defaults)
    
    return create_defect

# ========================================================================
# MOCK FIXTURES
# ========================================================================

@pytest.fixture
def mock_sqlite_connection():
    """Mock SQLite connection for unit tests."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.execute.return_value = mock_cursor
    mock_conn.row_factory = sqlite3.Row
    mock_cursor.fetchone.return_value = None
    mock_cursor.fetchall.return_value = []
    mock_cursor.rowcount = 0
    mock_cursor.lastrowid = 1
    return mock_conn

@pytest.fixture 
def mock_file_system():
    """Mock file system operations."""
    with patch("os.path.exists") as mock_exists, \
         patch("os.makedirs") as mock_makedirs, \
         patch("os.unlink") as mock_unlink, \
         patch("shutil.copy2") as mock_copy:
        
        mock_exists.return_value = True
        yield {
            "exists": mock_exists,
            "makedirs": mock_makedirs, 
            "unlink": mock_unlink,
            "copy": mock_copy
        }

@pytest.fixture
def mock_websocket():
    """Mock WebSocket connection."""
    mock_ws = MagicMock()
    mock_ws.accept = AsyncMock()
    mock_ws.send_text = AsyncMock()
    mock_ws.send_json = AsyncMock()
    mock_ws.receive_text = AsyncMock()
    mock_ws.receive_json = AsyncMock()
    mock_ws.close = AsyncMock()
    return mock_ws

# ========================================================================
# UTILITY FIXTURES
# ========================================================================

@pytest.fixture
def sample_test_data() -> Dict[str, Any]:
    """Sample test data for various test scenarios."""
    return {
        "login_request": {
            "username": "test_user",
            "password": "test_password"
        },
        "create_project": {
            "name": "Sample Project",
            "description": "A sample test project",
            "test_type": "UNIT"
        },
        "create_test_case": {
            "name": "Sample Test Case",
            "description": "A sample test case",
            "priority": 5,
            "estimated_duration": 300
        },
        "validation_rule": {
            "name": "Element Exists",
            "description": "Check if element exists",
            "rule_type": "element",
            "selector": "#test-element"
        }
    }

@pytest.fixture
def temp_screenshot_dir() -> Generator[Path, None, None]:
    """Create temporary directory for screenshot tests."""
    temp_dir = Path(tempfile.mkdtemp())
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)

@pytest.fixture
def mock_browser():
    """Mock browser automation for UI tests."""
    mock_browser = MagicMock()
    mock_page = MagicMock()
    
    mock_browser.new_page = AsyncMock(return_value=mock_page)
    mock_browser.close = AsyncMock()
    
    mock_page.goto = AsyncMock()
    mock_page.click = AsyncMock()
    mock_page.fill = AsyncMock()
    mock_page.screenshot = AsyncMock(return_value=b"fake_screenshot_data")
    mock_page.locator.return_value.is_visible = AsyncMock(return_value=True)
    
    return mock_browser

# ========================================================================
# PERFORMANCE TEST FIXTURES
# ========================================================================

@pytest.fixture
def performance_monitor():
    """Monitor for performance tests."""
    import time
    import psutil
    
    class PerformanceMonitor:
        def __init__(self):
            self.start_time = None
            self.end_time = None
            self.process = psutil.Process()
            self.initial_memory = None
            self.peak_memory = None
        
        def start(self):
            self.start_time = time.time()
            self.initial_memory = self.process.memory_info().rss
            self.peak_memory = self.initial_memory
        
        def stop(self):
            self.end_time = time.time()
            current_memory = self.process.memory_info().rss
            if current_memory > self.peak_memory:
                self.peak_memory = current_memory
        
        @property
        def duration(self):
            if self.start_time and self.end_time:
                return self.end_time - self.start_time
            return 0
        
        @property
        def memory_delta_mb(self):
            if self.initial_memory and self.peak_memory:
                return (self.peak_memory - self.initial_memory) / 1024 / 1024
            return 0
    
    return PerformanceMonitor()

# ========================================================================
# CLEANUP FIXTURES
# ========================================================================

@pytest.fixture(autouse=True)
async def cleanup_after_tests():
    """Cleanup after each test."""
    yield
    
    # Add any global cleanup logic here
    # For example, clearing caches, resetting singletons, etc.
    pass

# ========================================================================
# MARKS AND PARAMETRIZATION
# ========================================================================

# Common test data for parametrized tests
TEST_USERS = [
    {"username": "admin", "role": UserRole.ADMIN},
    {"username": "user", "role": UserRole.USER}
]

TEST_STATUSES = [status for status in TestStatus]

TEST_TYPES = [test_type for test_type in TestType]

# Pytest markers for test categorization
pytestmark = [
    pytest.mark.asyncio
]