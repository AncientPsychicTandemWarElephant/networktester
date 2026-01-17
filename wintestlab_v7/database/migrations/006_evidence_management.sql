-- Migration: 006_evidence_management.sql
-- Description: Day 6 Sprint 1 - Evidence Management & Shared Folder Integration
-- Author: Database Administrator
-- Date: 2025-09-14
-- Version: 1.5.0

BEGIN TRANSACTION;

-- ============================================================================
-- EVIDENCE STORAGE TABLE
-- ============================================================================
-- Enhanced evidence tracking with network paths for remote access

CREATE TABLE IF NOT EXISTS evidence_storage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Core identification
    test_execution_id INTEGER NOT NULL,
    evidence_type TEXT NOT NULL CHECK (
        evidence_type IN ('screenshot', 'video', 'har_file', 'log_file', 
                         'trace_file', 'pdf_report', 'json_data', 'xml_data',
                         'performance_profile', 'memory_dump', 'network_capture',
                         'console_log', 'browser_state', 'test_artifact')
    ),
    
    -- Path management (critical architecture requirement)
    local_path TEXT NOT NULL, -- Local temporary path
    network_path TEXT NOT NULL, -- Network shared folder path: \\10.0.0.24\SharedFolder\WinTestLab\results\
    relative_path TEXT, -- Relative path within network structure
    
    -- File metadata
    original_filename TEXT,
    file_size INTEGER NOT NULL DEFAULT 0,
    file_extension TEXT,
    mime_type TEXT,
    encoding TEXT DEFAULT 'utf-8',
    
    -- Data integrity
    hash_checksum TEXT, -- SHA-256 hash for integrity verification
    compression_ratio REAL DEFAULT 1.0, -- Compression ratio (1.0 = no compression)
    is_compressed INTEGER DEFAULT 0,
    compression_type TEXT, -- gzip, zip, etc.
    
    -- Storage status and lifecycle
    status TEXT NOT NULL DEFAULT 'pending' CHECK (
        status IN ('pending', 'uploading', 'stored', 'synchronized', 
                  'archived', 'failed', 'corrupted', 'expired')
    ),
    upload_attempts INTEGER DEFAULT 0,
    max_upload_attempts INTEGER DEFAULT 3,
    
    -- Network storage metadata
    network_verified_at DATETIME,
    last_sync_at DATETIME,
    sync_status TEXT DEFAULT 'pending' CHECK (
        sync_status IN ('pending', 'syncing', 'synced', 'failed', 'conflict')
    ),
    
    -- Evidence context
    captured_at DATETIME NOT NULL,
    test_step_sequence INTEGER,
    page_url TEXT,
    browser_context TEXT,
    viewport_size TEXT, -- JSON: {"width": 1920, "height": 1080}
    
    -- Storage policies
    retention_policy TEXT DEFAULT 'standard' CHECK (
        retention_policy IN ('temporary', 'standard', 'extended', 'permanent', 'compliance')
    ),
    auto_cleanup_eligible INTEGER DEFAULT 1,
    
    -- Rich metadata storage
    metadata_json TEXT, -- Flexible metadata storage
    capture_context TEXT, -- Test execution context when captured
    tags TEXT, -- Comma-separated tags for categorization
    
    -- Performance tracking
    upload_duration_ms INTEGER,
    download_duration_ms INTEGER,
    processing_time_ms INTEGER,
    
    -- Audit and tracking
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    uploaded_at DATETIME,
    accessed_at DATETIME,
    created_by INTEGER,
    
    -- Foreign keys
    FOREIGN KEY (test_execution_id) REFERENCES test_execution_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- NETWORK STORAGE CONFIGURATION TABLE
-- ============================================================================
-- Network storage configuration and monitoring for shared folder access

CREATE TABLE IF NOT EXISTS network_storage_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Storage identification
    config_name TEXT NOT NULL UNIQUE,
    network_path TEXT NOT NULL, -- Base network path: \\10.0.0.24\SharedFolder\WinTestLab\results\
    storage_type TEXT DEFAULT 'smb' CHECK (
        storage_type IN ('smb', 'nfs', 'ftp', 'sftp', 's3', 'azure_blob', 'gcp_storage')
    ),
    
    -- Connection configuration
    server_address TEXT NOT NULL, -- 10.0.0.24
    share_name TEXT, -- SharedFolder
    port INTEGER,
    protocol_version TEXT,
    
    -- Authentication (encrypted/hashed)
    auth_method TEXT DEFAULT 'integrated' CHECK (
        auth_method IN ('integrated', 'basic', 'ntlm', 'kerberos', 'token', 'key')
    ),
    username TEXT,
    password_hash TEXT, -- Encrypted password
    domain TEXT,
    certificate_path TEXT,
    
    -- Storage monitoring
    status TEXT NOT NULL DEFAULT 'unknown' CHECK (
        status IN ('online', 'offline', 'degraded', 'maintenance', 'unknown', 'error')
    ),
    last_check DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_successful_check DATETIME,
    
    -- Performance metrics
    ping_ms INTEGER DEFAULT 0, -- Network latency
    throughput_mbps REAL DEFAULT 0.0, -- Upload/download speed
    error_rate_percent REAL DEFAULT 0.0,
    
    -- Capacity management
    total_space_gb REAL DEFAULT 0.0,
    available_space_gb REAL DEFAULT 0.0,
    used_space_gb REAL DEFAULT 0.0,
    reserved_space_gb REAL DEFAULT 5.0, -- Reserved space threshold
    
    -- Reliability features
    fallback_enabled INTEGER DEFAULT 1,
    fallback_path TEXT, -- Alternative storage location
    retry_count INTEGER DEFAULT 3,
    retry_interval_ms INTEGER DEFAULT 5000, -- 5 seconds between retries
    timeout_ms INTEGER DEFAULT 30000, -- 30 second timeout
    
    -- Health monitoring
    consecutive_failures INTEGER DEFAULT 0,
    max_failures_before_offline INTEGER DEFAULT 5,
    health_check_interval_ms INTEGER DEFAULT 60000, -- 1 minute health checks
    auto_recovery_enabled INTEGER DEFAULT 1,
    
    -- Storage organization
    folder_structure TEXT, -- JSON config for folder organization
    naming_convention TEXT, -- Pattern for file naming
    max_folder_depth INTEGER DEFAULT 5,
    max_files_per_folder INTEGER DEFAULT 1000,
    
    -- Cleanup and maintenance
    auto_cleanup_enabled INTEGER DEFAULT 1,
    cleanup_schedule TEXT, -- Cron-like schedule
    archive_older_than_days INTEGER DEFAULT 90,
    delete_older_than_days INTEGER DEFAULT 365,
    
    -- Configuration metadata
    description TEXT,
    environment TEXT DEFAULT 'production',
    priority INTEGER DEFAULT 1, -- Storage priority (1=highest)
    is_default INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1,
    
    -- Audit fields
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_maintenance_at DATETIME,
    created_by INTEGER,
    
    -- Foreign keys
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- EVIDENCE ANALYSIS TABLE  
-- ============================================================================
-- Evidence analysis results and AI insights for test evidence

CREATE TABLE IF NOT EXISTS evidence_analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Analysis identification
    evidence_id INTEGER NOT NULL,
    analysis_type TEXT NOT NULL CHECK (
        analysis_type IN ('visual_regression', 'performance_analysis', 'log_analysis', 
                         'security_scan', 'accessibility_check', 'content_validation',
                         'network_analysis', 'error_detection', 'pattern_recognition',
                         'anomaly_detection', 'compliance_check', 'ai_interpretation')
    ),
    
    -- Analysis execution
    analyzer_name TEXT NOT NULL, -- Name of analysis tool/engine
    analyzer_version TEXT,
    analysis_engine TEXT, -- AI model or analysis engine used
    
    -- Analysis results
    results_json TEXT NOT NULL, -- Detailed analysis results in JSON format
    summary TEXT, -- Human-readable summary
    findings_count INTEGER DEFAULT 0,
    issues_found INTEGER DEFAULT 0,
    
    -- Confidence and scoring
    confidence_score REAL DEFAULT 0.0 CHECK (confidence_score >= 0.0 AND confidence_score <= 1.0),
    severity_score REAL DEFAULT 0.0 CHECK (severity_score >= 0.0 AND severity_score <= 10.0),
    quality_score REAL DEFAULT 0.0 CHECK (quality_score >= 0.0 AND quality_score <= 100.0),
    
    -- Analysis categories and tags
    categories TEXT, -- JSON array of analysis categories
    tags TEXT, -- Comma-separated analysis tags
    risk_level TEXT CHECK (risk_level IN ('low', 'medium', 'high', 'critical')) DEFAULT 'low',
    
    -- Performance metrics
    processing_time_ms INTEGER NOT NULL DEFAULT 0,
    cpu_time_ms INTEGER DEFAULT 0,
    memory_used_mb INTEGER DEFAULT 0,
    disk_io_mb INTEGER DEFAULT 0,
    
    -- Analysis context
    baseline_id INTEGER, -- Reference to baseline for comparison
    previous_analysis_id INTEGER, -- Reference to previous analysis for trends
    comparison_results TEXT, -- JSON results of comparison analysis
    
    -- Status and lifecycle
    status TEXT NOT NULL DEFAULT 'pending' CHECK (
        status IN ('pending', 'running', 'completed', 'failed', 'cancelled', 'expired')
    ),
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    
    -- Analysis metadata
    input_parameters TEXT, -- JSON of analysis parameters
    environment_context TEXT, -- Analysis environment information  
    external_references TEXT, -- JSON array of external reference data
    
    -- Recommendations and actions
    recommendations TEXT, -- JSON array of recommended actions
    auto_actions_taken TEXT, -- JSON array of automatic actions performed
    manual_review_required INTEGER DEFAULT 0,
    
    -- Audit and tracking
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME,
    analyzed_by INTEGER, -- User or system that initiated analysis
    reviewed_by INTEGER, -- User who reviewed the results
    
    -- Foreign keys
    FOREIGN KEY (evidence_id) REFERENCES evidence_storage(id) ON DELETE CASCADE,
    FOREIGN KEY (baseline_id) REFERENCES evidence_analysis(id) ON DELETE SET NULL,
    FOREIGN KEY (previous_analysis_id) REFERENCES evidence_analysis(id) ON DELETE SET NULL,
    FOREIGN KEY (analyzed_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (reviewed_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- EVIDENCE THUMBNAILS TABLE
-- ============================================================================
-- Thumbnail and preview management for quick evidence access

CREATE TABLE IF NOT EXISTS evidence_thumbnails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Thumbnail identification
    evidence_id INTEGER NOT NULL,
    thumbnail_type TEXT NOT NULL CHECK (
        thumbnail_type IN ('small', 'medium', 'large', 'preview', 'icon', 'banner')
    ),
    
    -- Thumbnail paths and storage
    thumbnail_path TEXT NOT NULL, -- Local path to thumbnail
    network_thumbnail_path TEXT, -- Network path for thumbnail
    preview_path TEXT, -- Path to larger preview image
    
    -- Thumbnail specifications
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    aspect_ratio REAL, -- width/height ratio
    format TEXT NOT NULL CHECK (format IN ('jpeg', 'png', 'webp', 'gif', 'svg')),
    quality INTEGER DEFAULT 80 CHECK (quality >= 1 AND quality <= 100),
    
    -- File metadata
    file_size INTEGER NOT NULL DEFAULT 0,
    compression_ratio REAL DEFAULT 1.0,
    color_depth INTEGER DEFAULT 24, -- bits per pixel
    has_transparency INTEGER DEFAULT 0,
    
    -- Generation metadata
    generation_method TEXT NOT NULL CHECK (
        generation_method IN ('auto_generated', 'extracted_frame', 'manual_upload', 
                            'ai_generated', 'template_based', 'preview_capture')
    ),
    source_timestamp INTEGER, -- For video thumbnails: timestamp in ms
    source_page INTEGER, -- For document thumbnails: page number
    extraction_quality TEXT DEFAULT 'standard' CHECK (
        extraction_quality IN ('draft', 'standard', 'high', 'ultra')
    ),
    
    -- Processing information
    processing_time_ms INTEGER DEFAULT 0,
    processing_tool TEXT, -- Tool used to generate thumbnail
    processing_options TEXT, -- JSON of processing options used
    
    -- Thumbnail status and validation
    status TEXT NOT NULL DEFAULT 'generated' CHECK (
        status IN ('generating', 'generated', 'uploaded', 'verified', 'failed', 'expired')
    ),
    is_valid INTEGER DEFAULT 1,
    validation_checksum TEXT,
    last_verified_at DATETIME,
    
    -- Usage and performance
    access_count INTEGER DEFAULT 0,
    last_accessed_at DATETIME,
    cache_hit_count INTEGER DEFAULT 0,
    average_load_time_ms INTEGER DEFAULT 0,
    
    -- Metadata and context
    metadata_json TEXT, -- Additional thumbnail metadata
    alt_text TEXT, -- Accessibility description
    tags TEXT, -- Comma-separated tags
    
    -- Lifecycle management
    expires_at DATETIME, -- When thumbnail should be regenerated
    auto_refresh_enabled INTEGER DEFAULT 1,
    priority INTEGER DEFAULT 1, -- Generation priority (1=highest)
    
    -- Audit fields
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER,
    
    -- Foreign keys
    FOREIGN KEY (evidence_id) REFERENCES evidence_storage(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- EVIDENCE RETENTION TABLE
-- ============================================================================
-- Retention policies and cleanup tracking for evidence lifecycle management

CREATE TABLE IF NOT EXISTS evidence_retention (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Retention identification
    evidence_id INTEGER NOT NULL,
    retention_policy_name TEXT NOT NULL,
    
    -- Retention configuration
    retention_days INTEGER NOT NULL CHECK (retention_days >= 0),
    retention_category TEXT NOT NULL CHECK (
        retention_category IN ('temporary', 'standard', 'extended', 'permanent', 
                              'compliance', 'legal_hold', 'audit_required')
    ),
    
    -- Important dates
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME, -- Calculated expiration date
    scheduled_cleanup_date DATETIME, -- When cleanup should occur
    grace_period_days INTEGER DEFAULT 7, -- Additional days before deletion
    final_deletion_date DATETIME, -- Final deletion date including grace period
    
    -- Archive management
    is_archived INTEGER DEFAULT 0,
    archive_location TEXT, -- Path to archived evidence
    archive_method TEXT CHECK (
        archive_method IN ('local_archive', 'network_archive', 'cloud_archive', 
                          'tape_backup', 'cold_storage', 'compressed_archive')
    ),
    archived_at DATETIME,
    archive_size_bytes INTEGER,
    archive_checksum TEXT,
    
    -- Legal and compliance holds
    legal_hold INTEGER DEFAULT 0, -- Evidence under legal hold
    compliance_hold INTEGER DEFAULT 0, -- Evidence under compliance hold
    hold_reason TEXT, -- Reason for hold
    hold_expiry_date DATETIME, -- When hold expires
    hold_contact TEXT, -- Contact person for hold
    
    -- Retention policy details
    policy_json TEXT, -- Full policy configuration in JSON
    policy_version TEXT, -- Version of retention policy applied
    business_justification TEXT, -- Why this retention period
    regulatory_requirement TEXT, -- Regulatory compliance requirement
    
    -- Cleanup tracking
    cleanup_attempts INTEGER DEFAULT 0,
    last_cleanup_attempt DATETIME,
    cleanup_status TEXT DEFAULT 'pending' CHECK (
        cleanup_status IN ('pending', 'scheduled', 'in_progress', 'completed', 
                          'failed', 'skipped', 'on_hold')
    ),
    cleanup_error_message TEXT,
    
    -- Notification and escalation
    notification_sent INTEGER DEFAULT 0,
    notification_date DATETIME,
    escalation_required INTEGER DEFAULT 0,
    escalation_date DATETIME,
    escalation_contact TEXT,
    
    -- Audit and tracking
    policy_applied_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    policy_applied_by INTEGER,
    last_review_date DATETIME,
    next_review_date DATETIME,
    reviewed_by INTEGER,
    
    -- Status tracking
    status TEXT NOT NULL DEFAULT 'active' CHECK (
        status IN ('active', 'expired', 'archived', 'deleted', 'on_hold', 'under_review')
    ),
    notes TEXT,
    
    -- Foreign keys
    FOREIGN KEY (evidence_id) REFERENCES evidence_storage(id) ON DELETE CASCADE,
    FOREIGN KEY (policy_applied_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (reviewed_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- ENHANCE EXISTING TABLES
-- ============================================================================

-- Add evidence tracking columns to test_execution_sessions
ALTER TABLE test_execution_sessions 
ADD COLUMN evidence_count INTEGER DEFAULT 0;

ALTER TABLE test_execution_sessions 
ADD COLUMN total_evidence_size INTEGER DEFAULT 0;

ALTER TABLE test_execution_sessions 
ADD COLUMN network_evidence_synced INTEGER DEFAULT 0;

ALTER TABLE test_execution_sessions 
ADD COLUMN evidence_upload_status TEXT DEFAULT 'pending' CHECK (
    evidence_upload_status IN ('pending', 'uploading', 'completed', 'failed', 'partial')
);

-- Add network connectivity fields to system_config
ALTER TABLE system_config 
ADD COLUMN network_storage_enabled INTEGER DEFAULT 1;

ALTER TABLE system_config 
ADD COLUMN default_network_path TEXT DEFAULT '\\10.0.0.24\SharedFolder\WinTestLab\results\';

ALTER TABLE system_config 
ADD COLUMN network_check_interval_ms INTEGER DEFAULT 60000;

ALTER TABLE system_config 
ADD COLUMN network_timeout_ms INTEGER DEFAULT 30000;

ALTER TABLE system_config 
ADD COLUMN auto_evidence_cleanup INTEGER DEFAULT 1;

-- ============================================================================
-- PERFORMANCE INDEXES
-- ============================================================================

-- Evidence storage indexes for optimal query performance
CREATE INDEX IF NOT EXISTS idx_evidence_storage_test_execution 
    ON evidence_storage(test_execution_id);

CREATE INDEX IF NOT EXISTS idx_evidence_storage_type_status 
    ON evidence_storage(evidence_type, status);

CREATE INDEX IF NOT EXISTS idx_evidence_storage_network_path 
    ON evidence_storage(network_path);

CREATE INDEX IF NOT EXISTS idx_evidence_storage_created_at 
    ON evidence_storage(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_evidence_storage_hash_checksum 
    ON evidence_storage(hash_checksum);

CREATE INDEX IF NOT EXISTS idx_evidence_storage_retention_policy 
    ON evidence_storage(retention_policy);

-- Evidence analysis indexes
CREATE INDEX IF NOT EXISTS idx_evidence_analysis_evidence_id 
    ON evidence_analysis(evidence_id);

CREATE INDEX IF NOT EXISTS idx_evidence_analysis_type_status 
    ON evidence_analysis(analysis_type, status);

CREATE INDEX IF NOT EXISTS idx_evidence_analysis_confidence_score 
    ON evidence_analysis(confidence_score DESC);

CREATE INDEX IF NOT EXISTS idx_evidence_analysis_created_at 
    ON evidence_analysis(created_at DESC);

-- Evidence thumbnails indexes  
CREATE INDEX IF NOT EXISTS idx_evidence_thumbnails_evidence_id 
    ON evidence_thumbnails(evidence_id);

CREATE INDEX IF NOT EXISTS idx_evidence_thumbnails_type_size 
    ON evidence_thumbnails(thumbnail_type, width, height);

-- Evidence retention indexes
CREATE INDEX IF NOT EXISTS idx_evidence_retention_evidence_id 
    ON evidence_retention(evidence_id);

CREATE INDEX IF NOT EXISTS idx_evidence_retention_cleanup_date 
    ON evidence_retention(scheduled_cleanup_date);

CREATE INDEX IF NOT EXISTS idx_evidence_retention_expires_at 
    ON evidence_retention(expires_at);

CREATE INDEX IF NOT EXISTS idx_evidence_retention_status 
    ON evidence_retention(status);

-- Network storage config indexes
CREATE INDEX IF NOT EXISTS idx_network_storage_config_path 
    ON network_storage_config(network_path);

CREATE INDEX IF NOT EXISTS idx_network_storage_config_status 
    ON network_storage_config(status);

CREATE INDEX IF NOT EXISTS idx_network_storage_config_priority 
    ON network_storage_config(priority DESC);

-- Composite indexes for complex queries
CREATE INDEX IF NOT EXISTS idx_evidence_storage_composite 
    ON evidence_storage(test_execution_id, evidence_type, status, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_evidence_analysis_composite 
    ON evidence_analysis(evidence_id, analysis_type, status, confidence_score DESC);

-- ============================================================================
-- NETWORK STORAGE FUNCTIONS AND TRIGGERS
-- ============================================================================

-- Trigger to automatically update evidence count in test_execution_sessions
CREATE TRIGGER IF NOT EXISTS trg_evidence_storage_update_session_count
AFTER INSERT ON evidence_storage
BEGIN
    UPDATE test_execution_sessions 
    SET 
        evidence_count = (
            SELECT COUNT(*) 
            FROM evidence_storage 
            WHERE test_execution_id = NEW.test_execution_id
        ),
        total_evidence_size = (
            SELECT COALESCE(SUM(file_size), 0) 
            FROM evidence_storage 
            WHERE test_execution_id = NEW.test_execution_id
        ),
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.test_execution_id;
END;

-- Trigger to update session count when evidence is deleted
CREATE TRIGGER IF NOT EXISTS trg_evidence_storage_delete_session_count
AFTER DELETE ON evidence_storage
BEGIN
    UPDATE test_execution_sessions 
    SET 
        evidence_count = (
            SELECT COUNT(*) 
            FROM evidence_storage 
            WHERE test_execution_id = OLD.test_execution_id
        ),
        total_evidence_size = (
            SELECT COALESCE(SUM(file_size), 0) 
            FROM evidence_storage 
            WHERE test_execution_id = OLD.test_execution_id
        ),
        updated_at = CURRENT_TIMESTAMP
    WHERE id = OLD.test_execution_id;
END;

-- Trigger to automatically create retention records
CREATE TRIGGER IF NOT EXISTS trg_evidence_storage_create_retention
AFTER INSERT ON evidence_storage
BEGIN
    INSERT INTO evidence_retention (
        evidence_id,
        retention_policy_name,
        retention_days,
        retention_category,
        expires_at,
        scheduled_cleanup_date
    ) VALUES (
        NEW.id,
        NEW.retention_policy || '_policy',
        CASE NEW.retention_policy
            WHEN 'temporary' THEN 7
            WHEN 'standard' THEN 30
            WHEN 'extended' THEN 90
            WHEN 'permanent' THEN -1
            WHEN 'compliance' THEN 2555 -- 7 years
            ELSE 30
        END,
        NEW.retention_policy,
        CASE 
            WHEN NEW.retention_policy = 'permanent' THEN NULL
            ELSE datetime(NEW.created_at, '+' || 
                CASE NEW.retention_policy
                    WHEN 'temporary' THEN 7
                    WHEN 'standard' THEN 30
                    WHEN 'extended' THEN 90
                    WHEN 'compliance' THEN 2555
                    ELSE 30
                END || ' days')
        END,
        CASE 
            WHEN NEW.retention_policy = 'permanent' THEN NULL
            ELSE datetime(NEW.created_at, '+' || 
                CASE NEW.retention_policy
                    WHEN 'temporary' THEN 7
                    WHEN 'standard' THEN 30
                    WHEN 'extended' THEN 90
                    WHEN 'compliance' THEN 2555
                    ELSE 30
                END || ' days', '+7 days') -- Grace period
        END
    );
END;

-- Trigger to update timestamps automatically
CREATE TRIGGER IF NOT EXISTS trg_evidence_storage_update_timestamp
AFTER UPDATE ON evidence_storage
BEGIN
    UPDATE evidence_storage 
    SET updated_at = CURRENT_TIMESTAMP 
    WHERE id = NEW.id;
END;

-- ============================================================================
-- DEFAULT DATA AND CONFIGURATION
-- ============================================================================

-- Insert default network storage configuration
INSERT OR REPLACE INTO network_storage_config (
    config_name,
    network_path,
    storage_type,
    server_address,
    share_name,
    status,
    is_default,
    is_active,
    description,
    environment,
    priority,
    retry_count,
    timeout_ms,
    health_check_interval_ms,
    auto_recovery_enabled,
    folder_structure,
    naming_convention,
    created_at
) VALUES (
    'default_shared_storage',
    '\\10.0.0.24\SharedFolder\WinTestLab\results\',
    'smb',
    '10.0.0.24',
    'SharedFolder',
    'unknown',
    1,
    1,
    'Default network storage for WinTestLab v7 evidence storage',
    'production',
    1,
    3,
    30000,
    60000,
    1,
    '{"base": "\\10.0.0.24\\SharedFolder\\WinTestLab\\results", "structure": "year/month/day/execution_id"}',
    'evidence_{timestamp}_{type}_{id}',
    CURRENT_TIMESTAMP
);

-- Insert system configuration updates for network storage
UPDATE system_config 
SET 
    value = '\\10.0.0.24\SharedFolder\WinTestLab\results\',
    updated_at = CURRENT_TIMESTAMP
WHERE key = 'evidence_network_path'
   OR key = 'default_network_path';

-- Insert if not exists
INSERT OR IGNORE INTO system_config (key, value, description, updated_at) VALUES
('evidence_network_path', '\\10.0.0.24\SharedFolder\WinTestLab\results\', 'Network path for evidence storage', CURRENT_TIMESTAMP),
('evidence_auto_upload', 'true', 'Automatically upload evidence to network storage', CURRENT_TIMESTAMP),
('evidence_compression_enabled', 'true', 'Enable evidence compression for storage optimization', CURRENT_TIMESTAMP),
('evidence_thumbnail_generation', 'true', 'Automatically generate thumbnails for visual evidence', CURRENT_TIMESTAMP),
('evidence_retention_default_days', '30', 'Default retention period in days for evidence', CURRENT_TIMESTAMP),
('network_health_check_interval', '60000', 'Network storage health check interval in ms', CURRENT_TIMESTAMP),
('evidence_sync_batch_size', '10', 'Number of evidence files to sync in each batch', CURRENT_TIMESTAMP),
('evidence_max_file_size_mb', '100', 'Maximum file size for evidence in MB', CURRENT_TIMESTAMP);

-- ============================================================================
-- SAMPLE DATA FOR TESTING
-- ============================================================================

-- Insert sample evidence analysis types configuration
INSERT OR IGNORE INTO system_config (key, value, description, updated_at) VALUES
('analysis_visual_regression_enabled', 'true', 'Enable visual regression analysis', CURRENT_TIMESTAMP),
('analysis_performance_enabled', 'true', 'Enable performance analysis', CURRENT_TIMESTAMP),
('analysis_log_analysis_enabled', 'true', 'Enable log file analysis', CURRENT_TIMESTAMP),
('analysis_security_scan_enabled', 'false', 'Enable security scanning analysis', CURRENT_TIMESTAMP),
('analysis_accessibility_enabled', 'true', 'Enable accessibility analysis', CURRENT_TIMESTAMP),
('analysis_ai_interpretation_enabled', 'false', 'Enable AI-powered analysis interpretation', CURRENT_TIMESTAMP);

-- Insert thumbnail generation settings
INSERT OR IGNORE INTO system_config (key, value, description, updated_at) VALUES
('thumbnail_small_size', '150x150', 'Small thumbnail dimensions', CURRENT_TIMESTAMP),
('thumbnail_medium_size', '300x300', 'Medium thumbnail dimensions', CURRENT_TIMESTAMP),
('thumbnail_large_size', '600x600', 'Large thumbnail dimensions', CURRENT_TIMESTAMP),
('thumbnail_quality', '85', 'Thumbnail JPEG quality (1-100)', CURRENT_TIMESTAMP),
('thumbnail_format', 'jpeg', 'Default thumbnail format', CURRENT_TIMESTAMP),
('preview_max_size', '1200x1200', 'Maximum preview image size', CURRENT_TIMESTAMP);

-- Update database version
UPDATE app_metadata 
SET 
    value = '1.5.0',
    updated_at = CURRENT_TIMESTAMP
WHERE key = 'db_version';

INSERT OR IGNORE INTO app_metadata (key, value, updated_at) VALUES
('evidence_management_version', '1.5.0', CURRENT_TIMESTAMP),
('network_storage_version', '1.0.0', CURRENT_TIMESTAMP),
('last_evidence_migration', '006_evidence_management', CURRENT_TIMESTAMP);

COMMIT;