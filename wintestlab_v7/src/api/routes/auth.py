"""
WinTestLab v7.0 - Authentication Routes
Simple authentication for desktop application
"""

import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from ..models.requests import LoginRequest
from ..models.responses import StandardResponse, LoginResponse, AuthStatusResponse
from ..dependencies import get_auth_service, get_optional_current_user, security
from ...services.auth_service import AuthService
from ...database.models import User

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/login",
    response_model=StandardResponse,
    summary="User Login",
    description="Authenticate user and return session token",
)
async def login(
    login_data: LoginRequest, auth_service: AuthService = Depends(get_auth_service)
):
    """
    Authenticate user with username/password for desktop application.
    Returns a JWT token for subsequent API calls.
    """
    try:
        # Authenticate user
        user = await auth_service.authenticate_user(
            login_data.username, login_data.password
        )
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        # Create access token
        token_data = await auth_service.create_access_token(user)

        # Update last login
        user.last_login = datetime.now()
        await auth_service.db.update_user(user)

        # Prepare response
        login_response = LoginResponse(
            token=token_data["access_token"],
            user={
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
                "role": user.role.value,
            },
            expires_in=token_data["expires_in"],
        )

        logger.info(f"User {user.username} logged in successfully")

        return StandardResponse(success=True, data=login_response.dict())

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication service error",
        )


@router.post(
    "/logout", status_code=204, summary="User Logout", description="End current session"
)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service),
):
    """
    Logout user and invalidate session token.
    For desktop application, this mainly logs the event.
    """
    try:
        if credentials:
            # In a full implementation, you'd invalidate the token
            # For desktop app, we just log the logout
            logger.info("User logged out")

        # Return 204 No Content
        return None

    except Exception as e:
        logger.error(f"Logout error: {e}")
        # Even if logout fails, return success for UX
        return None


@router.get(
    "/status",
    response_model=StandardResponse,
    summary="Authentication Status",
    description="Check current authentication status",
)
async def get_auth_status(
    current_user: User = Depends(get_optional_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """
    Get current authentication status.
    Returns user information if authenticated.
    """
    try:
        if current_user:
            auth_status = AuthStatusResponse(
                authenticated=True,
                user={
                    "id": current_user.id,
                    "username": current_user.username,
                    "full_name": current_user.full_name,
                    "role": current_user.role.value,
                },
                session_expires=None,  # Would be calculated from JWT in full implementation
            )
        else:
            auth_status = AuthStatusResponse(
                authenticated=False, user=None, session_expires=None
            )

        return StandardResponse(success=True, data=auth_status.dict())

    except Exception as e:
        logger.error(f"Auth status check error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to check authentication status",
        )


@router.post(
    "/refresh",
    response_model=StandardResponse,
    summary="Refresh Token",
    description="Refresh authentication token",
)
async def refresh_token(
    current_user: User = Depends(get_optional_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """
    Refresh authentication token for extended session.
    """
    try:
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )

        # Create new access token
        token_data = await auth_service.create_access_token(current_user)

        login_response = LoginResponse(
            token=token_data["access_token"],
            user={
                "id": current_user.id,
                "username": current_user.username,
                "full_name": current_user.full_name,
                "role": current_user.role.value,
            },
            expires_in=token_data["expires_in"],
        )

        logger.info(f"Token refreshed for user {current_user.username}")

        return StandardResponse(success=True, data=login_response.dict())

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed",
        )


@router.get(
    "/me",
    response_model=StandardResponse,
    summary="Get Current User",
    description="Get current user profile information",
)
async def get_current_user_profile(
    current_user: User = Depends(get_optional_current_user),
):
    """
    Get current user profile information.
    Requires authentication.
    """
    try:
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )

        user_profile = {
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "role": current_user.role.value,
            "last_login": (
                current_user.last_login.isoformat() if current_user.last_login else None
            ),
            "preferences": current_user.preferences,
            "created_at": (
                current_user.created_at.isoformat() if current_user.created_at else None
            ),
            "is_active": current_user.is_active,
        }

        return StandardResponse(success=True, data=user_profile)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get user profile error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve user profile",
        )
