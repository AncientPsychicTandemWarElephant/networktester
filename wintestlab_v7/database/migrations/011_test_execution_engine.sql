-- Migration: 011_test_execution_engine.sql
-- Description: Test Execution Engine schema for WinTestLab v7
-- Date: 2024
-- Sprint 1 Day 11

-- Table: Test execution queue
CREATE TABLE IF NOT EXISTS test_execution_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_id INTEGER NOT NULL,
    test_suite_id INTEGER,
    priority INTEGER DEFAULT 5,
    status VARCHAR(20) DEFAULT 'pending', -- pending, running, completed, failed, cancelled
    scheduled_at DATETIME,
    started_at DATETIME,
    completed_at DATETIME,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    execution_config JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE,
    FOREIGN KEY (test_suite_id) REFERENCES test_suites(id) ON DELETE SET NULL
);

-- Table: Browser sessions for test execution
CREATE TABLE IF NOT EXISTS browser_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id VARCHAR(100) UNIQUE NOT NULL,
    browser_type VARCHAR(20) NOT NULL, -- chrome, firefox, edge, safari
    version VARCHAR(50),
    headless BOOLEAN DEFAULT 0,
    viewport_width INTEGER DEFAULT 1920,
    viewport_height INTEGER DEFAULT 1080,
    user_agent TEXT,
    status VARCHAR(20) DEFAULT 'active', -- active, idle, terminated
    test_execution_id INTEGER,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
    terminated_at DATETIME,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE SET NULL
);

-- Table: Test step executions
CREATE TABLE IF NOT EXISTS test_step_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    step_number INTEGER NOT NULL,
    action_type VARCHAR(50) NOT NULL, -- click, type, navigate, wait, assert, screenshot
    target_selector TEXT,
    input_data TEXT,
    expected_result TEXT,
    actual_result TEXT,
    status VARCHAR(20) NOT NULL, -- pending, running, passed, failed, skipped
    error_message TEXT,
    screenshot_path TEXT,
    execution_time_ms INTEGER,
    started_at DATETIME,
    completed_at DATETIME,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Element interactions
CREATE TABLE IF NOT EXISTS element_interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    step_execution_id INTEGER,
    element_selector TEXT NOT NULL,
    element_type VARCHAR(50),
    element_text TEXT,
    element_value TEXT,
    element_attributes JSON,
    action VARCHAR(50) NOT NULL,
    success BOOLEAN NOT NULL,
    error_details TEXT,
    screenshot_before TEXT,
    screenshot_after TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (step_execution_id) REFERENCES test_step_executions(id) ON DELETE CASCADE
);

-- Table: Dynamic content handlers
CREATE TABLE IF NOT EXISTS dynamic_content_handlers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    handler_name VARCHAR(100) UNIQUE NOT NULL,
    handler_type VARCHAR(50) NOT NULL, -- wait_for_element, wait_for_text, wait_for_ajax, custom
    selector_pattern TEXT,
    wait_condition TEXT,
    max_wait_time_ms INTEGER DEFAULT 30000,
    retry_interval_ms INTEGER DEFAULT 500,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Test validations
CREATE TABLE IF NOT EXISTS test_validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    validation_type VARCHAR(50) NOT NULL, -- element_exists, text_match, value_match, visual_regression
    target_selector TEXT,
    expected_value TEXT,
    actual_value TEXT,
    comparison_operator VARCHAR(20), -- equals, contains, regex, not_equals
    passed BOOLEAN NOT NULL,
    confidence_score FLOAT,
    validation_details JSON,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Parallel execution groups
CREATE TABLE IF NOT EXISTS parallel_execution_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_name VARCHAR(100),
    max_parallel_tests INTEGER DEFAULT 5,
    current_running INTEGER DEFAULT 0,
    total_tests INTEGER,
    completed_tests INTEGER DEFAULT 0,
    failed_tests INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'pending',
    started_at DATETIME,
    completed_at DATETIME,
    execution_config JSON
);

-- Table: Test dependencies
CREATE TABLE IF NOT EXISTS test_dependencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_id INTEGER NOT NULL,
    depends_on_test_id INTEGER NOT NULL,
    dependency_type VARCHAR(20) DEFAULT 'hard', -- hard (must pass), soft (preferred)
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE,
    FOREIGN KEY (depends_on_test_id) REFERENCES tests(id) ON DELETE CASCADE,
    UNIQUE(test_id, depends_on_test_id)
);

-- Table: Retry configurations
CREATE TABLE IF NOT EXISTS retry_configurations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_id INTEGER,
    test_suite_id INTEGER,
    retry_on_failure BOOLEAN DEFAULT 1,
    max_retry_attempts INTEGER DEFAULT 3,
    retry_delay_ms INTEGER DEFAULT 5000,
    exponential_backoff BOOLEAN DEFAULT 0,
    retry_only_on_errors JSON, -- specific error types to retry
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE,
    FOREIGN KEY (test_suite_id) REFERENCES test_suites(id) ON DELETE CASCADE
);

-- Table: Execution metrics
CREATE TABLE IF NOT EXISTS execution_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    total_steps INTEGER,
    passed_steps INTEGER,
    failed_steps INTEGER,
    skipped_steps INTEGER,
    total_duration_ms INTEGER,
    browser_startup_time_ms INTEGER,
    page_load_time_ms INTEGER,
    average_step_time_ms INTEGER,
    memory_usage_mb FLOAT,
    cpu_usage_percent FLOAT,
    network_requests_count INTEGER,
    console_errors_count INTEGER,
    recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_execution_queue_status ON test_execution_queue(status, priority);
CREATE INDEX IF NOT EXISTS idx_browser_sessions_status ON browser_sessions(status);
CREATE INDEX IF NOT EXISTS idx_step_executions_test ON test_step_executions(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_element_interactions_test ON element_interactions(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_validations_test ON test_validations(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_parallel_groups_status ON parallel_execution_groups(status);
CREATE INDEX IF NOT EXISTS idx_test_dependencies ON test_dependencies(test_id);

-- Views for execution monitoring
CREATE VIEW IF NOT EXISTS active_test_executions AS
SELECT 
    tq.id as queue_id,
    t.name as test_name,
    tq.status,
    tq.started_at,
    bs.browser_type,
    bs.session_id
FROM test_execution_queue tq
JOIN tests t ON tq.test_id = t.id
LEFT JOIN browser_sessions bs ON bs.test_execution_id = tq.id
WHERE tq.status IN ('running', 'pending');

CREATE VIEW IF NOT EXISTS execution_success_rate AS
SELECT 
    t.id as test_id,
    t.name as test_name,
    COUNT(te.id) as total_executions,
    SUM(CASE WHEN te.status = 'passed' THEN 1 ELSE 0 END) as passed_count,
    ROUND(CAST(SUM(CASE WHEN te.status = 'passed' THEN 1 ELSE 0 END) AS FLOAT) / COUNT(te.id) * 100, 2) as success_rate
FROM tests t
LEFT JOIN test_executions te ON t.id = te.test_id
GROUP BY t.id, t.name;

-- Sample data for dynamic content handlers
INSERT INTO dynamic_content_handlers (handler_name, handler_type, selector_pattern, wait_condition) VALUES
    ('Wait for page load', 'wait_for_element', 'body', 'document.readyState === "complete"'),
    ('Wait for AJAX', 'wait_for_ajax', NULL, 'jQuery.active === 0'),
    ('Wait for Angular', 'custom', NULL, 'window.getAllAngularTestabilities().every(t => t.isStable())'),
    ('Wait for React', 'custom', NULL, 'document.querySelector("[data-reactroot]") !== null');

-- Trigger to update browser session activity
CREATE TRIGGER IF NOT EXISTS update_browser_activity
AFTER INSERT ON element_interactions
BEGIN
    UPDATE browser_sessions 
    SET last_activity = CURRENT_TIMESTAMP 
    WHERE test_execution_id = NEW.test_execution_id;
END;

-- Trigger to update execution queue on completion
CREATE TRIGGER IF NOT EXISTS update_queue_on_completion
AFTER UPDATE ON test_executions
WHEN NEW.status IN ('passed', 'failed', 'error')
BEGIN
    UPDATE test_execution_queue
    SET status = 'completed',
        completed_at = CURRENT_TIMESTAMP
    WHERE test_id = NEW.test_id
    AND status = 'running';
END;