"""
Security and authentication models for WinTestLab v7.
Enhanced security features for Windows desktop application.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text, JSON,
    ForeignKey, Enum, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from core.database import Base


class AuthAttemptType(enum.Enum):
    """Types of authentication attempts."""
    LOGIN = "login"
    API_KEY = "api_key"
    OAUTH = "oauth"
    TWO_FACTOR = "two_factor"


class EventCategory(enum.Enum):
    """Security event categories."""
    AUTH = "auth"
    ACCESS = "access"
    DATA = "data"
    SYSTEM = "system"


class RiskLevel(enum.Enum):
    """Risk severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ListType(enum.Enum):
    """IP access control list types."""
    WHITELIST = "whitelist"
    BLACKLIST = "blacklist"


class TokenType(enum.Enum):
    """Security token types."""
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFY = "email_verify"
    API_ACTIVATION = "api_activation"
    TWO_FACTOR = "two_factor"


class TwoFactorMethod(enum.Enum):
    """Two-factor authentication methods."""
    TOTP = "totp"
    SMS = "sms"
    EMAIL = "email"
    APP = "app"


class UserSession(Base):
    """User session tracking with enhanced security."""
    
    __tablename__ = "user_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(255), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    device_info = Column(JSON, nullable=True)
    location_info = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    last_activity = Column(DateTime(timezone=True), nullable=False, default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    logout_reason = Column(String(100), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    
    __table_args__ = (
        Index('idx_sessions_active', 'is_active', 'expires_at'),
    )


class AuthAttempt(Base):
    """Track authentication attempts for security monitoring."""
    
    __tablename__ = "auth_attempts"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), nullable=True, index=True)
    ip_address = Column(String(45), nullable=True, index=True)
    user_agent = Column(Text, nullable=True)
    attempt_type = Column(Enum(AuthAttemptType), nullable=False)
    success = Column(Boolean, nullable=False)
    failure_reason = Column(String(255), nullable=True)
    risk_score = Column(Float, nullable=True)
    blocked = Column(Boolean, default=False, nullable=False)
    attempted_at = Column(DateTime(timezone=True), nullable=False, default=func.now(), index=True)
    
    __table_args__ = (
        Index('idx_auth_attempts_time', 'attempted_at'),
        Index('idx_auth_attempts_ip_time', 'ip_address', 'attempted_at'),
    )


class APIKey(Base):
    """API key management for programmatic access."""
    
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    key_id = Column(String(100), unique=True, nullable=False, index=True)
    key_hash = Column(String(255), nullable=False)  # Hashed API key
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    permissions = Column(JSON, nullable=True)
    rate_limit = Column(Integer, default=1000, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    last_used_ip = Column(String(45), nullable=True)
    usage_count = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    revoked_reason = Column(String(255), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="api_keys")
    
    __table_args__ = (
        Index('idx_api_keys_active', 'is_active', 'expires_at'),
    )


class Role(Base):
    """Role-based access control roles."""
    
    __tablename__ = "roles"
    
    id = Column(Integer, primary_key=True, index=True)
    role_name = Column(String(50), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    permissions_json = Column(JSON, nullable=True)  # Quick permission check
    priority = Column(Integer, default=0, nullable=False)
    is_system_role = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=func.now(), onupdate=func.now())
    
    # Relationships
    user_roles = relationship("UserRole", back_populates="role")
    role_permissions = relationship("RolePermission", back_populates="role")


class UserRole(Base):
    """Mapping between users and roles."""
    
    __tablename__ = "user_roles"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    granted_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    granted_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="user_roles")
    role = relationship("Role", back_populates="user_roles")
    granter = relationship("User", foreign_keys=[granted_by])
    
    __table_args__ = (
        UniqueConstraint('user_id', 'role_id', name='uq_user_role'),
    )


class Permission(Base):
    """Permission definitions for fine-grained access control."""
    
    __tablename__ = "permissions"
    
    id = Column(Integer, primary_key=True, index=True)
    permission_name = Column(String(100), unique=True, nullable=False)
    resource = Column(String(100), nullable=False)
    action = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    is_system = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    
    # Relationships
    role_permissions = relationship("RolePermission", back_populates="permission")


class RolePermission(Base):
    """Mapping between roles and permissions."""
    
    __tablename__ = "role_permissions"
    
    id = Column(Integer, primary_key=True, index=True)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    permission_id = Column(Integer, ForeignKey("permissions.id"), nullable=False)
    granted_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    
    # Relationships
    role = relationship("Role", back_populates="role_permissions")
    permission = relationship("Permission", back_populates="role_permissions")
    
    __table_args__ = (
        UniqueConstraint('role_id', 'permission_id', name='uq_role_permission'),
    )


class SecurityAuditLog(Base):
    """Comprehensive security audit logging."""
    
    __tablename__ = "security_audit_log"
    
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    event_category = Column(Enum(EventCategory), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    username = Column(String(100), nullable=True)
    ip_address = Column(String(45), nullable=True)
    resource = Column(String(255), nullable=True)
    action = Column(String(100), nullable=True)
    result = Column(String(50), nullable=True)
    risk_level = Column(Enum(RiskLevel), nullable=True)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    __table_args__ = (
        Index('idx_audit_log_type_category', 'event_type', 'event_category'),
        Index('idx_audit_log_user_time', 'user_id', 'timestamp'),
    )


class TwoFactorAuth(Base):
    """Two-factor authentication settings."""
    
    __tablename__ = "two_factor_auth"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    secret_key = Column(String(255), nullable=False)  # Encrypted
    backup_codes = Column(JSON, nullable=True)  # Encrypted backup codes
    enabled = Column(Boolean, default=False, nullable=False)
    verified = Column(Boolean, default=False, nullable=False)
    method = Column(Enum(TwoFactorMethod), default=TwoFactorMethod.TOTP, nullable=False)
    phone_number = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    last_used = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="two_factor_auth")


class PasswordHistory(Base):
    """Track password history to prevent reuse."""
    
    __tablename__ = "password_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    changed_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    changed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    change_reason = Column(String(100), nullable=True)
    
    # Relationships
    user = relationship("User", foreign_keys=[user_id], back_populates="password_history")
    changer = relationship("User", foreign_keys=[changed_by])


class SecurityPolicy(Base):
    """Configurable security policies."""
    
    __tablename__ = "security_policies"
    
    id = Column(Integer, primary_key=True, index=True)
    policy_name = Column(String(100), unique=True, nullable=False)
    policy_type = Column(String(50), nullable=False)  # password, session, access, audit
    policy_value = Column(JSON, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=func.now(), onupdate=func.now())


class IPAccessControl(Base):
    """IP-based access control (whitelist/blacklist)."""
    
    __tablename__ = "ip_access_control"
    
    id = Column(Integer, primary_key=True, index=True)
    ip_address = Column(String(45), nullable=False, index=True)
    ip_range_start = Column(String(45), nullable=True)
    ip_range_end = Column(String(45), nullable=True)
    list_type = Column(Enum(ListType), nullable=False)
    reason = Column(String(255), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    
    # Relationships
    creator = relationship("User")


class OAuthProvider(Base):
    """OAuth2 provider configuration."""
    
    __tablename__ = "oauth_providers"
    
    id = Column(Integer, primary_key=True, index=True)
    provider_name = Column(String(50), unique=True, nullable=False)
    client_id = Column(String(255), nullable=False)
    client_secret = Column(String(255), nullable=True)  # Encrypted
    authorization_url = Column(String(500), nullable=True)
    token_url = Column(String(500), nullable=True)
    user_info_url = Column(String(500), nullable=True)
    scopes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    
    # Relationships
    connections = relationship("OAuthConnection", back_populates="provider")


class OAuthConnection(Base):
    """OAuth2 user connections."""
    
    __tablename__ = "oauth_connections"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    provider_id = Column(Integer, ForeignKey("oauth_providers.id"), nullable=False)
    provider_user_id = Column(String(255), nullable=False)
    access_token = Column(Text, nullable=True)  # Encrypted
    refresh_token = Column(Text, nullable=True)  # Encrypted
    token_expires_at = Column(DateTime(timezone=True), nullable=True)
    profile_data = Column(JSON, nullable=True)
    connected_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    last_used = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="oauth_connections")
    provider = relationship("OAuthProvider", back_populates="connections")
    
    __table_args__ = (
        UniqueConstraint('provider_id', 'provider_user_id', name='uq_provider_user'),
    )


class SecurityToken(Base):
    """Security tokens for various authentication flows."""
    
    __tablename__ = "security_tokens"
    
    id = Column(Integer, primary_key=True, index=True)
    token_hash = Column(String(255), unique=True, nullable=False)
    token_type = Column(Enum(TokenType), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    used = Column(Boolean, default=False, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    used_at = Column(DateTime(timezone=True), nullable=True)
    ip_address = Column(String(45), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="security_tokens")
    
    __table_args__ = (
        Index('idx_security_tokens_type', 'user_id', 'token_type'),
    )