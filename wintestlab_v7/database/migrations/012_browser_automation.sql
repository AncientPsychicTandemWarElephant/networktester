-- Migration: 012_browser_automation.sql
-- Description: Browser Automation & Playwright Integration schema for WinTestLab v7
-- Date: 2024
-- Sprint 1 Day 12

-- Table: Browser pool management
CREATE TABLE IF NOT EXISTS browser_pool (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    browser_id VARCHAR(100) UNIQUE NOT NULL,
    browser_type VARCHAR(20) NOT NULL, -- chromium, firefox, webkit
    version VARCHAR(50),
    executable_path TEXT,
    is_available BOOLEAN DEFAULT 1,
    is_healthy BOOLEAN DEFAULT 1,
    last_health_check DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    pid INTEGER,
    port INTEGER,
    debug_port INTEGER
);

-- Table: Page objects for automation
CREATE TABLE IF NOT EXISTS page_objects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    page_name VARCHAR(100) UNIQUE NOT NULL,
    url_pattern TEXT,
    selectors JSON, -- {"login_button": "#login", "username": "input[name='user']"}
    wait_conditions JSON,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Element selectors library
CREATE TABLE IF NOT EXISTS element_selectors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    selector_name VARCHAR(100) NOT NULL,
    page_object_id INTEGER,
    selector_type VARCHAR(20), -- css, xpath, text, role, testid
    selector_value TEXT NOT NULL,
    fallback_selectors JSON, -- Array of alternative selectors
    description TEXT,
    is_dynamic BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (page_object_id) REFERENCES page_objects(id) ON DELETE CASCADE
);

-- Table: Browser actions log
CREATE TABLE IF NOT EXISTS browser_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    action_type VARCHAR(50) NOT NULL, -- click, type, select, hover, drag, upload
    target_selector TEXT,
    input_value TEXT,
    options JSON, -- {"force": true, "timeout": 5000}
    success BOOLEAN,
    error_message TEXT,
    duration_ms INTEGER,
    screenshot_path TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Network activity monitoring
CREATE TABLE IF NOT EXISTS network_activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    request_id VARCHAR(100),
    method VARCHAR(10),
    url TEXT,
    status_code INTEGER,
    request_headers JSON,
    response_headers JSON,
    request_body TEXT,
    response_body TEXT,
    duration_ms INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Console logs capture
CREATE TABLE IF NOT EXISTS console_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    log_level VARCHAR(20), -- log, info, warn, error
    message TEXT,
    source VARCHAR(100),
    line_number INTEGER,
    column_number INTEGER,
    stack_trace TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Wait strategies
CREATE TABLE IF NOT EXISTS wait_strategies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    strategy_name VARCHAR(100) UNIQUE NOT NULL,
    strategy_type VARCHAR(50), -- fixed, element_visible, network_idle, dom_stable
    wait_config JSON,
    timeout_ms INTEGER DEFAULT 30000,
    is_default BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Browser contexts (for isolation)
CREATE TABLE IF NOT EXISTS browser_contexts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    context_id VARCHAR(100) UNIQUE NOT NULL,
    browser_id VARCHAR(100) NOT NULL,
    viewport_width INTEGER DEFAULT 1920,
    viewport_height INTEGER DEFAULT 1080,
    user_agent TEXT,
    locale VARCHAR(10),
    timezone VARCHAR(50),
    geolocation JSON,
    permissions JSON,
    cookies JSON,
    local_storage JSON,
    session_storage JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (browser_id) REFERENCES browser_pool(browser_id) ON DELETE CASCADE
);

-- Table: Screenshot management
CREATE TABLE IF NOT EXISTS screenshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER,
    screenshot_type VARCHAR(20), -- full_page, viewport, element
    file_path TEXT NOT NULL,
    file_size INTEGER,
    width INTEGER,
    height INTEGER,
    element_selector TEXT,
    description TEXT,
    captured_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Video recordings
CREATE TABLE IF NOT EXISTS video_recordings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    file_size INTEGER,
    duration_seconds INTEGER,
    fps INTEGER DEFAULT 30,
    resolution VARCHAR(20),
    started_at DATETIME,
    stopped_at DATETIME,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Download tracking
CREATE TABLE IF NOT EXISTS download_tracking (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    file_name TEXT,
    file_path TEXT,
    file_size INTEGER,
    mime_type VARCHAR(100),
    url TEXT,
    started_at DATETIME,
    completed_at DATETIME,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Dialog handling
CREATE TABLE IF NOT EXISTS dialog_handling (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    dialog_type VARCHAR(20), -- alert, confirm, prompt, beforeunload
    message TEXT,
    default_value TEXT,
    action_taken VARCHAR(20), -- accept, dismiss
    input_value TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_browser_pool_available ON browser_pool(is_available, is_healthy);
CREATE INDEX IF NOT EXISTS idx_page_objects_active ON page_objects(is_active);
CREATE INDEX IF NOT EXISTS idx_browser_actions_test ON browser_actions(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_network_activity_test ON network_activity(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_console_logs_test ON console_logs(test_execution_id, log_level);
CREATE INDEX IF NOT EXISTS idx_screenshots_test ON screenshots(test_execution_id);

-- Views for browser monitoring
CREATE VIEW IF NOT EXISTS browser_pool_status AS
SELECT 
    browser_type,
    COUNT(*) as total_browsers,
    SUM(CASE WHEN is_available = 1 THEN 1 ELSE 0 END) as available,
    SUM(CASE WHEN is_healthy = 1 THEN 1 ELSE 0 END) as healthy
FROM browser_pool
GROUP BY browser_type;

CREATE VIEW IF NOT EXISTS recent_browser_errors AS
SELECT 
    ba.test_execution_id,
    ba.action_type,
    ba.error_message,
    ba.timestamp,
    te.test_id,
    t.name as test_name
FROM browser_actions ba
JOIN test_executions te ON ba.test_execution_id = te.id
JOIN tests t ON te.test_id = t.id
WHERE ba.success = 0
AND ba.timestamp > datetime('now', '-1 hour')
ORDER BY ba.timestamp DESC;

-- Sample wait strategies
INSERT INTO wait_strategies (strategy_name, strategy_type, wait_config, timeout_ms, is_default) VALUES
    ('Default Wait', 'element_visible', '{"state": "visible"}', 30000, 1),
    ('Network Idle', 'network_idle', '{"idleTime": 500}', 30000, 0),
    ('DOM Stable', 'dom_stable', '{"stableTime": 500}', 30000, 0),
    ('Quick Wait', 'fixed', '{"duration": 1000}', 1000, 0),
    ('Long Wait', 'fixed', '{"duration": 60000}', 60000, 0);

-- Sample page objects
INSERT INTO page_objects (page_name, url_pattern, selectors) VALUES
    ('Login Page', '*/login', '{"username": "#username", "password": "#password", "submit": "button[type=submit]"}'),
    ('Dashboard', '*/dashboard', '{"menu": ".sidebar", "content": ".main-content", "logout": "#logout"}'),
    ('Test Results', '*/results', '{"table": ".results-table", "filter": ".filter-input", "export": "#export-btn"}');

-- Trigger to update page object timestamp
CREATE TRIGGER IF NOT EXISTS update_page_object_timestamp
AFTER UPDATE ON page_objects
BEGIN
    UPDATE page_objects SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;