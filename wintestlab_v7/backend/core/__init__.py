"""
Core module for WinTestLab v7 Backend.
Contains configuration, database, and dependency injection utilities.
"""

from .config import settings
from .database import get_db_session, db_manager, Base
from .dependencies import (
    get_redis_client,
    verify_token,
    get_current_user,
    require_authentication,
    get_pagination_params,
    rate_limit_strict,
    rate_limit_moderate,
    rate_limit_loose
)

__all__ = [
    "settings",
    "get_db_session",
    "db_manager",
    "Base",
    "get_redis_client",
    "verify_token",
    "get_current_user",
    "require_authentication",
    "get_pagination_params",
    "rate_limit_strict",
    "rate_limit_moderate",
    "rate_limit_loose",
]