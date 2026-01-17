-- Migration: 003_day3_enhancements.sql
-- Description: Day 3 Sprint 1 enhancements - ValidationRules, ScreenshotArtifacts, Performance Optimization
-- Author: Database Administrator
-- Date: 2025-09-14
-- Version: 1.2.0

BEGIN TRANSACTION;

-- ============================================================================
-- VALIDATION RULES TABLE
-- ============================================================================
-- Validation rule definitions, thresholds, conditions, rule templates, and custom validators

CREATE TABLE IF NOT EXISTS validation_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Basic rule information
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    rule_type TEXT NOT NULL CHECK (rule_type IN ('element', 'visual', 'performance', 'content', 'behavior', 'custom')),
    category TEXT NOT NULL DEFAULT 'general',
    
    -- Rule configuration
    selector TEXT, -- CSS selector or identifier for element-based rules
    validation_logic TEXT NOT NULL, -- JSON configuration for validation logic
    expected_value TEXT, -- Expected value or state
    threshold_config TEXT, -- JSON configuration for thresholds (min, max, tolerance)
    
    -- Rule template and reusability
    is_template INTEGER DEFAULT 0, -- 0 = specific rule, 1 = reusable template
    template_variables TEXT, -- JSON array of variable names for templates
    parent_template_id INTEGER, -- Reference to template if this is an instance
    
    -- Custom validation code
    custom_validator_code TEXT, -- Python/JavaScript code for custom validations
    validation_function TEXT, -- Name of validation function
    
    -- Rule execution settings
    is_active INTEGER DEFAULT 1,
    retry_count INTEGER DEFAULT 0,
    timeout_seconds INTEGER DEFAULT 30,
    execution_order INTEGER DEFAULT 0,
    
    -- Failure handling
    failure_action TEXT DEFAULT 'continue' CHECK (failure_action IN ('continue', 'stop', 'retry', 'skip_remaining')),
    failure_severity TEXT DEFAULT 'medium' CHECK (failure_severity IN ('critical', 'high', 'medium', 'low', 'info')),
    
    -- Usage tracking
    usage_count INTEGER DEFAULT 0,
    last_used_at DATETIME,
    success_rate REAL DEFAULT 0.0,
    
    -- Audit fields
    created_by INTEGER,
    updated_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (parent_template_id) REFERENCES validation_rules(id) ON DELETE SET NULL,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- SCREENSHOT ARTIFACTS TABLE
-- ============================================================================
-- Screenshot storage paths, metadata, timestamps, comparison baselines, and visual diff results

CREATE TABLE IF NOT EXISTS screenshot_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Basic artifact information
    name TEXT NOT NULL,
    description TEXT,
    
    -- File storage information
    file_path TEXT NOT NULL, -- Absolute path to screenshot file
    relative_path TEXT, -- Relative path for portability
    file_size INTEGER,
    image_format TEXT DEFAULT 'png' CHECK (image_format IN ('png', 'jpg', 'jpeg', 'webp', 'bmp')),
    image_quality INTEGER DEFAULT 90, -- For lossy formats
    
    -- Image properties
    width INTEGER,
    height INTEGER,
    color_depth INTEGER,
    has_alpha INTEGER DEFAULT 0,
    image_hash TEXT, -- Perceptual hash for duplicate detection
    
    -- Context and associations
    execution_id INTEGER,
    test_result_id INTEGER,
    test_step_id INTEGER,
    browser_session_id INTEGER,
    page_url TEXT,
    element_selector TEXT, -- If screenshot is of specific element
    
    -- Screenshot type and purpose
    screenshot_type TEXT NOT NULL DEFAULT 'full_page' CHECK (
        screenshot_type IN ('full_page', 'viewport', 'element', 'comparison_baseline', 'comparison_actual', 'diff_result')
    ),
    capture_method TEXT DEFAULT 'automatic' CHECK (capture_method IN ('automatic', 'manual', 'on_failure', 'scheduled')),
    
    -- Visual comparison data
    baseline_id INTEGER, -- Reference to baseline screenshot
    comparison_result TEXT, -- JSON with comparison metrics
    diff_percentage REAL, -- Percentage difference from baseline
    similarity_score REAL, -- Similarity score (0.0 to 1.0)
    has_differences INTEGER DEFAULT 0,
    difference_regions TEXT, -- JSON array of different regions
    
    -- Comparison thresholds
    pixel_threshold INTEGER DEFAULT 0, -- Pixel-level difference threshold
    region_threshold REAL DEFAULT 0.01, -- Region-based difference threshold
    
    -- Visual analysis metadata
    dominant_colors TEXT, -- JSON array of dominant colors
    brightness_average REAL,
    contrast_ratio REAL,
    text_regions TEXT, -- JSON array of detected text regions
    ui_elements TEXT, -- JSON array of detected UI elements
    
    -- Storage and retention
    storage_location TEXT DEFAULT 'local' CHECK (storage_location IN ('local', 's3', 'gcs', 'azure')),
    retention_policy TEXT DEFAULT 'default',
    auto_cleanup_after DATETIME,
    is_archived INTEGER DEFAULT 0,
    archive_path TEXT,
    
    -- Tags and categorization
    tags TEXT, -- Comma-separated tags
    test_phase TEXT CHECK (test_phase IN ('setup', 'execution', 'validation', 'teardown', 'comparison')),
    importance_level TEXT DEFAULT 'normal' CHECK (importance_level IN ('critical', 'high', 'normal', 'low')),
    
    -- Audit and tracking
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    accessed_count INTEGER DEFAULT 0,
    last_accessed_at DATETIME,
    
    -- Foreign keys
    FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id) ON DELETE CASCADE,
    FOREIGN KEY (browser_session_id) REFERENCES browser_sessions(id) ON DELETE SET NULL,
    FOREIGN KEY (baseline_id) REFERENCES screenshot_artifacts(id) ON DELETE SET NULL
);

-- ============================================================================
-- PERFORMANCE INDEXES FOR OPTIMIZATION
-- ============================================================================

-- Validation Rules indexes
CREATE INDEX IF NOT EXISTS idx_validation_rules_type ON validation_rules(rule_type);
CREATE INDEX IF NOT EXISTS idx_validation_rules_category ON validation_rules(category);
CREATE INDEX IF NOT EXISTS idx_validation_rules_active ON validation_rules(is_active) WHERE is_active = 1;
CREATE INDEX IF NOT EXISTS idx_validation_rules_template ON validation_rules(is_template) WHERE is_template = 1;
CREATE INDEX IF NOT EXISTS idx_validation_rules_parent ON validation_rules(parent_template_id) WHERE parent_template_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_validation_rules_usage ON validation_rules(usage_count DESC, last_used_at DESC);
CREATE INDEX IF NOT EXISTS idx_validation_rules_success_rate ON validation_rules(success_rate DESC) WHERE success_rate > 0;

-- Composite indexes for common validation rule queries
CREATE INDEX IF NOT EXISTS idx_validation_rules_type_active ON validation_rules(rule_type, is_active) WHERE is_active = 1;
CREATE INDEX IF NOT EXISTS idx_validation_rules_category_type ON validation_rules(category, rule_type);

-- Screenshot Artifacts indexes
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_execution ON screenshot_artifacts(execution_id);
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_test_result ON screenshot_artifacts(test_result_id);
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_browser_session ON screenshot_artifacts(browser_session_id);
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_type ON screenshot_artifacts(screenshot_type);
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_baseline ON screenshot_artifacts(baseline_id) WHERE baseline_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_hash ON screenshot_artifacts(image_hash) WHERE image_hash IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_created ON screenshot_artifacts(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_size ON screenshot_artifacts(file_size DESC);
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_differences ON screenshot_artifacts(has_differences) WHERE has_differences = 1;

-- Composite indexes for screenshot queries
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_execution_type ON screenshot_artifacts(execution_id, screenshot_type);
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_type_created ON screenshot_artifacts(screenshot_type, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_screenshot_artifacts_comparison ON screenshot_artifacts(baseline_id, diff_percentage) WHERE baseline_id IS NOT NULL;

-- Enhanced indexes for existing tables (performance optimization)
-- Test Results performance indexes
CREATE INDEX IF NOT EXISTS idx_test_results_status_started ON test_results(status, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_results_execution_status ON test_results(execution_id, status);
CREATE INDEX IF NOT EXISTS idx_test_results_duration ON test_results(duration_ms DESC) WHERE duration_ms IS NOT NULL;

-- Test Executions performance indexes
CREATE INDEX IF NOT EXISTS idx_test_executions_plan_status ON test_executions(test_plan_id, status);
CREATE INDEX IF NOT EXISTS idx_test_executions_started ON test_executions(started_at DESC) WHERE started_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_executions_completed ON test_executions(completed_at DESC) WHERE completed_at IS NOT NULL;

-- Browser Sessions performance indexes
CREATE INDEX IF NOT EXISTS idx_browser_sessions_execution_type ON browser_sessions(execution_id, browser_type);
CREATE INDEX IF NOT EXISTS idx_browser_sessions_status ON browser_sessions(status) WHERE status IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_browser_sessions_duration ON browser_sessions(started_at, closed_at) WHERE closed_at IS NOT NULL;

-- Test Artifacts performance indexes
CREATE INDEX IF NOT EXISTS idx_test_artifacts_type_created ON test_artifacts(artifact_type, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_artifacts_execution_type ON test_artifacts(execution_id, artifact_type);
CREATE INDEX IF NOT EXISTS idx_test_artifacts_size ON test_artifacts(file_size DESC) WHERE file_size > 0;

-- System performance indexes
CREATE INDEX IF NOT EXISTS idx_audit_logs_action_created ON audit_logs(action, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_system_health_checked ON system_health(checked_at DESC);
CREATE INDEX IF NOT EXISTS idx_performance_metrics_created ON performance_metrics(created_at DESC);

-- ============================================================================
-- VIEWS FOR COMMON QUERIES
-- ============================================================================

-- Active validation rules with usage statistics
CREATE VIEW IF NOT EXISTS active_validation_rules AS
SELECT 
    vr.*,
    u_created.username as created_by_username,
    u_updated.username as updated_by_username,
    CASE 
        WHEN vr.usage_count > 0 THEN 
            ROUND((vr.success_rate * 100), 2) || '%'
        ELSE 'No usage data'
    END as success_rate_display,
    CASE 
        WHEN vr.last_used_at IS NOT NULL THEN
            ROUND((julianday('now') - julianday(vr.last_used_at)), 1) || ' days ago'
        ELSE 'Never used'
    END as last_used_display
FROM validation_rules vr
LEFT JOIN users u_created ON vr.created_by = u_created.id
LEFT JOIN users u_updated ON vr.updated_by = u_updated.id
WHERE vr.is_active = 1
ORDER BY vr.usage_count DESC, vr.success_rate DESC;

-- Screenshot comparison summary
CREATE VIEW IF NOT EXISTS screenshot_comparison_summary AS
SELECT 
    sa.id,
    sa.name,
    sa.screenshot_type,
    sa.execution_id,
    sa.test_result_id,
    sa.file_path,
    sa.width,
    sa.height,
    sa.file_size,
    sa.diff_percentage,
    sa.similarity_score,
    sa.has_differences,
    sa.created_at,
    baseline.file_path as baseline_path,
    te.test_plan_id,
    tr.test_case_id,
    tc.name as test_case_name
FROM screenshot_artifacts sa
LEFT JOIN screenshot_artifacts baseline ON sa.baseline_id = baseline.id
LEFT JOIN test_executions te ON sa.execution_id = te.id
LEFT JOIN test_results tr ON sa.test_result_id = tr.id
LEFT JOIN test_cases tc ON tr.test_case_id = tc.id
WHERE sa.screenshot_type IN ('comparison_actual', 'diff_result')
ORDER BY sa.created_at DESC;

-- Test execution artifacts summary
CREATE VIEW IF NOT EXISTS execution_artifacts_summary AS
SELECT 
    te.id as execution_id,
    te.test_plan_id,
    tp.name as test_plan_name,
    te.status as execution_status,
    COUNT(DISTINCT ta.id) as total_artifacts,
    COUNT(DISTINCT sa.id) as total_screenshots,
    COUNT(DISTINCT CASE WHEN sa.has_differences = 1 THEN sa.id END) as screenshots_with_differences,
    SUM(ta.file_size) + SUM(sa.file_size) as total_storage_bytes,
    MIN(te.started_at) as execution_started,
    MAX(te.completed_at) as execution_completed
FROM test_executions te
LEFT JOIN test_plans tp ON te.test_plan_id = tp.id
LEFT JOIN test_artifacts ta ON te.id = ta.execution_id
LEFT JOIN screenshot_artifacts sa ON te.id = sa.execution_id
GROUP BY te.id, te.test_plan_id, tp.name, te.status
ORDER BY te.started_at DESC;

-- Validation rules usage analytics
CREATE VIEW IF NOT EXISTS validation_rules_analytics AS
SELECT 
    rule_type,
    category,
    COUNT(*) as total_rules,
    COUNT(CASE WHEN is_active = 1 THEN 1 END) as active_rules,
    COUNT(CASE WHEN is_template = 1 THEN 1 END) as template_rules,
    AVG(success_rate) as avg_success_rate,
    SUM(usage_count) as total_usage,
    MAX(last_used_at) as most_recent_usage
FROM validation_rules
GROUP BY rule_type, category
ORDER BY total_usage DESC;

-- ============================================================================
-- TRIGGERS FOR DATA INTEGRITY
-- ============================================================================

-- Auto-update timestamp triggers for validation_rules
CREATE TRIGGER IF NOT EXISTS validation_rules_updated_at 
AFTER UPDATE ON validation_rules
FOR EACH ROW
BEGIN
    UPDATE validation_rules SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Auto-update timestamp triggers for screenshot_artifacts
CREATE TRIGGER IF NOT EXISTS screenshot_artifacts_updated_at 
AFTER UPDATE ON screenshot_artifacts
FOR EACH ROW
BEGIN
    UPDATE screenshot_artifacts SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Auto-increment usage count for validation rules
CREATE TRIGGER IF NOT EXISTS validation_rules_track_usage
AFTER INSERT ON test_results
FOR EACH ROW
WHEN NEW.validation_data IS NOT NULL
BEGIN
    -- This would be enhanced with actual validation rule usage tracking
    -- For now, we'll update last_used_at for demonstration
    UPDATE validation_rules 
    SET last_used_at = CURRENT_TIMESTAMP,
        usage_count = usage_count + 1
    WHERE id IN (
        -- Parse validation_data JSON to extract rule IDs
        -- This is a simplified version - real implementation would parse JSON
        SELECT id FROM validation_rules WHERE is_active = 1 LIMIT 1
    );
END;

-- Auto-cleanup for old screenshots based on retention policy
CREATE TRIGGER IF NOT EXISTS screenshot_artifacts_cleanup_check
AFTER INSERT ON screenshot_artifacts
FOR EACH ROW
WHEN NEW.auto_cleanup_after IS NOT NULL
BEGIN
    -- Mark for cleanup if past retention date
    UPDATE screenshot_artifacts 
    SET is_archived = 1
    WHERE auto_cleanup_after < datetime('now')
      AND is_archived = 0
      AND screenshot_type NOT IN ('comparison_baseline');
END;

-- Validation rule template consistency trigger
CREATE TRIGGER IF NOT EXISTS validation_rules_template_consistency
BEFORE UPDATE ON validation_rules
FOR EACH ROW
WHEN NEW.is_template = 0 AND OLD.is_template = 1
BEGIN
    -- Prevent converting template to non-template if it has children
    SELECT CASE 
        WHEN EXISTS(SELECT 1 FROM validation_rules WHERE parent_template_id = NEW.id)
        THEN RAISE(ABORT, 'Cannot convert template to non-template: has dependent rules')
    END;
END;

-- Screenshot baseline protection trigger
CREATE TRIGGER IF NOT EXISTS screenshot_baseline_protection
BEFORE DELETE ON screenshot_artifacts
FOR EACH ROW
WHEN OLD.screenshot_type = 'comparison_baseline'
BEGIN
    -- Prevent deletion of baseline if it has dependent comparisons
    SELECT CASE 
        WHEN EXISTS(SELECT 1 FROM screenshot_artifacts WHERE baseline_id = OLD.id)
        THEN RAISE(ABORT, 'Cannot delete baseline screenshot: has dependent comparisons')
    END;
END;

-- ============================================================================
-- SAMPLE DATA AND CONFIGURATION
-- ============================================================================

-- Sample validation rules
INSERT OR IGNORE INTO validation_rules (name, description, rule_type, category, validation_logic, is_template, is_active) VALUES
('Element Visibility Check', 'Validates that specified element is visible on page', 'element', 'ui_validation', 
 '{"type": "visibility", "selector": "{{selector}}", "timeout": 5000}', 1, 1),

('Page Load Time Validation', 'Ensures page loads within acceptable time limit', 'performance', 'performance', 
 '{"type": "load_time", "threshold_ms": 3000, "metric": "domContentLoaded"}', 1, 1),

('Text Content Match', 'Validates element contains expected text content', 'content', 'ui_validation',
 '{"type": "text_match", "selector": "{{selector}}", "expected": "{{expected_text}}", "match_type": "exact"}', 1, 1),

('Visual Regression Check', 'Compares current screenshot with baseline', 'visual', 'visual_testing',
 '{"type": "visual_diff", "threshold": 0.05, "ignore_regions": []}', 1, 1),

('Form Submission Behavior', 'Validates form submission and response handling', 'behavior', 'functional',
 '{"type": "form_submission", "form_selector": "{{form_selector}}", "success_indicator": "{{success_selector}}"}', 1, 1);

-- Sample screenshot artifact configurations
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('screenshot_default_format', '"png"', 'Default format for screenshot artifacts'),
('screenshot_quality', '90', 'Default quality for lossy image formats'),
('screenshot_retention_days', '90', 'Default retention period for screenshots'),
('visual_diff_threshold', '0.05', 'Default threshold for visual differences (5%)'),
('screenshot_storage_path', '"/var/wintestlab/screenshots"', 'Base path for screenshot storage'),
('screenshot_max_file_size', '10485760', 'Maximum file size for screenshots (10MB)'),
('screenshot_auto_cleanup', 'true', 'Enable automatic cleanup of old screenshots');

-- Add validation rule related configurations
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('validation_rule_timeout_default', '30', 'Default timeout for validation rules (seconds)'),
('validation_rule_retry_count', '3', 'Default retry count for failed validations'),
('validation_rule_batch_size', '50', 'Maximum validation rules per batch execution'),
('custom_validator_enabled', 'true', 'Enable custom validation code execution'),
('validation_rule_templates_enabled', 'true', 'Enable validation rule templates');

-- Record migration completion
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'migration_003_applied', 
    'true', 
    'Day 3 enhancements migration applied - ValidationRules and ScreenshotArtifacts',
    CURRENT_TIMESTAMP
);

-- Update schema version
UPDATE system_config 
SET value = '"1.2.0"', updated_at = CURRENT_TIMESTAMP
WHERE key = 'schema_version';

COMMIT;

-- ============================================================================
-- POST-MIGRATION OPTIMIZATION
-- ============================================================================

-- Analyze tables for query optimization
ANALYZE validation_rules;
ANALYZE screenshot_artifacts;

-- Update statistics for all tables
ANALYZE;

-- Display completion message
SELECT 'Migration 003: Day 3 enhancements completed successfully!' as message,
       'Added ValidationRules and ScreenshotArtifacts tables with performance optimizations' as details;