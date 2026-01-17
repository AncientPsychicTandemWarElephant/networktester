-- Migration: 005_browser_automation.sql
-- Description: Day 5 Sprint 1 - Browser Automation & Test Execution Module
-- Author: Database Administrator  
-- Date: 2025-09-14
-- Version: 1.4.0

BEGIN TRANSACTION;

-- ============================================================================
-- BROWSER POOL CONFIGURATION TABLE
-- ============================================================================
-- Browser pool configuration for managing browser instances with Playwright

CREATE TABLE IF NOT EXISTS browser_pool_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Pool identification
    pool_name TEXT NOT NULL UNIQUE,
    browser_type TEXT NOT NULL CHECK (
        browser_type IN ('chromium', 'firefox', 'webkit', 'chrome', 'edge')
    ),
    
    -- Pool configuration
    max_instances INTEGER NOT NULL DEFAULT 5 CHECK (max_instances > 0),
    launch_options TEXT, -- JSON configuration for browser launch options
    is_active INTEGER NOT NULL DEFAULT 1,
    
    -- Pool management settings
    idle_timeout_ms INTEGER DEFAULT 60000, -- 1 minute
    startup_timeout_ms INTEGER DEFAULT 30000, -- 30 seconds
    health_check_interval_ms INTEGER DEFAULT 10000, -- 10 seconds
    
    -- Resource limits
    memory_limit_mb INTEGER DEFAULT 1024,
    cpu_limit_percent INTEGER DEFAULT 80,
    concurrent_limit INTEGER DEFAULT 3,
    
    -- Pool metadata
    description TEXT,
    tags TEXT, -- Comma-separated tags
    environment_specific INTEGER DEFAULT 0,
    
    -- Audit fields
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER,
    
    -- Foreign keys
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- ENHANCED BROWSER SESSIONS TABLE
-- ============================================================================
-- We need to add new fields to the existing browser_sessions table for Day 5

-- Add new columns to browser_sessions for Playwright support
ALTER TABLE browser_sessions ADD COLUMN session_id TEXT;
ALTER TABLE browser_sessions ADD COLUMN last_activity DATETIME;
ALTER TABLE browser_sessions ADD COLUMN configuration TEXT; -- JSON config
ALTER TABLE browser_sessions ADD COLUMN metadata TEXT; -- JSON metadata
ALTER TABLE browser_sessions ADD COLUMN pool_config_id INTEGER;
ALTER TABLE browser_sessions ADD COLUMN context_id TEXT; -- Browser context ID
ALTER TABLE browser_sessions ADD COLUMN page_count INTEGER DEFAULT 0;
ALTER TABLE browser_sessions ADD COLUMN error_count INTEGER DEFAULT 0;
ALTER TABLE browser_sessions ADD COLUMN last_error TEXT;

-- Add foreign key reference (SQLite doesn't support adding FK constraints directly)
-- We'll handle this with triggers for referential integrity

-- ============================================================================
-- TEST EXECUTION SESSIONS TABLE
-- ============================================================================
-- Track test execution sessions with browser automation

CREATE TABLE IF NOT EXISTS test_execution_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Session identification
    session_id TEXT NOT NULL UNIQUE,
    
    -- Test association
    test_case_id INTEGER NOT NULL,
    test_suite_id INTEGER, -- Optional test suite reference
    browser_session_id INTEGER NOT NULL,
    
    -- Execution details
    status TEXT NOT NULL DEFAULT 'pending' CHECK (
        status IN ('pending', 'running', 'passed', 'failed', 'error', 'timeout', 'cancelled', 'skipped')
    ),
    
    -- Timing information
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME,
    duration_ms INTEGER,
    
    -- Error handling
    error_message TEXT,
    error_stack TEXT,
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    
    -- Test context
    test_environment TEXT,
    base_url TEXT,
    test_data TEXT, -- JSON test data
    configuration TEXT, -- JSON execution configuration
    
    -- Results and metrics
    steps_total INTEGER DEFAULT 0,
    steps_passed INTEGER DEFAULT 0,
    steps_failed INTEGER DEFAULT 0,
    steps_skipped INTEGER DEFAULT 0,
    
    -- Evidence collection
    screenshots_captured INTEGER DEFAULT 0,
    videos_recorded INTEGER DEFAULT 0,
    har_files_created INTEGER DEFAULT 0,
    logs_collected INTEGER DEFAULT 0,
    
    -- Performance tracking
    page_loads INTEGER DEFAULT 0,
    network_requests INTEGER DEFAULT 0,
    console_errors INTEGER DEFAULT 0,
    js_exceptions INTEGER DEFAULT 0,
    
    -- Metadata
    metadata TEXT, -- JSON additional data
    tags TEXT, -- Comma-separated tags
    
    -- Audit fields
    created_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
    FOREIGN KEY (test_suite_id) REFERENCES test_plans(id) ON DELETE SET NULL,
    FOREIGN KEY (browser_session_id) REFERENCES browser_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- TEST EXECUTION STEPS TABLE
-- ============================================================================
-- Track individual test step execution with detailed information

CREATE TABLE IF NOT EXISTS test_execution_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Step association
    execution_session_id INTEGER NOT NULL,
    step_number INTEGER NOT NULL,
    
    -- Step details
    step_type TEXT NOT NULL CHECK (
        step_type IN ('navigate', 'click', 'type', 'wait', 'assert', 'extract', 'screenshot', 'scroll', 'hover', 'select', 'upload', 'download', 'custom')
    ),
    step_name TEXT,
    step_description TEXT,
    
    -- Target information
    target_selector TEXT,
    target_type TEXT CHECK (
        target_type IN ('css', 'xpath', 'id', 'class', 'name', 'tag', 'text', 'placeholder', 'label', 'role', 'data-testid')
    ),
    target_element_info TEXT, -- JSON element details
    
    -- Action data
    action_data TEXT, -- JSON data for the action (input values, assertions, etc.)
    expected_result TEXT,
    actual_result TEXT,
    
    -- Step execution
    status TEXT NOT NULL DEFAULT 'pending' CHECK (
        status IN ('pending', 'running', 'passed', 'failed', 'error', 'skipped', 'timeout')
    ),
    
    -- Timing
    executed_at DATETIME,
    duration_ms INTEGER,
    wait_time_ms INTEGER DEFAULT 0,
    
    -- Evidence
    screenshot_path TEXT,
    screenshot_before_path TEXT,
    screenshot_after_path TEXT,
    video_segment_path TEXT,
    
    -- Error information
    error_message TEXT,
    error_type TEXT,
    error_stack TEXT,
    retry_attempt INTEGER DEFAULT 0,
    
    -- Element interaction details
    element_found INTEGER, -- 1 if element was found, 0 if not
    element_visible INTEGER, -- 1 if element was visible
    element_enabled INTEGER, -- 1 if element was enabled
    element_text TEXT, -- Text content of element
    element_attributes TEXT, -- JSON element attributes
    
    -- Performance metrics
    network_activity_start INTEGER DEFAULT 0,
    network_activity_end INTEGER DEFAULT 0,
    dom_mutations INTEGER DEFAULT 0,
    style_recalculations INTEGER DEFAULT 0,
    
    -- Validation results
    validation_rules TEXT, -- JSON validation rules applied
    validation_results TEXT, -- JSON validation results
    
    -- Metadata
    metadata TEXT, -- JSON additional step data
    tags TEXT, -- Comma-separated tags
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (execution_session_id) REFERENCES test_execution_sessions(id) ON DELETE CASCADE
);

-- ============================================================================
-- TEST EVIDENCE TABLE
-- ============================================================================
-- Evidence collection (screenshots, videos, HAR files, logs)

CREATE TABLE IF NOT EXISTS test_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Evidence association
    execution_session_id INTEGER NOT NULL,
    step_id INTEGER, -- Optional - if evidence is step-specific
    
    -- Evidence details
    evidence_type TEXT NOT NULL CHECK (
        evidence_type IN ('screenshot', 'video', 'har', 'log', 'trace', 'network', 'console', 'performance', 'coverage', 'heap_snapshot', 'timeline', 'pdf')
    ),
    evidence_subtype TEXT, -- Additional classification (e.g., 'error_screenshot', 'full_page', 'element_only')
    
    -- File information
    file_path TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_size INTEGER,
    file_extension TEXT,
    mime_type TEXT,
    
    -- Content details
    content_hash TEXT, -- For deduplication
    thumbnail_path TEXT, -- For visual evidence
    
    -- Capture context
    captured_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    capture_trigger TEXT, -- What triggered the evidence capture
    page_url TEXT,
    page_title TEXT,
    viewport_size TEXT, -- JSON {width, height}
    device_info TEXT, -- JSON device/browser info
    
    -- Evidence metadata
    description TEXT,
    annotations TEXT, -- JSON annotations/markups
    quality_score REAL, -- Evidence quality metric (0-1)
    relevance_score REAL, -- Relevance to test failure (0-1)
    
    -- Processing status
    processing_status TEXT DEFAULT 'raw' CHECK (
        processing_status IN ('raw', 'processing', 'processed', 'compressed', 'archived', 'deleted')
    ),
    processed_at DATETIME,
    
    -- Storage management
    storage_tier TEXT DEFAULT 'hot' CHECK (
        storage_tier IN ('hot', 'warm', 'cold', 'archived')
    ),
    retention_policy TEXT, -- JSON retention configuration
    expiry_date DATETIME,
    
    -- Analysis results
    analysis_results TEXT, -- JSON analysis data (e.g., OCR text, object detection)
    ai_insights TEXT, -- JSON AI-generated insights
    similarity_hash TEXT, -- For visual similarity detection
    
    -- Metadata
    metadata TEXT, -- JSON additional evidence data
    tags TEXT, -- Comma-separated tags
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (execution_session_id) REFERENCES test_execution_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (step_id) REFERENCES test_execution_steps(id) ON DELETE SET NULL
);

-- ============================================================================
-- AUTOMATION CONFIG TABLE
-- ============================================================================
-- Browser automation configuration presets

CREATE TABLE IF NOT EXISTS automation_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Configuration identification
    config_name TEXT NOT NULL UNIQUE,
    description TEXT,
    
    -- Browser configuration
    browser_type TEXT NOT NULL CHECK (
        browser_type IN ('chromium', 'firefox', 'webkit', 'chrome', 'edge')
    ),
    browser_channel TEXT, -- stable, beta, dev, canary
    browser_executable_path TEXT,
    
    -- Viewport configuration
    viewport_width INTEGER DEFAULT 1280,
    viewport_height INTEGER DEFAULT 720,
    device_scale_factor REAL DEFAULT 1.0,
    is_mobile INTEGER DEFAULT 0,
    has_touch INTEGER DEFAULT 0,
    
    -- Execution settings
    headless INTEGER DEFAULT 1,
    slow_mo_ms INTEGER DEFAULT 0, -- Slow down operations
    timeout_ms INTEGER DEFAULT 30000,
    navigation_timeout_ms INTEGER DEFAULT 30000,
    
    -- Recording and evidence
    record_video INTEGER DEFAULT 0,
    video_size TEXT, -- JSON {width, height}
    video_fps INTEGER DEFAULT 25,
    record_har INTEGER DEFAULT 0,
    screenshot_on_failure INTEGER DEFAULT 1,
    screenshot_mode TEXT DEFAULT 'viewport' CHECK (
        screenshot_mode IN ('viewport', 'fullPage')
    ),
    
    -- Network and proxy
    proxy_server TEXT,
    proxy_username TEXT,
    proxy_password TEXT,
    ignore_https_errors INTEGER DEFAULT 0,
    
    -- Permissions and features
    permissions TEXT, -- JSON array of permissions
    geolocation TEXT, -- JSON {latitude, longitude}
    locale TEXT DEFAULT 'en-US',
    timezone TEXT DEFAULT 'UTC',
    color_scheme TEXT CHECK (color_scheme IN ('light', 'dark', 'no-preference')),
    
    -- Advanced settings
    args TEXT, -- JSON array of browser arguments
    env TEXT, -- JSON environment variables
    downloads_path TEXT,
    user_data_dir TEXT,
    
    -- Performance settings
    cpu_throttling_rate INTEGER DEFAULT 1, -- 1 = no throttling
    network_throttling TEXT, -- JSON network throttling config
    memory_limit_mb INTEGER,
    
    -- Testing features
    accept_downloads INTEGER DEFAULT 0,
    bypass_csp INTEGER DEFAULT 0,
    java_script_enabled INTEGER DEFAULT 1,
    offline INTEGER DEFAULT 0,
    
    -- Retry and reliability
    retry_on_failure INTEGER DEFAULT 1,
    retry_count INTEGER DEFAULT 3,
    retry_delay_ms INTEGER DEFAULT 1000,
    
    -- Custom settings
    settings TEXT, -- JSON for additional custom settings
    
    -- Usage tracking
    usage_count INTEGER DEFAULT 0,
    last_used_at DATETIME,
    success_rate REAL DEFAULT 0.0,
    
    -- Metadata
    tags TEXT, -- Comma-separated tags
    environment_compatibility TEXT, -- JSON array of compatible environments
    test_type_compatibility TEXT, -- JSON array of compatible test types
    
    -- Status
    is_active INTEGER DEFAULT 1,
    is_default INTEGER DEFAULT 0,
    
    -- Audit fields
    created_by INTEGER,
    updated_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- INDEXES FOR PERFORMANCE OPTIMIZATION
-- ============================================================================

-- Browser pool configuration indexes
CREATE INDEX IF NOT EXISTS idx_browser_pool_config_name ON browser_pool_config(pool_name);
CREATE INDEX IF NOT EXISTS idx_browser_pool_config_type ON browser_pool_config(browser_type);
CREATE INDEX IF NOT EXISTS idx_browser_pool_config_active ON browser_pool_config(is_active) WHERE is_active = 1;

-- Enhanced browser sessions indexes
CREATE INDEX IF NOT EXISTS idx_browser_sessions_session_id ON browser_sessions(session_id) WHERE session_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_browser_sessions_last_activity ON browser_sessions(last_activity DESC) WHERE last_activity IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_browser_sessions_pool_config ON browser_sessions(pool_config_id) WHERE pool_config_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_browser_sessions_status_type ON browser_sessions(status, browser_type);

-- Test execution sessions indexes
CREATE INDEX IF NOT EXISTS idx_test_execution_sessions_session_id ON test_execution_sessions(session_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_sessions_test_case ON test_execution_sessions(test_case_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_sessions_browser ON test_execution_sessions(browser_session_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_sessions_status ON test_execution_sessions(status);
CREATE INDEX IF NOT EXISTS idx_test_execution_sessions_started ON test_execution_sessions(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_execution_sessions_completed ON test_execution_sessions(completed_at DESC) WHERE completed_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_execution_sessions_duration ON test_execution_sessions(duration_ms DESC) WHERE duration_ms IS NOT NULL;

-- Test execution steps indexes
CREATE INDEX IF NOT EXISTS idx_test_execution_steps_session ON test_execution_steps(execution_session_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_steps_number ON test_execution_steps(execution_session_id, step_number);
CREATE INDEX IF NOT EXISTS idx_test_execution_steps_type ON test_execution_steps(step_type);
CREATE INDEX IF NOT EXISTS idx_test_execution_steps_status ON test_execution_steps(status);
CREATE INDEX IF NOT EXISTS idx_test_execution_steps_executed ON test_execution_steps(executed_at DESC) WHERE executed_at IS NOT NULL;

-- Test evidence indexes
CREATE INDEX IF NOT EXISTS idx_test_evidence_session ON test_evidence(execution_session_id);
CREATE INDEX IF NOT EXISTS idx_test_evidence_step ON test_evidence(step_id) WHERE step_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_evidence_type ON test_evidence(evidence_type);
CREATE INDEX IF NOT EXISTS idx_test_evidence_captured ON test_evidence(captured_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_evidence_file_path ON test_evidence(file_path);
CREATE INDEX IF NOT EXISTS idx_test_evidence_hash ON test_evidence(content_hash) WHERE content_hash IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_evidence_storage_tier ON test_evidence(storage_tier, created_at);
CREATE INDEX IF NOT EXISTS idx_test_evidence_processing ON test_evidence(processing_status) WHERE processing_status != 'processed';

-- Automation config indexes
CREATE INDEX IF NOT EXISTS idx_automation_config_name ON automation_config(config_name);
CREATE INDEX IF NOT EXISTS idx_automation_config_browser ON automation_config(browser_type);
CREATE INDEX IF NOT EXISTS idx_automation_config_active ON automation_config(is_active) WHERE is_active = 1;
CREATE INDEX IF NOT EXISTS idx_automation_config_default ON automation_config(is_default) WHERE is_default = 1;
CREATE INDEX IF NOT EXISTS idx_automation_config_usage ON automation_config(usage_count DESC, success_rate DESC);

-- Composite indexes for common queries
CREATE INDEX IF NOT EXISTS idx_test_execution_sessions_test_status ON test_execution_sessions(test_case_id, status, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_execution_steps_session_status ON test_execution_steps(execution_session_id, status, step_number);
CREATE INDEX IF NOT EXISTS idx_test_evidence_session_type ON test_evidence(execution_session_id, evidence_type, captured_at DESC);

-- ============================================================================
-- TRIGGERS FOR DATA INTEGRITY AND AUTOMATION
-- ============================================================================

-- Auto-update browser_sessions last_activity when referenced
CREATE TRIGGER IF NOT EXISTS browser_sessions_update_activity
AFTER INSERT ON test_execution_sessions
FOR EACH ROW
BEGIN
    UPDATE browser_sessions 
    SET last_activity = CURRENT_TIMESTAMP,
        page_count = page_count + 1
    WHERE id = NEW.browser_session_id;
END;

-- Update test_execution_sessions statistics when steps are added/updated
CREATE TRIGGER IF NOT EXISTS test_execution_sessions_step_stats_insert
AFTER INSERT ON test_execution_steps
FOR EACH ROW
BEGIN
    UPDATE test_execution_sessions 
    SET steps_total = steps_total + 1,
        steps_passed = steps_passed + CASE WHEN NEW.status = 'passed' THEN 1 ELSE 0 END,
        steps_failed = steps_failed + CASE WHEN NEW.status = 'failed' THEN 1 ELSE 0 END,
        steps_skipped = steps_skipped + CASE WHEN NEW.status = 'skipped' THEN 1 ELSE 0 END,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.execution_session_id;
END;

CREATE TRIGGER IF NOT EXISTS test_execution_sessions_step_stats_update
AFTER UPDATE OF status ON test_execution_steps
FOR EACH ROW
WHEN OLD.status != NEW.status
BEGIN
    UPDATE test_execution_sessions 
    SET steps_passed = steps_passed + 
            CASE WHEN NEW.status = 'passed' THEN 1 ELSE 0 END -
            CASE WHEN OLD.status = 'passed' THEN 1 ELSE 0 END,
        steps_failed = steps_failed + 
            CASE WHEN NEW.status = 'failed' THEN 1 ELSE 0 END -
            CASE WHEN OLD.status = 'failed' THEN 1 ELSE 0 END,
        steps_skipped = steps_skipped + 
            CASE WHEN NEW.status = 'skipped' THEN 1 ELSE 0 END -
            CASE WHEN OLD.status = 'skipped' THEN 1 ELSE 0 END,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.execution_session_id;
END;

-- Update evidence counters
CREATE TRIGGER IF NOT EXISTS test_execution_sessions_evidence_counter
AFTER INSERT ON test_evidence
FOR EACH ROW
BEGIN
    UPDATE test_execution_sessions 
    SET screenshots_captured = screenshots_captured + 
            CASE WHEN NEW.evidence_type = 'screenshot' THEN 1 ELSE 0 END,
        videos_recorded = videos_recorded + 
            CASE WHEN NEW.evidence_type = 'video' THEN 1 ELSE 0 END,
        har_files_created = har_files_created + 
            CASE WHEN NEW.evidence_type = 'har' THEN 1 ELSE 0 END,
        logs_collected = logs_collected + 
            CASE WHEN NEW.evidence_type IN ('log', 'console', 'network') THEN 1 ELSE 0 END,
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.execution_session_id;
END;

-- Auto-calculate duration when execution completes
CREATE TRIGGER IF NOT EXISTS test_execution_sessions_calculate_duration
AFTER UPDATE OF completed_at ON test_execution_sessions
FOR EACH ROW
WHEN NEW.completed_at IS NOT NULL AND OLD.completed_at IS NULL
BEGIN
    UPDATE test_execution_sessions 
    SET duration_ms = CAST((julianday(NEW.completed_at) - julianday(NEW.started_at)) * 86400000 AS INTEGER),
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.id;
END;

-- Update automation config usage statistics
CREATE TRIGGER IF NOT EXISTS automation_config_usage_tracking
AFTER INSERT ON test_execution_sessions
FOR EACH ROW
WHEN NEW.configuration IS NOT NULL
BEGIN
    UPDATE automation_config 
    SET usage_count = usage_count + 1,
        last_used_at = CURRENT_TIMESTAMP
    WHERE config_name = json_extract(NEW.configuration, '$.config_name');
END;

-- Auto-update timestamps for automation_config
CREATE TRIGGER IF NOT EXISTS automation_config_updated_at 
AFTER UPDATE ON automation_config
FOR EACH ROW
BEGIN
    UPDATE automation_config SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Ensure only one default automation config per browser type
CREATE TRIGGER IF NOT EXISTS automation_config_single_default_insert
AFTER INSERT ON automation_config
FOR EACH ROW
WHEN NEW.is_default = 1
BEGIN
    UPDATE automation_config 
    SET is_default = 0 
    WHERE browser_type = NEW.browser_type 
      AND id != NEW.id 
      AND is_default = 1;
END;

CREATE TRIGGER IF NOT EXISTS automation_config_single_default_update
AFTER UPDATE OF is_default ON automation_config
FOR EACH ROW
WHEN NEW.is_default = 1 AND OLD.is_default = 0
BEGIN
    UPDATE automation_config 
    SET is_default = 0 
    WHERE browser_type = NEW.browser_type 
      AND id != NEW.id 
      AND is_default = 1;
END;

-- ============================================================================
-- SAMPLE DATA AND INITIAL CONFIGURATION
-- ============================================================================

-- Default browser pool configurations
INSERT OR IGNORE INTO browser_pool_config (
    pool_name, browser_type, max_instances, launch_options, description, created_by
) VALUES
('chrome-headless-pool', 'chromium', 3, 
 '{"headless": true, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}',
 'Default headless Chrome pool for automated testing', 1),

('chrome-headed-pool', 'chromium', 2,
 '{"headless": false, "slowMo": 100, "args": ["--start-maximized"]}',
 'Headed Chrome pool for debugging and development', 1),

('firefox-pool', 'firefox', 2,
 '{"headless": true, "args": ["--no-first-run"]}',
 'Firefox automation pool', 1),

('webkit-pool', 'webkit', 2,
 '{"headless": true}',
 'WebKit (Safari) automation pool', 1);

-- Default automation configurations
INSERT OR IGNORE INTO automation_config (
    config_name, description, browser_type, viewport_width, viewport_height,
    headless, record_video, record_har, screenshot_on_failure, timeout_ms,
    slow_mo_ms, settings, is_default, created_by
) VALUES
('default-chrome-headless', 'Default Chrome headless configuration', 'chromium', 
 1280, 720, 1, 0, 1, 1, 30000, 0,
 '{"ignoreHTTPSErrors": true, "waitUntil": "networkidle"}', 1, 1),

('debug-chrome-headed', 'Chrome configuration for debugging', 'chromium',
 1920, 1080, 0, 1, 1, 1, 60000, 500,
 '{"devtools": true, "ignoreHTTPSErrors": true}', 0, 1),

('mobile-chrome', 'Mobile Chrome simulation', 'chromium',
 375, 667, 1, 0, 0, 1, 30000, 0,
 '{"isMobile": true, "hasTouch": true, "deviceScaleFactor": 2}', 0, 1),

('default-firefox', 'Default Firefox configuration', 'firefox',
 1280, 720, 1, 0, 1, 1, 30000, 0,
 '{"ignoreHTTPSErrors": true}', 1, 1),

('performance-testing', 'Configuration optimized for performance testing', 'chromium',
 1280, 720, 1, 0, 1, 0, 60000, 0,
 '{"ignoreHTTPSErrors": true, "waitUntil": "networkidle", "throttleCPU": 4}', 0, 1);

-- Update browser_sessions to make session_id unique where not null
CREATE UNIQUE INDEX IF NOT EXISTS idx_browser_sessions_session_id_unique 
ON browser_sessions(session_id) WHERE session_id IS NOT NULL;

-- System configuration for browser automation
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('browser_pool_cleanup_interval_ms', '300000', 'Interval for cleaning up idle browser instances (5 minutes)'),
('browser_session_timeout_ms', '1800000', 'Browser session timeout (30 minutes)'),
('evidence_retention_days', '30', 'Days to retain test evidence files'),
('evidence_compression_enabled', 'true', 'Enable compression for large evidence files'),
('screenshot_quality', '80', 'JPEG quality for screenshots (0-100)'),
('video_recording_enabled', 'true', 'Enable video recording for failed tests'),
('har_recording_enabled', 'true', 'Enable HAR file recording for network analysis'),
('parallel_execution_limit', '5', 'Maximum parallel test executions'),
('evidence_storage_path', '/tmp/wintestlab_evidence', 'Base path for storing test evidence'),
('browser_automation_enabled', 'true', 'Master switch for browser automation features');

-- Record migration completion
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'migration_005_applied', 
    'true', 
    'Day 5 browser automation and test execution migration applied - Browser pools, execution sessions, steps, evidence, and automation config',
    CURRENT_TIMESTAMP
);

-- Update schema version
UPDATE system_config 
SET value = '"1.4.0"', updated_at = CURRENT_TIMESTAMP
WHERE key = 'schema_version';

COMMIT;

-- ============================================================================
-- POST-MIGRATION OPTIMIZATION
-- ============================================================================

-- Analyze new tables for query optimization
ANALYZE browser_pool_config;
ANALYZE test_execution_sessions;
ANALYZE test_execution_steps;
ANALYZE test_evidence;
ANALYZE automation_config;

-- Update statistics for all tables
ANALYZE;

-- Display completion message
SELECT 'Migration 005: Day 5 Browser Automation & Test Execution completed successfully!' as message,
       'Added browser pool config, enhanced browser sessions, execution sessions, steps, evidence, and automation config tables' as details;