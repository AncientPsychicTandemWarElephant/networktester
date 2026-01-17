-- Migration: 004_reporting_analytics.sql
-- Description: Day 4 Sprint 1 - Comprehensive Reporting and Analytics Tables
-- Author: Database Administrator  
-- Date: 2025-09-14
-- Version: 1.3.0

BEGIN TRANSACTION;

-- ============================================================================
-- REPORTS TABLE
-- ============================================================================
-- Report definitions, templates, scheduling, and generated report history

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Basic report information
    name TEXT NOT NULL,
    description TEXT,
    report_category TEXT NOT NULL DEFAULT 'general' CHECK (
        report_category IN ('execution', 'performance', 'coverage', 'trend', 'summary', 'custom', 'compliance')
    ),
    
    -- Report template and configuration
    report_type TEXT NOT NULL CHECK (
        report_type IN ('template', 'generated', 'scheduled', 'adhoc')
    ),
    template_config TEXT NOT NULL, -- JSON configuration for report structure
    query_definition TEXT, -- SQL queries or data source definitions
    visualization_config TEXT, -- JSON for charts, graphs, formatting
    
    -- Parameters and filters
    parameters TEXT, -- JSON array of report parameters
    default_filters TEXT, -- JSON object of default filter values
    parameter_validation TEXT, -- JSON schema for parameter validation
    
    -- Output format configuration
    supported_formats TEXT DEFAULT '["html", "pdf", "excel", "csv"]', -- JSON array
    default_format TEXT DEFAULT 'html' CHECK (
        default_format IN ('html', 'pdf', 'excel', 'csv', 'json')
    ),
    layout_template TEXT, -- Template file path or inline template
    styling_config TEXT, -- JSON for custom styling and branding
    
    -- Scheduling configuration
    is_scheduled INTEGER DEFAULT 0,
    schedule_expression TEXT, -- Cron expression for scheduled reports
    schedule_enabled INTEGER DEFAULT 0,
    next_execution DATETIME,
    last_execution DATETIME,
    schedule_timezone TEXT DEFAULT 'UTC',
    
    -- Recipients and distribution
    email_recipients TEXT, -- JSON array of email addresses
    notification_config TEXT, -- JSON for notification settings
    auto_distribute INTEGER DEFAULT 0,
    distribution_list TEXT, -- JSON array of distribution settings
    
    -- Access control and permissions
    is_public INTEGER DEFAULT 0,
    access_level TEXT DEFAULT 'private' CHECK (
        access_level IN ('private', 'team', 'organization', 'public')
    ),
    allowed_users TEXT, -- JSON array of user IDs
    allowed_roles TEXT, -- JSON array of role names
    
    -- Report metadata
    tags TEXT, -- Comma-separated tags for categorization
    data_sources TEXT, -- JSON array of data source tables/APIs
    dependencies TEXT, -- JSON array of dependent report IDs
    execution_timeout INTEGER DEFAULT 300, -- seconds
    cache_duration INTEGER DEFAULT 0, -- seconds, 0 = no cache
    
    -- Usage tracking
    execution_count INTEGER DEFAULT 0,
    last_executed_by INTEGER,
    average_execution_time INTEGER, -- milliseconds
    success_rate REAL DEFAULT 0.0, -- percentage
    error_count INTEGER DEFAULT 0,
    last_error_message TEXT,
    last_error_at DATETIME,
    
    -- Audit fields
    created_by INTEGER NOT NULL,
    updated_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Status and lifecycle
    status TEXT DEFAULT 'active' CHECK (
        status IN ('active', 'inactive', 'archived', 'deprecated')
    ),
    version INTEGER DEFAULT 1,
    is_template INTEGER DEFAULT 0,
    parent_template_id INTEGER,
    
    -- Foreign keys
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (last_executed_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (parent_template_id) REFERENCES reports(id) ON DELETE SET NULL
);

-- ============================================================================
-- REPORT METRICS TABLE  
-- ============================================================================
-- Performance metrics, execution statistics, and analytics data for reports

CREATE TABLE IF NOT EXISTS report_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Report association
    report_id INTEGER NOT NULL,
    execution_id INTEGER, -- Link to test_executions if applicable
    
    -- Execution information
    execution_instance_id TEXT NOT NULL, -- Unique identifier for this execution
    execution_status TEXT NOT NULL CHECK (
        execution_status IN ('running', 'completed', 'failed', 'cancelled', 'timeout')
    ),
    
    -- Timing metrics
    started_at DATETIME NOT NULL,
    completed_at DATETIME,
    execution_time_ms INTEGER, -- Total execution time
    data_collection_time_ms INTEGER, -- Time to collect data
    rendering_time_ms INTEGER, -- Time to generate output
    distribution_time_ms INTEGER, -- Time to send/distribute
    
    -- Data metrics
    records_processed INTEGER DEFAULT 0,
    data_volume_bytes INTEGER DEFAULT 0,
    query_count INTEGER DEFAULT 0,
    average_query_time_ms INTEGER,
    cache_hit_rate REAL DEFAULT 0.0,
    
    -- Output metrics
    output_size_bytes INTEGER,
    output_pages INTEGER, -- For paginated reports
    chart_count INTEGER DEFAULT 0,
    table_count INTEGER DEFAULT 0,
    image_count INTEGER DEFAULT 0,
    
    -- Quality metrics
    data_completeness_score REAL, -- Percentage of expected data available
    data_freshness_hours REAL, -- Hours since data was last updated
    accuracy_score REAL, -- Data accuracy validation score
    
    -- Performance benchmarks
    compared_to_baseline REAL, -- Performance vs baseline (percentage)
    baseline_execution_time_ms INTEGER,
    performance_trend TEXT, -- 'improving', 'stable', 'degrading'
    
    -- Resource usage
    memory_usage_mb INTEGER,
    cpu_usage_percent REAL,
    disk_io_mb INTEGER,
    network_requests INTEGER,
    
    -- Test coverage metrics (when applicable)
    total_test_cases INTEGER,
    test_cases_covered INTEGER,
    coverage_percentage REAL,
    pass_rate REAL,
    defect_density REAL, -- Defects per test case
    
    -- Trend analysis data
    period_type TEXT CHECK (period_type IN ('daily', 'weekly', 'monthly', 'quarterly', 'yearly')),
    period_start DATE,
    period_end DATE,
    trend_direction TEXT CHECK (trend_direction IN ('up', 'down', 'stable', 'volatile')),
    trend_percentage REAL,
    
    -- Comparison metrics
    previous_period_value REAL,
    year_over_year_change REAL,
    month_over_month_change REAL,
    week_over_week_change REAL,
    
    -- Error tracking
    error_count INTEGER DEFAULT 0,
    warning_count INTEGER DEFAULT 0,
    error_details TEXT, -- JSON array of error messages
    warning_details TEXT, -- JSON array of warning messages
    
    -- Metadata
    parameters_used TEXT, -- JSON object of parameters used for this execution
    filters_applied TEXT, -- JSON object of filters applied
    environment_context TEXT, -- JSON object describing execution environment
    user_context TEXT, -- JSON object with user information
    
    -- Created timestamp
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (report_id) REFERENCES reports(id) ON DELETE CASCADE,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE SET NULL
);

-- ============================================================================
-- EXECUTION SUMMARIES VIEW
-- ============================================================================
-- Aggregated execution data with comprehensive metrics

CREATE VIEW IF NOT EXISTS execution_summaries AS
SELECT 
    -- Execution basics
    e.id as execution_id,
    e.test_plan_id,
    tp.name as test_plan_name,
    tp.test_type,
    e.status as execution_status,
    e.environment_id,
    env.name as environment_name,
    
    -- Execution timing
    e.started_at,
    e.completed_at,
    e.duration_ms as total_duration_ms,
    ROUND(e.duration_ms / 1000.0, 2) as total_duration_seconds,
    
    -- Test result aggregations
    COUNT(DISTINCT tr.id) as total_test_cases,
    COUNT(DISTINCT CASE WHEN tr.status = 'passed' THEN tr.id END) as passed_tests,
    COUNT(DISTINCT CASE WHEN tr.status = 'failed' THEN tr.id END) as failed_tests,
    COUNT(DISTINCT CASE WHEN tr.status = 'skipped' THEN tr.id END) as skipped_tests,
    COUNT(DISTINCT CASE WHEN tr.status = 'error' THEN tr.id END) as error_tests,
    
    -- Pass/fail rates
    ROUND(
        (COUNT(CASE WHEN tr.status = 'passed' THEN 1 END) * 100.0) / 
        NULLIF(COUNT(tr.id), 0), 2
    ) as pass_rate_percent,
    ROUND(
        (COUNT(CASE WHEN tr.status = 'failed' THEN 1 END) * 100.0) / 
        NULLIF(COUNT(tr.id), 0), 2
    ) as fail_rate_percent,
    
    -- Test execution time metrics
    ROUND(AVG(tr.duration_ms), 2) as avg_test_duration_ms,
    MIN(tr.duration_ms) as min_test_duration_ms,
    MAX(tr.duration_ms) as max_test_duration_ms,
    ROUND(
        SUM(tr.duration_ms) / 1000.0, 2
    ) as total_test_time_seconds,
    
    -- Retry and attempt metrics
    AVG(tr.attempts) as avg_attempts,
    COUNT(CASE WHEN tr.attempts > 1 THEN 1 END) as tests_with_retries,
    MAX(tr.attempts) as max_attempts,
    
    -- Defect metrics (if defects table exists)
    COUNT(DISTINCT d.id) as total_defects,
    COUNT(DISTINCT CASE WHEN d.severity = 'critical' THEN d.id END) as critical_defects,
    COUNT(DISTINCT CASE WHEN d.severity = 'high' THEN d.id END) as high_defects,
    COUNT(DISTINCT CASE WHEN d.severity = 'medium' THEN d.id END) as medium_defects,
    COUNT(DISTINCT CASE WHEN d.severity = 'low' THEN d.id END) as low_defects,
    
    -- Defect density (defects per test case)
    ROUND(
        COUNT(DISTINCT d.id) * 1.0 / NULLIF(COUNT(DISTINCT tr.id), 0), 3
    ) as defect_density,
    
    -- Browser session metrics
    COUNT(DISTINCT bs.id) as browser_sessions,
    COUNT(DISTINCT bs.browser_type) as unique_browsers_used,
    
    -- Artifact metrics
    COUNT(DISTINCT ta.id) as total_artifacts,
    COUNT(DISTINCT CASE WHEN ta.artifact_type = 'screenshot' THEN ta.id END) as screenshots,
    COUNT(DISTINCT CASE WHEN ta.artifact_type = 'video' THEN ta.id END) as videos,
    COUNT(DISTINCT CASE WHEN ta.artifact_type = 'log' THEN ta.id END) as logs,
    ROUND(SUM(ta.file_size) / (1024.0 * 1024.0), 2) as total_artifacts_mb,
    
    -- Performance metrics aggregation
    ROUND(AVG(pm.page_load_time_ms), 2) as avg_page_load_ms,
    ROUND(AVG(pm.first_contentful_paint_ms), 2) as avg_fcp_ms,
    ROUND(AVG(pm.time_to_interactive_ms), 2) as avg_tti_ms,
    ROUND(AVG(pm.memory_usage_mb), 2) as avg_memory_mb,
    ROUND(AVG(pm.cpu_usage_percent), 2) as avg_cpu_percent,
    
    -- Data freshness
    ROUND((julianday('now') - julianday(e.completed_at)) * 24, 1) as hours_since_completion
    
FROM test_executions e
LEFT JOIN test_plans tp ON e.test_plan_id = tp.id
LEFT JOIN environments env ON e.environment_id = env.id
LEFT JOIN test_results tr ON e.id = tr.execution_id
LEFT JOIN defects d ON e.id = d.execution_id
LEFT JOIN browser_sessions bs ON e.id = bs.execution_id
LEFT JOIN test_artifacts ta ON e.id = ta.execution_id
LEFT JOIN performance_metrics pm ON tr.id = pm.test_result_id
GROUP BY e.id, e.test_plan_id, tp.name, tp.test_type, e.status, 
         e.environment_id, env.name, e.started_at, e.completed_at, e.duration_ms
ORDER BY e.started_at DESC;

-- ============================================================================
-- TEST COVERAGE VIEW
-- ============================================================================
-- Comprehensive test coverage analysis

CREATE VIEW IF NOT EXISTS test_coverage AS
SELECT 
    -- Test plan coverage
    tp.id as test_plan_id,
    tp.name as test_plan_name,
    tp.test_type,
    tp.status as plan_status,
    
    -- Module/Category coverage (derived from tags)
    CASE 
        WHEN tc.tags IS NOT NULL THEN 
            SUBSTR(tc.tags, 1, INSTR(tc.tags || ',', ',') - 1)
        ELSE 'untagged'
    END as module_name,
    
    -- Coverage counts
    COUNT(DISTINCT tc.id) as total_test_cases,
    COUNT(DISTINCT CASE WHEN tc.is_automated = 1 THEN tc.id END) as automated_test_cases,
    COUNT(DISTINCT CASE WHEN tc.is_automated = 0 THEN tc.id END) as manual_test_cases,
    
    -- Execution coverage
    COUNT(DISTINCT tr.id) as executed_test_cases,
    COUNT(DISTINCT CASE WHEN tr.status = 'passed' THEN tr.id END) as passed_executions,
    COUNT(DISTINCT CASE WHEN tr.status = 'failed' THEN tr.id END) as failed_executions,
    
    -- Coverage percentages
    ROUND(
        (COUNT(DISTINCT tr.id) * 100.0) / NULLIF(COUNT(DISTINCT tc.id), 0), 2
    ) as execution_coverage_percent,
    
    ROUND(
        (COUNT(DISTINCT CASE WHEN tc.is_automated = 1 THEN tc.id END) * 100.0) / 
        NULLIF(COUNT(DISTINCT tc.id), 0), 2
    ) as automation_coverage_percent,
    
    ROUND(
        (COUNT(DISTINCT CASE WHEN tr.status = 'passed' THEN tr.id END) * 100.0) / 
        NULLIF(COUNT(DISTINCT tr.id), 0), 2
    ) as pass_coverage_percent,
    
    -- Priority coverage
    ROUND(AVG(tc.priority), 1) as avg_priority,
    COUNT(DISTINCT CASE WHEN tc.priority >= 8 THEN tc.id END) as high_priority_tests,
    COUNT(DISTINCT CASE WHEN tc.priority <= 3 THEN tc.id END) as low_priority_tests,
    
    -- Uncovered areas identification
    COUNT(DISTINCT CASE WHEN tr.id IS NULL THEN tc.id END) as never_executed_tests,
    COUNT(DISTINCT CASE WHEN tc.is_automated = 0 AND tr.id IS NULL THEN tc.id END) as manual_not_executed,
    
    -- Recent activity
    MAX(tr.completed_at) as last_execution_date,
    COUNT(DISTINCT CASE 
        WHEN tr.completed_at > datetime('now', '-7 days') THEN tr.id 
    END) as executions_last_7_days,
    
    COUNT(DISTINCT CASE 
        WHEN tr.completed_at > datetime('now', '-30 days') THEN tr.id 
    END) as executions_last_30_days,
    
    -- Coverage trends
    ROUND((julianday('now') - julianday(MAX(tr.completed_at))) * 24, 1) as hours_since_last_execution,
    
    -- Test maintenance indicators
    COUNT(DISTINCT CASE WHEN tc.updated_at > datetime('now', '-30 days') THEN tc.id END) as recently_updated_tests,
    
    ROUND(
        (COUNT(DISTINCT CASE WHEN tc.updated_at > datetime('now', '-30 days') THEN tc.id END) * 100.0) /
        NULLIF(COUNT(DISTINCT tc.id), 0), 2
    ) as test_maintenance_rate_percent
    
FROM test_plans tp
LEFT JOIN test_cases tc ON tp.id = tc.test_plan_id
LEFT JOIN test_results tr ON tc.id = tr.test_case_id
WHERE tp.status != 'archived'
GROUP BY tp.id, tp.name, tp.test_type, tp.status, module_name
ORDER BY tp.name, module_name;

-- ============================================================================
-- PERFORMANCE TRENDS VIEW
-- ============================================================================
-- Performance trend analysis and regression detection

CREATE VIEW IF NOT EXISTS performance_trends AS
SELECT 
    -- Time grouping (by day)
    DATE(tr.completed_at) as trend_date,
    DATE(tr.completed_at, 'weekday 0', '-6 days') as week_start,
    DATE(tr.completed_at, 'start of month') as month_start,
    
    -- Test identification
    tc.id as test_case_id,
    tc.name as test_case_name,
    tp.id as test_plan_id,
    tp.name as test_plan_name,
    tp.test_type,
    
    -- Environment context
    env.name as environment_name,
    bs.browser_type,
    
    -- Execution timing trends
    COUNT(tr.id) as executions_count,
    ROUND(AVG(tr.duration_ms), 2) as avg_execution_time_ms,
    MIN(tr.duration_ms) as min_execution_time_ms,
    MAX(tr.duration_ms) as max_execution_time_ms,
    ROUND(
        (MAX(tr.duration_ms) - MIN(tr.duration_ms)) * 100.0 / NULLIF(MIN(tr.duration_ms), 0), 2
    ) as execution_time_variance_percent,
    
    -- Performance metrics trends
    ROUND(AVG(pm.page_load_time_ms), 2) as avg_page_load_ms,
    ROUND(AVG(pm.first_contentful_paint_ms), 2) as avg_fcp_ms,
    ROUND(AVG(pm.time_to_interactive_ms), 2) as avg_tti_ms,
    ROUND(AVG(pm.largest_contentful_paint_ms), 2) as avg_lcp_ms,
    ROUND(AVG(pm.cumulative_layout_shift), 4) as avg_cls,
    ROUND(AVG(pm.first_input_delay_ms), 2) as avg_fid_ms,
    
    -- Resource usage trends
    ROUND(AVG(pm.memory_usage_mb), 2) as avg_memory_mb,
    ROUND(AVG(pm.cpu_usage_percent), 2) as avg_cpu_percent,
    ROUND(AVG(pm.network_requests_count), 0) as avg_network_requests,
    
    -- Success rate trends
    ROUND(
        (COUNT(CASE WHEN tr.status = 'passed' THEN 1 END) * 100.0) / 
        NULLIF(COUNT(tr.id), 0), 2
    ) as pass_rate_percent,
    
    -- Performance score calculation (simplified Core Web Vitals)
    ROUND(
        CASE 
            WHEN AVG(pm.page_load_time_ms) <= 2500 
             AND AVG(pm.first_contentful_paint_ms) <= 1800
             AND AVG(pm.cumulative_layout_shift) <= 0.1 
             AND AVG(pm.first_input_delay_ms) <= 100
            THEN 100
            WHEN AVG(pm.page_load_time_ms) <= 4000 
             AND AVG(pm.first_contentful_paint_ms) <= 3000
             AND AVG(pm.cumulative_layout_shift) <= 0.25 
             AND AVG(pm.first_input_delay_ms) <= 300
            THEN 75
            ELSE 50
        END, 0
    ) as performance_score,
    
    -- Bottleneck identification
    CASE 
        WHEN AVG(pm.page_load_time_ms) > 4000 THEN 'Slow Page Load'
        WHEN AVG(pm.first_contentful_paint_ms) > 3000 THEN 'Slow First Paint'
        WHEN AVG(pm.time_to_interactive_ms) > 5000 THEN 'Slow Interactivity'
        WHEN AVG(pm.cumulative_layout_shift) > 0.25 THEN 'Layout Instability'
        WHEN AVG(pm.first_input_delay_ms) > 300 THEN 'Input Responsiveness'
        WHEN AVG(pm.memory_usage_mb) > 500 THEN 'High Memory Usage'
        WHEN AVG(pm.cpu_usage_percent) > 80 THEN 'High CPU Usage'
        ELSE 'No Issues'
    END as primary_bottleneck,
    
    -- Regression detection (simplified)
    CASE 
        WHEN COUNT(tr.id) >= 2 THEN
            CASE 
                WHEN (MAX(tr.duration_ms) - MIN(tr.duration_ms)) > (MIN(tr.duration_ms) * 0.5)
                THEN 'High Variance'
                WHEN AVG(tr.duration_ms) > 
                    (SELECT AVG(duration_ms) FROM test_results 
                     WHERE test_case_id = tc.id 
                     AND completed_at < DATE(tr.completed_at, '-7 days'))
                THEN 'Performance Regression'
                ELSE 'Stable'
            END
        ELSE 'Insufficient Data'
    END as performance_status
    
FROM test_results tr
JOIN test_cases tc ON tr.test_case_id = tc.id
JOIN test_executions e ON tr.execution_id = e.id
JOIN test_plans tp ON e.test_plan_id = tp.id
LEFT JOIN environments env ON e.environment_id = env.id
LEFT JOIN browser_sessions bs ON e.id = bs.execution_id
LEFT JOIN performance_metrics pm ON tr.id = pm.test_result_id
WHERE tr.completed_at IS NOT NULL
  AND tr.status IN ('passed', 'failed') -- Exclude skipped/error for performance analysis
GROUP BY DATE(tr.completed_at), tc.id, tc.name, tp.id, tp.name, tp.test_type, 
         env.name, bs.browser_type
HAVING COUNT(tr.id) > 0
ORDER BY trend_date DESC, avg_execution_time_ms DESC;

-- ============================================================================
-- PERFORMANCE INDEXES FOR REPORTING
-- ============================================================================

-- Reports table indexes
CREATE INDEX IF NOT EXISTS idx_reports_category ON reports(report_category);
CREATE INDEX IF NOT EXISTS idx_reports_type ON reports(report_type);
CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status) WHERE status = 'active';
CREATE INDEX IF NOT EXISTS idx_reports_scheduled ON reports(is_scheduled, schedule_enabled) WHERE is_scheduled = 1;
CREATE INDEX IF NOT EXISTS idx_reports_next_execution ON reports(next_execution) WHERE next_execution IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_reports_created_by ON reports(created_by);
CREATE INDEX IF NOT EXISTS idx_reports_template ON reports(is_template) WHERE is_template = 1;
CREATE INDEX IF NOT EXISTS idx_reports_parent_template ON reports(parent_template_id) WHERE parent_template_id IS NOT NULL;

-- Composite indexes for reports
CREATE INDEX IF NOT EXISTS idx_reports_category_type ON reports(report_category, report_type);
CREATE INDEX IF NOT EXISTS idx_reports_status_updated ON reports(status, updated_at DESC);

-- Report metrics table indexes
CREATE INDEX IF NOT EXISTS idx_report_metrics_report_id ON report_metrics(report_id);
CREATE INDEX IF NOT EXISTS idx_report_metrics_execution ON report_metrics(execution_id) WHERE execution_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_report_metrics_instance ON report_metrics(execution_instance_id);
CREATE INDEX IF NOT EXISTS idx_report_metrics_status ON report_metrics(execution_status);
CREATE INDEX IF NOT EXISTS idx_report_metrics_started ON report_metrics(started_at DESC);
CREATE INDEX IF NOT EXISTS idx_report_metrics_completed ON report_metrics(completed_at DESC) WHERE completed_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_report_metrics_performance ON report_metrics(execution_time_ms DESC);
CREATE INDEX IF NOT EXISTS idx_report_metrics_period ON report_metrics(period_type, period_start, period_end);

-- Composite indexes for report metrics
CREATE INDEX IF NOT EXISTS idx_report_metrics_report_started ON report_metrics(report_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_report_metrics_status_time ON report_metrics(execution_status, execution_time_ms);

-- Enhanced indexes for view performance
CREATE INDEX IF NOT EXISTS idx_test_results_completed_status ON test_results(completed_at DESC, status) WHERE completed_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_cases_plan_automation ON test_cases(test_plan_id, is_automated);
CREATE INDEX IF NOT EXISTS idx_performance_metrics_comprehensive ON performance_metrics(
    test_result_id, page_load_time_ms, first_contentful_paint_ms, cumulative_layout_shift
);

-- ============================================================================
-- STORED PROCEDURES (TRIGGERS) FOR COMPLEX METRICS
-- ============================================================================

-- Auto-update report execution statistics
CREATE TRIGGER IF NOT EXISTS reports_update_stats
AFTER INSERT ON report_metrics
FOR EACH ROW
BEGIN
    UPDATE reports 
    SET execution_count = execution_count + 1,
        last_executed_by = (
            SELECT created_by FROM report_metrics WHERE id = NEW.id LIMIT 1
        ),
        average_execution_time = (
            SELECT AVG(execution_time_ms) 
            FROM report_metrics 
            WHERE report_id = NEW.report_id 
              AND execution_status = 'completed'
        ),
        success_rate = (
            SELECT (COUNT(CASE WHEN execution_status = 'completed' THEN 1 END) * 100.0) / COUNT(*)
            FROM report_metrics 
            WHERE report_id = NEW.report_id
        ),
        last_execution = NEW.started_at,
        error_count = CASE 
            WHEN NEW.execution_status = 'failed' THEN error_count + 1 
            ELSE error_count 
        END,
        last_error_message = CASE 
            WHEN NEW.execution_status = 'failed' THEN 
                json_extract(NEW.error_details, '$[0].message')
            ELSE last_error_message
        END,
        last_error_at = CASE 
            WHEN NEW.execution_status = 'failed' THEN NEW.completed_at
            ELSE last_error_at
        END
    WHERE id = NEW.report_id;
END;

-- Auto-calculate next scheduled execution
CREATE TRIGGER IF NOT EXISTS reports_schedule_next
AFTER UPDATE OF last_execution ON reports
FOR EACH ROW
WHEN NEW.is_scheduled = 1 AND NEW.schedule_enabled = 1 AND NEW.schedule_expression IS NOT NULL
BEGIN
    UPDATE reports 
    SET next_execution = datetime('now', '+1 day') -- Simplified - real implementation would parse cron
    WHERE id = NEW.id;
END;

-- Auto-update timestamps for reports
CREATE TRIGGER IF NOT EXISTS reports_updated_at 
AFTER UPDATE ON reports
FOR EACH ROW
BEGIN
    UPDATE reports SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Performance trend analysis trigger (simplified version)
CREATE TRIGGER IF NOT EXISTS performance_trend_analysis
AFTER INSERT ON performance_metrics
FOR EACH ROW
BEGIN
    -- This would trigger more complex analytics in a real implementation
    -- For now, we'll just ensure the performance data is properly linked
    UPDATE test_results 
    SET metadata = json_set(
        COALESCE(metadata, '{}'), 
        '$.performance_analyzed', 
        'true'
    )
    WHERE id = NEW.test_result_id;
END;

-- ============================================================================
-- SAMPLE REPORT TEMPLATES AND CONFIGURATION
-- ============================================================================

-- Sample report templates
INSERT OR IGNORE INTO reports (
    name, description, report_category, report_type, template_config, 
    query_definition, is_template, created_by, status
) VALUES
('Execution Summary Report', 'Standard test execution summary with pass/fail rates', 'execution', 'template',
 '{"sections": ["summary", "results", "trends"], "charts": ["pass_rate", "duration"], "tables": ["test_results"]}',
 'SELECT * FROM execution_summaries WHERE execution_id = ?', 1, 1, 'active'),

('Performance Trend Analysis', 'Performance metrics and trend analysis over time', 'performance', 'template',
 '{"sections": ["performance", "trends", "bottlenecks"], "charts": ["load_times", "resource_usage"], "alerts": ["regression"]}',
 'SELECT * FROM performance_trends WHERE test_case_id = ? AND trend_date >= ?', 1, 1, 'active'),

('Test Coverage Report', 'Comprehensive test coverage analysis by module', 'coverage', 'template',
 '{"sections": ["coverage_overview", "module_breakdown", "gaps"], "charts": ["coverage_by_module", "automation_rate"]}',
 'SELECT * FROM test_coverage WHERE test_plan_id = ?', 1, 1, 'active'),

('Weekly Test Summary', 'Weekly summary report for stakeholders', 'summary', 'template',
 '{"sections": ["week_summary", "key_metrics", "issues"], "format": "executive", "charts": ["weekly_trends"]}',
 'SELECT * FROM execution_summaries WHERE started_at >= date("now", "-7 days")', 1, 1, 'active');

-- Sample scheduled reports
INSERT OR IGNORE INTO reports (
    name, description, report_category, report_type, template_config,
    query_definition, is_scheduled, schedule_expression, schedule_enabled,
    email_recipients, created_by, status, parent_template_id
) VALUES
('Daily Execution Report', 'Automated daily execution summary', 'execution', 'scheduled',
 '{"sections": ["daily_summary"], "format": "email", "charts": ["daily_pass_rate"]}',
 'SELECT * FROM execution_summaries WHERE DATE(started_at) = DATE("now", "-1 day")',
 1, '0 8 * * *', 1, '["admin@wintestlab.local"]', 1, 'active', 1);

-- System configuration for reporting
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('report_max_execution_time', '600', 'Maximum report execution time in seconds'),
('report_cache_enabled', 'true', 'Enable report result caching'),
('report_email_enabled', 'false', 'Enable email report distribution'),
('report_retention_days', '90', 'Days to keep generated report files'),
('report_concurrent_limit', '3', 'Maximum concurrent report executions'),
('performance_baseline_days', '30', 'Days of data to use for performance baselines'),
('trend_analysis_min_data_points', '5', 'Minimum data points required for trend analysis'),
('regression_threshold_percent', '25', 'Performance regression threshold percentage');

-- Record migration completion
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'migration_004_applied', 
    'true', 
    'Day 4 reporting and analytics migration applied - Reports, ReportMetrics, and Views',
    CURRENT_TIMESTAMP
);

-- Update schema version
UPDATE system_config 
SET value = '"1.3.0"', updated_at = CURRENT_TIMESTAMP
WHERE key = 'schema_version';

COMMIT;

-- ============================================================================
-- POST-MIGRATION OPTIMIZATION
-- ============================================================================

-- Analyze new tables for query optimization
ANALYZE reports;
ANALYZE report_metrics;

-- Update statistics for all tables to optimize view performance
ANALYZE;

-- Display completion message
SELECT 'Migration 004: Day 4 reporting and analytics completed successfully!' as message,
       'Added Reports, ReportMetrics tables and ExecutionSummaries, TestCoverage, PerformanceTrends views' as details;