-- WinTestLab v7 Migration: Data Retention Policies
-- Migration: 003_data_retention_policies.sql
-- Created: September 14, 2025
-- Purpose: Implement automated data retention, archiving, and cleanup policies

-- =====================================================
-- DATA RETENTION POLICIES IMPLEMENTATION
-- =====================================================

-- Start transaction to ensure atomicity
BEGIN;

-- Enable the pg_cron extension for scheduled jobs (if not already enabled)
CREATE EXTENSION IF NOT EXISTS pg_cron;

-- =====================================================
-- ARCHIVE SCHEMA CREATION
-- =====================================================

-- Create archive schema for long-term data storage
CREATE SCHEMA IF NOT EXISTS archive;

-- Grant appropriate permissions
GRANT USAGE ON SCHEMA archive TO postgres;
GRANT CREATE ON SCHEMA archive TO postgres;

-- =====================================================
-- ARCHIVE TABLES CREATION
-- =====================================================

-- Archived test results (structure mirrors main table)
CREATE TABLE IF NOT EXISTS archive.test_results (
    id UUID PRIMARY KEY,
    execution_id UUID,
    test_case_id UUID,
    status VARCHAR(50) NOT NULL,
    duration_ms INTEGER,
    attempts INTEGER DEFAULT 1,
    error_message TEXT,
    error_stack_trace TEXT,
    actual_results JSONB,
    metadata JSONB,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    original_created_at TIMESTAMP
);

-- Archived test executions
CREATE TABLE IF NOT EXISTS archive.test_executions (
    id UUID PRIMARY KEY,
    test_plan_id UUID,
    environment_id UUID,
    status VARCHAR(50) NOT NULL,
    trigger_type VARCHAR(50),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    duration_ms INTEGER,
    config JSONB,
    executed_by UUID,
    created_at TIMESTAMP,
    archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Archived test artifacts (metadata only, files handled separately)
CREATE TABLE IF NOT EXISTS archive.test_artifacts (
    id UUID PRIMARY KEY,
    execution_id UUID,
    test_result_id UUID,
    artifact_type VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    file_size BIGINT,
    mime_type VARCHAR(100),
    metadata JSONB,
    retention_days INTEGER,
    created_at TIMESTAMP,
    archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Archived audit logs for compliance
CREATE TABLE IF NOT EXISTS archive.audit_logs (
    id BIGINT PRIMARY KEY,
    user_id UUID,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50),
    entity_id UUID,
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    created_at TIMESTAMP,
    archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes on archive tables for better query performance
CREATE INDEX IF NOT EXISTS idx_archive_results_execution ON archive.test_results(execution_id);
CREATE INDEX IF NOT EXISTS idx_archive_results_completed ON archive.test_results(completed_at DESC);
CREATE INDEX IF NOT EXISTS idx_archive_executions_plan ON archive.test_executions(test_plan_id);
CREATE INDEX IF NOT EXISTS idx_archive_executions_date ON archive.test_executions(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_archive_artifacts_execution ON archive.test_artifacts(execution_id);
CREATE INDEX IF NOT EXISTS idx_archive_audit_user ON archive.audit_logs(user_id, created_at DESC);

-- =====================================================
-- DATA RETENTION FUNCTIONS
-- =====================================================

-- Main cleanup function for test artifacts based on retention policy
CREATE OR REPLACE FUNCTION cleanup_old_artifacts()
RETURNS void AS $$
DECLARE
    deleted_count INTEGER := 0;
    archived_count INTEGER := 0;
BEGIN
    -- Archive and delete expired artifacts with specific retention policies
    WITH expired_artifacts AS (
        SELECT id, file_path, created_at + INTERVAL '1 day' * retention_days as expiry_date
        FROM test_artifacts 
        WHERE retention_days IS NOT NULL 
        AND created_at + INTERVAL '1 day' * retention_days < CURRENT_TIMESTAMP
    )
    DELETE FROM test_artifacts 
    WHERE id IN (SELECT id FROM expired_artifacts);
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    
    -- Delete old artifacts without retention policy (default 30 days)
    DELETE FROM test_artifacts 
    WHERE retention_days IS NULL 
    AND created_at < CURRENT_TIMESTAMP - INTERVAL '30 days';
    
    GET DIAGNOSTICS archived_count = ROW_COUNT;
    deleted_count := deleted_count + archived_count;
    
    -- Log cleanup activity
    INSERT INTO audit_logs (user_id, action, entity_type, new_values, ip_address)
    VALUES (
        NULL,
        'CLEANUP_ARTIFACTS',
        'SYSTEM_MAINTENANCE',
        jsonb_build_object(
            'deleted_count', deleted_count,
            'cleanup_date', CURRENT_TIMESTAMP,
            'retention_policy', 'automated'
        ),
        '127.0.0.1'::inet
    );
    
    RAISE NOTICE 'Cleaned up % test artifacts', deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Archive old test results (90+ days old)
CREATE OR REPLACE FUNCTION archive_old_test_results()
RETURNS void AS $$
DECLARE
    archived_count INTEGER := 0;
BEGIN
    -- Insert old test results into archive
    INSERT INTO archive.test_results (
        id, execution_id, test_case_id, status, duration_ms, attempts,
        error_message, error_stack_trace, actual_results, metadata,
        started_at, completed_at, original_created_at
    )
    SELECT 
        id, execution_id, test_case_id, status, duration_ms, attempts,
        error_message, error_stack_trace, actual_results, metadata,
        started_at, completed_at, completed_at as original_created_at
    FROM test_results 
    WHERE completed_at < CURRENT_TIMESTAMP - INTERVAL '90 days'
    AND completed_at IS NOT NULL
    ON CONFLICT (id) DO NOTHING;
    
    -- Delete archived results from main table
    DELETE FROM test_results 
    WHERE completed_at < CURRENT_TIMESTAMP - INTERVAL '90 days'
    AND completed_at IS NOT NULL;
    
    GET DIAGNOSTICS archived_count = ROW_COUNT;
    
    -- Log archival activity
    INSERT INTO audit_logs (user_id, action, entity_type, new_values, ip_address)
    VALUES (
        NULL,
        'ARCHIVE_TEST_RESULTS',
        'SYSTEM_MAINTENANCE',
        jsonb_build_object(
            'archived_count', archived_count,
            'archive_date', CURRENT_TIMESTAMP,
            'retention_days', 90
        ),
        '127.0.0.1'::inet
    );
    
    RAISE NOTICE 'Archived % test results older than 90 days', archived_count;
END;
$$ LANGUAGE plpgsql;

-- Archive old test executions (180+ days old)
CREATE OR REPLACE FUNCTION archive_old_executions()
RETURNS void AS $$
DECLARE
    archived_count INTEGER := 0;
BEGIN
    -- Insert old executions into archive
    INSERT INTO archive.test_executions (
        id, test_plan_id, environment_id, status, trigger_type,
        started_at, completed_at, duration_ms, config, executed_by, created_at
    )
    SELECT 
        id, test_plan_id, environment_id, status, trigger_type,
        started_at, completed_at, duration_ms, config, executed_by, created_at
    FROM test_executions 
    WHERE completed_at < CURRENT_TIMESTAMP - INTERVAL '180 days'
    AND completed_at IS NOT NULL
    ON CONFLICT (id) DO NOTHING;
    
    -- Delete archived executions from main table
    DELETE FROM test_executions 
    WHERE completed_at < CURRENT_TIMESTAMP - INTERVAL '180 days'
    AND completed_at IS NOT NULL;
    
    GET DIAGNOSTICS archived_count = ROW_COUNT;
    
    -- Log archival activity
    INSERT INTO audit_logs (user_id, action, entity_type, new_values, ip_address)
    VALUES (
        NULL,
        'ARCHIVE_EXECUTIONS',
        'SYSTEM_MAINTENANCE',
        jsonb_build_object(
            'archived_count', archived_count,
            'archive_date', CURRENT_TIMESTAMP,
            'retention_days', 180
        ),
        '127.0.0.1'::inet
    );
    
    RAISE NOTICE 'Archived % test executions older than 180 days', archived_count;
END;
$$ LANGUAGE plpgsql;

-- Clean up browser session logs (7+ days old)
CREATE OR REPLACE FUNCTION cleanup_browser_logs()
RETURNS void AS $$
DECLARE
    network_deleted INTEGER := 0;
    console_deleted INTEGER := 0;
    interaction_deleted INTEGER := 0;
    session_deleted INTEGER := 0;
BEGIN
    -- Delete old network logs (these can be very large)
    DELETE FROM network_logs 
    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '7 days';
    GET DIAGNOSTICS network_deleted = ROW_COUNT;
    
    -- Delete old console logs
    DELETE FROM console_logs 
    WHERE timestamp < CURRENT_TIMESTAMP - INTERVAL '7 days';
    GET DIAGNOSTICS console_deleted = ROW_COUNT;
    
    -- Delete old page interactions (keep for 14 days for debugging)
    DELETE FROM page_interactions 
    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '14 days';
    GET DIAGNOSTICS interaction_deleted = ROW_COUNT;
    
    -- Clean up old closed browser sessions (30+ days)
    DELETE FROM browser_sessions 
    WHERE closed_at IS NOT NULL 
    AND closed_at < CURRENT_TIMESTAMP - INTERVAL '30 days';
    GET DIAGNOSTICS session_deleted = ROW_COUNT;
    
    -- Log cleanup activity
    INSERT INTO audit_logs (user_id, action, entity_type, new_values, ip_address)
    VALUES (
        NULL,
        'CLEANUP_BROWSER_LOGS',
        'SYSTEM_MAINTENANCE',
        jsonb_build_object(
            'network_logs_deleted', network_deleted,
            'console_logs_deleted', console_deleted,
            'interactions_deleted', interaction_deleted,
            'sessions_deleted', session_deleted,
            'cleanup_date', CURRENT_TIMESTAMP
        ),
        '127.0.0.1'::inet
    );
    
    RAISE NOTICE 'Browser log cleanup: network=%, console=%, interactions=%, sessions=%', 
                 network_deleted, console_deleted, interaction_deleted, session_deleted;
END;
$$ LANGUAGE plpgsql;

-- Archive old audit logs (1+ year old) for compliance
CREATE OR REPLACE FUNCTION archive_audit_logs()
RETURNS void AS $$
DECLARE
    archived_count INTEGER := 0;
BEGIN
    -- Archive audit logs older than 1 year
    INSERT INTO archive.audit_logs (
        id, user_id, action, entity_type, entity_id, old_values, 
        new_values, ip_address, created_at
    )
    SELECT 
        id, user_id, action, entity_type, entity_id, old_values, 
        new_values, ip_address, created_at
    FROM audit_logs 
    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '1 year'
    ON CONFLICT (id) DO NOTHING;
    
    -- Delete archived audit logs from main table
    DELETE FROM audit_logs 
    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '1 year';
    
    GET DIAGNOSTICS archived_count = ROW_COUNT;
    
    -- Log archival (to archive table since main audit_logs was cleaned)
    INSERT INTO archive.audit_logs (user_id, action, entity_type, new_values, ip_address, created_at)
    VALUES (
        NULL,
        'ARCHIVE_AUDIT_LOGS',
        'SYSTEM_MAINTENANCE',
        jsonb_build_object(
            'archived_count', archived_count,
            'archive_date', CURRENT_TIMESTAMP,
            'retention_years', 1
        ),
        '127.0.0.1'::inet,
        CURRENT_TIMESTAMP
    );
    
    RAISE NOTICE 'Archived % audit logs older than 1 year', archived_count;
END;
$$ LANGUAGE plpgsql;

-- Clean up expired user sessions
CREATE OR REPLACE FUNCTION cleanup_expired_sessions()
RETURNS void AS $$
DECLARE
    deleted_count INTEGER := 0;
BEGIN
    -- Delete expired user sessions
    DELETE FROM user_sessions 
    WHERE expires_at < CURRENT_TIMESTAMP;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    
    -- Also clean up very old sessions regardless of expiry (safety measure)
    DELETE FROM user_sessions 
    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '30 days';
    
    -- Log cleanup activity
    INSERT INTO audit_logs (user_id, action, entity_type, new_values, ip_address)
    VALUES (
        NULL,
        'CLEANUP_EXPIRED_SESSIONS',
        'SYSTEM_MAINTENANCE',
        jsonb_build_object(
            'deleted_count', deleted_count,
            'cleanup_date', CURRENT_TIMESTAMP
        ),
        '127.0.0.1'::inet
    );
    
    RAISE NOTICE 'Cleaned up % expired user sessions', deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Comprehensive cleanup function
CREATE OR REPLACE FUNCTION daily_maintenance_cleanup()
RETURNS void AS $$
BEGIN
    RAISE NOTICE 'Starting daily maintenance cleanup at %', CURRENT_TIMESTAMP;
    
    -- Run all cleanup functions in sequence
    PERFORM cleanup_old_artifacts();
    PERFORM cleanup_browser_logs();
    PERFORM cleanup_expired_sessions();
    
    -- Update table statistics after cleanup
    ANALYZE test_artifacts;
    ANALYZE network_logs;
    ANALYZE console_logs;
    ANALYZE page_interactions;
    ANALYZE browser_sessions;
    ANALYZE user_sessions;
    
    RAISE NOTICE 'Daily maintenance cleanup completed at %', CURRENT_TIMESTAMP;
END;
$$ LANGUAGE plpgsql;

-- Weekly archival function
CREATE OR REPLACE FUNCTION weekly_archival_process()
RETURNS void AS $$
BEGIN
    RAISE NOTICE 'Starting weekly archival process at %', CURRENT_TIMESTAMP;
    
    -- Run archival functions
    PERFORM archive_old_test_results();
    PERFORM archive_old_executions();
    
    -- Update statistics after archival
    ANALYZE test_results;
    ANALYZE test_executions;
    ANALYZE archive.test_results;
    ANALYZE archive.test_executions;
    
    RAISE NOTICE 'Weekly archival process completed at %', CURRENT_TIMESTAMP;
END;
$$ LANGUAGE plpgsql;

-- Monthly compliance archival
CREATE OR REPLACE FUNCTION monthly_compliance_archival()
RETURNS void AS $$
BEGIN
    RAISE NOTICE 'Starting monthly compliance archival at %', CURRENT_TIMESTAMP;
    
    -- Archive audit logs for compliance
    PERFORM archive_audit_logs();
    
    -- Clean up very old background jobs (completed/failed > 30 days)
    DELETE FROM background_jobs 
    WHERE completed_at IS NOT NULL 
    AND completed_at < CURRENT_TIMESTAMP - INTERVAL '30 days'
    AND status IN ('completed', 'failed');
    
    -- Update statistics
    ANALYZE audit_logs;
    ANALYZE background_jobs;
    ANALYZE archive.audit_logs;
    
    RAISE NOTICE 'Monthly compliance archival completed at %', CURRENT_TIMESTAMP;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- SCHEDULED JOBS CONFIGURATION
-- =====================================================

-- Schedule daily cleanup at 2 AM
SELECT cron.schedule(
    'daily-cleanup', 
    '0 2 * * *', 
    'SELECT daily_maintenance_cleanup();'
);

-- Schedule weekly archival on Sundays at 3 AM
SELECT cron.schedule(
    'weekly-archival', 
    '0 3 * * 0', 
    'SELECT weekly_archival_process();'
);

-- Schedule monthly compliance archival on 1st of each month at 1 AM
SELECT cron.schedule(
    'monthly-compliance', 
    '0 1 1 * *', 
    'SELECT monthly_compliance_archival();'
);

-- Schedule vacuum and analyze weekly on Saturdays at 4 AM
SELECT cron.schedule(
    'weekly-vacuum', 
    '0 4 * * 6', 
    'VACUUM ANALYZE;'
);

-- =====================================================
-- MONITORING AND ALERTING FUNCTIONS
-- =====================================================

-- Function to check data retention compliance
CREATE OR REPLACE FUNCTION check_retention_compliance()
RETURNS TABLE(
    table_name text,
    old_records_count bigint,
    oldest_record_date timestamp,
    compliance_status text
) AS $$
BEGIN
    RETURN QUERY
    WITH retention_check AS (
        SELECT 
            'test_artifacts' as table_name,
            COUNT(*) as old_records,
            MIN(created_at) as oldest_date,
            CASE 
                WHEN MIN(created_at) < CURRENT_TIMESTAMP - INTERVAL '60 days' THEN 'WARNING'
                WHEN MIN(created_at) < CURRENT_TIMESTAMP - INTERVAL '90 days' THEN 'CRITICAL'
                ELSE 'OK'
            END as status
        FROM test_artifacts
        WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '30 days'
        
        UNION ALL
        
        SELECT 
            'test_results' as table_name,
            COUNT(*) as old_records,
            MIN(completed_at) as oldest_date,
            CASE 
                WHEN MIN(completed_at) < CURRENT_TIMESTAMP - INTERVAL '120 days' THEN 'WARNING'
                WHEN MIN(completed_at) < CURRENT_TIMESTAMP - INTERVAL '180 days' THEN 'CRITICAL'
                ELSE 'OK'
            END as status
        FROM test_results
        WHERE completed_at < CURRENT_TIMESTAMP - INTERVAL '90 days'
        AND completed_at IS NOT NULL
        
        UNION ALL
        
        SELECT 
            'audit_logs' as table_name,
            COUNT(*) as old_records,
            MIN(created_at) as oldest_date,
            CASE 
                WHEN MIN(created_at) < CURRENT_TIMESTAMP - INTERVAL '18 months' THEN 'CRITICAL'
                WHEN MIN(created_at) < CURRENT_TIMESTAMP - INTERVAL '15 months' THEN 'WARNING'
                ELSE 'OK'
            END as status
        FROM audit_logs
        WHERE created_at < CURRENT_TIMESTAMP - INTERVAL '1 year'
    )
    SELECT rc.table_name::text, rc.old_records, rc.oldest_date, rc.status::text
    FROM retention_check rc
    WHERE rc.old_records > 0;
END;
$$ LANGUAGE plpgsql;

-- Function to get storage usage statistics
CREATE OR REPLACE FUNCTION get_storage_stats()
RETURNS TABLE(
    schema_name text,
    table_name text,
    table_size text,
    index_size text,
    total_size text,
    row_count bigint
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        schemaname::text,
        tablename::text,
        pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename))::text as table_size,
        pg_size_pretty(pg_indexes_size(schemaname||'.'||tablename))::text as index_size,
        pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename) + pg_indexes_size(schemaname||'.'||tablename))::text as total_size,
        COALESCE(c.reltuples::bigint, 0) as row_count
    FROM pg_tables pt
    LEFT JOIN pg_class c ON c.relname = pt.tablename
    WHERE pt.schemaname IN ('public', 'archive')
    ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- CONFIGURATION TABLE FOR RETENTION POLICIES
-- =====================================================

-- Insert default retention policies into system_config
INSERT INTO system_config (key, value, description) VALUES 
('retention.artifacts.default_days', '30', 'Default retention period for test artifacts in days'),
('retention.test_results.archive_days', '90', 'Days before test results are archived'),
('retention.executions.archive_days', '180', 'Days before test executions are archived'),
('retention.browser_logs.cleanup_days', '7', 'Days before browser logs are cleaned up'),
('retention.audit_logs.archive_years', '1', 'Years before audit logs are archived'),
('retention.user_sessions.max_age_days', '30', 'Maximum age for user sessions'),
('maintenance.vacuum.enabled', 'true', 'Enable automatic vacuum operations'),
('maintenance.cleanup.enabled', 'true', 'Enable automatic cleanup operations'),
('maintenance.archival.enabled', 'true', 'Enable automatic archival operations')
ON CONFLICT (key) DO NOTHING;

-- =====================================================
-- COMMIT TRANSACTION
-- =====================================================

COMMIT;

-- Log successful completion
INSERT INTO audit_logs (user_id, action, entity_type, entity_id, new_values, ip_address)
VALUES (
    NULL,
    'MIGRATION_COMPLETE',
    'DATA_RETENTION',
    gen_random_uuid(),
    '{"migration": "003_data_retention_policies.sql", "status": "completed", "scheduled_jobs": 4, "functions_created": 8, "timestamp": "' || CURRENT_TIMESTAMP || '"}'::jsonb,
    '127.0.0.1'::inet
);

-- Display validation results
SELECT 'Data Retention Policies Implementation Results:' as message;
SELECT * FROM get_storage_stats() LIMIT 10;
SELECT '' as separator;
SELECT 'Scheduled Jobs:' as job_info;
SELECT jobname, schedule, active FROM cron.job WHERE jobname LIKE '%cleanup%' OR jobname LIKE '%archival%' OR jobname LIKE '%vacuum%';
SELECT '' as separator2;
SELECT 'Retention Compliance Check:' as compliance_info;
SELECT * FROM check_retention_compliance();

-- Final recommendations
SELECT 'Migration 003_data_retention_policies.sql completed successfully.' as result;
SELECT 'Automated cleanup scheduled: Daily at 2 AM, Weekly archival on Sundays at 3 AM' as schedule_info;
SELECT 'Monitor retention compliance using: SELECT * FROM check_retention_compliance();' as monitoring_note;
SELECT 'Monitor storage usage using: SELECT * FROM get_storage_stats();' as storage_note;