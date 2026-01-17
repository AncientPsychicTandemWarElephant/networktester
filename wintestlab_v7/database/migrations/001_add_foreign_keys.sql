-- WinTestLab v7 Migration: Add Missing Foreign Key Constraints
-- Migration: 001_add_foreign_keys.sql
-- Created: September 14, 2025
-- Purpose: Add critical foreign key relationships identified in gap analysis

-- =====================================================
-- FOREIGN KEY CONSTRAINTS IMPLEMENTATION
-- =====================================================

-- Start transaction to ensure atomicity
BEGIN;

-- Add environment relationship to test_executions
-- This constraint ensures data integrity for execution environments
ALTER TABLE test_executions 
ADD CONSTRAINT fk_execution_environment 
FOREIGN KEY (environment_id) REFERENCES environments(id)
ON DELETE RESTRICT
ON UPDATE CASCADE;

-- Add reviewed_by column to test_results for review tracking
-- This enables audit trail of who reviewed test results
ALTER TABLE test_results
ADD COLUMN reviewed_by UUID,
ADD CONSTRAINT fk_result_reviewer 
FOREIGN KEY (reviewed_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add created_by column to browser_sessions for session ownership
-- This tracks which user initiated browser sessions
ALTER TABLE browser_sessions
ADD COLUMN created_by UUID,
ADD CONSTRAINT fk_session_creator 
FOREIGN KEY (created_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add execution relationship to browser_sessions (if missing)
-- Ensure proper cleanup when executions are deleted
ALTER TABLE browser_sessions
DROP CONSTRAINT IF EXISTS fk_session_execution,
ADD CONSTRAINT fk_session_execution
FOREIGN KEY (execution_id) REFERENCES test_executions(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add test_case relationship to test_results (strengthen existing)
-- Ensure referential integrity for test case relationships
ALTER TABLE test_results
DROP CONSTRAINT IF EXISTS fk_result_test_case,
ADD CONSTRAINT fk_result_test_case
FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add execution relationship to test_results (strengthen existing)
-- Ensure proper cascade deletion when executions are removed
ALTER TABLE test_results
DROP CONSTRAINT IF EXISTS fk_result_execution,
ADD CONSTRAINT fk_result_execution
FOREIGN KEY (execution_id) REFERENCES test_executions(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add user relationships to test_plans (strengthen existing)
ALTER TABLE test_plans
DROP CONSTRAINT IF EXISTS fk_plan_creator,
ADD CONSTRAINT fk_plan_creator
FOREIGN KEY (created_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

ALTER TABLE test_plans
DROP CONSTRAINT IF EXISTS fk_plan_updater,
ADD CONSTRAINT fk_plan_updater
FOREIGN KEY (updated_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add user relationships to test_cases
ALTER TABLE test_cases
DROP CONSTRAINT IF EXISTS fk_case_creator,
ADD CONSTRAINT fk_case_creator
FOREIGN KEY (created_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add user relationships to test_executions
ALTER TABLE test_executions
DROP CONSTRAINT IF EXISTS fk_execution_user,
ADD CONSTRAINT fk_execution_user
FOREIGN KEY (executed_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add plan relationship to test_executions (strengthen existing)
ALTER TABLE test_executions
DROP CONSTRAINT IF EXISTS fk_execution_plan,
ADD CONSTRAINT fk_execution_plan
FOREIGN KEY (test_plan_id) REFERENCES test_plans(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add user relationships to audit logs (strengthen existing)
ALTER TABLE audit_logs
DROP CONSTRAINT IF EXISTS fk_audit_user,
ADD CONSTRAINT fk_audit_user
FOREIGN KEY (user_id) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add user relationships to generated_reports
ALTER TABLE generated_reports
DROP CONSTRAINT IF EXISTS fk_report_generator,
ADD CONSTRAINT fk_report_generator
FOREIGN KEY (generated_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add user relationships to review_sessions
ALTER TABLE review_sessions
DROP CONSTRAINT IF EXISTS fk_review_reviewer,
ADD CONSTRAINT fk_review_reviewer
FOREIGN KEY (reviewer_id) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add execution relationships to review_sessions
ALTER TABLE review_sessions
DROP CONSTRAINT IF EXISTS fk_review_execution,
ADD CONSTRAINT fk_review_execution
FOREIGN KEY (execution_id) REFERENCES test_executions(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

ALTER TABLE review_sessions
DROP CONSTRAINT IF EXISTS fk_review_result,
ADD CONSTRAINT fk_review_result
FOREIGN KEY (test_result_id) REFERENCES test_results(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add user relationships to human_observations
ALTER TABLE human_observations
DROP CONSTRAINT IF EXISTS fk_observation_observer,
ADD CONSTRAINT fk_observation_observer
FOREIGN KEY (observer_id) REFERENCES users(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add execution relationships to human_observations
ALTER TABLE human_observations
DROP CONSTRAINT IF EXISTS fk_observation_execution,
ADD CONSTRAINT fk_observation_execution
FOREIGN KEY (execution_id) REFERENCES test_executions(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

ALTER TABLE human_observations
DROP CONSTRAINT IF EXISTS fk_observation_result,
ADD CONSTRAINT fk_observation_result
FOREIGN KEY (test_result_id) REFERENCES test_results(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add user relationships to collaborative_sessions
ALTER TABLE collaborative_sessions
DROP CONSTRAINT IF EXISTS fk_collab_host,
ADD CONSTRAINT fk_collab_host
FOREIGN KEY (host_id) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add execution relationship to collaborative_sessions
ALTER TABLE collaborative_sessions
DROP CONSTRAINT IF EXISTS fk_collab_execution,
ADD CONSTRAINT fk_collab_execution
FOREIGN KEY (execution_id) REFERENCES test_executions(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add user relationships to visual_baselines
ALTER TABLE visual_baselines
DROP CONSTRAINT IF EXISTS fk_baseline_approver,
ADD CONSTRAINT fk_baseline_approver
FOREIGN KEY (approved_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add case/environment relationships to visual_baselines
ALTER TABLE visual_baselines
DROP CONSTRAINT IF EXISTS fk_baseline_case,
ADD CONSTRAINT fk_baseline_case
FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

ALTER TABLE visual_baselines
DROP CONSTRAINT IF EXISTS fk_baseline_environment,
ADD CONSTRAINT fk_baseline_environment
FOREIGN KEY (environment_id) REFERENCES environments(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add relationships to visual_comparisons
ALTER TABLE visual_comparisons
DROP CONSTRAINT IF EXISTS fk_comparison_result,
ADD CONSTRAINT fk_comparison_result
FOREIGN KEY (test_result_id) REFERENCES test_results(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

ALTER TABLE visual_comparisons
DROP CONSTRAINT IF EXISTS fk_comparison_baseline,
ADD CONSTRAINT fk_comparison_baseline
FOREIGN KEY (baseline_id) REFERENCES visual_baselines(id)
ON DELETE CASCADE
ON UPDATE CASCADE;

-- Add user relationships to system_config
ALTER TABLE system_config
DROP CONSTRAINT IF EXISTS fk_config_updater,
ADD CONSTRAINT fk_config_updater
FOREIGN KEY (updated_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- Add test data template relationships
ALTER TABLE test_data_templates
DROP CONSTRAINT IF EXISTS fk_template_creator,
ADD CONSTRAINT fk_template_creator
FOREIGN KEY (created_by) REFERENCES users(id)
ON DELETE SET NULL
ON UPDATE CASCADE;

-- =====================================================
-- VALIDATION QUERIES
-- =====================================================

-- Create a validation function to check constraint integrity
CREATE OR REPLACE FUNCTION validate_foreign_keys()
RETURNS TABLE(constraint_name text, table_name text, status text) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        c.conname::text,
        cl.relname::text,
        CASE 
            WHEN c.convalidated THEN 'VALID'
            ELSE 'INVALID'
        END::text
    FROM pg_constraint c
    JOIN pg_class cl ON c.conrelid = cl.oid
    WHERE c.contype = 'f'
    AND cl.relnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')
    ORDER BY cl.relname, c.conname;
END;
$$ LANGUAGE plpgsql;

-- Check for any orphaned records before committing
DO $$
DECLARE
    orphan_count integer;
BEGIN
    -- Check for orphaned test_executions without valid environment
    SELECT COUNT(*) INTO orphan_count
    FROM test_executions te
    LEFT JOIN environments e ON te.environment_id = e.id
    WHERE te.environment_id IS NOT NULL AND e.id IS NULL;
    
    IF orphan_count > 0 THEN
        RAISE NOTICE 'Found % orphaned test_executions with invalid environment_id', orphan_count;
        -- For safety, set invalid environment_id to NULL
        UPDATE test_executions 
        SET environment_id = NULL 
        WHERE environment_id NOT IN (SELECT id FROM environments);
    END IF;
    
    -- Check for other potential orphaned records and log warnings
    SELECT COUNT(*) INTO orphan_count
    FROM test_results tr
    LEFT JOIN test_executions te ON tr.execution_id = te.id
    WHERE tr.execution_id IS NOT NULL AND te.id IS NULL;
    
    IF orphan_count > 0 THEN
        RAISE WARNING 'Found % orphaned test_results - these will be cleaned up by CASCADE', orphan_count;
    END IF;
END
$$;

-- =====================================================
-- COMMIT TRANSACTION
-- =====================================================

COMMIT;

-- Log successful completion
INSERT INTO audit_logs (user_id, action, entity_type, entity_id, new_values, ip_address)
VALUES (
    NULL,
    'MIGRATION_COMPLETE',
    'DATABASE_SCHEMA',
    gen_random_uuid(),
    '{"migration": "001_add_foreign_keys.sql", "status": "completed", "timestamp": "' || CURRENT_TIMESTAMP || '"}'::jsonb,
    '127.0.0.1'::inet
);

-- Display validation results
SELECT 'Foreign Key Validation Results:' as message;
SELECT * FROM validate_foreign_keys();

-- Performance note: After this migration, consider running ANALYZE
-- to update table statistics for the query planner
SELECT 'Migration 001_add_foreign_keys.sql completed successfully.' as result;
SELECT 'Next: Run ANALYZE on affected tables to update statistics.' as recommendation;