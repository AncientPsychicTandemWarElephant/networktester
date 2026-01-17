-- Migration: 002_add_defects_table.sql
-- Description: Add defects table for bug tracking integration
-- Author: Database Administrator
-- Date: 2025-09-14
-- Version: 1.1.0

BEGIN TRANSACTION;

-- Check if migration was already applied
-- Note: If migration was already applied, the defects table will already exist
-- and the CREATE TABLE IF NOT EXISTS will be ignored

-- ============================================================================
-- DEFECTS TABLE FOR BUG TRACKING
-- ============================================================================

-- Create defects table
CREATE TABLE IF NOT EXISTS defects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    severity TEXT NOT NULL DEFAULT 'medium' CHECK (severity IN ('critical', 'high', 'medium', 'low')),
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'in_progress', 'resolved', 'closed', 'rejected', 'reopen')),
    
    -- Test relation fields
    test_result_id INTEGER,
    test_case_id INTEGER,
    execution_id INTEGER,
    
    -- User assignment fields
    reported_by INTEGER,
    assigned_to INTEGER,
    
    -- External integration fields
    external_id TEXT, -- For integration with Jira, GitHub Issues, etc.
    external_url TEXT,
    
    -- Bug details
    steps_to_reproduce TEXT, -- JSON array of strings
    expected_behavior TEXT,
    actual_behavior TEXT,
    environment_info TEXT, -- JSON string with environment details
    attachments TEXT, -- JSON array of file paths
    tags TEXT, -- Comma-separated tags
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME,
    
    -- Foreign key constraints
    FOREIGN KEY (test_result_id) REFERENCES test_results(id) ON DELETE SET NULL,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE SET NULL,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE SET NULL,
    FOREIGN KEY (reported_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================================

-- Core indexes for defects
CREATE INDEX IF NOT EXISTS idx_defects_status ON defects(status);
CREATE INDEX IF NOT EXISTS idx_defects_severity ON defects(severity);
CREATE INDEX IF NOT EXISTS idx_defects_assigned_to ON defects(assigned_to);
CREATE INDEX IF NOT EXISTS idx_defects_reported_by ON defects(reported_by);
CREATE INDEX IF NOT EXISTS idx_defects_created ON defects(created_at DESC);

-- Relationship indexes
CREATE INDEX IF NOT EXISTS idx_defects_test_result ON defects(test_result_id);
CREATE INDEX IF NOT EXISTS idx_defects_test_case ON defects(test_case_id);
CREATE INDEX IF NOT EXISTS idx_defects_execution ON defects(execution_id);

-- External integration indexes
CREATE INDEX IF NOT EXISTS idx_defects_external_id ON defects(external_id) WHERE external_id IS NOT NULL;

-- Composite indexes for common queries
CREATE INDEX IF NOT EXISTS idx_defects_status_severity ON defects(status, severity);
CREATE INDEX IF NOT EXISTS idx_defects_assigned_status ON defects(assigned_to, status) WHERE assigned_to IS NOT NULL;

-- ============================================================================
-- TRIGGERS FOR AUTO-UPDATE TIMESTAMPS
-- ============================================================================

-- Auto-update trigger for updated_at column
CREATE TRIGGER IF NOT EXISTS defects_updated_at 
AFTER UPDATE ON defects
FOR EACH ROW
BEGIN
    UPDATE defects SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Auto-set resolved_at when status changes to resolved/closed
CREATE TRIGGER IF NOT EXISTS defects_resolved_at
AFTER UPDATE OF status ON defects
FOR EACH ROW
WHEN NEW.status IN ('resolved', 'closed') AND OLD.status NOT IN ('resolved', 'closed')
BEGIN
    UPDATE defects SET resolved_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Clear resolved_at when status changes from resolved/closed to other states
CREATE TRIGGER IF NOT EXISTS defects_clear_resolved_at
AFTER UPDATE OF status ON defects
FOR EACH ROW
WHEN NEW.status NOT IN ('resolved', 'closed') AND OLD.status IN ('resolved', 'closed')
BEGIN
    UPDATE defects SET resolved_at = NULL WHERE id = NEW.id;
END;

-- ============================================================================
-- VIEWS FOR COMMON QUERIES
-- ============================================================================

-- Active defects view
CREATE VIEW IF NOT EXISTS active_defects AS
SELECT 
    d.*,
    u_reported.username as reported_by_username,
    u_assigned.username as assigned_to_username,
    tc.name as test_case_name,
    tr.status as test_result_status,
    te.test_plan_id
FROM defects d
LEFT JOIN users u_reported ON d.reported_by = u_reported.id
LEFT JOIN users u_assigned ON d.assigned_to = u_assigned.id
LEFT JOIN test_cases tc ON d.test_case_id = tc.id
LEFT JOIN test_results tr ON d.test_result_id = tr.id
LEFT JOIN test_executions te ON d.execution_id = te.id
WHERE d.status NOT IN ('resolved', 'closed');

-- Defect summary by severity view
CREATE VIEW IF NOT EXISTS defect_summary AS
SELECT 
    severity,
    status,
    COUNT(*) as count,
    COUNT(CASE WHEN assigned_to IS NOT NULL THEN 1 END) as assigned_count,
    AVG(
        CASE 
            WHEN resolved_at IS NOT NULL AND created_at IS NOT NULL 
            THEN (julianday(resolved_at) - julianday(created_at)) * 24 * 60 * 60
            ELSE NULL 
        END
    ) as avg_resolution_time_seconds
FROM defects
GROUP BY severity, status;

-- ============================================================================
-- SAMPLE DATA AND CONFIGURATION
-- ============================================================================

-- Add defect-related system configurations
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('defect_auto_assign', 'false', 'Automatically assign defects to test case creators'),
('defect_severity_threshold', '"medium"', 'Minimum severity for auto-notifications'),
('external_bug_tracker', 'null', 'External bug tracker integration config'),
('defect_retention_days', '365', 'Days to keep resolved defects before cleanup');

-- Record migration completion
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'migration_002_applied', 
    'true', 
    'Defects table migration applied',
    CURRENT_TIMESTAMP
);

-- Update schema version
UPDATE system_config 
SET value = '"1.1.0"', updated_at = CURRENT_TIMESTAMP
WHERE key = 'schema_version';

COMMIT;

-- Optimize database after migration
ANALYZE;

-- Display completion message
SELECT 'Migration 002: Defects table created successfully!' as message;