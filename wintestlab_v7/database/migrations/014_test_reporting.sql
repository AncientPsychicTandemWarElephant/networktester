-- Migration: 014_test_reporting.sql
-- Description: Test Results & Reporting schema for WinTestLab v7
-- Date: 2024
-- Sprint 1 Day 14 - Final day of Sprint 1

-- Table: Test reports
CREATE TABLE IF NOT EXISTS test_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id VARCHAR(100) UNIQUE NOT NULL,
    report_name VARCHAR(255) NOT NULL,
    report_type VARCHAR(50) NOT NULL, -- summary, detailed, executive, technical
    test_suite_id INTEGER,
    test_execution_ids JSON, -- Array of execution IDs included
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    generated_by VARCHAR(100),
    file_path TEXT, -- Path to report file on network share
    file_format VARCHAR(20), -- html, pdf, excel, json
    file_size INTEGER,
    
    FOREIGN KEY (test_suite_id) REFERENCES test_suites(id) ON DELETE SET NULL
);

-- Table: Report templates
CREATE TABLE IF NOT EXISTS report_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    template_name VARCHAR(100) UNIQUE NOT NULL,
    template_type VARCHAR(50), -- html, markdown, excel
    template_content TEXT,
    sections JSON, -- Report sections configuration
    charts_config JSON, -- Chart configurations
    is_default BOOLEAN DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Execution summary
CREATE TABLE IF NOT EXISTS execution_summary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER UNIQUE NOT NULL,
    total_tests INTEGER,
    passed_tests INTEGER,
    failed_tests INTEGER,
    skipped_tests INTEGER,
    pass_rate FLOAT,
    total_duration_ms INTEGER,
    start_time DATETIME,
    end_time DATETIME,
    browser_type VARCHAR(20),
    environment VARCHAR(50),
    test_data JSON,
    error_summary JSON,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- Table: Test metrics
CREATE TABLE IF NOT EXISTS test_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_id INTEGER NOT NULL,
    metric_date DATE NOT NULL,
    execution_count INTEGER DEFAULT 0,
    pass_count INTEGER DEFAULT 0,
    fail_count INTEGER DEFAULT 0,
    avg_duration_ms INTEGER,
    min_duration_ms INTEGER,
    max_duration_ms INTEGER,
    flakiness_score FLOAT, -- 0-1, higher means more flaky
    reliability_score FLOAT, -- 0-100
    
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE,
    UNIQUE(test_id, metric_date)
);

-- Table: Trend analysis
CREATE TABLE IF NOT EXISTS trend_analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    analysis_type VARCHAR(50), -- daily, weekly, monthly
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    total_executions INTEGER,
    overall_pass_rate FLOAT,
    avg_execution_time_ms INTEGER,
    top_failures JSON,
    improvement_areas JSON,
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Executive dashboard data
CREATE TABLE IF NOT EXISTS executive_dashboard (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dashboard_date DATE UNIQUE NOT NULL,
    total_tests_run INTEGER,
    overall_pass_rate FLOAT,
    critical_failures INTEGER,
    automation_coverage FLOAT,
    time_saved_hours FLOAT,
    cost_savings FLOAT,
    key_metrics JSON,
    recommendations JSON,
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Test coverage
CREATE TABLE IF NOT EXISTS test_coverage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    component_name VARCHAR(100) NOT NULL,
    feature_name VARCHAR(100),
    total_scenarios INTEGER,
    automated_scenarios INTEGER,
    manual_scenarios INTEGER,
    coverage_percentage FLOAT,
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(component_name, feature_name)
);

-- Table: Defect tracking
CREATE TABLE IF NOT EXISTS defects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    defect_id VARCHAR(50) UNIQUE NOT NULL,
    test_execution_id INTEGER,
    test_id INTEGER,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    severity VARCHAR(20), -- critical, high, medium, low
    status VARCHAR(20), -- new, open, in_progress, resolved, closed
    found_in_version VARCHAR(50),
    fixed_in_version VARCHAR(50),
    screenshot_path TEXT,
    steps_to_reproduce TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME,
    
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE SET NULL,
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE SET NULL
);

-- Table: Report distribution
CREATE TABLE IF NOT EXISTS report_distribution (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL,
    recipient_email VARCHAR(255),
    recipient_name VARCHAR(100),
    sent_at DATETIME,
    delivery_status VARCHAR(20), -- pending, sent, failed
    error_message TEXT,
    
    FOREIGN KEY (report_id) REFERENCES test_reports(id) ON DELETE CASCADE
);

-- Table: Custom KPIs
CREATE TABLE IF NOT EXISTS custom_kpis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kpi_name VARCHAR(100) UNIQUE NOT NULL,
    kpi_formula TEXT, -- SQL or calculation formula
    kpi_unit VARCHAR(20), -- percentage, count, hours, etc
    target_value FLOAT,
    current_value FLOAT,
    trend VARCHAR(10), -- up, down, stable
    last_calculated DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_test_reports_type ON test_reports(report_type);
CREATE INDEX IF NOT EXISTS idx_test_reports_generated ON test_reports(generated_at);
CREATE INDEX IF NOT EXISTS idx_execution_summary_test ON execution_summary(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_test_metrics_date ON test_metrics(test_id, metric_date);
CREATE INDEX IF NOT EXISTS idx_trend_analysis_period ON trend_analysis(period_start, period_end);
CREATE INDEX IF NOT EXISTS idx_defects_status ON defects(status, severity);

-- Views for reporting
CREATE VIEW IF NOT EXISTS test_health_overview AS
SELECT 
    t.id,
    t.name as test_name,
    tm.execution_count,
    tm.pass_count,
    tm.fail_count,
    ROUND(CAST(tm.pass_count AS FLOAT) / tm.execution_count * 100, 2) as pass_rate,
    tm.avg_duration_ms,
    tm.flakiness_score,
    tm.reliability_score
FROM tests t
LEFT JOIN test_metrics tm ON t.id = tm.test_id
WHERE tm.metric_date = DATE('now')
ORDER BY tm.reliability_score DESC;

CREATE VIEW IF NOT EXISTS weekly_summary AS
SELECT 
    DATE('now', 'weekday 0', '-7 days') as week_start,
    DATE('now', 'weekday 0', '-1 days') as week_end,
    COUNT(DISTINCT te.id) as total_executions,
    COUNT(DISTINCT te.test_id) as unique_tests,
    SUM(CASE WHEN te.status = 'passed' THEN 1 ELSE 0 END) as passed,
    SUM(CASE WHEN te.status = 'failed' THEN 1 ELSE 0 END) as failed,
    ROUND(AVG(te.duration_ms), 0) as avg_duration_ms
FROM test_executions te
WHERE te.started_at >= DATE('now', 'weekday 0', '-7 days')
AND te.started_at < DATE('now', 'weekday 0');

CREATE VIEW IF NOT EXISTS failure_analysis AS
SELECT 
    t.name as test_name,
    COUNT(*) as failure_count,
    te.error_message,
    te.error_type,
    MAX(te.started_at) as last_failure
FROM test_executions te
JOIN tests t ON te.test_id = t.id
WHERE te.status = 'failed'
AND te.started_at > datetime('now', '-7 days')
GROUP BY t.name, te.error_message, te.error_type
ORDER BY failure_count DESC;

-- Sample report templates
INSERT INTO report_templates (template_name, template_type, sections, is_default) VALUES
    ('Standard Test Report', 'html', '["summary", "test_results", "failures", "metrics", "trends"]', 1),
    ('Executive Summary', 'html', '["kpi_dashboard", "pass_rate", "coverage", "recommendations"]', 0),
    ('Detailed Technical Report', 'html', '["test_details", "logs", "screenshots", "performance", "defects"]', 0),
    ('Daily Status Report', 'markdown', '["daily_summary", "new_failures", "fixed_issues", "tomorrow_plan"]', 0);

-- Sample KPIs
INSERT INTO custom_kpis (kpi_name, kpi_unit, target_value, current_value, trend) VALUES
    ('Overall Pass Rate', 'percentage', 95.0, 92.5, 'up'),
    ('Test Automation Coverage', 'percentage', 80.0, 75.0, 'up'),
    ('Average Execution Time', 'seconds', 30.0, 28.5, 'down'),
    ('Critical Defects', 'count', 0, 2, 'stable'),
    ('Tests Run Today', 'count', 100, 87, 'up');

-- Trigger to update metrics
CREATE TRIGGER IF NOT EXISTS update_test_metrics
AFTER INSERT ON test_executions
BEGIN
    INSERT OR REPLACE INTO test_metrics (
        test_id,
        metric_date,
        execution_count,
        pass_count,
        fail_count,
        avg_duration_ms
    )
    SELECT 
        NEW.test_id,
        DATE(NEW.started_at),
        COUNT(*),
        SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END),
        SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END),
        AVG(duration_ms)
    FROM test_executions
    WHERE test_id = NEW.test_id
    AND DATE(started_at) = DATE(NEW.started_at);
END;

-- Trigger to calculate flakiness
CREATE TRIGGER IF NOT EXISTS calculate_flakiness
AFTER UPDATE ON test_metrics
BEGIN
    UPDATE test_metrics
    SET flakiness_score = CAST(fail_count AS FLOAT) / execution_count,
        reliability_score = (CAST(pass_count AS FLOAT) / execution_count) * 100
    WHERE id = NEW.id;
END;