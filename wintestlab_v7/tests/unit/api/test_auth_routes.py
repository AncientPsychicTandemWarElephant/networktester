"""
Unit tests for Authentication Routes - Testing auth endpoints
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException, status
from httpx import AsyncClient

from src.api.routes.auth import router
from src.database.models import User, UserRole
from src.services.auth_service import AuthService


@pytest.mark.unit
@pytest.mark.api
@pytest.mark.auth
class TestAuthRoutes:
    """Test authentication route endpoints."""

    async def test_login_success(self, async_client: AsyncClient, populated_database):
        """Test successful user login."""
        login_data = {
            "username": "admin_test",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth, \
             patch('src.services.auth_service.AuthService.create_access_token') as mock_token, \
             patch('src.services.auth_service.AuthService.update_user') as mock_update:
            
            # Mock successful authentication
            test_user = User(
                id=1,
                username="admin_test",
                email="admin@test.com",
                full_name="Test Admin",
                role=UserRole.ADMIN
            )
            mock_auth.return_value = test_user
            
            # Mock token creation
            mock_token.return_value = {
                "access_token": "fake_jwt_token",
                "expires_in": 3600
            }
            
            mock_update.return_value = test_user
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 200
            data = response.json()
            
            assert data["success"] is True
            assert "data" in data
            assert data["data"]["token"] == "fake_jwt_token"
            assert data["data"]["user"]["username"] == "admin_test"
            assert data["data"]["user"]["role"] == "admin"
            assert data["data"]["expires_in"] == 3600
            
            # Verify service methods were called
            mock_auth.assert_called_once_with("admin_test", "test_password")
            mock_token.assert_called_once_with(test_user)

    async def test_login_invalid_credentials(self, async_client: AsyncClient):
        """Test login with invalid credentials."""
        login_data = {
            "username": "invalid_user",
            "password": "wrong_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            # Mock failed authentication
            mock_auth.return_value = None
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 401
            detail = response.json()["detail"]
            assert detail == "Invalid credentials"

    async def test_login_missing_username(self, async_client: AsyncClient):
        """Test login with missing username."""
        login_data = {
            "password": "test_password"
        }
        
        response = await async_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 422  # Validation error

    async def test_login_missing_password(self, async_client: AsyncClient):
        """Test login with missing password."""
        login_data = {
            "username": "test_user"
        }
        
        response = await async_client.post("/api/v1/auth/login", json=login_data)
        
        assert response.status_code == 422  # Validation error

    async def test_login_empty_credentials(self, async_client: AsyncClient):
        """Test login with empty credentials."""
        login_data = {
            "username": "",
            "password": ""
        }
        
        response = await async_client.post("/api/v1/auth/login", json=login_data)
        
        # Should still attempt authentication, but fail
        assert response.status_code in [401, 422]

    async def test_login_service_error(self, async_client: AsyncClient):
        """Test login with service error."""
        login_data = {
            "username": "test_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            # Mock service error
            mock_auth.side_effect = Exception("Database connection error")
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 500
            detail = response.json()["detail"]
            assert detail == "Authentication service error"

    async def test_login_token_creation_error(self, async_client: AsyncClient):
        """Test login with token creation error."""
        login_data = {
            "username": "test_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth, \
             patch('src.services.auth_service.AuthService.create_access_token') as mock_token:
            
            test_user = User(
                id=1,
                username="test_user",
                role=UserRole.USER
            )
            mock_auth.return_value = test_user
            
            # Mock token creation error
            mock_token.side_effect = Exception("JWT signing error")
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 500

    async def test_login_updates_last_login(self, async_client: AsyncClient):
        """Test that login updates user's last_login timestamp."""
        login_data = {
            "username": "test_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth, \
             patch('src.services.auth_service.AuthService.create_access_token') as mock_token, \
             patch('src.database.database_manager.DatabaseManager.update_user') as mock_update:
            
            test_user = User(
                id=1,
                username="test_user",
                role=UserRole.USER,
                last_login=None
            )
            mock_auth.return_value = test_user
            mock_token.return_value = {
                "access_token": "fake_token",
                "expires_in": 3600
            }
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 200
            
            # Verify that update was called and last_login was set
            mock_update.assert_called_once()
            updated_user = mock_update.call_args[0][0]
            assert updated_user.last_login is not None
            assert isinstance(updated_user.last_login, datetime)

    async def test_logout_success(self, async_client: AsyncClient):
        """Test successful logout."""
        # Set authorization header
        async_client.headers.update({"Authorization": "Bearer fake_token"})
        
        response = await async_client.post("/api/v1/auth/logout")
        
        assert response.status_code == 204
        assert response.content == b''

    async def test_logout_without_token(self, async_client: AsyncClient):
        """Test logout without authorization token."""
        response = await async_client.post("/api/v1/auth/logout")
        
        # Should still succeed - logout doesn't require authentication
        # in this simple implementation
        assert response.status_code in [204, 401]

    async def test_logout_with_invalid_token(self, async_client: AsyncClient):
        """Test logout with invalid authorization token."""
        async_client.headers.update({"Authorization": "Bearer invalid_token"})
        
        response = await async_client.post("/api/v1/auth/logout")
        
        # Should handle gracefully
        assert response.status_code in [204, 401]

    async def test_logout_service_error(self, async_client: AsyncClient):
        """Test logout with service error."""
        async_client.headers.update({"Authorization": "Bearer valid_token"})
        
        with patch('src.api.routes.auth.logger.info') as mock_logger:
            mock_logger.side_effect = Exception("Logging error")
            
            response = await async_client.post("/api/v1/auth/logout")
            
            # Should handle errors gracefully
            assert response.status_code == 204


@pytest.mark.unit
@pytest.mark.api
@pytest.mark.auth
class TestAuthRoutesValidation:
    """Test authentication route input validation."""

    async def test_login_request_validation_types(self, async_client: AsyncClient):
        """Test login request validation with wrong types."""
        # Username as number
        response = await async_client.post("/api/v1/auth/login", json={
            "username": 12345,
            "password": "test_password"
        })
        assert response.status_code == 422
        
        # Password as number  
        response = await async_client.post("/api/v1/auth/login", json={
            "username": "test_user",
            "password": 12345
        })
        assert response.status_code == 422

    async def test_login_request_validation_null_values(self, async_client: AsyncClient):
        """Test login request validation with null values."""
        response = await async_client.post("/api/v1/auth/login", json={
            "username": None,
            "password": "test_password"
        })
        assert response.status_code == 422
        
        response = await async_client.post("/api/v1/auth/login", json={
            "username": "test_user",
            "password": None
        })
        assert response.status_code == 422

    async def test_login_request_extra_fields_ignored(self, async_client: AsyncClient):
        """Test that extra fields in login request are ignored."""
        login_data = {
            "username": "test_user",
            "password": "test_password",
            "extra_field": "should_be_ignored",
            "remember_me": True
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            mock_auth.return_value = None  # Will cause 401
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            # Should still process request normally
            assert response.status_code == 401
            mock_auth.assert_called_once_with("test_user", "test_password")

    async def test_login_request_very_long_credentials(self, async_client: AsyncClient):
        """Test login with very long credentials."""
        long_string = "a" * 10000
        
        login_data = {
            "username": long_string,
            "password": long_string
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            mock_auth.return_value = None
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            # Should handle long inputs gracefully
            assert response.status_code == 401  # Authentication will fail

    async def test_login_request_special_characters(self, async_client: AsyncClient):
        """Test login with special characters in credentials."""
        special_chars_data = {
            "username": "user@domain.com",
            "password": "p@ssw0rd!#$%"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            mock_auth.return_value = None
            
            response = await async_client.post("/api/v1/auth/login", json=special_chars_data)
            
            assert response.status_code == 401
            mock_auth.assert_called_once_with("user@domain.com", "p@ssw0rd!#$%")

    async def test_login_request_unicode_characters(self, async_client: AsyncClient):
        """Test login with unicode characters."""
        unicode_data = {
            "username": "用户名",
            "password": "密码123"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            mock_auth.return_value = None
            
            response = await async_client.post("/api/v1/auth/login", json=unicode_data)
            
            assert response.status_code == 401
            mock_auth.assert_called_once_with("用户名", "密码123")


@pytest.mark.unit
@pytest.mark.api
@pytest.mark.auth
class TestAuthRoutesErrorHandling:
    """Test authentication route error handling."""

    async def test_login_database_connection_error(self, async_client: AsyncClient):
        """Test login when database connection fails."""
        login_data = {
            "username": "test_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            mock_auth.side_effect = ConnectionError("Database unavailable")
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 500
            detail = response.json()["detail"]
            assert detail == "Authentication service error"

    async def test_login_timeout_error(self, async_client: AsyncClient):
        """Test login when authentication times out."""
        login_data = {
            "username": "test_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            mock_auth.side_effect = TimeoutError("Authentication timeout")
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 500

    async def test_login_http_exception_passthrough(self, async_client: AsyncClient):
        """Test that HTTPExceptions are passed through correctly."""
        login_data = {
            "username": "test_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth:
            # Raise HTTPException directly
            mock_auth.side_effect = HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account locked"
            )
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 403
            detail = response.json()["detail"]
            assert detail == "Account locked"

    async def test_login_malformed_json(self, async_client: AsyncClient):
        """Test login with malformed JSON."""
        # Send malformed JSON
        response = await async_client.post(
            "/api/v1/auth/login",
            content='{"username": "test", "password":}',  # Invalid JSON
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422

    async def test_login_wrong_content_type(self, async_client: AsyncClient):
        """Test login with wrong content type."""
        response = await async_client.post(
            "/api/v1/auth/login",
            data="username=test&password=test",  # Form data instead of JSON
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        assert response.status_code == 422

    async def test_logout_internal_error(self, async_client: AsyncClient):
        """Test logout with internal error."""
        async_client.headers.update({"Authorization": "Bearer valid_token"})
        
        with patch('src.api.routes.auth.logger.error') as mock_logger:
            mock_logger.side_effect = Exception("Logger error")
            
            # Even with internal error, logout should succeed
            response = await async_client.post("/api/v1/auth/logout")
            
            # Should handle gracefully
            assert response.status_code == 204


@pytest.mark.unit
@pytest.mark.api
@pytest.mark.auth
class TestAuthRoutesIntegration:
    """Integration tests for authentication routes."""

    async def test_full_login_logout_flow(self, async_client: AsyncClient):
        """Test complete login/logout flow."""
        login_data = {
            "username": "test_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth, \
             patch('src.services.auth_service.AuthService.create_access_token') as mock_token, \
             patch('src.services.auth_service.AuthService.update_user') as mock_update:
            
            test_user = User(
                id=1,
                username="test_user",
                full_name="Test User",
                role=UserRole.USER
            )
            mock_auth.return_value = test_user
            mock_token.return_value = {
                "access_token": "test_jwt_token",
                "expires_in": 3600
            }
            mock_update.return_value = test_user
            
            # Step 1: Login
            login_response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert login_response.status_code == 200
            login_data_response = login_response.json()
            
            assert login_data_response["success"] is True
            token = login_data_response["data"]["token"]
            assert token == "test_jwt_token"
            
            # Step 2: Use token for logout
            async_client.headers.update({"Authorization": f"Bearer {token}"})
            
            logout_response = await async_client.post("/api/v1/auth/logout")
            assert logout_response.status_code == 204

    async def test_login_response_format(self, async_client: AsyncClient):
        """Test that login response follows expected format."""
        login_data = {
            "username": "format_test_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth, \
             patch('src.services.auth_service.AuthService.create_access_token') as mock_token, \
             patch('src.services.auth_service.AuthService.update_user') as mock_update:
            
            test_user = User(
                id=42,
                username="format_test_user",
                full_name="Format Test User",
                email="format@test.com",
                role=UserRole.ADMIN
            )
            mock_auth.return_value = test_user
            mock_token.return_value = {
                "access_token": "formatted_token",
                "expires_in": 7200
            }
            mock_update.return_value = test_user
            
            response = await async_client.post("/api/v1/auth/login", json=login_data)
            
            assert response.status_code == 200
            data = response.json()
            
            # Verify response structure
            assert "success" in data
            assert data["success"] is True
            assert "data" in data
            
            response_data = data["data"]
            assert "token" in response_data
            assert "user" in response_data
            assert "expires_in" in response_data
            
            # Verify user data structure
            user_data = response_data["user"]
            assert user_data["id"] == 42
            assert user_data["username"] == "format_test_user"
            assert user_data["full_name"] == "Format Test User"
            assert user_data["role"] == "admin"
            # Email should not be included in response for security
            assert "email" not in user_data
            assert "password_hash" not in user_data
            
            # Verify token data
            assert response_data["token"] == "formatted_token"
            assert response_data["expires_in"] == 7200

    async def test_concurrent_login_attempts(self, async_client: AsyncClient):
        """Test handling of concurrent login attempts."""
        import asyncio
        
        login_data = {
            "username": "concurrent_user",
            "password": "test_password"
        }
        
        with patch('src.services.auth_service.AuthService.authenticate_user') as mock_auth, \
             patch('src.services.auth_service.AuthService.create_access_token') as mock_token, \
             patch('src.services.auth_service.AuthService.update_user') as mock_update:
            
            test_user = User(
                id=1,
                username="concurrent_user",
                role=UserRole.USER
            )
            mock_auth.return_value = test_user
            mock_token.return_value = {
                "access_token": "concurrent_token",
                "expires_in": 3600
            }
            mock_update.return_value = test_user
            
            # Make multiple concurrent login requests
            tasks = [
                async_client.post("/api/v1/auth/login", json=login_data)
                for _ in range(5)
            ]
            
            responses = await asyncio.gather(*tasks)
            
            # All should succeed
            for response in responses:
                assert response.status_code == 200
                data = response.json()
                assert data["success"] is True