"""
Enhanced authentication service for WinTestLab v7.
Provides secure authentication for Windows desktop application.
"""

import os
import secrets
import hashlib
import pyotp
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func

from models.security_models import (
    UserSession, AuthAttempt, APIKey, Role, UserRole,
    Permission, RolePermission, SecurityAuditLog, TwoFactorAuth,
    PasswordHistory, SecurityPolicy, SecurityToken,
    AuthAttemptType, EventCategory, RiskLevel, TokenType
)
from core.config import settings


class AuthenticationService:
    """Enhanced authentication service with security features."""
    
    def __init__(self):
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.secret_key = settings.SECRET_KEY
        self.algorithm = "HS256"
        self.access_token_expire = timedelta(hours=8)
        self.refresh_token_expire = timedelta(days=7)
        self.max_login_attempts = 5
        self.lockout_duration = timedelta(minutes=30)
    
    # ==================== Password Management ====================
    
    def hash_password(self, password: str) -> str:
        """Hash a password using bcrypt."""
        return self.pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    async def validate_password_policy(
        self,
        password: str,
        session: AsyncSession
    ) -> Tuple[bool, List[str]]:
        """Validate password against security policy."""
        errors = []
        
        # Get password policy
        policy_result = await session.execute(
            select(SecurityPolicy).where(
                and_(
                    SecurityPolicy.policy_name == "password_policy",
                    SecurityPolicy.is_active == True
                )
            )
        )
        policy = policy_result.scalar_one_or_none()
        
        if not policy:
            # Default policy if none exists
            policy_value = {
                "min_length": 12,
                "require_uppercase": True,
                "require_lowercase": True,
                "require_numbers": True,
                "require_special": True
            }
        else:
            policy_value = policy.policy_value
        
        # Validate length
        if len(password) < policy_value.get("min_length", 12):
            errors.append(f"Password must be at least {policy_value.get('min_length', 12)} characters")
        
        # Validate character requirements
        if policy_value.get("require_uppercase") and not any(c.isupper() for c in password):
            errors.append("Password must contain uppercase letters")
        
        if policy_value.get("require_lowercase") and not any(c.islower() for c in password):
            errors.append("Password must contain lowercase letters")
        
        if policy_value.get("require_numbers") and not any(c.isdigit() for c in password):
            errors.append("Password must contain numbers")
        
        if policy_value.get("require_special") and not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            errors.append("Password must contain special characters")
        
        return len(errors) == 0, errors
    
    async def check_password_history(
        self,
        user_id: int,
        password: str,
        session: AsyncSession
    ) -> bool:
        """Check if password was recently used."""
        # Get password policy for history count
        policy_result = await session.execute(
            select(SecurityPolicy).where(
                and_(
                    SecurityPolicy.policy_name == "password_policy",
                    SecurityPolicy.is_active == True
                )
            )
        )
        policy = policy_result.scalar_one_or_none()
        history_count = 5  # Default
        
        if policy and policy.policy_value:
            history_count = policy.policy_value.get("history_count", 5)
        
        # Get recent password hashes
        history_result = await session.execute(
            select(PasswordHistory)
            .where(PasswordHistory.user_id == user_id)
            .order_by(PasswordHistory.changed_at.desc())
            .limit(history_count)
        )
        history_entries = history_result.scalars().all()
        
        # Check against history
        for entry in history_entries:
            if self.verify_password(password, entry.password_hash):
                return False  # Password was recently used
        
        return True  # Password is new
    
    # ==================== Token Management ====================
    
    def create_access_token(
        self,
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create a JWT access token."""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + self.access_token_expire
        
        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        })
        
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
    
    def create_refresh_token(
        self,
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create a JWT refresh token."""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + self.refresh_token_expire
        
        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh"
        })
        
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
    
    def decode_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Decode and validate a JWT token."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.JWTError:
            return None
    
    # ==================== Session Management ====================
    
    async def create_session(
        self,
        user_id: int,
        ip_address: str,
        user_agent: str,
        session: AsyncSession,
        device_info: Optional[Dict] = None
    ) -> str:
        """Create a new user session."""
        # Generate session ID
        session_id = secrets.token_urlsafe(32)
        
        # Get session policy
        policy_result = await session.execute(
            select(SecurityPolicy).where(
                and_(
                    SecurityPolicy.policy_name == "session_policy",
                    SecurityPolicy.is_active == True
                )
            )
        )
        policy = policy_result.scalar_one_or_none()
        
        max_duration = 8  # Default hours
        if policy and policy.policy_value:
            max_duration = policy.policy_value.get("max_duration_hours", 8)
        
        # Create session
        user_session = UserSession(
            session_id=session_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            device_info=device_info,
            expires_at=datetime.utcnow() + timedelta(hours=max_duration)
        )
        
        session.add(user_session)
        await session.commit()
        
        return session_id
    
    async def validate_session(
        self,
        session_id: str,
        session: AsyncSession
    ) -> Optional[UserSession]:
        """Validate an existing session."""
        result = await session.execute(
            select(UserSession).where(
                and_(
                    UserSession.session_id == session_id,
                    UserSession.is_active == True,
                    UserSession.expires_at > datetime.utcnow()
                )
            )
        )
        user_session = result.scalar_one_or_none()
        
        if user_session:
            # Update last activity
            user_session.last_activity = datetime.utcnow()
            await session.commit()
        
        return user_session
    
    async def invalidate_session(
        self,
        session_id: str,
        reason: str,
        session: AsyncSession
    ) -> bool:
        """Invalidate a user session."""
        result = await session.execute(
            select(UserSession).where(UserSession.session_id == session_id)
        )
        user_session = result.scalar_one_or_none()
        
        if user_session:
            user_session.is_active = False
            user_session.logout_reason = reason
            await session.commit()
            return True
        
        return False
    
    # ==================== Authentication Attempts ====================
    
    async def record_auth_attempt(
        self,
        username: str,
        ip_address: str,
        success: bool,
        session: AsyncSession,
        attempt_type: AuthAttemptType = AuthAttemptType.LOGIN,
        failure_reason: Optional[str] = None
    ) -> None:
        """Record an authentication attempt."""
        # Calculate risk score
        risk_score = await self.calculate_risk_score(username, ip_address, session)
        
        # Record attempt
        auth_attempt = AuthAttempt(
            username=username,
            ip_address=ip_address,
            attempt_type=attempt_type,
            success=success,
            failure_reason=failure_reason,
            risk_score=risk_score,
            blocked=(risk_score > 0.8)  # Block if high risk
        )
        
        session.add(auth_attempt)
        
        # Log to audit
        await self.log_security_event(
            event_type="auth_attempt",
            event_category=EventCategory.AUTH,
            username=username,
            ip_address=ip_address,
            action="login" if attempt_type == AuthAttemptType.LOGIN else attempt_type.value,
            result="success" if success else "failure",
            risk_level=self._risk_score_to_level(risk_score),
            session=session
        )
        
        await session.commit()
    
    async def calculate_risk_score(
        self,
        username: str,
        ip_address: str,
        session: AsyncSession
    ) -> float:
        """Calculate risk score for authentication attempt."""
        risk_score = 0.0
        
        # Check recent failures
        recent_failures = await session.execute(
            select(func.count(AuthAttempt.id))
            .where(
                and_(
                    AuthAttempt.username == username,
                    AuthAttempt.success == False,
                    AuthAttempt.attempted_at > datetime.utcnow() - timedelta(hours=1)
                )
            )
        )
        failure_count = recent_failures.scalar()
        
        if failure_count > 5:
            risk_score += 0.5
        elif failure_count > 3:
            risk_score += 0.3
        elif failure_count > 0:
            risk_score += 0.1
        
        # Check IP reputation
        ip_failures = await session.execute(
            select(func.count(AuthAttempt.id))
            .where(
                and_(
                    AuthAttempt.ip_address == ip_address,
                    AuthAttempt.success == False,
                    AuthAttempt.attempted_at > datetime.utcnow() - timedelta(hours=24)
                )
            )
        )
        ip_failure_count = ip_failures.scalar()
        
        if ip_failure_count > 10:
            risk_score += 0.3
        elif ip_failure_count > 5:
            risk_score += 0.2
        
        # Check if IP is blacklisted
        from models.security_models import IPAccessControl, ListType
        blacklist_result = await session.execute(
            select(IPAccessControl).where(
                and_(
                    IPAccessControl.ip_address == ip_address,
                    IPAccessControl.list_type == ListType.BLACKLIST,
                    IPAccessControl.is_active == True
                )
            )
        )
        if blacklist_result.scalar_one_or_none():
            risk_score += 0.5
        
        return min(1.0, risk_score)
    
    def _risk_score_to_level(self, risk_score: float) -> RiskLevel:
        """Convert risk score to risk level."""
        if risk_score >= 0.8:
            return RiskLevel.CRITICAL
        elif risk_score >= 0.6:
            return RiskLevel.HIGH
        elif risk_score >= 0.3:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    async def check_account_lockout(
        self,
        username: str,
        session: AsyncSession
    ) -> bool:
        """Check if account is locked out due to failed attempts."""
        # Count recent failures
        result = await session.execute(
            select(func.count(AuthAttempt.id))
            .where(
                and_(
                    AuthAttempt.username == username,
                    AuthAttempt.success == False,
                    AuthAttempt.attempted_at > datetime.utcnow() - self.lockout_duration
                )
            )
        )
        failure_count = result.scalar()
        
        return failure_count >= self.max_login_attempts
    
    # ==================== Two-Factor Authentication ====================
    
    async def setup_2fa(
        self,
        user_id: int,
        session: AsyncSession
    ) -> Dict[str, str]:
        """Setup two-factor authentication for user."""
        # Generate secret
        secret = pyotp.random_base32()
        
        # Check if 2FA already exists
        result = await session.execute(
            select(TwoFactorAuth).where(TwoFactorAuth.user_id == user_id)
        )
        two_fa = result.scalar_one_or_none()
        
        if two_fa:
            two_fa.secret_key = secret
            two_fa.enabled = False
            two_fa.verified = False
        else:
            two_fa = TwoFactorAuth(
                user_id=user_id,
                secret_key=secret,
                enabled=False,
                verified=False
            )
            session.add(two_fa)
        
        await session.commit()
        
        # Generate provisioning URI
        totp = pyotp.TOTP(secret)
        provisioning_uri = totp.provisioning_uri(
            name=str(user_id),
            issuer_name="WinTestLab"
        )
        
        return {
            "secret": secret,
            "provisioning_uri": provisioning_uri
        }
    
    async def verify_2fa_setup(
        self,
        user_id: int,
        token: str,
        session: AsyncSession
    ) -> bool:
        """Verify 2FA setup with token."""
        result = await session.execute(
            select(TwoFactorAuth).where(TwoFactorAuth.user_id == user_id)
        )
        two_fa = result.scalar_one_or_none()
        
        if not two_fa:
            return False
        
        # Verify token
        totp = pyotp.TOTP(two_fa.secret_key)
        if totp.verify(token, valid_window=1):
            two_fa.enabled = True
            two_fa.verified = True
            two_fa.last_used = datetime.utcnow()
            
            # Generate backup codes
            backup_codes = [secrets.token_hex(4) for _ in range(10)]
            two_fa.backup_codes = [self.hash_password(code) for code in backup_codes]
            
            await session.commit()
            return True
        
        return False
    
    async def verify_2fa_token(
        self,
        user_id: int,
        token: str,
        session: AsyncSession
    ) -> bool:
        """Verify a 2FA token."""
        result = await session.execute(
            select(TwoFactorAuth).where(
                and_(
                    TwoFactorAuth.user_id == user_id,
                    TwoFactorAuth.enabled == True
                )
            )
        )
        two_fa = result.scalar_one_or_none()
        
        if not two_fa:
            return False
        
        # Try TOTP token
        totp = pyotp.TOTP(two_fa.secret_key)
        if totp.verify(token, valid_window=1):
            two_fa.last_used = datetime.utcnow()
            await session.commit()
            return True
        
        # Try backup codes
        if two_fa.backup_codes:
            for i, code_hash in enumerate(two_fa.backup_codes):
                if self.verify_password(token, code_hash):
                    # Remove used backup code
                    two_fa.backup_codes.pop(i)
                    two_fa.last_used = datetime.utcnow()
                    await session.commit()
                    return True
        
        return False
    
    # ==================== API Key Management ====================
    
    async def create_api_key(
        self,
        user_id: int,
        name: str,
        permissions: Optional[List[str]],
        session: AsyncSession,
        expires_in_days: Optional[int] = None
    ) -> str:
        """Create a new API key."""
        # Generate key
        key_id = secrets.token_urlsafe(16)
        key_secret = secrets.token_urlsafe(32)
        full_key = f"{key_id}.{key_secret}"
        
        # Hash the secret part
        key_hash = self.hash_password(key_secret)
        
        # Set expiration
        expires_at = None
        if expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
        
        # Create API key record
        api_key = APIKey(
            key_id=key_id,
            key_hash=key_hash,
            user_id=user_id,
            name=name,
            permissions=permissions,
            expires_at=expires_at
        )
        
        session.add(api_key)
        await session.commit()
        
        return full_key
    
    async def validate_api_key(
        self,
        api_key: str,
        session: AsyncSession
    ) -> Optional[APIKey]:
        """Validate an API key."""
        try:
            key_id, key_secret = api_key.split(".")
        except ValueError:
            return None
        
        # Find key by ID
        result = await session.execute(
            select(APIKey).where(
                and_(
                    APIKey.key_id == key_id,
                    APIKey.is_active == True
                )
            )
        )
        key_record = result.scalar_one_or_none()
        
        if not key_record:
            return None
        
        # Check expiration
        if key_record.expires_at and key_record.expires_at < datetime.utcnow():
            return None
        
        # Verify secret
        if not self.verify_password(key_secret, key_record.key_hash):
            return None
        
        # Update usage
        key_record.last_used_at = datetime.utcnow()
        key_record.usage_count += 1
        await session.commit()
        
        return key_record
    
    # ==================== Role-Based Access Control ====================
    
    async def assign_role(
        self,
        user_id: int,
        role_name: str,
        granted_by: int,
        session: AsyncSession,
        expires_in_days: Optional[int] = None
    ) -> bool:
        """Assign a role to a user."""
        # Find role
        role_result = await session.execute(
            select(Role).where(Role.role_name == role_name)
        )
        role = role_result.scalar_one_or_none()
        
        if not role:
            return False
        
        # Check if already assigned
        existing_result = await session.execute(
            select(UserRole).where(
                and_(
                    UserRole.user_id == user_id,
                    UserRole.role_id == role.id
                )
            )
        )
        existing = existing_result.scalar_one_or_none()
        
        if existing:
            # Update existing
            existing.is_active = True
            existing.granted_by = granted_by
            existing.granted_at = datetime.utcnow()
            if expires_in_days:
                existing.expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
        else:
            # Create new
            expires_at = None
            if expires_in_days:
                expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
            
            user_role = UserRole(
                user_id=user_id,
                role_id=role.id,
                granted_by=granted_by,
                expires_at=expires_at
            )
            session.add(user_role)
        
        await session.commit()
        return True
    
    async def check_permission(
        self,
        user_id: int,
        resource: str,
        action: str,
        session: AsyncSession
    ) -> bool:
        """Check if user has specific permission."""
        # Get user's active roles
        roles_result = await session.execute(
            select(UserRole.role_id)
            .where(
                and_(
                    UserRole.user_id == user_id,
                    UserRole.is_active == True,
                    or_(
                        UserRole.expires_at == None,
                        UserRole.expires_at > datetime.utcnow()
                    )
                )
            )
        )
        role_ids = [r for r in roles_result.scalars()]
        
        if not role_ids:
            return False
        
        # Check permissions
        permission_result = await session.execute(
            select(Permission)
            .join(RolePermission)
            .where(
                and_(
                    RolePermission.role_id.in_(role_ids),
                    or_(
                        and_(Permission.resource == resource, Permission.action == action),
                        and_(Permission.resource == "*", Permission.action == "*"),
                        and_(Permission.resource == resource, Permission.action == "*"),
                        and_(Permission.resource == "*", Permission.action == action)
                    )
                )
            )
        )
        
        return permission_result.scalar_one_or_none() is not None
    
    # ==================== Security Logging ====================
    
    async def log_security_event(
        self,
        event_type: str,
        event_category: EventCategory,
        session: AsyncSession,
        user_id: Optional[int] = None,
        username: Optional[str] = None,
        ip_address: Optional[str] = None,
        resource: Optional[str] = None,
        action: Optional[str] = None,
        result: Optional[str] = None,
        risk_level: Optional[RiskLevel] = None,
        details: Optional[Dict] = None
    ) -> None:
        """Log a security event."""
        audit_log = SecurityAuditLog(
            event_type=event_type,
            event_category=event_category,
            user_id=user_id,
            username=username,
            ip_address=ip_address,
            resource=resource,
            action=action,
            result=result,
            risk_level=risk_level,
            details=details
        )
        
        session.add(audit_log)
        # Note: Commit handled by caller
    
    # ==================== Security Token Management ====================
    
    async def create_security_token(
        self,
        user_id: int,
        token_type: TokenType,
        session: AsyncSession,
        expires_in_hours: int = 24
    ) -> str:
        """Create a security token for various purposes."""
        # Generate token
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        
        # Create token record
        security_token = SecurityToken(
            token_hash=token_hash,
            token_type=token_type,
            user_id=user_id,
            expires_at=datetime.utcnow() + timedelta(hours=expires_in_hours)
        )
        
        session.add(security_token)
        await session.commit()
        
        return token
    
    async def validate_security_token(
        self,
        token: str,
        token_type: TokenType,
        session: AsyncSession
    ) -> Optional[SecurityToken]:
        """Validate a security token."""
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        
        result = await session.execute(
            select(SecurityToken).where(
                and_(
                    SecurityToken.token_hash == token_hash,
                    SecurityToken.token_type == token_type,
                    SecurityToken.used == False,
                    SecurityToken.expires_at > datetime.utcnow()
                )
            )
        )
        security_token = result.scalar_one_or_none()
        
        if security_token:
            security_token.used = True
            security_token.used_at = datetime.utcnow()
            await session.commit()
        
        return security_token