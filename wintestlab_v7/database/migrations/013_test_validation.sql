-- Migration: 013_test_validation.sql
-- Description: Test Validation & Assertions schema for WinTestLab v7
-- Date: 2024
-- Sprint 1 Day 13

-- Table: Assertion definitions
CREATE TABLE IF NOT EXISTS assertions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assertion_name VARCHAR(100) NOT NULL,
    assertion_type VARCHAR(50) NOT NULL, -- text_equals, contains, regex, exists, visible, enabled
    description TEXT,
    error_message_template TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Validation rules
CREATE TABLE IF NOT EXISTS validation_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_name VARCHAR(100) UNIQUE NOT NULL,
    rule_type VARCHAR(50) NOT NULL, -- element, text, value, attribute, css, javascript
    selector TEXT,
    expected_value TEXT,
    comparison_operator VARCHAR(20), -- equals, not_equals, contains, starts_with, ends_with, regex
    case_sensitive BOOLEAN DEFAULT 1,
    trim_whitespace BOOLEAN DEFAULT 1,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Test assertions execution
CREATE TABLE IF NOT EXISTS test_assertions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    assertion_id INTEGER,
    step_number INTEGER,
    assertion_type VARCHAR(50) NOT NULL,
    target_selector TEXT,
    expected_value TEXT,
    actual_value TEXT,
    passed BOOLEAN NOT NULL,
    error_message TEXT,
    execution_time_ms INTEGER,
    screenshot_path TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (assertion_id) REFERENCES assertions(id) ON DELETE SET NULL
);

-- Table: Visual validations
CREATE TABLE IF NOT EXISTS visual_validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    baseline_image_path TEXT,
    actual_image_path TEXT,
    diff_image_path TEXT,
    similarity_score FLOAT, -- 0.0 to 1.0
    pixel_diff_count INTEGER,
    passed BOOLEAN NOT NULL,
    threshold FLOAT DEFAULT 0.95,
    ignore_regions JSON, -- [{"x": 0, "y": 0, "width": 100, "height": 50}]
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Data validations
CREATE TABLE IF NOT EXISTS data_validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    validation_type VARCHAR(50), -- json, xml, csv, database
    source TEXT, -- API endpoint, file path, query
    expected_data JSON,
    actual_data JSON,
    differences JSON,
    passed BOOLEAN NOT NULL,
    validation_rules JSON,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Performance validations
CREATE TABLE IF NOT EXISTS performance_validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_type VARCHAR(50), -- page_load, response_time, render_time, script_execution
    expected_value FLOAT,
    actual_value FLOAT,
    threshold_min FLOAT,
    threshold_max FLOAT,
    passed BOOLEAN NOT NULL,
    unit VARCHAR(20), -- ms, s, MB, KB
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Accessibility validations
CREATE TABLE IF NOT EXISTS accessibility_validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    standard VARCHAR(20), -- WCAG2A, WCAG2AA, WCAG2AAA, Section508
    rule_id VARCHAR(50),
    rule_description TEXT,
    element_selector TEXT,
    issue_type VARCHAR(50), -- error, warning, notice
    passed BOOLEAN NOT NULL,
    impact VARCHAR(20), -- minor, moderate, serious, critical
    help_url TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Form validations
CREATE TABLE IF NOT EXISTS form_validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    form_selector TEXT,
    field_name VARCHAR(100),
    field_type VARCHAR(50), -- text, email, number, date, select, checkbox, radio
    validation_type VARCHAR(50), -- required, pattern, min, max, email, url
    input_value TEXT,
    expected_behavior TEXT,
    actual_behavior TEXT,
    passed BOOLEAN NOT NULL,
    error_message TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: API response validations
CREATE TABLE IF NOT EXISTS api_validations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    endpoint TEXT NOT NULL,
    method VARCHAR(10),
    expected_status_code INTEGER,
    actual_status_code INTEGER,
    expected_headers JSON,
    actual_headers JSON,
    expected_body JSON,
    actual_body JSON,
    response_time_ms INTEGER,
    passed BOOLEAN NOT NULL,
    validation_errors JSON,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Custom validators
CREATE TABLE IF NOT EXISTS custom_validators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    validator_name VARCHAR(100) UNIQUE NOT NULL,
    validator_type VARCHAR(50), -- javascript, regex, xpath, jsonpath
    validation_script TEXT,
    parameters JSON,
    description TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Validation groups (for complex multi-step validations)
CREATE TABLE IF NOT EXISTS validation_groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_name VARCHAR(100) NOT NULL,
    test_id INTEGER,
    validations JSON, -- Array of validation IDs and their order
    require_all_pass BOOLEAN DEFAULT 1,
    continue_on_failure BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_test_assertions_execution ON test_assertions(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_test_assertions_passed ON test_assertions(passed);
CREATE INDEX IF NOT EXISTS idx_visual_validations_execution ON visual_validations(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_data_validations_execution ON data_validations(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_performance_validations_execution ON performance_validations(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_api_validations_execution ON api_validations(test_execution_id);

-- Views for validation analysis
CREATE VIEW IF NOT EXISTS validation_summary AS
SELECT 
    te.id as test_execution_id,
    t.name as test_name,
    COUNT(ta.id) as total_assertions,
    SUM(CASE WHEN ta.passed = 1 THEN 1 ELSE 0 END) as passed_assertions,
    SUM(CASE WHEN ta.passed = 0 THEN 1 ELSE 0 END) as failed_assertions,
    ROUND(CAST(SUM(CASE WHEN ta.passed = 1 THEN 1 ELSE 0 END) AS FLOAT) / COUNT(ta.id) * 100, 2) as pass_rate
FROM test_executions te
JOIN tests t ON te.test_id = t.id
LEFT JOIN test_assertions ta ON te.id = ta.test_execution_id
GROUP BY te.id, t.name;

CREATE VIEW IF NOT EXISTS common_failures AS
SELECT 
    assertion_type,
    target_selector,
    COUNT(*) as failure_count,
    GROUP_CONCAT(DISTINCT error_message) as error_messages
FROM test_assertions
WHERE passed = 0
AND timestamp > datetime('now', '-7 days')
GROUP BY assertion_type, target_selector
ORDER BY failure_count DESC;

-- Sample assertions
INSERT INTO assertions (assertion_name, assertion_type, description, error_message_template) VALUES
    ('Element Exists', 'exists', 'Verify element exists in DOM', 'Element {selector} not found'),
    ('Element Visible', 'visible', 'Verify element is visible', 'Element {selector} is not visible'),
    ('Text Equals', 'text_equals', 'Verify exact text match', 'Expected "{expected}" but got "{actual}"'),
    ('Text Contains', 'contains', 'Verify text contains substring', 'Text does not contain "{expected}"'),
    ('Element Enabled', 'enabled', 'Verify element is enabled', 'Element {selector} is disabled'),
    ('Element Selected', 'selected', 'Verify element is selected', 'Element {selector} is not selected'),
    ('Attribute Equals', 'attribute', 'Verify attribute value', 'Attribute {attribute} expected "{expected}" but got "{actual}"'),
    ('CSS Property', 'css', 'Verify CSS property value', 'CSS {property} expected "{expected}" but got "{actual}"');

-- Sample validation rules
INSERT INTO validation_rules (rule_name, rule_type, comparison_operator, is_active) VALUES
    ('Required Field', 'element', 'not_equals', 1),
    ('Email Format', 'value', 'regex', 1),
    ('URL Format', 'value', 'regex', 1),
    ('Minimum Length', 'text', 'greater_than', 1),
    ('Maximum Length', 'text', 'less_than', 1),
    ('Number Range', 'value', 'between', 1);

-- Sample custom validators
INSERT INTO custom_validators (validator_name, validator_type, validation_script, description) VALUES
    ('Email Validator', 'regex', '^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', 'Validate email format'),
    ('Phone Validator', 'regex', '^\+?1?\d{9,15}$', 'Validate phone number format'),
    ('Date Validator', 'javascript', 'return !isNaN(Date.parse(value))', 'Validate date format'),
    ('JSON Validator', 'javascript', 'try { JSON.parse(value); return true; } catch { return false; }', 'Validate JSON format');