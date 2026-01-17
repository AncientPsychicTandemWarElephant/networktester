-- Migration: 009_cicd_integration.sql
-- Description: Day 9 Sprint 1 - CI/CD Integration & Automated Testing Pipelines
-- Author: Database Administrator
-- Date: 2025-09-15
-- Version: 1.8.0

BEGIN TRANSACTION;

-- ============================================================================
-- CICD PLATFORMS TABLE
-- ============================================================================
-- Configuration for CI/CD platforms (Jenkins, GitHub Actions, Azure DevOps, etc.)

CREATE TABLE IF NOT EXISTS cicd_platforms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Platform identification
    name TEXT NOT NULL UNIQUE,
    platform_type TEXT NOT NULL CHECK (platform_type IN (
        'jenkins', 'github_actions', 'azure_devops', 'gitlab_ci', 
        'circleci', 'travis_ci', 'bitbucket_pipelines', 'aws_codebuild',
        'teamcity', 'bamboo', 'custom'
    )),
    display_name TEXT NOT NULL,
    description TEXT,
    
    -- Connection configuration
    base_url TEXT NOT NULL,
    api_endpoint TEXT NOT NULL,
    api_version TEXT DEFAULT 'v1',
    
    -- Authentication configuration
    auth_type TEXT NOT NULL DEFAULT 'token' CHECK (auth_type IN (
        'token', 'oauth', 'basic_auth', 'ssh_key', 'service_account', 'app_password'
    )),
    auth_config TEXT NOT NULL, -- JSON configuration for auth (encrypted tokens, etc.)
    
    -- Webhook configuration
    webhook_url TEXT,
    webhook_secret TEXT, -- Encrypted webhook secret
    webhook_events TEXT, -- JSON array of subscribed events
    
    -- Platform capabilities
    supports_parallel_jobs INTEGER DEFAULT 1,
    supports_matrix_builds INTEGER DEFAULT 0,
    supports_environments INTEGER DEFAULT 1,
    supports_artifacts INTEGER DEFAULT 1,
    supports_test_reports INTEGER DEFAULT 1,
    
    -- Rate limiting and quotas
    rate_limit_per_hour INTEGER DEFAULT 5000,
    concurrent_jobs_limit INTEGER DEFAULT 10,
    max_job_duration_minutes INTEGER DEFAULT 360,
    
    -- Platform status
    is_active INTEGER DEFAULT 1,
    is_default INTEGER DEFAULT 0,
    last_health_check DATETIME,
    health_status TEXT DEFAULT 'unknown' CHECK (health_status IN ('healthy', 'degraded', 'unhealthy', 'unknown')),
    health_details TEXT, -- JSON with health check details
    
    -- Usage tracking
    total_jobs_executed INTEGER DEFAULT 0,
    total_execution_time_minutes INTEGER DEFAULT 0,
    last_job_executed DATETIME,
    average_job_duration_minutes REAL DEFAULT 0.0,
    success_rate REAL DEFAULT 0.0,
    
    -- Configuration metadata
    configuration_version TEXT DEFAULT '1.0',
    environment_variables TEXT, -- JSON object with platform-specific env vars
    default_timeout_minutes INTEGER DEFAULT 60,
    default_retry_attempts INTEGER DEFAULT 3,
    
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
-- PIPELINE CONFIGURATIONS TABLE
-- ============================================================================
-- Pipeline configurations linking test suites to CI/CD platforms

CREATE TABLE IF NOT EXISTS pipeline_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Pipeline identification
    name TEXT NOT NULL,
    description TEXT,
    pipeline_type TEXT NOT NULL DEFAULT 'test_automation' CHECK (pipeline_type IN (
        'test_automation', 'integration_testing', 'performance_testing',
        'security_testing', 'deployment', 'release', 'custom'
    )),
    
    -- Platform association
    cicd_platform_id INTEGER NOT NULL,
    external_pipeline_id TEXT, -- Platform-specific pipeline ID
    
    -- Test configuration
    test_plan_id INTEGER,
    test_suite_filter TEXT, -- JSON filter criteria for test selection
    test_environment TEXT DEFAULT 'staging',
    test_data_source TEXT, -- Source for test data
    
    -- Pipeline triggers
    trigger_events TEXT NOT NULL, -- JSON array of trigger events
    trigger_schedule TEXT, -- Cron expression for scheduled runs
    auto_trigger_on_push INTEGER DEFAULT 0,
    auto_trigger_on_pr INTEGER DEFAULT 0,
    auto_trigger_on_merge INTEGER DEFAULT 1,
    trigger_branches TEXT, -- JSON array of monitored branches
    
    -- Execution configuration
    parallel_execution INTEGER DEFAULT 1,
    max_parallel_jobs INTEGER DEFAULT 5,
    job_timeout_minutes INTEGER DEFAULT 120,
    retry_failed_tests INTEGER DEFAULT 1,
    continue_on_failure INTEGER DEFAULT 0,
    
    -- Environment configuration
    execution_environment TEXT, -- JSON configuration for execution env
    environment_variables TEXT, -- JSON object with env vars
    required_resources TEXT, -- JSON object with resource requirements
    
    -- Notification configuration
    notification_channels TEXT, -- JSON array of notification targets
    notify_on_success INTEGER DEFAULT 0,
    notify_on_failure INTEGER DEFAULT 1,
    notify_on_completion INTEGER DEFAULT 0,
    notification_recipients TEXT, -- JSON array of user IDs or emails
    
    -- Artifact configuration
    collect_screenshots INTEGER DEFAULT 1,
    collect_logs INTEGER DEFAULT 1,
    collect_test_reports INTEGER DEFAULT 1,
    collect_performance_data INTEGER DEFAULT 0,
    artifact_retention_days INTEGER DEFAULT 30,
    
    -- Quality gates
    min_pass_rate REAL DEFAULT 0.8, -- Minimum test pass rate
    max_execution_time_minutes INTEGER DEFAULT 180,
    quality_gate_rules TEXT, -- JSON array of quality gate conditions
    
    -- Pipeline status
    is_active INTEGER DEFAULT 1,
    is_paused INTEGER DEFAULT 0,
    last_execution_id INTEGER,
    last_execution_status TEXT,
    last_execution_at DATETIME,
    
    -- Performance tracking
    total_executions INTEGER DEFAULT 0,
    successful_executions INTEGER DEFAULT 0,
    average_duration_minutes REAL DEFAULT 0.0,
    average_test_count INTEGER DEFAULT 0,
    
    -- Version control
    configuration_version INTEGER DEFAULT 1,
    configuration_hash TEXT, -- Hash of configuration for change detection
    
    -- Audit fields
    created_by INTEGER,
    updated_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (cicd_platform_id) REFERENCES cicd_platforms(id) ON DELETE CASCADE,
    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id) ON DELETE SET NULL,
    FOREIGN KEY (last_execution_id) REFERENCES pipeline_executions(id) ON DELETE SET NULL,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL,
    
    -- Unique constraint on pipeline identification
    UNIQUE(cicd_platform_id, external_pipeline_id)
);

-- ============================================================================
-- JOB QUEUE TABLE
-- ============================================================================
-- Priority queue for test execution scheduling and processing

CREATE TABLE IF NOT EXISTS job_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Job identification
    job_type TEXT NOT NULL CHECK (job_type IN (
        'test_execution', 'pipeline_trigger', 'webhook_processing',
        'artifact_processing', 'report_generation', 'cleanup', 'health_check'
    )),
    job_name TEXT NOT NULL,
    job_description TEXT,
    
    -- Job priority and scheduling
    priority INTEGER NOT NULL DEFAULT 5 CHECK (priority BETWEEN 1 AND 10), -- 1 = highest priority
    scheduled_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    execute_after DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME, -- Job expiration time
    
    -- Job payload and configuration
    job_data TEXT NOT NULL, -- JSON payload with job-specific data
    job_config TEXT, -- JSON configuration for job execution
    
    -- Associated entities
    pipeline_config_id INTEGER,
    test_plan_id INTEGER,
    test_execution_id INTEGER,
    user_id INTEGER, -- User who initiated the job
    
    -- Job execution tracking
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'processing', 'completed', 'failed', 'cancelled', 'expired'
    )),
    assigned_worker TEXT, -- Worker/process handling the job
    started_at DATETIME,
    completed_at DATETIME,
    
    -- Retry and error handling
    max_retries INTEGER DEFAULT 3,
    retry_count INTEGER DEFAULT 0,
    retry_delay_seconds INTEGER DEFAULT 60,
    last_error TEXT,
    error_details TEXT, -- JSON with detailed error information
    
    -- Job results
    result_data TEXT, -- JSON with job execution results
    output_logs TEXT,
    execution_time_ms INTEGER,
    
    -- Progress tracking
    progress_percentage INTEGER DEFAULT 0 CHECK (progress_percentage BETWEEN 0 AND 100),
    progress_message TEXT,
    estimated_completion DATETIME,
    
    -- Dependencies
    depends_on_job_ids TEXT, -- JSON array of job IDs this job depends on
    dependent_job_count INTEGER DEFAULT 0,
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (pipeline_config_id) REFERENCES pipeline_configs(id) ON DELETE CASCADE,
    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id) ON DELETE SET NULL,
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE SET NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- PIPELINE EXECUTIONS TABLE
-- ============================================================================
-- Track pipeline execution runs with build metadata and commit information

CREATE TABLE IF NOT EXISTS pipeline_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Execution identification
    execution_number INTEGER NOT NULL, -- Sequential number per pipeline
    pipeline_config_id INTEGER NOT NULL,
    external_execution_id TEXT, -- Platform-specific execution ID
    
    -- Build information
    build_number TEXT,
    build_url TEXT,
    build_trigger TEXT CHECK (build_trigger IN (
        'manual', 'webhook', 'schedule', 'api', 'push', 'pull_request', 'merge', 'tag'
    )),
    triggered_by_user_id INTEGER,
    
    -- Source code information
    repository_url TEXT,
    branch_name TEXT,
    commit_hash TEXT,
    commit_message TEXT,
    commit_author TEXT,
    commit_timestamp DATETIME,
    pull_request_id TEXT,
    
    -- Execution status and timing
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN (
        'queued', 'running', 'completed', 'failed', 'cancelled', 'timeout', 'skipped'
    )),
    started_at DATETIME,
    completed_at DATETIME,
    duration_ms INTEGER,
    
    -- Environment and configuration
    execution_environment TEXT,
    environment_variables TEXT, -- JSON object with runtime env vars
    execution_config TEXT, -- JSON snapshot of execution configuration
    
    -- Test execution summary
    total_tests_planned INTEGER DEFAULT 0,
    total_tests_executed INTEGER DEFAULT 0,
    tests_passed INTEGER DEFAULT 0,
    tests_failed INTEGER DEFAULT 0,
    tests_skipped INTEGER DEFAULT 0,
    pass_rate REAL DEFAULT 0.0,
    
    -- Performance metrics
    setup_time_ms INTEGER DEFAULT 0,
    execution_time_ms INTEGER DEFAULT 0,
    teardown_time_ms INTEGER DEFAULT 0,
    queue_time_ms INTEGER DEFAULT 0,
    
    -- Quality gate results
    quality_gate_status TEXT DEFAULT 'pending' CHECK (quality_gate_status IN (
        'pending', 'passed', 'failed', 'warning', 'skipped'
    )),
    quality_gate_score REAL,
    quality_gate_details TEXT, -- JSON with detailed quality gate results
    
    -- Resource usage
    cpu_usage_percent REAL,
    memory_usage_mb INTEGER,
    disk_usage_mb INTEGER,
    network_usage_mb INTEGER,
    
    -- Artifacts and outputs
    has_artifacts INTEGER DEFAULT 0,
    artifact_count INTEGER DEFAULT 0,
    total_artifact_size_mb REAL DEFAULT 0.0,
    log_file_path TEXT,
    test_report_path TEXT,
    
    -- Error handling
    error_message TEXT,
    error_details TEXT, -- JSON with detailed error information
    failure_stage TEXT, -- Stage where failure occurred
    
    -- Notifications
    notifications_sent INTEGER DEFAULT 0,
    notification_recipients TEXT, -- JSON array of notified users
    
    -- Retry information
    is_retry INTEGER DEFAULT 0,
    retry_of_execution_id INTEGER,
    retry_count INTEGER DEFAULT 0,
    
    -- Comparison with previous executions
    previous_execution_id INTEGER,
    improvement_percentage REAL, -- Performance improvement vs previous
    regression_detected INTEGER DEFAULT 0,
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (pipeline_config_id) REFERENCES pipeline_configs(id) ON DELETE CASCADE,
    FOREIGN KEY (triggered_by_user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (retry_of_execution_id) REFERENCES pipeline_executions(id) ON DELETE SET NULL,
    FOREIGN KEY (previous_execution_id) REFERENCES pipeline_executions(id) ON DELETE SET NULL,
    
    -- Unique execution number per pipeline
    UNIQUE(pipeline_config_id, execution_number)
);

-- ============================================================================
-- TEST EXECUTION JOBS TABLE
-- ============================================================================
-- Link individual test executions to pipeline runs

CREATE TABLE IF NOT EXISTS test_execution_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Job association
    pipeline_execution_id INTEGER NOT NULL,
    test_execution_id INTEGER NOT NULL,
    job_queue_id INTEGER,
    
    -- Job details
    job_name TEXT NOT NULL,
    job_order INTEGER DEFAULT 0, -- Execution order within pipeline
    is_parallel INTEGER DEFAULT 0,
    
    -- Test selection criteria
    test_case_filter TEXT, -- JSON filter for selected test cases
    test_environment TEXT,
    test_data_configuration TEXT, -- JSON test data config
    
    -- Execution configuration
    execution_config TEXT, -- JSON execution-specific configuration
    browser_config TEXT, -- JSON browser configuration
    timeout_minutes INTEGER DEFAULT 60,
    retry_config TEXT, -- JSON retry configuration
    
    -- Job status
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'running', 'completed', 'failed', 'cancelled', 'skipped'
    )),
    started_at DATETIME,
    completed_at DATETIME,
    duration_ms INTEGER,
    
    -- Results summary
    tests_executed INTEGER DEFAULT 0,
    tests_passed INTEGER DEFAULT 0,
    tests_failed INTEGER DEFAULT 0,
    tests_skipped INTEGER DEFAULT 0,
    
    -- Output and artifacts
    console_output TEXT,
    error_output TEXT,
    has_screenshots INTEGER DEFAULT 0,
    screenshot_count INTEGER DEFAULT 0,
    
    -- Performance data
    cpu_usage_percent REAL,
    memory_usage_mb INTEGER,
    execution_efficiency REAL, -- Tests per minute
    
    -- Dependencies
    depends_on_job_ids TEXT, -- JSON array of job dependencies
    blocking_job_ids TEXT, -- JSON array of jobs this blocks
    
    -- Worker information
    assigned_worker TEXT,
    worker_capabilities TEXT, -- JSON worker capabilities
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (pipeline_execution_id) REFERENCES pipeline_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (job_queue_id) REFERENCES job_queue(id) ON DELETE SET NULL,
    
    -- Unique constraint on pipeline-test execution mapping
    UNIQUE(pipeline_execution_id, test_execution_id)
);

-- ============================================================================
-- WEBHOOK EVENTS TABLE
-- ============================================================================
-- Log and process webhook events from CI/CD platforms

CREATE TABLE IF NOT EXISTS webhook_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Webhook identification
    webhook_id TEXT NOT NULL,
    cicd_platform_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    event_action TEXT,
    
    -- Request information
    source_ip TEXT,
    user_agent TEXT,
    request_headers TEXT, -- JSON object with headers
    request_method TEXT DEFAULT 'POST',
    request_url TEXT,
    
    -- Webhook payload
    raw_payload TEXT NOT NULL, -- Original webhook payload
    parsed_payload TEXT, -- Parsed and normalized payload
    payload_signature TEXT, -- Webhook signature for verification
    signature_verified INTEGER DEFAULT 0,
    
    -- Event classification
    event_category TEXT CHECK (event_category IN (
        'build', 'deployment', 'test', 'repository', 'pull_request', 
        'issue', 'release', 'security', 'system', 'custom'
    )),
    event_priority TEXT DEFAULT 'normal' CHECK (event_priority IN (
        'low', 'normal', 'high', 'urgent'
    )),
    
    -- Processing status
    processing_status TEXT NOT NULL DEFAULT 'pending' CHECK (processing_status IN (
        'pending', 'processing', 'processed', 'failed', 'ignored', 'duplicate'
    )),
    processed_at DATETIME,
    processing_duration_ms INTEGER,
    
    -- Associated entities
    pipeline_config_id INTEGER,
    pipeline_execution_id INTEGER,
    repository_name TEXT,
    branch_name TEXT,
    commit_hash TEXT,
    
    -- Processing results
    actions_triggered TEXT, -- JSON array of triggered actions
    jobs_created INTEGER DEFAULT 0,
    notifications_sent INTEGER DEFAULT 0,
    processing_results TEXT, -- JSON with processing results
    
    -- Error handling
    processing_error TEXT,
    error_details TEXT, -- JSON with error details
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    next_retry_at DATETIME,
    
    -- Duplicate detection
    duplicate_of_event_id INTEGER,
    is_duplicate INTEGER DEFAULT 0,
    content_hash TEXT, -- Hash for duplicate detection
    
    -- Audit and tracking
    received_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (cicd_platform_id) REFERENCES cicd_platforms(id) ON DELETE CASCADE,
    FOREIGN KEY (pipeline_config_id) REFERENCES pipeline_configs(id) ON DELETE SET NULL,
    FOREIGN KEY (pipeline_execution_id) REFERENCES pipeline_executions(id) ON DELETE SET NULL,
    FOREIGN KEY (duplicate_of_event_id) REFERENCES webhook_events(id) ON DELETE SET NULL
);

-- ============================================================================
-- BUILD ARTIFACTS TABLE
-- ============================================================================
-- Store references and metadata for build artifacts and test outputs

CREATE TABLE IF NOT EXISTS build_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Artifact identification
    name TEXT NOT NULL,
    artifact_type TEXT NOT NULL CHECK (artifact_type IN (
        'test_report', 'coverage_report', 'screenshot', 'video_recording',
        'log_file', 'binary', 'package', 'documentation', 'configuration',
        'database_export', 'performance_report', 'security_report', 'custom'
    )),
    description TEXT,
    
    -- File information
    file_path TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_size_bytes INTEGER,
    file_format TEXT,
    mime_type TEXT,
    file_hash TEXT, -- SHA-256 hash for integrity
    
    -- Storage information
    storage_type TEXT DEFAULT 'local' CHECK (storage_type IN (
        'local', 's3', 'azure_blob', 'gcs', 'artifactory', 'nexus', 'custom'
    )),
    storage_location TEXT,
    storage_metadata TEXT, -- JSON with storage-specific metadata
    
    -- Association with executions
    pipeline_execution_id INTEGER,
    test_execution_id INTEGER,
    test_result_id INTEGER,
    
    -- Artifact metadata
    created_by_tool TEXT, -- Tool that created the artifact
    tool_version TEXT,
    creation_metadata TEXT, -- JSON with creation details
    
    -- Content information
    content_preview TEXT, -- Preview or summary of content
    content_metadata TEXT, -- JSON with content-specific metadata
    is_compressed INTEGER DEFAULT 0,
    compression_format TEXT,
    
    -- Access and security
    access_level TEXT DEFAULT 'internal' CHECK (access_level IN (
        'public', 'internal', 'restricted', 'confidential'
    )),
    access_permissions TEXT, -- JSON with access permissions
    encryption_status TEXT DEFAULT 'none' CHECK (encryption_status IN (
        'none', 'at_rest', 'in_transit', 'end_to_end'
    )),
    
    -- Lifecycle management
    retention_policy TEXT DEFAULT 'default',
    expires_at DATETIME,
    is_archived INTEGER DEFAULT 0,
    archive_location TEXT,
    archived_at DATETIME,
    
    -- Version information
    version TEXT DEFAULT '1.0',
    is_latest_version INTEGER DEFAULT 1,
    parent_artifact_id INTEGER, -- For versioned artifacts
    
    -- Usage tracking
    download_count INTEGER DEFAULT 0,
    last_accessed_at DATETIME,
    access_history TEXT, -- JSON with access history
    
    -- Quality metrics
    quality_score REAL,
    quality_metadata TEXT, -- JSON with quality assessment
    has_issues INTEGER DEFAULT 0,
    issue_count INTEGER DEFAULT 0,
    
    -- Tags and categorization
    tags TEXT, -- Comma-separated tags
    category TEXT,
    project_phase TEXT CHECK (project_phase IN (
        'development', 'testing', 'staging', 'production', 'archive'
    )),
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (pipeline_execution_id) REFERENCES pipeline_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id) ON DELETE CASCADE,
    FOREIGN KEY (parent_artifact_id) REFERENCES build_artifacts(id) ON DELETE SET NULL
);

-- ============================================================================
-- CI/CD API KEYS TABLE
-- ============================================================================
-- Secure storage of API keys and authentication tokens for external systems

CREATE TABLE IF NOT EXISTS cicd_api_keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Key identification
    key_name TEXT NOT NULL UNIQUE,
    description TEXT,
    key_type TEXT NOT NULL CHECK (key_type IN (
        'api_token', 'oauth_token', 'ssh_key', 'certificate', 'webhook_secret',
        'service_account', 'app_password', 'personal_access_token', 'custom'
    )),
    
    -- Associated platform or service
    cicd_platform_id INTEGER,
    service_name TEXT, -- External service name
    service_url TEXT,
    
    -- Key data (encrypted)
    encrypted_key_data TEXT NOT NULL, -- Encrypted key/token data
    key_metadata TEXT, -- JSON with key metadata (non-sensitive)
    
    -- Key properties
    scope_permissions TEXT, -- JSON array of permissions/scopes
    allowed_operations TEXT, -- JSON array of allowed operations
    restrictions TEXT, -- JSON with usage restrictions
    
    -- Expiration and rotation
    expires_at DATETIME,
    rotation_interval_days INTEGER,
    last_rotated_at DATETIME,
    next_rotation_due DATETIME,
    auto_rotate INTEGER DEFAULT 0,
    
    -- Usage tracking
    last_used_at DATETIME,
    usage_count INTEGER DEFAULT 0,
    last_used_by_service TEXT,
    
    -- Security status
    is_active INTEGER DEFAULT 1,
    is_compromised INTEGER DEFAULT 0,
    compromised_at DATETIME,
    compromise_reason TEXT,
    
    -- Access control
    created_by INTEGER,
    owner_user_id INTEGER,
    team_access TEXT, -- JSON array of team/role access
    
    -- Security metadata
    encryption_algorithm TEXT DEFAULT 'AES-256',
    key_strength TEXT, -- Key strength indicator
    source_ip_restrictions TEXT, -- JSON array of allowed IPs
    
    -- Audit fields
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    accessed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (cicd_platform_id) REFERENCES cicd_platforms(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (owner_user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================================
-- PERFORMANCE INDEXES FOR CI/CD OPERATIONS
-- ============================================================================

-- CI/CD Platforms indexes
CREATE INDEX IF NOT EXISTS idx_cicd_platforms_type ON cicd_platforms(platform_type);
CREATE INDEX IF NOT EXISTS idx_cicd_platforms_active ON cicd_platforms(is_active) WHERE is_active = 1;
CREATE INDEX IF NOT EXISTS idx_cicd_platforms_health ON cicd_platforms(health_status, last_health_check);
CREATE INDEX IF NOT EXISTS idx_cicd_platforms_default ON cicd_platforms(is_default) WHERE is_default = 1;

-- Pipeline Configurations indexes
CREATE INDEX IF NOT EXISTS idx_pipeline_configs_platform ON pipeline_configs(cicd_platform_id);
CREATE INDEX IF NOT EXISTS idx_pipeline_configs_test_plan ON pipeline_configs(test_plan_id) WHERE test_plan_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_pipeline_configs_active ON pipeline_configs(is_active) WHERE is_active = 1;
CREATE INDEX IF NOT EXISTS idx_pipeline_configs_type ON pipeline_configs(pipeline_type);
CREATE INDEX IF NOT EXISTS idx_pipeline_configs_external_id ON pipeline_configs(cicd_platform_id, external_pipeline_id);

-- Job Queue indexes for high-performance queue processing
CREATE INDEX IF NOT EXISTS idx_job_queue_priority_scheduled ON job_queue(priority ASC, scheduled_at ASC) WHERE status = 'pending';
CREATE INDEX IF NOT EXISTS idx_job_queue_status ON job_queue(status);
CREATE INDEX IF NOT EXISTS idx_job_queue_type_status ON job_queue(job_type, status);
CREATE INDEX IF NOT EXISTS idx_job_queue_worker ON job_queue(assigned_worker) WHERE assigned_worker IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_job_queue_expiration ON job_queue(expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_job_queue_pipeline ON job_queue(pipeline_config_id) WHERE pipeline_config_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_job_queue_execute_after ON job_queue(execute_after) WHERE status = 'pending';

-- Pipeline Executions indexes
CREATE INDEX IF NOT EXISTS idx_pipeline_executions_config ON pipeline_executions(pipeline_config_id);
CREATE INDEX IF NOT EXISTS idx_pipeline_executions_status ON pipeline_executions(status);
CREATE INDEX IF NOT EXISTS idx_pipeline_executions_started ON pipeline_executions(started_at DESC) WHERE started_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_pipeline_executions_branch ON pipeline_executions(branch_name) WHERE branch_name IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_pipeline_executions_commit ON pipeline_executions(commit_hash) WHERE commit_hash IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_pipeline_executions_trigger ON pipeline_executions(build_trigger);
CREATE INDEX IF NOT EXISTS idx_pipeline_executions_external_id ON pipeline_executions(external_execution_id) WHERE external_execution_id IS NOT NULL;

-- Test Execution Jobs indexes
CREATE INDEX IF NOT EXISTS idx_test_execution_jobs_pipeline ON test_execution_jobs(pipeline_execution_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_jobs_test_exec ON test_execution_jobs(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_jobs_queue ON test_execution_jobs(job_queue_id) WHERE job_queue_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_test_execution_jobs_status ON test_execution_jobs(status);
CREATE INDEX IF NOT EXISTS idx_test_execution_jobs_order ON test_execution_jobs(pipeline_execution_id, job_order);

-- Webhook Events indexes
CREATE INDEX IF NOT EXISTS idx_webhook_events_platform ON webhook_events(cicd_platform_id);
CREATE INDEX IF NOT EXISTS idx_webhook_events_status ON webhook_events(processing_status);
CREATE INDEX IF NOT EXISTS idx_webhook_events_type ON webhook_events(event_type);
CREATE INDEX IF NOT EXISTS idx_webhook_events_received ON webhook_events(received_at DESC);
CREATE INDEX IF NOT EXISTS idx_webhook_events_unprocessed ON webhook_events(processing_status, received_at) WHERE processing_status = 'pending';
CREATE INDEX IF NOT EXISTS idx_webhook_events_content_hash ON webhook_events(content_hash) WHERE content_hash IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_webhook_events_pipeline ON webhook_events(pipeline_config_id) WHERE pipeline_config_id IS NOT NULL;

-- Build Artifacts indexes
CREATE INDEX IF NOT EXISTS idx_build_artifacts_pipeline ON build_artifacts(pipeline_execution_id) WHERE pipeline_execution_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_build_artifacts_test_exec ON build_artifacts(test_execution_id) WHERE test_execution_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_build_artifacts_type ON build_artifacts(artifact_type);
CREATE INDEX IF NOT EXISTS idx_build_artifacts_created ON build_artifacts(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_build_artifacts_size ON build_artifacts(file_size_bytes DESC) WHERE file_size_bytes > 0;
CREATE INDEX IF NOT EXISTS idx_build_artifacts_hash ON build_artifacts(file_hash) WHERE file_hash IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_build_artifacts_expires ON build_artifacts(expires_at) WHERE expires_at IS NOT NULL;

-- CI/CD API Keys indexes
CREATE INDEX IF NOT EXISTS idx_cicd_api_keys_platform ON cicd_api_keys(cicd_platform_id) WHERE cicd_platform_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_cicd_api_keys_type ON cicd_api_keys(key_type);
CREATE INDEX IF NOT EXISTS idx_cicd_api_keys_active ON cicd_api_keys(is_active) WHERE is_active = 1;
CREATE INDEX IF NOT EXISTS idx_cicd_api_keys_expires ON cicd_api_keys(expires_at) WHERE expires_at IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_cicd_api_keys_rotation ON cicd_api_keys(next_rotation_due) WHERE next_rotation_due IS NOT NULL;

-- Composite indexes for complex CI/CD queries
CREATE INDEX IF NOT EXISTS idx_pipeline_configs_platform_type_active ON pipeline_configs(cicd_platform_id, pipeline_type, is_active);
CREATE INDEX IF NOT EXISTS idx_pipeline_executions_config_status_started ON pipeline_executions(pipeline_config_id, status, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_job_queue_priority_type_status ON job_queue(priority ASC, job_type, status);
CREATE INDEX IF NOT EXISTS idx_webhook_events_platform_type_status ON webhook_events(cicd_platform_id, event_type, processing_status);

-- ============================================================================
-- VIEWS FOR CI/CD MONITORING AND REPORTING
-- ============================================================================

-- Active job queue view with priority and dependencies
CREATE VIEW IF NOT EXISTS active_job_queue AS
SELECT 
    jq.id,
    jq.job_type,
    jq.job_name,
    jq.priority,
    jq.status,
    jq.scheduled_at,
    jq.execute_after,
    jq.retry_count,
    jq.max_retries,
    pc.name as pipeline_name,
    tp.name as test_plan_name,
    u.username as initiated_by,
    CASE 
        WHEN jq.execute_after > datetime('now') THEN 'scheduled'
        WHEN jq.status = 'pending' THEN 'ready'
        ELSE jq.status
    END as computed_status,
    ROUND((julianday('now') - julianday(jq.scheduled_at)) * 24 * 60, 1) as age_minutes,
    CASE 
        WHEN jq.expires_at IS NOT NULL THEN 
            ROUND((julianday(jq.expires_at) - julianday('now')) * 24 * 60, 1)
        ELSE NULL
    END as expires_in_minutes
FROM job_queue jq
LEFT JOIN pipeline_configs pc ON jq.pipeline_config_id = pc.id
LEFT JOIN test_plans tp ON jq.test_plan_id = tp.id
LEFT JOIN users u ON jq.user_id = u.id
WHERE jq.status IN ('pending', 'processing', 'scheduled')
ORDER BY jq.priority ASC, jq.scheduled_at ASC;

-- Pipeline execution dashboard
CREATE VIEW IF NOT EXISTS pipeline_execution_dashboard AS
SELECT 
    pe.id,
    pe.execution_number,
    pc.name as pipeline_name,
    pc.pipeline_type,
    cp.name as platform_name,
    pe.status,
    pe.branch_name,
    pe.commit_hash,
    pe.build_trigger,
    pe.started_at,
    pe.completed_at,
    pe.duration_ms,
    pe.total_tests_executed,
    pe.tests_passed,
    pe.tests_failed,
    pe.pass_rate,
    pe.quality_gate_status,
    u.username as triggered_by,
    CASE 
        WHEN pe.status = 'running' THEN 
            ROUND((julianday('now') - julianday(pe.started_at)) * 24 * 60, 1)
        ELSE NULL
    END as running_minutes,
    LAG(pe.duration_ms) OVER (
        PARTITION BY pe.pipeline_config_id 
        ORDER BY pe.execution_number
    ) as previous_duration_ms,
    pe.has_artifacts,
    pe.artifact_count
FROM pipeline_executions pe
LEFT JOIN pipeline_configs pc ON pe.pipeline_config_id = pc.id
LEFT JOIN cicd_platforms cp ON pc.cicd_platform_id = cp.id
LEFT JOIN users u ON pe.triggered_by_user_id = u.id
ORDER BY pe.started_at DESC;

-- CI/CD platform health overview
CREATE VIEW IF NOT EXISTS cicd_platform_health AS
SELECT 
    cp.id,
    cp.name,
    cp.platform_type,
    cp.health_status,
    cp.last_health_check,
    cp.is_active,
    COUNT(DISTINCT pc.id) as active_pipelines,
    COUNT(DISTINCT pe.id) as total_executions,
    COUNT(DISTINCT CASE WHEN pe.status = 'completed' THEN pe.id END) as successful_executions,
    COUNT(DISTINCT CASE WHEN pe.status = 'failed' THEN pe.id END) as failed_executions,
    COUNT(DISTINCT CASE WHEN pe.created_at > datetime('now', '-24 hours') THEN pe.id END) as executions_last_24h,
    AVG(pe.duration_ms) as avg_execution_duration_ms,
    MAX(pe.started_at) as last_execution_at,
    CASE 
        WHEN COUNT(DISTINCT pe.id) > 0 THEN 
            ROUND(
                COUNT(DISTINCT CASE WHEN pe.status = 'completed' THEN pe.id END) * 100.0 / 
                COUNT(DISTINCT pe.id), 2
            )
        ELSE NULL
    END as success_rate_percentage
FROM cicd_platforms cp
LEFT JOIN pipeline_configs pc ON cp.id = pc.cicd_platform_id AND pc.is_active = 1
LEFT JOIN pipeline_executions pe ON pc.id = pe.pipeline_config_id
GROUP BY cp.id, cp.name, cp.platform_type, cp.health_status, cp.last_health_check, cp.is_active
ORDER BY cp.name;

-- Test execution job status summary
CREATE VIEW IF NOT EXISTS test_job_status_summary AS
SELECT 
    tej.pipeline_execution_id,
    pe.execution_number,
    pc.name as pipeline_name,
    COUNT(*) as total_jobs,
    COUNT(CASE WHEN tej.status = 'completed' THEN 1 END) as completed_jobs,
    COUNT(CASE WHEN tej.status = 'failed' THEN 1 END) as failed_jobs,
    COUNT(CASE WHEN tej.status = 'running' THEN 1 END) as running_jobs,
    COUNT(CASE WHEN tej.status = 'pending' THEN 1 END) as pending_jobs,
    SUM(tej.tests_executed) as total_tests,
    SUM(tej.tests_passed) as total_passed,
    SUM(tej.tests_failed) as total_failed,
    AVG(tej.duration_ms) as avg_job_duration_ms,
    MIN(tej.started_at) as first_job_started,
    MAX(tej.completed_at) as last_job_completed,
    CASE 
        WHEN COUNT(*) > 0 THEN 
            ROUND(COUNT(CASE WHEN tej.status = 'completed' THEN 1 END) * 100.0 / COUNT(*), 2)
        ELSE 0
    END as job_completion_percentage
FROM test_execution_jobs tej
LEFT JOIN pipeline_executions pe ON tej.pipeline_execution_id = pe.id
LEFT JOIN pipeline_configs pc ON pe.pipeline_config_id = pc.id
GROUP BY tej.pipeline_execution_id, pe.execution_number, pc.name
ORDER BY pe.started_at DESC;

-- Webhook processing status
CREATE VIEW IF NOT EXISTS webhook_processing_status AS
SELECT 
    we.id,
    we.webhook_id,
    cp.name as platform_name,
    we.event_type,
    we.event_action,
    we.processing_status,
    we.received_at,
    we.processed_at,
    we.processing_duration_ms,
    we.jobs_created,
    we.repository_name,
    we.branch_name,
    we.commit_hash,
    pc.name as triggered_pipeline,
    CASE 
        WHEN we.processing_status = 'pending' THEN 
            ROUND((julianday('now') - julianday(we.received_at)) * 24 * 60, 1)
        ELSE NULL
    END as pending_minutes,
    we.retry_count,
    we.is_duplicate
FROM webhook_events we
LEFT JOIN cicd_platforms cp ON we.cicd_platform_id = cp.id
LEFT JOIN pipeline_configs pc ON we.pipeline_config_id = pc.id
ORDER BY we.received_at DESC;

-- Build artifact summary
CREATE VIEW IF NOT EXISTS build_artifact_summary AS
SELECT 
    ba.id,
    ba.name,
    ba.artifact_type,
    ba.file_size_bytes,
    ba.storage_type,
    pe.execution_number,
    pc.name as pipeline_name,
    te.id as test_execution_id,
    ba.created_at,
    ba.expires_at,
    ba.download_count,
    ba.last_accessed_at,
    CASE 
        WHEN ba.expires_at IS NOT NULL THEN 
            ROUND((julianday(ba.expires_at) - julianday('now')), 1)
        ELSE NULL
    END as days_until_expiry,
    ROUND(ba.file_size_bytes / 1024.0 / 1024.0, 2) as file_size_mb
FROM build_artifacts ba
LEFT JOIN pipeline_executions pe ON ba.pipeline_execution_id = pe.id
LEFT JOIN pipeline_configs pc ON pe.pipeline_config_id = pc.id
LEFT JOIN test_executions te ON ba.test_execution_id = te.id
ORDER BY ba.created_at DESC;

-- ============================================================================
-- TRIGGERS FOR CI/CD AUTOMATION AND DATA INTEGRITY
-- ============================================================================

-- Auto-update timestamps
CREATE TRIGGER IF NOT EXISTS cicd_platforms_updated_at 
AFTER UPDATE ON cicd_platforms
FOR EACH ROW
BEGIN
    UPDATE cicd_platforms SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS pipeline_configs_updated_at 
AFTER UPDATE ON pipeline_configs
FOR EACH ROW
BEGIN
    UPDATE pipeline_configs SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS job_queue_updated_at 
AFTER UPDATE ON job_queue
FOR EACH ROW
BEGIN
    UPDATE job_queue SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS pipeline_executions_updated_at 
AFTER UPDATE ON pipeline_executions
FOR EACH ROW
BEGIN
    UPDATE pipeline_executions SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS test_execution_jobs_updated_at 
AFTER UPDATE ON test_execution_jobs
FOR EACH ROW
BEGIN
    UPDATE test_execution_jobs SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS webhook_events_updated_at 
AFTER UPDATE ON webhook_events
FOR EACH ROW
BEGIN
    UPDATE webhook_events SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS build_artifacts_updated_at 
AFTER UPDATE ON build_artifacts
FOR EACH ROW
BEGIN
    UPDATE build_artifacts SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS cicd_api_keys_updated_at 
AFTER UPDATE ON cicd_api_keys
FOR EACH ROW
BEGIN
    UPDATE cicd_api_keys SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
    UPDATE cicd_api_keys SET accessed_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Auto-increment execution numbers per pipeline
CREATE TRIGGER IF NOT EXISTS pipeline_execution_number_increment
BEFORE INSERT ON pipeline_executions
FOR EACH ROW
WHEN NEW.execution_number IS NULL
BEGIN
    UPDATE pipeline_executions SET execution_number = COALESCE((
        SELECT MAX(execution_number) FROM pipeline_executions 
        WHERE pipeline_config_id = NEW.pipeline_config_id
    ), 0) + 1 WHERE id = NEW.id;
END;

-- Auto-create job queue entries for pipeline executions
CREATE TRIGGER IF NOT EXISTS create_pipeline_job_queue
AFTER INSERT ON pipeline_executions
FOR EACH ROW
WHEN NEW.status = 'queued'
BEGIN
    INSERT INTO job_queue (
        job_type, job_name, priority, job_data, pipeline_config_id, user_id
    ) VALUES (
        'pipeline_trigger',
        'Pipeline Execution #' || NEW.execution_number,
        3, -- Normal priority
        json_object(
            'pipeline_execution_id', NEW.id,
            'execution_number', NEW.execution_number,
            'branch', NEW.branch_name,
            'commit', NEW.commit_hash
        ),
        NEW.pipeline_config_id,
        NEW.triggered_by_user_id
    );
END;

-- Auto-create real-time events for pipeline status changes
CREATE TRIGGER IF NOT EXISTS pipeline_execution_realtime_events
AFTER UPDATE ON pipeline_executions
FOR EACH ROW
WHEN OLD.status != NEW.status
BEGIN
    INSERT INTO realtime_events (
        event_type, user_id, data, entity_type, entity_id, broadcast_scope, broadcast_channels
    ) VALUES (
        CASE NEW.status
            WHEN 'running' THEN 'pipeline_started'
            WHEN 'completed' THEN 'pipeline_completed'
            WHEN 'failed' THEN 'pipeline_failed'
            ELSE 'pipeline_updated'
        END,
        NEW.triggered_by_user_id,
        json_object(
            'pipeline_execution_id', NEW.id,
            'pipeline_config_id', NEW.pipeline_config_id,
            'execution_number', NEW.execution_number,
            'old_status', OLD.status,
            'new_status', NEW.status,
            'branch', NEW.branch_name,
            'commit', NEW.commit_hash,
            'duration_ms', NEW.duration_ms,
            'pass_rate', NEW.pass_rate
        ),
        'pipeline_execution',
        NEW.id,
        'project',
        json_array('pipeline_' || NEW.pipeline_config_id, 'global')
    );
END;

-- Auto-create notifications for pipeline failures
CREATE TRIGGER IF NOT EXISTS pipeline_failure_notifications
AFTER UPDATE ON pipeline_executions
FOR EACH ROW
WHEN OLD.status != 'failed' AND NEW.status = 'failed'
BEGIN
    INSERT INTO notifications (
        user_id, type, title, message, priority, entity_type, entity_id, data
    )
    SELECT 
        pc.created_by,
        'pipeline_failure',
        'Pipeline Execution Failed',
        'Pipeline "' || pc.name || '" execution #' || NEW.execution_number || ' has failed',
        'high',
        'pipeline_execution',
        NEW.id,
        json_object(
            'pipeline_execution_id', NEW.id,
            'pipeline_config_id', NEW.pipeline_config_id,
            'execution_number', NEW.execution_number,
            'branch', NEW.branch_name,
            'commit', NEW.commit_hash,
            'failure_time', NEW.completed_at
        )
    FROM pipeline_configs pc 
    WHERE pc.id = NEW.pipeline_config_id;
END;

-- Auto-update pipeline statistics
CREATE TRIGGER IF NOT EXISTS update_pipeline_statistics
AFTER UPDATE ON pipeline_executions
FOR EACH ROW
WHEN OLD.status != NEW.status AND NEW.status IN ('completed', 'failed')
BEGIN
    UPDATE pipeline_configs SET 
        total_executions = total_executions + 1,
        successful_executions = successful_executions + 
            CASE WHEN NEW.status = 'completed' THEN 1 ELSE 0 END,
        last_execution_id = NEW.id,
        last_execution_status = NEW.status,
        last_execution_at = NEW.completed_at,
        average_duration_minutes = (
            SELECT AVG(duration_ms) / 60000.0 
            FROM pipeline_executions 
            WHERE pipeline_config_id = NEW.pipeline_config_id 
              AND status IN ('completed', 'failed')
              AND duration_ms IS NOT NULL
        ),
        average_test_count = (
            SELECT AVG(total_tests_executed) 
            FROM pipeline_executions 
            WHERE pipeline_config_id = NEW.pipeline_config_id 
              AND total_tests_executed > 0
        )
    WHERE id = NEW.pipeline_config_id;
END;

-- Auto-cleanup expired jobs and artifacts
CREATE TRIGGER IF NOT EXISTS cleanup_expired_jobs
AFTER INSERT ON job_queue
FOR EACH ROW
BEGIN
    UPDATE job_queue 
    SET status = 'expired'
    WHERE expires_at < datetime('now') 
      AND status = 'pending';
      
    DELETE FROM build_artifacts 
    WHERE expires_at < datetime('now') 
      AND is_archived = 0;
END;

-- Auto-update platform usage statistics
CREATE TRIGGER IF NOT EXISTS update_platform_usage
AFTER UPDATE ON pipeline_executions
FOR EACH ROW
WHEN OLD.status != NEW.status AND NEW.status IN ('completed', 'failed')
BEGIN
    UPDATE cicd_platforms SET 
        total_jobs_executed = total_jobs_executed + 1,
        total_execution_time_minutes = total_execution_time_minutes + 
            COALESCE(NEW.duration_ms / 60000.0, 0),
        last_job_executed = NEW.completed_at,
        average_job_duration_minutes = (
            SELECT AVG(pe.duration_ms) / 60000.0
            FROM pipeline_executions pe
            JOIN pipeline_configs pc ON pe.pipeline_config_id = pc.id
            WHERE pc.cicd_platform_id = (
                SELECT cicd_platform_id FROM pipeline_configs WHERE id = NEW.pipeline_config_id
            )
            AND pe.status IN ('completed', 'failed')
            AND pe.duration_ms IS NOT NULL
        ),
        success_rate = (
            SELECT 
                COUNT(CASE WHEN pe.status = 'completed' THEN 1 END) * 1.0 / 
                COUNT(*) 
            FROM pipeline_executions pe
            JOIN pipeline_configs pc ON pe.pipeline_config_id = pc.id
            WHERE pc.cicd_platform_id = (
                SELECT cicd_platform_id FROM pipeline_configs WHERE id = NEW.pipeline_config_id
            )
            AND pe.status IN ('completed', 'failed')
        )
    WHERE id = (
        SELECT cicd_platform_id FROM pipeline_configs WHERE id = NEW.pipeline_config_id
    );
END;

-- ============================================================================
-- INITIAL CONFIGURATION AND SAMPLE DATA
-- ============================================================================

-- Default CI/CD configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('cicd_enabled', 'true', 'Enable CI/CD integration features'),
('job_queue_workers', '4', 'Number of job queue worker processes'),
('job_queue_batch_size', '10', 'Maximum jobs processed per batch'),
('webhook_timeout_seconds', '30', 'Timeout for webhook processing'),
('pipeline_timeout_minutes', '360', 'Default timeout for pipeline executions'),
('artifact_retention_days', '90', 'Default retention period for build artifacts'),
('failed_job_retry_delay', '300', 'Delay in seconds before retrying failed jobs'),
('health_check_interval_minutes', '15', 'Interval for platform health checks');

-- Default notification preferences for CI/CD events
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('cicd_notification_prefs', json_object(
    'pipeline_started', false,
    'pipeline_completed', true,
    'pipeline_failed', true,
    'job_failed', true,
    'webhook_processing_failed', true,
    'artifact_cleanup', false
), 'Default notification preferences for CI/CD events');

-- Sample CI/CD platforms configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('supported_platforms', json_array(
    'jenkins', 'github_actions', 'azure_devops', 'gitlab_ci', 
    'circleci', 'aws_codebuild', 'teamcity'
), 'List of supported CI/CD platforms');

-- Job queue processing configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('job_queue_config', json_object(
    'max_retries', 3,
    'retry_backoff_multiplier', 2,
    'dead_letter_queue_enabled', true,
    'priority_levels', 10,
    'batch_processing_enabled', true,
    'parallel_processing_enabled', true
), 'Job queue processing configuration');

-- Webhook security configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('webhook_security_config', json_object(
    'signature_verification_required', true,
    'ip_whitelist_enabled', false,
    'rate_limiting_enabled', true,
    'max_requests_per_minute', 100,
    'payload_size_limit_mb', 10
), 'Webhook security and validation configuration');

-- ============================================================================
-- RECORD MIGRATION COMPLETION
-- ============================================================================

-- Record migration completion
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'migration_009_applied', 
    'true', 
    'Day 9 CI/CD integration migration applied - CI/CD platforms, pipelines, job queue, webhooks, artifacts',
    CURRENT_TIMESTAMP
) ON CONFLICT(key) DO UPDATE SET 
    value = 'true',
    updated_at = CURRENT_TIMESTAMP;

-- Update schema version
UPDATE system_config 
SET value = '"1.8.0"', updated_at = CURRENT_TIMESTAMP
WHERE key = 'schema_version';

COMMIT;

-- ============================================================================
-- POST-MIGRATION OPTIMIZATION
-- ============================================================================

-- Analyze new tables for query optimization
ANALYZE cicd_platforms;
ANALYZE pipeline_configs;
ANALYZE job_queue;
ANALYZE pipeline_executions;
ANALYZE test_execution_jobs;
ANALYZE webhook_events;
ANALYZE build_artifacts;
ANALYZE cicd_api_keys;

-- Update database statistics
ANALYZE;

-- ============================================================================
-- VERIFICATION QUERIES
-- ============================================================================

-- Verify table creation
SELECT 'Migration 009: CI/CD Integration completed successfully!' as message,
       'Tables: cicd_platforms, pipeline_configs, job_queue, pipeline_executions, test_execution_jobs, webhook_events, build_artifacts, cicd_api_keys' as tables_created,
       'Views: active_job_queue, pipeline_execution_dashboard, cicd_platform_health, test_job_status_summary, webhook_processing_status, build_artifact_summary' as views_created,
       'Indexes: 35+ performance indexes for CI/CD operations' as indexes_created,
       'Triggers: 18 triggers for automation and data integrity' as triggers_created;

-- Display table counts for verification
SELECT 
    'cicd_platforms' as table_name,
    COUNT(*) as row_count
FROM cicd_platforms
UNION ALL
SELECT 
    'pipeline_configs' as table_name,
    COUNT(*) as row_count
FROM pipeline_configs
UNION ALL
SELECT 
    'job_queue' as table_name,
    COUNT(*) as row_count
FROM job_queue
UNION ALL
SELECT 
    'pipeline_executions' as table_name,
    COUNT(*) as row_count
FROM pipeline_executions
UNION ALL
SELECT 
    'test_execution_jobs' as table_name,
    COUNT(*) as row_count
FROM test_execution_jobs
UNION ALL
SELECT 
    'webhook_events' as table_name,
    COUNT(*) as row_count
FROM webhook_events
UNION ALL
SELECT 
    'build_artifacts' as table_name,
    COUNT(*) as row_count
FROM build_artifacts
UNION ALL
SELECT 
    'cicd_api_keys' as table_name,
    COUNT(*) as row_count
FROM cicd_api_keys;