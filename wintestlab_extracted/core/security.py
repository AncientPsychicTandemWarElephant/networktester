"""
Security Manager for WinTestLab
Handles authentication, authorization, and security validation
"""

import logging
import hashlib
import secrets
import time
import jwt
from typing import Dict, Set, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

class SecurityLevel(Enum):
    """Security levels for different operations"""
    PUBLIC = "public"
    AUTHENTICATED = "authenticated"
    AUTHORIZED = "authorized"
    ADMIN = "admin"

@dataclass
class SecurityContext:
    """Security context for client sessions"""
    client_id: str
    user_id: Optional[str] = None
    session_token: Optional[str] = None
    permissions: Set[str] = None
    security_level: SecurityLevel = SecurityLevel.PUBLIC
    last_activity: datetime = None
    ip_address: str = None
    user_agent: str = None
    
    def __post_init__(self):
        if self.permissions is None:
            self.permissions = set()
        if self.last_activity is None:
            self.last_activity = datetime.utcnow()

class SecurityManager:
    """
    Centralized security management for WinTestLab
    Provides authentication, authorization, and security validation
    """
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.logger = logging.getLogger('WinTestLab.Security')
        
        # Security settings
        self.jwt_secret = self._get_jwt_secret()
        self.session_timeout = self.config.get('security.session_timeout', 3600)  # 1 hour
        self.max_failed_attempts = self.config.get('security.max_failed_attempts', 5)
        self.lockout_duration = self.config.get('security.lockout_duration', 900)  # 15 minutes
        
        # Active sessions and security state
        self.sessions: Dict[str, SecurityContext] = {}
        self.failed_attempts: Dict[str, list] = {}  # IP -> list of attempt timestamps
        self.blocked_ips: Dict[str, datetime] = {}  # IP -> block expiry time
        
        # Security policies
        self.allowed_origins = set(self.config.get('security.allowed_origins', ['*']))
        self.require_authentication = self.config.get('security.require_authentication', False)
        self.enable_rate_limiting = self.config.get('security.enable_rate_limiting', True)
        
        self.logger.info("SecurityManager initialized")
        
    def _get_jwt_secret(self) -> str:
        """Get or generate JWT secret key"""
        secret = self.config.get('security.jwt_secret')
        if not secret:
            secret = secrets.token_hex(32)
            # In a real implementation, this should be saved to secure config
            self.logger.warning("Generated temporary JWT secret. Configure persistent secret for production.")
        return secret
    
    def authenticate_client(self, client_id: str, credentials: Dict[str, Any], 
                          ip_address: str, user_agent: str = None) -> Tuple[bool, str]:
        """
        Authenticate a client connection
        
        Args:
            client_id: Unique client identifier
            credentials: Authentication credentials
            ip_address: Client IP address
            user_agent: Client user agent string
            
        Returns:
            Tuple of (success, message/token)
        """
        
        # Check if IP is blocked
        if self._is_ip_blocked(ip_address):
            self.logger.warning(f"Blocked IP attempted authentication: {ip_address}")
            return False, "IP address temporarily blocked"
        
        # For now, accept any client if authentication is not required
        if not self.require_authentication:
            session_token = self._create_session_token(client_id, ip_address, user_agent)
            self.logger.info(f"Client authenticated without credentials: {client_id}")
            return True, session_token
        
        # Basic credential validation
        username = credentials.get('username')
        password = credentials.get('password')
        
        if not username or not password:
            self._record_failed_attempt(ip_address)
            return False, "Username and password required"
        
        # For this stub implementation, accept specific test credentials
        if self._validate_credentials(username, password):
            session_token = self._create_session_token(client_id, ip_address, user_agent, username)
            self.logger.info(f"Client authenticated successfully: {client_id} ({username})")
            return True, session_token
        else:
            self._record_failed_attempt(ip_address)
            self.logger.warning(f"Authentication failed for {username} from {ip_address}")
            return False, "Invalid credentials"
    
    def _validate_credentials(self, username: str, password: str) -> bool:
        """
        Validate user credentials
        In a real implementation, this would check against a secure user database
        """
        # Stub implementation - accept test credentials
        test_users = {
            'admin': 'admin123',
            'test': 'test123',
            'wintestlab': 'wintestlab123'
        }
        
        return username in test_users and test_users[username] == password
    
    def _create_session_token(self, client_id: str, ip_address: str, 
                             user_agent: str = None, username: str = None) -> str:
        """Create a JWT session token"""
        
        payload = {
            'client_id': client_id,
            'ip_address': ip_address,
            'user_agent': user_agent,
            'username': username,
            'issued_at': datetime.utcnow().isoformat(),
            'expires_at': (datetime.utcnow() + timedelta(seconds=self.session_timeout)).isoformat()
        }
        
        token = jwt.encode(payload, self.jwt_secret, algorithm='HS256')
        
        # Create security context
        context = SecurityContext(
            client_id=client_id,
            user_id=username,
            session_token=token,
            ip_address=ip_address,
            user_agent=user_agent,
            security_level=SecurityLevel.AUTHENTICATED if username else SecurityLevel.PUBLIC
        )
        
        # Add default permissions based on user
        if username == 'admin':
            context.permissions.update(['admin', 'test_execute', 'test_manage', 'system_config'])
            context.security_level = SecurityLevel.ADMIN
        elif username:
            context.permissions.update(['test_execute', 'test_view'])
        
        self.sessions[client_id] = context
        return token
    
    def validate_session(self, client_id: str, token: str = None) -> Tuple[bool, str]:
        """
        Validate an active session
        
        Args:
            client_id: Client identifier
            token: Session token (optional)
            
        Returns:
            Tuple of (valid, message)
        """
        
        if client_id not in self.sessions:
            return False, "No active session"
        
        context = self.sessions[client_id]
        
        # Check session timeout
        if datetime.utcnow() - context.last_activity > timedelta(seconds=self.session_timeout):
            self.logger.info(f"Session expired for client: {client_id}")
            self.close_session(client_id)
            return False, "Session expired"
        
        # Validate token if provided
        if token and context.session_token != token:
            self.logger.warning(f"Invalid token for client: {client_id}")
            return False, "Invalid session token"
        
        # Update last activity
        context.last_activity = datetime.utcnow()
        return True, "Session valid"
    
    def authorize_action(self, client_id: str, action: str, resource: str = None) -> bool:
        """
        Check if client is authorized for a specific action
        
        Args:
            client_id: Client identifier
            action: Action to authorize (e.g., 'test_execute', 'admin')
            resource: Optional resource identifier
            
        Returns:
            True if authorized, False otherwise
        """
        
        if client_id not in self.sessions:
            return False
        
        context = self.sessions[client_id]
        
        # Public actions are always allowed
        if action in ['heartbeat', 'status', 'capabilities']:
            return True
        
        # Check permissions
        if action in context.permissions:
            return True
        
        # Admin users can do anything
        if 'admin' in context.permissions:
            return True
        
        self.logger.warning(f"Action '{action}' denied for client {client_id}")
        return False
    
    def get_security_context(self, client_id: str) -> Optional[SecurityContext]:
        """Get security context for a client"""
        return self.sessions.get(client_id)
    
    def close_session(self, client_id: str):
        """Close a client session"""
        if client_id in self.sessions:
            self.logger.info(f"Closing session for client: {client_id}")
            del self.sessions[client_id]
    
    def _is_ip_blocked(self, ip_address: str) -> bool:
        """Check if an IP address is currently blocked"""
        if ip_address not in self.blocked_ips:
            return False
        
        # Check if block has expired
        if datetime.utcnow() > self.blocked_ips[ip_address]:
            del self.blocked_ips[ip_address]
            return False
        
        return True
    
    def _record_failed_attempt(self, ip_address: str):
        """Record a failed authentication attempt"""
        now = datetime.utcnow()
        
        if ip_address not in self.failed_attempts:
            self.failed_attempts[ip_address] = []
        
        # Remove old attempts (older than 1 hour)
        self.failed_attempts[ip_address] = [
            attempt for attempt in self.failed_attempts[ip_address]
            if now - attempt < timedelta(hours=1)
        ]
        
        # Add current attempt
        self.failed_attempts[ip_address].append(now)
        
        # Block IP if too many failed attempts
        if len(self.failed_attempts[ip_address]) >= self.max_failed_attempts:
            self.blocked_ips[ip_address] = now + timedelta(seconds=self.lockout_duration)
            self.logger.warning(f"IP blocked due to failed attempts: {ip_address}")
    
    def validate_origin(self, origin: str) -> bool:
        """Validate request origin"""
        if '*' in self.allowed_origins:
            return True
        return origin in self.allowed_origins
    
    def get_security_headers(self) -> Dict[str, str]:
        """Get security headers for HTTP responses"""
        return {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'"
        }
    
    def cleanup_expired_sessions(self):
        """Clean up expired sessions and failed attempts"""
        now = datetime.utcnow()
        
        # Remove expired sessions
        expired_sessions = [
            client_id for client_id, context in self.sessions.items()
            if now - context.last_activity > timedelta(seconds=self.session_timeout)
        ]
        
        for client_id in expired_sessions:
            self.close_session(client_id)
        
        # Clean up old failed attempts
        for ip_address in list(self.failed_attempts.keys()):
            self.failed_attempts[ip_address] = [
                attempt for attempt in self.failed_attempts[ip_address]
                if now - attempt < timedelta(hours=1)
            ]
            if not self.failed_attempts[ip_address]:
                del self.failed_attempts[ip_address]
        
        # Remove expired IP blocks
        expired_blocks = [
            ip for ip, expiry in self.blocked_ips.items()
            if now > expiry
        ]
        
        for ip in expired_blocks:
            del self.blocked_ips[ip]
    
    def get_security_stats(self) -> Dict[str, Any]:
        """Get security statistics"""
        return {
            'active_sessions': len(self.sessions),
            'blocked_ips': len(self.blocked_ips),
            'failed_attempts_tracking': len(self.failed_attempts),
            'authentication_required': self.require_authentication,
            'rate_limiting_enabled': self.enable_rate_limiting
        }