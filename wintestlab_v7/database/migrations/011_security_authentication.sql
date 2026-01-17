-- Migration: 011_security_authentication.sql
-- Description: Enhanced Security & Authentication schema for WinTestLab v7
-- Date: 2024
-- Sprint 1 Day 11

-- Table: User sessions with enhanced tracking
CREATE TABLE IF NOT EXISTS user_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id VARCHAR(255) UNIQUE NOT NULL,
    user_id INTEGER NOT NULL,
    ip_address VARCHAR(45),
    user_agent TEXT,
    device_info JSON,
    location_info JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,
    is_active BOOLEAN DEFAULT 1,
    logout_reason VARCHAR(100),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Table: Authentication attempts tracking
CREATE TABLE IF NOT EXISTS auth_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(100),
    ip_address VARCHAR(45),
    user_agent TEXT,
    attempt_type VARCHAR(50), -- login, api_key, oauth
    success BOOLEAN NOT NULL,
    failure_reason VARCHAR(255),
    risk_score FLOAT,
    blocked BOOLEAN DEFAULT 0,
    attempted_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: API keys management
CREATE TABLE IF NOT EXISTS api_keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key_id VARCHAR(100) UNIQUE NOT NULL,
    key_hash VARCHAR(255) NOT NULL, -- Hashed API key
    user_id INTEGER NOT NULL,
    name VARCHAR(100) NOT NULL,
    permissions JSON,
    rate_limit INTEGER DEFAULT 1000,
    expires_at DATETIME,
    last_used_at DATETIME,
    last_used_ip VARCHAR(45),
    usage_count INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    revoked_at DATETIME,
    revoked_reason VARCHAR(255),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Table: Role-based access control
CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_name VARCHAR(50) UNIQUE NOT NULL,
    description TEXT,
    permissions JSON,
    priority INTEGER DEFAULT 0,
    is_system_role BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: User roles mapping
CREATE TABLE IF NOT EXISTS user_roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    role_id INTEGER NOT NULL,
    granted_by INTEGER,
    granted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME,
    is_active BOOLEAN DEFAULT 1,
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    FOREIGN KEY (granted_by) REFERENCES users(id) ON DELETE SET NULL,
    UNIQUE(user_id, role_id)
);

-- Table: Permission definitions
CREATE TABLE IF NOT EXISTS permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permission_name VARCHAR(100) UNIQUE NOT NULL,
    resource VARCHAR(100) NOT NULL,
    action VARCHAR(50) NOT NULL,
    description TEXT,
    is_system BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Role permissions mapping
CREATE TABLE IF NOT EXISTS role_permissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_id INTEGER NOT NULL,
    permission_id INTEGER NOT NULL,
    granted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE,
    UNIQUE(role_id, permission_id)
);

-- Table: Security audit log
CREATE TABLE IF NOT EXISTS security_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type VARCHAR(100) NOT NULL,
    event_category VARCHAR(50) NOT NULL, -- auth, access, data, system
    user_id INTEGER,
    username VARCHAR(100),
    ip_address VARCHAR(45),
    resource VARCHAR(255),
    action VARCHAR(100),
    result VARCHAR(50), -- success, failure, blocked
    risk_level VARCHAR(20), -- low, medium, high, critical
    details JSON,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- Table: Two-factor authentication
CREATE TABLE IF NOT EXISTS two_factor_auth (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    secret_key VARCHAR(255) NOT NULL, -- Encrypted
    backup_codes JSON, -- Encrypted backup codes
    enabled BOOLEAN DEFAULT 0,
    verified BOOLEAN DEFAULT 0,
    method VARCHAR(20) DEFAULT 'totp', -- totp, sms, email
    phone_number VARCHAR(20),
    email VARCHAR(255),
    last_used DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Table: Password history
CREATE TABLE IF NOT EXISTS password_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    changed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    changed_by INTEGER,
    change_reason VARCHAR(100),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (changed_by) REFERENCES users(id) ON DELETE SET NULL
);

-- Table: Security policies
CREATE TABLE IF NOT EXISTS security_policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_name VARCHAR(100) UNIQUE NOT NULL,
    policy_type VARCHAR(50) NOT NULL, -- password, session, access, audit
    policy_value JSON NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: IP whitelist/blacklist
CREATE TABLE IF NOT EXISTS ip_access_control (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip_address VARCHAR(45) NOT NULL,
    ip_range_start VARCHAR(45),
    ip_range_end VARCHAR(45),
    list_type VARCHAR(20) NOT NULL, -- whitelist, blacklist
    reason VARCHAR(255),
    expires_at DATETIME,
    is_active BOOLEAN DEFAULT 1,
    created_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

-- Table: OAuth2 providers
CREATE TABLE IF NOT EXISTS oauth_providers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    provider_name VARCHAR(50) UNIQUE NOT NULL,
    client_id VARCHAR(255) NOT NULL,
    client_secret VARCHAR(255), -- Encrypted
    authorization_url VARCHAR(500),
    token_url VARCHAR(500),
    user_info_url VARCHAR(500),
    scopes TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: OAuth2 user connections
CREATE TABLE IF NOT EXISTS oauth_connections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    provider_id INTEGER NOT NULL,
    provider_user_id VARCHAR(255) NOT NULL,
    access_token TEXT, -- Encrypted
    refresh_token TEXT, -- Encrypted
    token_expires_at DATETIME,
    profile_data JSON,
    connected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_used DATETIME,
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (provider_id) REFERENCES oauth_providers(id) ON DELETE CASCADE,
    UNIQUE(provider_id, provider_user_id)
);

-- Table: Security tokens (for password reset, email verification, etc.)
CREATE TABLE IF NOT EXISTS security_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token_hash VARCHAR(255) UNIQUE NOT NULL,
    token_type VARCHAR(50) NOT NULL, -- password_reset, email_verify, api_activation
    user_id INTEGER NOT NULL,
    used BOOLEAN DEFAULT 0,
    expires_at DATETIME NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    used_at DATETIME,
    ip_address VARCHAR(45),
    
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_active ON user_sessions(is_active, expires_at);
CREATE INDEX IF NOT EXISTS idx_auth_attempts_ip ON auth_attempts(ip_address, attempted_at);
CREATE INDEX IF NOT EXISTS idx_auth_attempts_username ON auth_attempts(username, attempted_at);
CREATE INDEX IF NOT EXISTS idx_api_keys_user ON api_keys(user_id);
CREATE INDEX IF NOT EXISTS idx_api_keys_active ON api_keys(is_active, expires_at);
CREATE INDEX IF NOT EXISTS idx_audit_log_user ON security_audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON security_audit_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_log_type ON security_audit_log(event_type, event_category);
CREATE INDEX IF NOT EXISTS idx_user_roles_user ON user_roles(user_id);
CREATE INDEX IF NOT EXISTS idx_oauth_connections_user ON oauth_connections(user_id);
CREATE INDEX IF NOT EXISTS idx_security_tokens_user ON security_tokens(user_id, token_type);

-- Views for security monitoring
CREATE VIEW IF NOT EXISTS active_sessions AS
SELECT 
    s.session_id,
    u.username,
    s.ip_address,
    s.created_at,
    s.last_activity,
    s.expires_at
FROM user_sessions s
JOIN users u ON s.user_id = u.id
WHERE s.is_active = 1 AND s.expires_at > CURRENT_TIMESTAMP;

CREATE VIEW IF NOT EXISTS recent_auth_failures AS
SELECT 
    username,
    ip_address,
    COUNT(*) as failure_count,
    MAX(attempted_at) as last_attempt
FROM auth_attempts
WHERE success = 0 AND attempted_at > datetime('now', '-1 hour')
GROUP BY username, ip_address
HAVING failure_count >= 3;

CREATE VIEW IF NOT EXISTS user_permissions_view AS
SELECT 
    u.id as user_id,
    u.username,
    r.role_name,
    p.permission_name,
    p.resource,
    p.action
FROM users u
JOIN user_roles ur ON u.id = ur.user_id
JOIN roles r ON ur.role_id = r.id
JOIN role_permissions rp ON r.id = rp.role_id
JOIN permissions p ON rp.permission_id = p.id
WHERE ur.is_active = 1;

-- Default roles and permissions
INSERT INTO roles (role_name, description, is_system_role) VALUES
    ('admin', 'Full system access', 1),
    ('developer', 'Development and testing access', 1),
    ('tester', 'Test execution and reporting', 1),
    ('viewer', 'Read-only access', 1),
    ('api_user', 'API access only', 1);

INSERT INTO permissions (permission_name, resource, action, is_system) VALUES
    ('admin.all', '*', '*', 1),
    ('tests.create', 'tests', 'create', 1),
    ('tests.read', 'tests', 'read', 1),
    ('tests.update', 'tests', 'update', 1),
    ('tests.delete', 'tests', 'delete', 1),
    ('tests.execute', 'tests', 'execute', 1),
    ('reports.create', 'reports', 'create', 1),
    ('reports.read', 'reports', 'read', 1),
    ('api.access', 'api', 'access', 1),
    ('settings.manage', 'settings', 'manage', 1);

-- Default security policies
INSERT INTO security_policies (policy_name, policy_type, policy_value) VALUES
    ('password_policy', 'password', '{"min_length": 12, "require_uppercase": true, "require_lowercase": true, "require_numbers": true, "require_special": true, "max_age_days": 90, "history_count": 5}'),
    ('session_policy', 'session', '{"max_duration_hours": 8, "idle_timeout_minutes": 30, "max_concurrent": 3}'),
    ('api_rate_limit', 'access', '{"default_limit": 1000, "window_minutes": 60}'),
    ('audit_retention', 'audit', '{"retention_days": 90, "archive_after_days": 30}');

-- Trigger to update timestamps
CREATE TRIGGER IF NOT EXISTS update_role_timestamp
AFTER UPDATE ON roles
BEGIN
    UPDATE roles SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS update_2fa_timestamp
AFTER UPDATE ON two_factor_auth
BEGIN
    UPDATE two_factor_auth SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS update_policy_timestamp
AFTER UPDATE ON security_policies
BEGIN
    UPDATE security_policies SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Trigger to log security events
CREATE TRIGGER IF NOT EXISTS log_auth_success
AFTER INSERT ON user_sessions
BEGIN
    INSERT INTO security_audit_log (event_type, event_category, user_id, ip_address, action, result)
    VALUES ('user_login', 'auth', NEW.user_id, NEW.ip_address, 'login', 'success');
END;

CREATE TRIGGER IF NOT EXISTS log_auth_failure
AFTER INSERT ON auth_attempts
WHEN NEW.success = 0
BEGIN
    INSERT INTO security_audit_log (event_type, event_category, username, ip_address, action, result, risk_level)
    VALUES ('login_failure', 'auth', NEW.username, NEW.ip_address, 'login', 'failure', 
            CASE WHEN NEW.risk_score > 0.7 THEN 'high' 
                 WHEN NEW.risk_score > 0.4 THEN 'medium' 
                 ELSE 'low' END);
END;