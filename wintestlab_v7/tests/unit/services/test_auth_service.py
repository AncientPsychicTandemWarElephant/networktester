"""
Unit tests for AuthService - Authentication and authorization logic
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from passlib.context import CryptContext

from src.services.auth_service import AuthService
from src.database.models import User, UserRole
from src.database.database_manager import DatabaseManager


@pytest.mark.unit
@pytest.mark.auth
class TestAuthService:
    """Test AuthService core functionality."""

    @pytest.fixture
    def auth_service(self, database_manager):
        """Create AuthService with mocked database."""
        return AuthService(db=database_manager)

    @pytest.fixture
    def mock_database_manager(self):
        """Mock database manager."""
        mock_db = MagicMock(spec=DatabaseManager)
        mock_db.get_user = AsyncMock()
        mock_db.create_user = AsyncMock()
        mock_db.update_user = AsyncMock()
        return mock_db

    @pytest.fixture
    def sample_user(self):
        """Sample user for testing."""
        return User(
            id=1,
            username="test_user",
            email="test@example.com",
            full_name="Test User",
            password_hash="$2b$12$hashed_password",
            role=UserRole.USER,
            is_active=True,
            created_at=datetime.now()
        )

    async def test_authenticate_user_success(self, auth_service, sample_user, mock_database_manager):
        """Test successful user authentication."""
        # Mock password verification
        with patch.object(auth_service, 'verify_password', return_value=True) as mock_verify:
            mock_database_manager.get_user.return_value = sample_user
            auth_service.db = mock_database_manager
            
            result = await auth_service.authenticate_user("test_user", "correct_password")
            
            assert result == sample_user
            mock_database_manager.get_user.assert_called_once_with(username="test_user")
            mock_verify.assert_called_once_with("correct_password", sample_user.password_hash)

    async def test_authenticate_user_not_found(self, auth_service, mock_database_manager):
        """Test authentication with non-existent user."""
        mock_database_manager.get_user.return_value = None
        auth_service.db = mock_database_manager
        
        result = await auth_service.authenticate_user("nonexistent", "password")
        
        assert result is None
        mock_database_manager.get_user.assert_called_once_with(username="nonexistent")

    async def test_authenticate_user_wrong_password(self, auth_service, sample_user, mock_database_manager):
        """Test authentication with wrong password."""
        with patch.object(auth_service, 'verify_password', return_value=False) as mock_verify:
            mock_database_manager.get_user.return_value = sample_user
            auth_service.db = mock_database_manager
            
            result = await auth_service.authenticate_user("test_user", "wrong_password")
            
            assert result is None
            mock_verify.assert_called_once_with("wrong_password", sample_user.password_hash)

    async def test_authenticate_user_inactive_account(self, auth_service, sample_user, mock_database_manager):
        """Test authentication with inactive user account."""
        sample_user.is_active = False
        
        with patch.object(auth_service, 'verify_password', return_value=True):
            mock_database_manager.get_user.return_value = sample_user
            auth_service.db = mock_database_manager
            
            result = await auth_service.authenticate_user("test_user", "correct_password")
            
            assert result is None

    async def test_authenticate_user_database_error(self, auth_service, mock_database_manager):
        """Test authentication with database error."""
        mock_database_manager.get_user.side_effect = Exception("Database error")
        auth_service.db = mock_database_manager
        
        with pytest.raises(Exception, match="Database error"):
            await auth_service.authenticate_user("test_user", "password")

    def test_verify_password_correct(self, auth_service):
        """Test password verification with correct password."""
        password = "test_password_123"
        hashed = auth_service.get_password_hash(password)
        
        result = auth_service.verify_password(password, hashed)
        
        assert result is True

    def test_verify_password_incorrect(self, auth_service):
        """Test password verification with incorrect password."""
        password = "test_password_123"
        wrong_password = "wrong_password_456"
        hashed = auth_service.get_password_hash(password)
        
        result = auth_service.verify_password(wrong_password, hashed)
        
        assert result is False

    def test_verify_password_empty_password(self, auth_service):
        """Test password verification with empty password."""
        hashed = auth_service.get_password_hash("test_password")
        
        result = auth_service.verify_password("", hashed)
        
        assert result is False

    def test_verify_password_none_password(self, auth_service):
        """Test password verification with None password."""
        hashed = auth_service.get_password_hash("test_password")
        
        result = auth_service.verify_password(None, hashed)
        
        assert result is False

    def test_get_password_hash(self, auth_service):
        """Test password hashing."""
        password = "secure_password_123"
        
        hashed = auth_service.get_password_hash(password)
        
        assert hashed != password  # Should be hashed
        assert hashed.startswith("$2b$")  # bcrypt format
        assert len(hashed) > 50  # Should be reasonably long

    def test_get_password_hash_deterministic(self, auth_service):
        """Test that same password produces different hashes (salt)."""
        password = "test_password"
        
        hash1 = auth_service.get_password_hash(password)
        hash2 = auth_service.get_password_hash(password)
        
        # Should be different due to salt
        assert hash1 != hash2
        
        # But both should verify correctly
        assert auth_service.verify_password(password, hash1)
        assert auth_service.verify_password(password, hash2)

    def test_get_password_hash_empty_password(self, auth_service):
        """Test hashing empty password."""
        hashed = auth_service.get_password_hash("")
        
        assert isinstance(hashed, str)
        assert len(hashed) > 0
        assert auth_service.verify_password("", hashed)

    async def test_create_access_token(self, auth_service, sample_user):
        """Test JWT token creation."""
        with patch('src.services.auth_service.jwt.encode') as mock_encode:
            mock_encode.return_value = "fake_jwt_token"
            
            token_data = await auth_service.create_access_token(sample_user)
            
            assert "access_token" in token_data
            assert "expires_in" in token_data
            assert token_data["access_token"] == "fake_jwt_token"
            assert token_data["expires_in"] == 3600  # 1 hour default
            
            # Verify JWT encode was called with correct data
            mock_encode.assert_called_once()
            call_args = mock_encode.call_args
            payload = call_args[0][0]
            
            assert payload["sub"] == sample_user.username
            assert payload["user_id"] == sample_user.id
            assert payload["role"] == sample_user.role.value
            assert "exp" in payload

    async def test_create_access_token_custom_expiry(self, auth_service, sample_user):
        """Test JWT token creation with custom expiry."""
        custom_expiry = 7200  # 2 hours
        
        with patch('src.services.auth_service.jwt.encode') as mock_encode:
            mock_encode.return_value = "custom_jwt_token"
            
            token_data = await auth_service.create_access_token(sample_user, expires_delta=custom_expiry)
            
            assert token_data["expires_in"] == custom_expiry
            
            # Verify expiration time in JWT payload
            call_args = mock_encode.call_args
            payload = call_args[0][0]
            
            # Should have expiration time set
            assert "exp" in payload
            exp_timestamp = payload["exp"]
            
            # Verify the expiration is approximately correct (within 1 minute tolerance)
            expected_exp = datetime.utcnow() + timedelta(seconds=custom_expiry)
            actual_exp = datetime.fromtimestamp(exp_timestamp)
            
            time_diff = abs((expected_exp - actual_exp).total_seconds())
            assert time_diff < 60  # Within 1 minute

    async def test_create_access_token_jwt_error(self, auth_service, sample_user):
        """Test JWT token creation with encoding error."""
        with patch('src.services.auth_service.jwt.encode') as mock_encode:
            mock_encode.side_effect = Exception("JWT encoding failed")
            
            with pytest.raises(Exception, match="JWT encoding failed"):
                await auth_service.create_access_token(sample_user)

    async def test_decode_access_token_success(self, auth_service, sample_user):
        """Test JWT token decoding success."""
        with patch('src.services.auth_service.jwt.decode') as mock_decode:
            mock_payload = {
                "sub": sample_user.username,
                "user_id": sample_user.id,
                "role": sample_user.role.value,
                "exp": (datetime.utcnow() + timedelta(hours=1)).timestamp()
            }
            mock_decode.return_value = mock_payload
            
            payload = await auth_service.decode_access_token("valid_token")
            
            assert payload == mock_payload
            mock_decode.assert_called_once_with(
                "valid_token",
                auth_service.secret_key,
                algorithms=[auth_service.algorithm]
            )

    async def test_decode_access_token_invalid(self, auth_service):
        """Test JWT token decoding with invalid token."""
        with patch('src.services.auth_service.jwt.decode') as mock_decode:
            from jose import jwt
            mock_decode.side_effect = jwt.JWTError("Invalid token")
            
            payload = await auth_service.decode_access_token("invalid_token")
            
            assert payload is None

    async def test_decode_access_token_expired(self, auth_service):
        """Test JWT token decoding with expired token."""
        with patch('src.services.auth_service.jwt.decode') as mock_decode:
            from jose import jwt
            mock_decode.side_effect = jwt.ExpiredSignatureError("Token expired")
            
            payload = await auth_service.decode_access_token("expired_token")
            
            assert payload is None

    async def test_get_current_user_success(self, auth_service, sample_user, mock_database_manager):
        """Test getting current user from token."""
        token_payload = {
            "sub": sample_user.username,
            "user_id": sample_user.id,
            "role": sample_user.role.value
        }
        
        with patch.object(auth_service, 'decode_access_token', return_value=token_payload):
            mock_database_manager.get_user.return_value = sample_user
            auth_service.db = mock_database_manager
            
            user = await auth_service.get_current_user("valid_token")
            
            assert user == sample_user
            mock_database_manager.get_user.assert_called_once_with(user_id=sample_user.id)

    async def test_get_current_user_invalid_token(self, auth_service):
        """Test getting current user with invalid token."""
        with patch.object(auth_service, 'decode_access_token', return_value=None):
            user = await auth_service.get_current_user("invalid_token")
            
            assert user is None

    async def test_get_current_user_user_not_found(self, auth_service, mock_database_manager):
        """Test getting current user when user not found in database."""
        token_payload = {
            "sub": "deleted_user",
            "user_id": 999,
            "role": "user"
        }
        
        with patch.object(auth_service, 'decode_access_token', return_value=token_payload):
            mock_database_manager.get_user.return_value = None
            auth_service.db = mock_database_manager
            
            user = await auth_service.get_current_user("valid_token")
            
            assert user is None

    async def test_get_current_user_database_error(self, auth_service, mock_database_manager):
        """Test getting current user with database error."""
        token_payload = {
            "sub": "test_user",
            "user_id": 1,
            "role": "user"
        }
        
        with patch.object(auth_service, 'decode_access_token', return_value=token_payload):
            mock_database_manager.get_user.side_effect = Exception("Database error")
            auth_service.db = mock_database_manager
            
            with pytest.raises(Exception, match="Database error"):
                await auth_service.get_current_user("valid_token")

    async def test_create_user_success(self, auth_service, mock_database_manager):
        """Test creating new user."""
        user_data = {
            "username": "new_user",
            "email": "new@example.com",
            "full_name": "New User",
            "password": "secure_password",
            "role": "user"
        }
        
        new_user = User(
            id=2,
            username="new_user",
            email="new@example.com",
            full_name="New User",
            password_hash="hashed_password",
            role=UserRole.USER
        )
        
        mock_database_manager.create_user.return_value = new_user
        auth_service.db = mock_database_manager
        
        with patch.object(auth_service, 'get_password_hash', return_value="hashed_password"):
            result = await auth_service.create_user(user_data)
            
            assert result == new_user
            mock_database_manager.create_user.assert_called_once()
            
            # Verify password was hashed
            created_user_arg = mock_database_manager.create_user.call_args[0][0]
            assert created_user_arg.password_hash == "hashed_password"

    async def test_create_user_duplicate_username(self, auth_service, mock_database_manager):
        """Test creating user with duplicate username."""
        user_data = {
            "username": "duplicate_user",
            "password": "password",
            "role": "user"
        }
        
        mock_database_manager.create_user.side_effect = Exception("Username already exists")
        auth_service.db = mock_database_manager
        
        with pytest.raises(Exception, match="Username already exists"):
            await auth_service.create_user(user_data)

    async def test_update_user_success(self, auth_service, sample_user, mock_database_manager):
        """Test updating user."""
        updated_user = User(
            id=sample_user.id,
            username=sample_user.username,
            email="updated@example.com",
            full_name="Updated Name",
            password_hash=sample_user.password_hash,
            role=sample_user.role,
            is_active=sample_user.is_active
        )
        
        mock_database_manager.update_user.return_value = updated_user
        auth_service.db = mock_database_manager
        
        result = await auth_service.update_user(updated_user)
        
        assert result == updated_user
        mock_database_manager.update_user.assert_called_once_with(updated_user)

    def test_password_strength_validation(self, auth_service):
        """Test password strength validation."""
        # Strong password
        assert auth_service.validate_password_strength("StrongP@ssw0rd123") is True
        
        # Weak passwords
        assert auth_service.validate_password_strength("weak") is False
        assert auth_service.validate_password_strength("12345678") is False
        assert auth_service.validate_password_strength("password") is False
        assert auth_service.validate_password_strength("") is False

    def test_username_validation(self, auth_service):
        """Test username validation."""
        # Valid usernames
        assert auth_service.validate_username("valid_user") is True
        assert auth_service.validate_username("user123") is True
        assert auth_service.validate_username("user.name") is True
        
        # Invalid usernames
        assert auth_service.validate_username("") is False
        assert auth_service.validate_username("a") is False  # Too short
        assert auth_service.validate_username("a" * 51) is False  # Too long
        assert auth_service.validate_username("user name") is False  # Space
        assert auth_service.validate_username("user@name") is False  # Special char


@pytest.mark.unit
@pytest.mark.auth
class TestAuthServiceSecurity:
    """Test AuthService security features."""

    @pytest.fixture
    def auth_service(self, mock_database_manager):
        """Create AuthService with mock database."""
        return AuthService(db=mock_database_manager)

    def test_password_hashing_uses_bcrypt(self, auth_service):
        """Test that password hashing uses bcrypt."""
        password = "test_password"
        hashed = auth_service.get_password_hash(password)
        
        # bcrypt hashes start with $2b$
        assert hashed.startswith("$2b$")

    def test_password_hash_cost_factor(self, auth_service):
        """Test that password hashing uses appropriate cost factor."""
        password = "test_password"
        hashed = auth_service.get_password_hash(password)
        
        # Extract cost factor from hash (format: $2b$cost$...)
        parts = hashed.split('$')
        cost_factor = int(parts[2])
        
        # Should use at least cost factor 12 for security
        assert cost_factor >= 12

    def test_timing_attack_resistance(self, auth_service):
        """Test resistance to timing attacks in password verification."""
        import time
        
        # Create a real hash
        real_password = "correct_password"
        real_hash = auth_service.get_password_hash(real_password)
        
        # Time verification with correct password
        start_time = time.time()
        result1 = auth_service.verify_password(real_password, real_hash)
        time1 = time.time() - start_time
        
        # Time verification with incorrect password
        start_time = time.time()
        result2 = auth_service.verify_password("wrong_password", real_hash)
        time2 = time.time() - start_time
        
        assert result1 is True
        assert result2 is False
        
        # Time difference should be small (both operations are similar)
        time_diff = abs(time1 - time2)
        assert time_diff < 0.1  # Less than 100ms difference

    async def test_jwt_secret_key_security(self, auth_service):
        """Test JWT secret key security."""
        # Secret key should be sufficiently long and complex
        assert len(auth_service.secret_key) >= 32
        assert auth_service.secret_key != "secret"  # Not default value
        
        # Algorithm should be secure
        assert auth_service.algorithm == "HS256"

    async def test_token_expiration_enforced(self, auth_service, sample_user):
        """Test that token expiration is properly enforced."""
        # Create a token with short expiry
        short_expiry = 1  # 1 second
        
        with patch('src.services.auth_service.jwt.encode') as mock_encode, \
             patch('src.services.auth_service.jwt.decode') as mock_decode:
            
            mock_encode.return_value = "short_token"
            
            # Create token
            token_data = await auth_service.create_access_token(sample_user, expires_delta=short_expiry)
            
            # Verify encode was called with correct expiration
            call_args = mock_encode.call_args
            payload = call_args[0][0]
            
            exp_time = datetime.fromtimestamp(payload["exp"])
            expected_exp = datetime.utcnow() + timedelta(seconds=short_expiry)
            
            # Should be within 1 second of expected
            time_diff = abs((exp_time - expected_exp).total_seconds())
            assert time_diff < 1

    def test_password_validation_security_requirements(self, auth_service):
        """Test password validation enforces security requirements."""
        # Should require minimum length
        assert auth_service.validate_password_strength("short") is False
        
        # Should require complexity
        assert auth_service.validate_password_strength("alllowercase") is False
        assert auth_service.validate_password_strength("ALLUPPERCASE") is False
        assert auth_service.validate_password_strength("NoNumbers!") is False
        assert auth_service.validate_password_strength("NoSymbols123") is False
        
        # Should accept strong passwords
        assert auth_service.validate_password_strength("StrongP@ssw0rd123") is True

    async def test_inactive_user_rejection(self, auth_service, sample_user, mock_database_manager):
        """Test that inactive users are rejected during authentication."""
        sample_user.is_active = False
        mock_database_manager.get_user.return_value = sample_user
        
        with patch.object(auth_service, 'verify_password', return_value=True):
            result = await auth_service.authenticate_user("test_user", "correct_password")
            
            assert result is None  # Should reject inactive user


@pytest.mark.unit
@pytest.mark.auth  
class TestAuthServicePerformance:
    """Test AuthService performance characteristics."""

    @pytest.fixture
    def auth_service(self, mock_database_manager):
        """Create AuthService with mock database."""
        return AuthService(db=mock_database_manager)

    def test_password_hashing_performance(self, auth_service, performance_monitor):
        """Test password hashing performance."""
        performance_monitor.start()
        
        password = "test_password_for_performance"
        hashed = auth_service.get_password_hash(password)
        
        performance_monitor.stop()
        
        assert hashed is not None
        # Password hashing should complete within reasonable time
        assert performance_monitor.duration < 1.0  # 1 second max

    def test_password_verification_performance(self, auth_service, performance_monitor):
        """Test password verification performance."""
        password = "test_password_for_verification"
        hashed = auth_service.get_password_hash(password)
        
        performance_monitor.start()
        
        result = auth_service.verify_password(password, hashed)
        
        performance_monitor.stop()
        
        assert result is True
        # Verification should be fast
        assert performance_monitor.duration < 0.5  # 500ms max

    @pytest.mark.slow
    def test_concurrent_password_operations(self, auth_service):
        """Test concurrent password operations performance."""
        import asyncio
        import concurrent.futures
        
        def hash_password(password):
            return auth_service.get_password_hash(password)
        
        def verify_password(password, hashed):
            return auth_service.verify_password(password, hashed)
        
        passwords = [f"password_{i}" for i in range(10)]
        
        # Test concurrent hashing
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            hash_futures = [executor.submit(hash_password, pwd) for pwd in passwords]
            hashes = [future.result() for future in concurrent.futures.as_completed(hash_futures)]
        
        assert len(hashes) == 10
        assert all(h is not None for h in hashes)
        
        # Test concurrent verification
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            verify_futures = [
                executor.submit(verify_password, passwords[i], hashes[i]) 
                for i in range(10)
            ]
            results = [future.result() for future in concurrent.futures.as_completed(verify_futures)]
        
        assert len(results) == 10
        assert all(r is True for r in results)

    async def test_token_creation_performance(self, auth_service, sample_user, performance_monitor):
        """Test JWT token creation performance."""
        performance_monitor.start()
        
        for _ in range(100):
            token_data = await auth_service.create_access_token(sample_user)
            assert token_data["access_token"] is not None
        
        performance_monitor.stop()
        
        # Should create 100 tokens quickly
        assert performance_monitor.duration < 1.0  # 1 second for 100 tokens
        avg_time_per_token = performance_monitor.duration / 100
        assert avg_time_per_token < 0.01  # Less than 10ms per token