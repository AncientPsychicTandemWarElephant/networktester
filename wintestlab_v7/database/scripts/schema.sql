-- WinTestLab v7.0 - SQLite Database Schema
-- Complete schema for Windows desktop application
-- Generated: September 14, 2025

-- Enable SQLite optimizations
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA cache_size = 10000;
PRAGMA temp_store = MEMORY;
PRAGMA mmap_size = 268435456;
PRAGMA foreign_keys = ON;

-- ============================================================================
-- USER MANAGEMENT TABLES
-- ============================================================================

-- Users table (simplified for desktop)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE,
    full_name TEXT,
    password_hash TEXT, -- Optional for single-user mode
    role TEXT NOT NULL DEFAULT 'user', -- user, admin
    is_active INTEGER DEFAULT 1, -- SQLite uses INTEGER for BOOLEAN
    last_login DATETIME,
    preferences TEXT, -- JSON string for user preferences
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_role CHECK (role IN ('user', 'admin'))
);

-- User sessions (for web UI access)
CREATE TABLE IF NOT EXISTS user_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    token TEXT UNIQUE NOT NULL,
    expires_at DATETIME NOT NULL,
    user_agent TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Simplified audit log (local events only)
CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id INTEGER,
    details TEXT, -- JSON string for event details
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- ============================================================================
-- TEST MANAGEMENT TABLES
-- ============================================================================

-- Test plans
CREATE TABLE IF NOT EXISTS test_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    test_type TEXT NOT NULL CHECK (test_type IN ('UNIT', 'INTEGRATION', 'E2E', 'PERFORMANCE')),
    status TEXT DEFAULT 'draft' CHECK (status IN ('draft', 'active', 'archived')),
    config TEXT DEFAULT '{}', -- JSON string
    tags TEXT, -- Comma-separated tags
    created_by INTEGER,
    updated_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    deleted_at DATETIME, -- Soft delete
    FOREIGN KEY (created_by) REFERENCES users(id),
    FOREIGN KEY (updated_by) REFERENCES users(id)
);

-- Test cases
CREATE TABLE IF NOT EXISTS test_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_plan_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    priority INTEGER DEFAULT 5 CHECK (priority BETWEEN 1 AND 10),
    estimated_duration INTEGER, -- seconds
    preconditions TEXT, -- JSON string
    steps TEXT NOT NULL, -- JSON string
    expected_results TEXT NOT NULL, -- JSON string
    tags TEXT, -- Comma-separated tags
    is_automated INTEGER DEFAULT 0, -- SQLite boolean
    created_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- Test data templates (simplified)
CREATE TABLE IF NOT EXISTS test_data_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    data_type TEXT NOT NULL CHECK (data_type IN ('USER', 'PRODUCT', 'ORDER', 'CUSTOM')),
    template TEXT NOT NULL, -- JSON string
    generation_rules TEXT, -- JSON string
    is_active INTEGER DEFAULT 1,
    created_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- Test environments (simplified for desktop)
CREATE TABLE IF NOT EXISTS environments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('development', 'staging', 'production')),
    base_url TEXT,
    config TEXT DEFAULT '{}', -- JSON string
    is_active INTEGER DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- TEST EXECUTION TABLES
-- ============================================================================

-- Test executions
CREATE TABLE IF NOT EXISTS test_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_plan_id INTEGER NOT NULL,
    environment_id INTEGER,
    status TEXT NOT NULL CHECK (status IN ('pending', 'running', 'completed', 'failed', 'cancelled')),
    trigger_type TEXT CHECK (trigger_type IN ('manual', 'scheduled', 'api')),
    started_at DATETIME,
    completed_at DATETIME,
    duration_ms INTEGER,
    config TEXT, -- JSON string
    executed_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id),
    FOREIGN KEY (environment_id) REFERENCES environments(id),
    FOREIGN KEY (executed_by) REFERENCES users(id)
);

-- Test results
CREATE TABLE IF NOT EXISTS test_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER NOT NULL,
    test_case_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('passed', 'failed', 'skipped', 'error')),
    duration_ms INTEGER,
    attempts INTEGER DEFAULT 1,
    error_message TEXT,
    error_stack_trace TEXT,
    actual_results TEXT, -- JSON string
    metadata TEXT, -- JSON string
    started_at DATETIME,
    completed_at DATETIME,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
);

-- Test step results
CREATE TABLE IF NOT EXISTS test_step_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_result_id INTEGER NOT NULL,
    step_index INTEGER NOT NULL,
    step_name TEXT,
    status TEXT NOT NULL CHECK (status IN ('passed', 'failed', 'skipped', 'error')),
    duration_ms INTEGER,
    screenshot_path TEXT, -- Local file path
    error_details TEXT, -- JSON string
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id) ON DELETE CASCADE
);

-- Retry attempts
CREATE TABLE IF NOT EXISTS retry_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_result_id INTEGER NOT NULL,
    attempt_number INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('passed', 'failed', 'skipped', 'error')),
    error_message TEXT,
    retry_reason TEXT,
    started_at DATETIME,
    completed_at DATETIME,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id) ON DELETE CASCADE
);

-- ============================================================================
-- BROWSER AUTOMATION TABLES
-- ============================================================================

-- Browser sessions
CREATE TABLE IF NOT EXISTS browser_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER,
    browser_type TEXT NOT NULL CHECK (browser_type IN ('chromium', 'firefox', 'webkit')),
    version TEXT,
    headless INTEGER DEFAULT 1, -- SQLite boolean
    viewport_width INTEGER,
    viewport_height INTEGER,
    user_agent TEXT,
    session_data TEXT, -- JSON string
    status TEXT CHECK (status IN ('active', 'idle', 'closed', 'crashed')),
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    closed_at DATETIME,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id)
);

-- Page interactions
CREATE TABLE IF NOT EXISTS page_interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    test_result_id INTEGER,
    interaction_type TEXT CHECK (interaction_type IN ('click', 'type', 'select', 'navigate', 'wait')),
    selector TEXT,
    value TEXT,
    success INTEGER, -- SQLite boolean
    duration_ms INTEGER,
    error_message TEXT,
    screenshot_before_path TEXT, -- Local file path
    screenshot_after_path TEXT, -- Local file path
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES browser_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id)
);

-- Network logs (simplified for desktop)
CREATE TABLE IF NOT EXISTS network_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    request_id TEXT,
    method TEXT,
    url TEXT,
    status_code INTEGER,
    request_headers TEXT, -- JSON string
    response_headers TEXT, -- JSON string
    request_body TEXT,
    response_body TEXT,
    duration_ms INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES browser_sessions(id) ON DELETE CASCADE
);

-- Console logs
CREATE TABLE IF NOT EXISTS console_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    level TEXT CHECK (level IN ('log', 'info', 'warn', 'error')),
    message TEXT,
    source TEXT,
    line_number INTEGER,
    timestamp DATETIME,
    FOREIGN KEY (session_id) REFERENCES browser_sessions(id) ON DELETE CASCADE
);

-- ============================================================================
-- EVIDENCE & ARTIFACTS TABLES
-- ============================================================================

-- Test artifacts (local file references)
CREATE TABLE IF NOT EXISTS test_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER,
    test_result_id INTEGER,
    artifact_type TEXT NOT NULL CHECK (artifact_type IN ('screenshot', 'video', 'log', 'har', 'report')),
    name TEXT NOT NULL,
    file_path TEXT NOT NULL, -- Windows local file path
    file_size INTEGER,
    mime_type TEXT,
    metadata TEXT, -- JSON string
    retention_days INTEGER DEFAULT 30,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id)
);

-- Visual baselines (local image storage)
CREATE TABLE IF NOT EXISTS visual_baselines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_case_id INTEGER NOT NULL,
    environment_id INTEGER,
    name TEXT NOT NULL,
    image_path TEXT NOT NULL, -- Local file path
    viewport_width INTEGER,
    viewport_height INTEGER,
    browser_type TEXT,
    is_active INTEGER DEFAULT 1,
    approved_by INTEGER,
    approved_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id),
    FOREIGN KEY (environment_id) REFERENCES environments(id),
    FOREIGN KEY (approved_by) REFERENCES users(id)
);

-- Visual comparisons
CREATE TABLE IF NOT EXISTS visual_comparisons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_result_id INTEGER NOT NULL,
    baseline_id INTEGER NOT NULL,
    similarity_score REAL CHECK (similarity_score BETWEEN 0.0 AND 1.0),
    diff_image_path TEXT, -- Local file path
    regions_compared TEXT, -- JSON string
    passed INTEGER, -- SQLite boolean
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id),
    FOREIGN KEY (baseline_id) REFERENCES visual_baselines(id)
);

-- ============================================================================
-- REPORTING & ANALYTICS TABLES
-- ============================================================================

-- Generated reports (local file storage)
CREATE TABLE IF NOT EXISTS generated_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    report_type TEXT NOT NULL CHECK (report_type IN ('execution', 'trend', 'summary', 'custom')),
    format TEXT NOT NULL CHECK (format IN ('html', 'pdf', 'json', 'csv')),
    file_path TEXT, -- Local file path
    parameters TEXT, -- JSON string
    generated_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (generated_by) REFERENCES users(id)
);

-- Test metrics (simplified for desktop)
CREATE TABLE IF NOT EXISTS test_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_name TEXT NOT NULL,
    metric_value REAL,
    tags TEXT, -- JSON string
    execution_id INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id)
);

-- Performance metrics
CREATE TABLE IF NOT EXISTS performance_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_result_id INTEGER NOT NULL,
    page_load_time_ms INTEGER,
    first_contentful_paint_ms INTEGER,
    time_to_interactive_ms INTEGER,
    largest_contentful_paint_ms INTEGER,
    cumulative_layout_shift REAL,
    first_input_delay_ms INTEGER,
    total_blocking_time_ms INTEGER,
    memory_usage_mb INTEGER,
    cpu_usage_percent REAL,
    network_requests_count INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id)
);

-- ============================================================================
-- HUMAN COLLABORATION TABLES
-- ============================================================================

-- Review sessions (simplified for desktop)
CREATE TABLE IF NOT EXISTS review_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER,
    test_result_id INTEGER,
    status TEXT NOT NULL CHECK (status IN ('pending', 'in_progress', 'approved', 'rejected')),
    reviewer_id INTEGER,
    comments TEXT,
    review_data TEXT, -- JSON string
    started_at DATETIME,
    completed_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id),
    FOREIGN KEY (test_result_id) REFERENCES test_results(id),
    FOREIGN KEY (reviewer_id) REFERENCES users(id)
);

-- Human observations
CREATE TABLE IF NOT EXISTS human_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER,
    test_result_id INTEGER,
    observer_id INTEGER NOT NULL,
    observation_type TEXT CHECK (observation_type IN ('bug', 'suggestion', 'note', 'issue')),
    severity TEXT CHECK (severity IN ('critical', 'high', 'medium', 'low')),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    screenshots TEXT, -- JSON array of local file paths
    metadata TEXT, -- JSON string
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id),
    FOREIGN KEY (test_result_id) REFERENCES test_results(id),
    FOREIGN KEY (observer_id) REFERENCES users(id)
);

-- ============================================================================
-- SYSTEM MANAGEMENT TABLES
-- ============================================================================

-- System health (local monitoring)
CREATE TABLE IF NOT EXISTS system_health (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    component TEXT NOT NULL CHECK (component IN ('application', 'database', 'browser', 'filesystem')),
    status TEXT NOT NULL CHECK (status IN ('healthy', 'degraded', 'down')),
    response_time_ms INTEGER,
    error_rate REAL,
    metrics TEXT, -- JSON string
    checked_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Background jobs (local task management)
CREATE TABLE IF NOT EXISTS background_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_type TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    payload TEXT, -- JSON string
    result TEXT, -- JSON string
    error_message TEXT,
    attempts INTEGER DEFAULT 0,
    scheduled_at DATETIME,
    started_at DATETIME,
    completed_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Configuration (application settings)
CREATE TABLE IF NOT EXISTS system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL, -- JSON string
    description TEXT,
    updated_by INTEGER,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (updated_by) REFERENCES users(id)
);

-- ============================================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================================

-- User indexes
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email) WHERE email IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_sessions_token ON user_sessions(token);
CREATE INDEX IF NOT EXISTS idx_sessions_expires ON user_sessions(expires_at);
CREATE INDEX IF NOT EXISTS idx_audit_user_date ON audit_logs(user_id, created_at DESC);

-- Test management indexes
CREATE INDEX IF NOT EXISTS idx_test_plans_status ON test_plans(status) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_test_plans_type ON test_plans(test_type);
CREATE INDEX IF NOT EXISTS idx_test_cases_plan ON test_cases(test_plan_id);
CREATE INDEX IF NOT EXISTS idx_test_cases_priority ON test_cases(priority DESC);
CREATE INDEX IF NOT EXISTS idx_environments_active ON environments(is_active);

-- Execution indexes
CREATE INDEX IF NOT EXISTS idx_executions_status ON test_executions(status);
CREATE INDEX IF NOT EXISTS idx_executions_date ON test_executions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_executions_plan ON test_executions(test_plan_id);
CREATE INDEX IF NOT EXISTS idx_results_execution ON test_results(execution_id);
CREATE INDEX IF NOT EXISTS idx_results_status ON test_results(status);
CREATE INDEX IF NOT EXISTS idx_results_case ON test_results(test_case_id);
CREATE INDEX IF NOT EXISTS idx_step_results_result ON test_step_results(test_result_id);

-- Browser automation indexes
CREATE INDEX IF NOT EXISTS idx_browser_sessions_execution ON browser_sessions(execution_id);
CREATE INDEX IF NOT EXISTS idx_browser_sessions_status ON browser_sessions(status);
CREATE INDEX IF NOT EXISTS idx_page_interactions_session ON page_interactions(session_id);
CREATE INDEX IF NOT EXISTS idx_network_logs_session ON network_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_console_logs_session ON console_logs(session_id);

-- Artifact indexes
CREATE INDEX IF NOT EXISTS idx_artifacts_execution ON test_artifacts(execution_id);
CREATE INDEX IF NOT EXISTS idx_artifacts_result ON test_artifacts(test_result_id);
CREATE INDEX IF NOT EXISTS idx_artifacts_type ON test_artifacts(artifact_type);
CREATE INDEX IF NOT EXISTS idx_artifacts_retention ON test_artifacts(created_at, retention_days);
CREATE INDEX IF NOT EXISTS idx_visual_baselines_case ON visual_baselines(test_case_id);
CREATE INDEX IF NOT EXISTS idx_visual_comparisons_result ON visual_comparisons(test_result_id);

-- Reporting indexes
CREATE INDEX IF NOT EXISTS idx_reports_type ON generated_reports(report_type);
CREATE INDEX IF NOT EXISTS idx_reports_created ON generated_reports(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_metrics_name_time ON test_metrics(metric_name, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_metrics_execution ON test_metrics(execution_id);
CREATE INDEX IF NOT EXISTS idx_performance_result ON performance_metrics(test_result_id);

-- Collaboration indexes
CREATE INDEX IF NOT EXISTS idx_review_sessions_execution ON review_sessions(execution_id);
CREATE INDEX IF NOT EXISTS idx_review_sessions_status ON review_sessions(status);
CREATE INDEX IF NOT EXISTS idx_observations_execution ON human_observations(execution_id);
CREATE INDEX IF NOT EXISTS idx_observations_type ON human_observations(observation_type);

-- System indexes
CREATE INDEX IF NOT EXISTS idx_health_component_time ON system_health(component, checked_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_type_status ON background_jobs(job_type, status);
CREATE INDEX IF NOT EXISTS idx_jobs_scheduled ON background_jobs(scheduled_at) WHERE status = 'pending';

-- ============================================================================
-- VIEWS FOR COMMON QUERIES
-- ============================================================================

-- Test execution summary view
CREATE VIEW IF NOT EXISTS execution_summary AS
SELECT 
    e.id,
    e.test_plan_id,
    tp.name as test_plan_name,
    e.status,
    COUNT(r.id) as total_tests,
    COUNT(CASE WHEN r.status = 'passed' THEN 1 END) as passed_tests,
    COUNT(CASE WHEN r.status = 'failed' THEN 1 END) as failed_tests,
    COUNT(CASE WHEN r.status = 'skipped' THEN 1 END) as skipped_tests,
    ROUND(AVG(r.duration_ms), 2) as avg_duration_ms,
    e.created_at,
    e.started_at,
    e.completed_at,
    e.duration_ms as total_duration_ms
FROM test_executions e
LEFT JOIN test_results r ON e.id = r.execution_id
LEFT JOIN test_plans tp ON e.test_plan_id = tp.id
GROUP BY e.id;

-- Active test plans view
CREATE VIEW IF NOT EXISTS active_test_plans AS
SELECT *
FROM test_plans
WHERE deleted_at IS NULL AND status = 'active';

-- Recent test results view
CREATE VIEW IF NOT EXISTS recent_test_results AS
SELECT 
    r.*,
    tc.name as test_case_name,
    e.test_plan_id,
    tp.name as test_plan_name
FROM test_results r
JOIN test_cases tc ON r.test_case_id = tc.id
JOIN test_executions e ON r.execution_id = e.id
JOIN test_plans tp ON e.test_plan_id = tp.id
ORDER BY r.completed_at DESC;

-- ============================================================================
-- TRIGGERS FOR AUTO-UPDATE TIMESTAMPS
-- ============================================================================

-- Auto-update triggers for updated_at columns
CREATE TRIGGER IF NOT EXISTS users_updated_at 
AFTER UPDATE ON users
FOR EACH ROW
BEGIN
    UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS test_plans_updated_at 
AFTER UPDATE ON test_plans
FOR EACH ROW
BEGIN
    UPDATE test_plans SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS test_cases_updated_at 
AFTER UPDATE ON test_cases
FOR EACH ROW
BEGIN
    UPDATE test_cases SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- ============================================================================
-- INITIAL DATA
-- ============================================================================

-- Default user for desktop application
INSERT OR IGNORE INTO users (username, email, full_name, role) 
VALUES ('admin', 'admin@wintestlab.local', 'Administrator', 'admin');

-- Default environment
INSERT OR IGNORE INTO environments (name, type, base_url) 
VALUES ('Local', 'development', 'http://localhost');

-- Default system configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('app_version', '"1.0.0"', 'Application version'),
('default_browser', '"chromium"', 'Default browser for testing'),
('max_parallel_tests', '4', 'Maximum parallel test execution'),
('screenshot_on_failure', 'true', 'Take screenshot on test failure'),
('artifact_retention_days', '30', 'Default artifact retention period'),
('log_level', '"INFO"', 'Application log level'),
('schema_version', '"1.0.0"', 'Database schema version');

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================

-- Optimize database after schema creation
ANALYZE;

-- Display completion message
SELECT 'WinTestLab v7.0 SQLite database schema created successfully!' as message;