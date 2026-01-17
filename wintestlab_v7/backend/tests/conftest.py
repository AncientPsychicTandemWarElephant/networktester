"""
Pytest configuration and fixtures for WinTestLab v7 Backend tests.
"""

import asyncio
import pytest
import pytest_asyncio
from typing import AsyncGenerator, Generator
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
import redis.asyncio as redis

from main import app
from core.config import settings
from core.database import get_db_session, Base
from models.user import User


# Test database URL (in-memory SQLite for speed)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False
    )
    
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create test database session."""
    TestSessionLocal = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest.fixture
def client(db_session: AsyncSession) -> TestClient:
    """Create test client with dependency overrides."""
    
    def get_test_db():
        yield db_session
    
    app.dependency_overrides[get_db_session] = get_test_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_redis() -> AsyncGenerator[redis.Redis, None]:
    """Create test Redis connection."""
    # Use fakeredis for testing if available, otherwise skip Redis tests
    try:
        import fakeredis.aioredis
        redis_client = fakeredis.aioredis.FakeRedis(decode_responses=True)
    except ImportError:
        pytest.skip("fakeredis not available for Redis testing")
    
    yield redis_client
    await redis_client.flushall()
    await redis_client.close()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create test user."""
    from passlib.context import CryptContext
    
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    user = User.create(
        username="testuser",
        email="test@example.com",
        hashed_password=pwd_context.hash("testpass123"),
        full_name="Test User",
        is_verified=True
    )
    
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    return user


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> User:
    """Create admin test user."""
    from passlib.context import CryptContext
    
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    user = User.create(
        username="admin",
        email="admin@example.com",
        hashed_password=pwd_context.hash("adminpass123"),
        full_name="Admin User",
        is_superuser=True,
        is_verified=True
    )
    
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    return user


@pytest.fixture
def auth_headers(client: TestClient, test_user: User) -> dict:
    """Get authentication headers for test user."""
    from fastapi.security import OAuth2PasswordRequestForm
    
    # Mock login to get token
    login_data = {
        "username": test_user.username,
        "password": "testpass123"
    }
    
    response = client.post("/api/v1/auth/login", data=login_data)
    assert response.status_code == 200
    
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client: TestClient, admin_user: User) -> dict:
    """Get authentication headers for admin user."""
    login_data = {
        "username": admin_user.username,
        "password": "adminpass123"
    }
    
    response = client.post("/api/v1/auth/login", data=login_data)
    assert response.status_code == 200
    
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_test_case() -> dict:
    """Sample test case data."""
    return {
        "name": "Sample Test Case",
        "description": "A sample test case for testing",
        "category": "unit",
        "tags": ["sample", "test"],
        "priority": "medium",
        "estimated_duration_minutes": 5,
        "test_script_path": "/tests/sample_test.py",
        "configuration": {
            "timeout": 30,
            "retry_count": 3
        }
    }


@pytest.fixture
def sample_execution_data() -> dict:
    """Sample test execution data."""
    return {
        "test_case_ids": ["test-case-1", "test-case-2"],
        "environment": "testing",
        "configuration_override": {
            "debug": True
        },
        "tags": ["automated"],
        "priority": "high"
    }


# Test environment configuration
@pytest.fixture(autouse=True)
def test_settings():
    """Override settings for testing."""
    settings.ENVIRONMENT = "testing"
    settings.SECRET_KEY = "test-secret-key-not-for-production"
    settings.ACCESS_TOKEN_EXPIRE_MINUTES = 30
    yield settings