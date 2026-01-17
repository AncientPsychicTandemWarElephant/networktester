#!/usr/bin/env python3
"""
WebSocket Security Layer for WinTestLab
Provides JWT authentication, rate limiting, origin validation, and audit logging
"""

import json
import time
import hashlib
import logging
import ipaddress
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Set, Optional, List, Any
from collections import defaultdict, deque
from urllib.parse import urlparse
import re

# JWT imports
try:
    import jwt
    HAS_JWT = True
except ImportError:
    HAS_JWT = False
    print("Warning: PyJWT not installed. Authentication disabled.")
    print("Install with: pip install PyJWT")


class SecurityConfig:
    """Security configuration manager"""
    
    def __init__(self, config_file: str = "security_config.json", environment: str = "production"):
        self.config_file = Path(config_file)
        self.environment = environment
        self.config = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load security configuration"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            # Merge environment-specific settings
            if self.environment in config and self.environment != "security":
                base_config = config["security"].copy()
                env_config = config[self.environment]
                
                # Deep merge environment overrides
                for key, value in env_config.items():
                    if isinstance(value, dict) and key in base_config:
                        base_config[key].update(value)
                    else:
                        base_config[key] = value
                        
                return base_config
            
            return config.get("security", {})
            
        except FileNotFoundError:
            print(f"Warning: Security config file {self.config_file} not found. Using defaults.")
            return self._get_default_config()
        except json.JSONDecodeError as e:
            print(f"Error parsing security config: {e}. Using defaults.")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default security configuration"""
        return {
            "jwt": {"require_auth": False},
            "rate_limiting": {"enabled": False},
            "origin_validation": {"enabled": False},
            "connection_limits": {"enabled": False},
            "audit_logging": {"enabled": True, "log_file": "security_audit.log"}
        }
    
    def get(self, key: str, default=None):
        """Get configuration value"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            value = value.get(k, {})
        return value if value != {} else default


class AuditLogger:
    """Security audit logging"""
    
    def __init__(self, config: SecurityConfig):
        self.config = config
        self.enabled = config.get('audit_logging.enabled', True)
        
        if self.enabled:
            log_file = config.get('audit_logging.log_file', 'security_audit.log')
            log_level = config.get('audit_logging.log_level', 'INFO')
            
            # Create security logger
            self.logger = logging.getLogger('security_audit')
            self.logger.setLevel(getattr(logging, log_level))
            
            # Avoid duplicate handlers
            if not self.logger.handlers:
                handler = logging.FileHandler(log_file)
                formatter = logging.Formatter(
                    '%(asctime)s - SECURITY - %(levelname)s - %(message)s'
                )
                handler.setFormatter(formatter)
                self.logger.addHandler(handler)
    
    def log_event(self, event_type: str, client_ip: str, details: Dict[str, Any] = None):
        """Log security event"""
        if not self.enabled:
            return
            
        events = self.config.get('audit_logging.events', [])
        if events and event_type not in events:
            return
        
        log_data = {
            'event': event_type,
            'client_ip': client_ip,
            'timestamp': datetime.now().isoformat(),
            'details': details or {}
        }
        
        self.logger.info(json.dumps(log_data))


class RateLimiter:
    """Rate limiting with sliding window"""
    
    def __init__(self, config: SecurityConfig, audit_logger: AuditLogger):
        self.config = config
        self.audit_logger = audit_logger
        self.enabled = config.get('rate_limiting.enabled', True)
        
        if self.enabled:
            self.requests_per_minute = config.get('rate_limiting.requests_per_minute', 30)
            self.burst_limit = config.get('rate_limiting.burst_limit', 5)
            self.ban_duration = config.get('rate_limiting.ban_duration_minutes', 15) * 60
            
            # Track requests per IP (sliding window)
            self.request_history: Dict[str, deque] = defaultdict(deque)
            self.banned_ips: Dict[str, float] = {}
    
    def is_allowed(self, client_ip: str) -> tuple[bool, str]:
        """Check if request is allowed"""
        if not self.enabled:
            return True, "Rate limiting disabled"
        
        current_time = time.time()
        
        # Check if IP is banned
        if client_ip in self.banned_ips:
            ban_time = self.banned_ips[client_ip]
            if current_time < ban_time:
                self.audit_logger.log_event('rate_limit_exceeded', client_ip, {
                    'reason': 'banned',
                    'ban_expires': datetime.fromtimestamp(ban_time).isoformat()
                })
                return False, f"IP banned until {datetime.fromtimestamp(ban_time)}"
            else:
                # Ban expired
                del self.banned_ips[client_ip]
        
        # Clean old requests (older than 1 minute)
        requests = self.request_history[client_ip]
        while requests and requests[0] < current_time - 60:
            requests.popleft()
        
        # Check burst limit
        recent_requests = sum(1 for req_time in requests if req_time > current_time - 10)
        if recent_requests >= self.burst_limit:
            self._ban_ip(client_ip, current_time)
            return False, "Burst limit exceeded"
        
        # Check rate limit
        if len(requests) >= self.requests_per_minute:
            self._ban_ip(client_ip, current_time)
            return False, "Rate limit exceeded"
        
        # Record request
        requests.append(current_time)
        return True, "OK"
    
    def _ban_ip(self, client_ip: str, current_time: float):
        """Ban IP address"""
        ban_until = current_time + self.ban_duration
        self.banned_ips[client_ip] = ban_until
        
        self.audit_logger.log_event('rate_limit_exceeded', client_ip, {
            'reason': 'rate_limit',
            'ban_duration_minutes': self.ban_duration / 60,
            'ban_expires': datetime.fromtimestamp(ban_until).isoformat()
        })


class OriginValidator:
    """Origin header validation for CSRF protection"""
    
    def __init__(self, config: SecurityConfig, audit_logger: AuditLogger):
        self.config = config
        self.audit_logger = audit_logger
        self.enabled = config.get('origin_validation.enabled', True)
        
        if self.enabled:
            self.allowed_origins = config.get('origin_validation.allowed_origins', [])
            self.strict_mode = config.get('origin_validation.strict_mode', False)
    
    def is_valid_origin(self, origin: str, client_ip: str) -> tuple[bool, str]:
        """Validate origin header"""
        if not self.enabled:
            return True, "Origin validation disabled"
        
        if not origin:
            if self.strict_mode:
                self.audit_logger.log_event('invalid_origin', client_ip, {
                    'reason': 'missing_origin',
                    'origin': None
                })
                return False, "Origin header required"
            return True, "Origin not required in non-strict mode"
        
        # Parse origin
        try:
            parsed = urlparse(origin)
            if not parsed.netloc:
                self.audit_logger.log_event('invalid_origin', client_ip, {
                    'reason': 'malformed_origin',
                    'origin': origin
                })
                return False, "Malformed origin"
        except Exception:
            self.audit_logger.log_event('invalid_origin', client_ip, {
                'reason': 'parse_error',
                'origin': origin
            })
            return False, "Invalid origin format"
        
        # Check against allowed origins
        for allowed in self.allowed_origins:
            if self._match_origin(origin, allowed):
                return True, "Origin allowed"
        
        self.audit_logger.log_event('invalid_origin', client_ip, {
            'reason': 'not_in_allowlist',
            'origin': origin,
            'allowed_origins': self.allowed_origins
        })
        return False, f"Origin {origin} not allowed"
    
    def _match_origin(self, origin: str, pattern: str) -> bool:
        """Match origin against pattern with wildcards"""
        # Convert pattern to regex
        pattern = pattern.replace('*', '.*')
        pattern = f"^{pattern}$"
        
        try:
            return bool(re.match(pattern, origin))
        except re.error:
            return origin == pattern.replace('.*', '*')


class ConnectionManager:
    """Connection limits and tracking"""
    
    def __init__(self, config: SecurityConfig, audit_logger: AuditLogger):
        self.config = config
        self.audit_logger = audit_logger
        self.enabled = config.get('connection_limits.enabled', True)
        
        if self.enabled:
            self.max_per_ip = config.get('connection_limits.max_connections_per_ip', 3)
            self.max_total = config.get('connection_limits.max_total_connections', 50)
            self.timeout = config.get('connection_limits.connection_timeout_seconds', 300)
        
        # Track connections
        self.connections_per_ip: Dict[str, Set] = defaultdict(set)
        self.connection_times: Dict[str, float] = {}
        self.total_connections = 0
    
    def can_connect(self, client_ip: str, connection_id: str) -> tuple[bool, str]:
        """Check if connection is allowed"""
        if not self.enabled:
            return True, "Connection limits disabled"
        
        # Clean expired connections
        self._cleanup_connections()
        
        # Check total connections
        if self.total_connections >= self.max_total:
            self.audit_logger.log_event('connection_attempt', client_ip, {
                'result': 'rejected',
                'reason': 'max_total_reached',
                'current_total': self.total_connections,
                'max_total': self.max_total
            })
            return False, f"Maximum total connections ({self.max_total}) reached"
        
        # Check per-IP limit
        if len(self.connections_per_ip[client_ip]) >= self.max_per_ip:
            self.audit_logger.log_event('connection_attempt', client_ip, {
                'result': 'rejected',
                'reason': 'max_per_ip_reached',
                'current_per_ip': len(self.connections_per_ip[client_ip]),
                'max_per_ip': self.max_per_ip
            })
            return False, f"Maximum connections per IP ({self.max_per_ip}) reached"
        
        return True, "Connection allowed"
    
    def add_connection(self, client_ip: str, connection_id: str):
        """Add connection"""
        if self.enabled:
            self.connections_per_ip[client_ip].add(connection_id)
            self.connection_times[connection_id] = time.time()
            self.total_connections += 1
            
            self.audit_logger.log_event('connection_attempt', client_ip, {
                'result': 'accepted',
                'connection_id': connection_id,
                'total_connections': self.total_connections
            })
    
    def remove_connection(self, client_ip: str, connection_id: str):
        """Remove connection"""
        if self.enabled:
            self.connections_per_ip[client_ip].discard(connection_id)
            self.connection_times.pop(connection_id, None)
            self.total_connections = max(0, self.total_connections - 1)
            
            # Clean empty IP entries
            if not self.connections_per_ip[client_ip]:
                del self.connections_per_ip[client_ip]
    
    def _cleanup_connections(self):
        """Remove expired connections"""
        if not self.enabled:
            return
            
        current_time = time.time()
        expired_connections = []
        
        for conn_id, connect_time in self.connection_times.items():
            if current_time - connect_time > self.timeout:
                expired_connections.append(conn_id)
        
        for conn_id in expired_connections:
            # Find IP for this connection
            for ip, connections in self.connections_per_ip.items():
                if conn_id in connections:
                    self.remove_connection(ip, conn_id)
                    break


class JWTAuthenticator:
    """JWT token authentication"""
    
    def __init__(self, config: SecurityConfig, audit_logger: AuditLogger):
        self.config = config
        self.audit_logger = audit_logger
        self.enabled = config.get('jwt.require_auth', True) and HAS_JWT
        
        if self.enabled and HAS_JWT:
            self.secret_key = config.get('jwt.secret_key', 'default-insecure-key')
            self.algorithm = config.get('jwt.algorithm', 'HS256')
            self.expiration = config.get('jwt.expiration_seconds', 3600)
            self.issuer = config.get('jwt.issuer', 'wintestlab')
            
            # Warn about insecure key
            if self.secret_key == 'default-insecure-key':
                print("WARNING: Using default JWT secret key. Change in production!")
    
    def generate_token(self, user_id: str, permissions: List[str] = None) -> str:
        """Generate JWT token"""
        if not self.enabled or not HAS_JWT:
            return "auth-disabled"
        
        payload = {
            'user_id': user_id,
            'permissions': permissions or ['test_execution'],
            'iss': self.issuer,
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + timedelta(seconds=self.expiration)
        }
        
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str, client_ip: str) -> tuple[bool, Dict[str, Any], str]:
        """Verify JWT token"""
        if not self.enabled or not HAS_JWT:
            return True, {'user_id': 'anonymous', 'permissions': ['test_execution']}, "Authentication disabled"
        
        if not token:
            self.audit_logger.log_event('authentication_failure', client_ip, {
                'reason': 'missing_token'
            })
            return False, {}, "Token required"
        
        try:
            payload = jwt.decode(
                token, 
                self.secret_key, 
                algorithms=[self.algorithm],
                issuer=self.issuer
            )
            
            return True, payload, "Token valid"
            
        except jwt.ExpiredSignatureError:
            self.audit_logger.log_event('authentication_failure', client_ip, {
                'reason': 'token_expired',
                'token_preview': token[:10] + '...' if len(token) > 10 else token
            })
            return False, {}, "Token expired"
            
        except jwt.InvalidTokenError as e:
            self.audit_logger.log_event('authentication_failure', client_ip, {
                'reason': 'invalid_token',
                'error': str(e),
                'token_preview': token[:10] + '...' if len(token) > 10 else token
            })
            return False, {}, f"Invalid token: {e}"
    
    def has_permission(self, payload: Dict[str, Any], required_permission: str) -> bool:
        """Check if user has required permission"""
        if not self.enabled:
            return True
        
        user_permissions = payload.get('permissions', [])
        return required_permission in user_permissions or 'admin' in user_permissions


class WebSocketSecurityLayer:
    """Main security layer for WebSocket connections"""
    
    def __init__(self, config_file: str = "security_config.json", environment: str = "production"):
        self.config = SecurityConfig(config_file, environment)
        self.audit_logger = AuditLogger(self.config)
        self.rate_limiter = RateLimiter(self.config, self.audit_logger)
        self.origin_validator = OriginValidator(self.config, self.audit_logger)
        self.connection_manager = ConnectionManager(self.config, self.audit_logger)
        self.jwt_authenticator = JWTAuthenticator(self.config, self.audit_logger)
        
    def validate_connection(self, headers: Dict[str, str], client_ip: str, connection_id: str) -> tuple[bool, str, Dict[str, Any]]:
        """Validate incoming WebSocket connection"""
        
        # Check rate limiting
        allowed, reason = self.rate_limiter.is_allowed(client_ip)
        if not allowed:
            return False, f"Rate limit: {reason}", {}
        
        # Check origin
        origin = headers.get('Origin') or headers.get('origin', '')
        valid_origin, origin_reason = self.origin_validator.is_valid_origin(origin, client_ip)
        if not valid_origin:
            return False, f"Origin validation: {origin_reason}", {}
        
        # Check connection limits
        can_connect, conn_reason = self.connection_manager.can_connect(client_ip, connection_id)
        if not can_connect:
            return False, f"Connection limit: {conn_reason}", {}
        
        # Check JWT token (if required)
        auth_header = headers.get('Authorization', '')
        token = ''
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]
        
        valid_token, payload, auth_reason = self.jwt_authenticator.verify_token(token, client_ip)
        if not valid_token:
            return False, f"Authentication: {auth_reason}", {}
        
        # All checks passed - add connection
        self.connection_manager.add_connection(client_ip, connection_id)
        
        self.audit_logger.log_event('connection_attempt', client_ip, {
            'result': 'accepted',
            'connection_id': connection_id,
            'origin': origin,
            'user_id': payload.get('user_id', 'anonymous')
        })
        
        return True, "Connection allowed", payload
    
    def validate_message(self, message_data: Dict[str, Any], client_ip: str, user_payload: Dict[str, Any]) -> tuple[bool, str]:
        """Validate incoming message"""
        
        message_type = message_data.get('type', 'unknown')
        
        # Check rate limiting for message
        allowed, reason = self.rate_limiter.is_allowed(client_ip)
        if not allowed:
            return False, f"Rate limit: {reason}"
        
        # Check permissions based on message type
        if message_type == 'test_request':
            if not self.jwt_authenticator.has_permission(user_payload, 'test_execution'):
                self.audit_logger.log_event('authentication_failure', client_ip, {
                    'reason': 'insufficient_permissions',
                    'required': 'test_execution',
                    'user_permissions': user_payload.get('permissions', [])
                })
                return False, "Insufficient permissions for test execution"
            
            # Log test execution
            self.audit_logger.log_event('test_execution', client_ip, {
                'user_id': user_payload.get('user_id'),
                'test_config': message_data.get('test_config', {})
            })
        
        return True, "Message allowed"
    
    def remove_connection(self, client_ip: str, connection_id: str):
        """Remove connection on disconnect"""
        self.connection_manager.remove_connection(client_ip, connection_id)
    
    def generate_auth_token(self, user_id: str, permissions: List[str] = None) -> str:
        """Generate authentication token"""
        return self.jwt_authenticator.generate_token(user_id, permissions)
    
    def get_security_info(self) -> Dict[str, Any]:
        """Get current security configuration info"""
        return {
            'authentication_required': self.jwt_authenticator.enabled,
            'rate_limiting_enabled': self.rate_limiter.enabled,
            'origin_validation_enabled': self.origin_validator.enabled,
            'connection_limits_enabled': self.connection_manager.enabled,
            'audit_logging_enabled': self.audit_logger.enabled,
            'total_connections': self.connection_manager.total_connections if self.connection_manager.enabled else 0,
            'environment': self.config.environment
        }


# Utility function to create tokens for testing
def create_test_token(config_file: str = "security_config.json", user_id: str = "test_user") -> str:
    """Create a test token for development/testing"""
    security = WebSocketSecurityLayer(config_file, "development")
    return security.generate_auth_token(user_id, ['test_execution', 'queue_management'])


if __name__ == "__main__":
    # Create a test token
    print("Creating test token...")
    token = create_test_token()
    print(f"Test token: {token}")
    
    # Test security layer
    security = WebSocketSecurityLayer("security_config.json", "development")
    info = security.get_security_info()
    print(f"Security info: {json.dumps(info, indent=2)}")