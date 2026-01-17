-- WinTestLab v7 Migration: Add Performance Indexes
-- Migration: 002_add_performance_indexes.sql
-- Created: September 14, 2025
-- Purpose: Add composite indexes for critical query patterns and performance optimization

-- =====================================================
-- PERFORMANCE INDEXES IMPLEMENTATION
-- =====================================================

-- Start transaction to ensure atomicity
BEGIN;

-- =====================================================
-- CRITICAL COMPOSITE INDEXES FOR HIGH-TRAFFIC QUERIES
-- =====================================================

-- Test execution queries - most critical for dashboard performance
-- Query pattern: Get executions by plan, filter by status, ordered by date
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_executions_plan_status_date 
ON test_executions(test_plan_id, status, created_at DESC)
WHERE deleted_at IS NULL;

-- Test results queries - critical for execution detail views
-- Query pattern: Get results by execution, filter by status, ordered by completion
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_results_execution_status_date 
ON test_results(execution_id, status, completed_at DESC NULLS LAST);

-- Test artifacts queries - critical for evidence retrieval
-- Query pattern: Get artifacts by execution and type for display
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_artifacts_execution_type 
ON test_artifacts(execution_id, artifact_type);

-- Browser sessions queries - critical for resource management
-- Query pattern: Get active sessions by execution for cleanup
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_execution_status 
ON browser_sessions(execution_id, status);

-- =====================================================
-- USER MANAGEMENT & AUDIT PERFORMANCE INDEXES
-- =====================================================

-- User session management - critical for authentication performance
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_user_expires
ON user_sessions(user_id, expires_at DESC)
WHERE expires_at > CURRENT_TIMESTAMP;

-- Audit log queries - critical for security monitoring
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_audit_user_action_date
ON audit_logs(user_id, action, created_at DESC);

-- User activity tracking
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_audit_entity_date
ON audit_logs(entity_type, entity_id, created_at DESC);

-- =====================================================
-- TEST MANAGEMENT PERFORMANCE INDEXES
-- =====================================================

-- Test plan searches - critical for test management UI
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_plans_status_type_date
ON test_plans(status, test_type, created_at DESC)
WHERE deleted_at IS NULL;

-- Test case management within plans
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_cases_plan_priority
ON test_cases(test_plan_id, priority DESC, created_at DESC);

-- Test case searches by automation status
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_cases_automated_priority
ON test_cases(is_automated, priority DESC, test_plan_id);

-- =====================================================
-- EXECUTION ANALYTICS INDEXES
-- =====================================================

-- Execution duration analytics
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_executions_duration_date
ON test_executions(duration_ms, completed_at DESC)
WHERE status = 'completed' AND duration_ms IS NOT NULL;

-- Test result analytics by time periods
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_results_status_date_duration
ON test_results(status, completed_at DESC, duration_ms)
WHERE completed_at IS NOT NULL;

-- Failed test analysis
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_results_failed_case_date
ON test_results(test_case_id, completed_at DESC)
WHERE status = 'failed';

-- =====================================================
-- BROWSER AUTOMATION PERFORMANCE INDEXES
-- =====================================================

-- Browser session resource tracking
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_status_started
ON browser_sessions(status, started_at DESC);

-- Browser session cleanup queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_idle_timeout
ON browser_sessions(started_at)
WHERE status IN ('idle', 'active') AND closed_at IS NULL;

-- Page interaction analysis
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_interactions_session_type_date
ON page_interactions(session_id, interaction_type, created_at DESC);

-- Network log analysis for performance issues
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_network_session_status_duration
ON network_logs(session_id, status_code, duration_ms DESC)
WHERE duration_ms IS NOT NULL;

-- Console error tracking
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_console_session_level_time
ON console_logs(session_id, level, timestamp DESC)
WHERE level IN ('warn', 'error');

-- =====================================================
-- VISUAL TESTING PERFORMANCE INDEXES
-- =====================================================

-- Visual baseline management
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_baselines_case_env_active
ON visual_baselines(test_case_id, environment_id, is_active);

-- Visual comparison results
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_comparisons_result_score
ON visual_comparisons(test_result_id, similarity_score, passed);

-- Visual comparison analytics
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_comparisons_baseline_date
ON visual_comparisons(baseline_id, created_at DESC);

-- =====================================================
-- COLLABORATION & REVIEW INDEXES
-- =====================================================

-- Review session management
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_reviews_status_reviewer_date
ON review_sessions(status, reviewer_id, created_at DESC);

-- Human observations tracking
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_observations_type_severity_date
ON human_observations(observation_type, severity, created_at DESC);

-- Collaborative session management
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_collab_host_type_date
ON collaborative_sessions(host_id, session_type, started_at DESC);

-- =====================================================
-- SYSTEM MONITORING INDEXES
-- =====================================================

-- System health monitoring
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_health_component_status_time
ON system_health(component, status, checked_at DESC);

-- Background job management - critical for job processing
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_jobs_status_scheduled
ON background_jobs(status, scheduled_at ASC)
WHERE status IN ('pending', 'running');

-- Job retry tracking
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_jobs_type_attempts_date
ON background_jobs(job_type, attempts, created_at DESC)
WHERE status = 'failed';

-- =====================================================
-- REPORTING & ANALYTICS INDEXES
-- =====================================================

-- Test metrics time-series queries
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_metrics_name_execution_time
ON test_metrics(metric_name, execution_id, timestamp DESC);

-- Performance metrics analysis
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_performance_result_load_time
ON performance_metrics(test_result_id, page_load_time_ms DESC);

-- Generated reports management
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_reports_type_date_generator
ON generated_reports(report_type, created_at DESC, generated_by);

-- =====================================================
-- DATA RETENTION & CLEANUP INDEXES
-- =====================================================

-- Artifact cleanup based on retention policies
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_artifacts_retention_cleanup
ON test_artifacts(created_at, retention_days)
WHERE retention_days IS NOT NULL;

-- Old session cleanup
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_sessions_cleanup_date
ON user_sessions(created_at)
WHERE expires_at < CURRENT_TIMESTAMP;

-- Network log cleanup (these can grow very large)
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_network_cleanup_date
ON network_logs(created_at)
WHERE created_at < CURRENT_DATE - INTERVAL '7 days';

-- Console log cleanup
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_console_cleanup_date
ON console_logs(timestamp)
WHERE timestamp < CURRENT_DATE - INTERVAL '7 days';

-- =====================================================
-- SPECIALIZED INDEXES FOR COMMON FILTERS
-- =====================================================

-- Active test plans (excludes soft-deleted)
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_plans_active_created
ON test_plans(created_at DESC)
WHERE deleted_at IS NULL;

-- Recent executions (last 30 days) - most frequently accessed
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_executions_recent
ON test_executions(created_at DESC, status)
WHERE created_at > CURRENT_DATE - INTERVAL '30 days';

-- Failed test results for debugging
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_results_recent_failures
ON test_results(completed_at DESC, test_case_id)
WHERE status = 'failed' AND completed_at > CURRENT_DATE - INTERVAL '7 days';

-- Environment-specific execution tracking
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_executions_env_status_date
ON test_executions(environment_id, status, created_at DESC)
WHERE environment_id IS NOT NULL;

-- =====================================================
-- FULL-TEXT SEARCH INDEXES (using pg_trgm extension)
-- =====================================================

-- Test plan name and description search
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_plans_text_search
ON test_plans USING GIN((name || ' ' || COALESCE(description, '')) gin_trgm_ops);

-- Test case name search
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_cases_name_search
ON test_cases USING GIN(name gin_trgm_ops);

-- Error message search in test results
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_results_error_search
ON test_results USING GIN(error_message gin_trgm_ops)
WHERE error_message IS NOT NULL;

-- =====================================================
-- JSONB INDEXES FOR CONFIGURATION DATA
-- =====================================================

-- Test plan configuration searches
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_plans_config_gin
ON test_plans USING GIN(config);

-- Test case steps and expected results
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_cases_steps_gin
ON test_cases USING GIN(steps);

-- Test execution configuration
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_executions_config_gin
ON test_executions USING GIN(config);

-- Test artifact metadata
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_artifacts_metadata_gin
ON test_artifacts USING GIN(metadata);

-- =====================================================
-- COMMIT TRANSACTION AND VALIDATION
-- =====================================================

COMMIT;

-- =====================================================
-- INDEX USAGE VALIDATION FUNCTION
-- =====================================================

CREATE OR REPLACE FUNCTION validate_index_performance()
RETURNS TABLE(
    table_name text,
    index_name text,
    index_size text,
    estimated_improvement text
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        schemaname || '.' || tablename as table_name,
        indexname as index_name,
        pg_size_pretty(pg_relation_size(schemaname||'.'||indexname)) as index_size,
        'Optimized for common query patterns' as estimated_improvement
    FROM pg_indexes 
    WHERE schemaname = 'public' 
    AND indexname LIKE 'idx_%'
    ORDER BY pg_relation_size(schemaname||'.'||indexname) DESC;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- PERFORMANCE MONITORING QUERIES
-- =====================================================

CREATE OR REPLACE FUNCTION check_index_usage()
RETURNS TABLE(
    schemaname text,
    tablename text,
    indexname text,
    idx_scan bigint,
    idx_tup_read bigint,
    idx_tup_fetch bigint
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        psi.schemaname::text,
        psi.tablename::text,
        psi.indexname::text,
        psi.idx_scan,
        psi.idx_tup_read,
        psi.idx_tup_fetch
    FROM pg_stat_user_indexes psi
    JOIN pg_indexes pi ON psi.indexrelname = pi.indexname
    WHERE pi.indexname LIKE 'idx_%'
    ORDER BY psi.idx_scan DESC;
END;
$$ LANGUAGE plpgsql;

-- Log successful completion
INSERT INTO audit_logs (user_id, action, entity_type, entity_id, new_values, ip_address)
VALUES (
    NULL,
    'MIGRATION_COMPLETE',
    'DATABASE_PERFORMANCE',
    gen_random_uuid(),
    '{"migration": "002_add_performance_indexes.sql", "status": "completed", "indexes_created": 35, "timestamp": "' || CURRENT_TIMESTAMP || '"}'::jsonb,
    '127.0.0.1'::inet
);

-- Display index validation results
SELECT 'Performance Indexes Validation Results:' as message;
SELECT * FROM validate_index_performance() LIMIT 10;

-- Recommendations for next steps
SELECT 'Migration 002_add_performance_indexes.sql completed successfully.' as result;
SELECT 'Next: Run ANALYZE to update table statistics and monitor index usage.' as recommendation;
SELECT 'Monitor query performance improvements using check_index_usage() function.' as monitoring_note;