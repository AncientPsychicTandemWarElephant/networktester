# WinTestLab v7 - Database Schema Design

## Overview

PostgreSQL 15 database schema designed for scalability, performance, and comprehensive test management.

## Database Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     PostgreSQL Primary                       │
│                    (Read/Write Operations)                   │
├──────────────────────────────────────────────────────────────┤
│                      Redis Cache Layer                       │
│                  (Session & Frequent Data)                   │
├──────────────────────────────────────────────────────────────┤
│                     File Storage System                      │
│                  (Artifacts & Large Objects)                 │
└──────────────────────────────────────────────────────────────┘
```

## Core Schema Design

### 1. User Management

```sql
-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(50) NOT NULL DEFAULT 'tester',
    is_active BOOLEAN DEFAULT true,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- User sessions
CREATE TABLE user_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(500) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Audit log
CREATE TABLE audit_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(50),
    entity_id UUID,
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_sessions_token ON user_sessions(token);
CREATE INDEX idx_sessions_expires ON user_sessions(expires_at);
CREATE INDEX idx_audit_user_date ON audit_logs(user_id, created_at DESC);
```

### 2. Test Management

```sql
-- Test plans
CREATE TABLE test_plans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    test_type VARCHAR(50) NOT NULL, -- UNIT, INTEGRATION, E2E, PERFORMANCE
    status VARCHAR(50) DEFAULT 'draft', -- draft, active, archived
    config JSONB NOT NULL DEFAULT '{}',
    tags TEXT[],
    created_by UUID REFERENCES users(id),
    updated_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP -- Soft delete
);

-- Test cases
CREATE TABLE test_cases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_plan_id UUID REFERENCES test_plans(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    priority INTEGER DEFAULT 5, -- 1-10 scale
    estimated_duration INTEGER, -- seconds
    preconditions JSONB,
    steps JSONB NOT NULL,
    expected_results JSONB NOT NULL,
    tags TEXT[],
    is_automated BOOLEAN DEFAULT false,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Test data templates
CREATE TABLE test_data_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    data_type VARCHAR(50) NOT NULL, -- USER, PRODUCT, ORDER, CUSTOM
    template JSONB NOT NULL,
    generation_rules JSONB,
    is_active BOOLEAN DEFAULT true,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Test environments
CREATE TABLE environments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) UNIQUE NOT NULL,
    type VARCHAR(50) NOT NULL, -- development, staging, production
    base_url VARCHAR(500),
    config JSONB NOT NULL DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX idx_test_plans_status ON test_plans(status);
CREATE INDEX idx_test_plans_type ON test_plans(test_type);
CREATE INDEX idx_test_plans_tags ON test_plans USING GIN(tags);
CREATE INDEX idx_test_cases_plan ON test_cases(test_plan_id);
CREATE INDEX idx_test_cases_priority ON test_cases(priority DESC);
```

### 3. Test Execution

```sql
-- Test executions
CREATE TABLE test_executions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_plan_id UUID REFERENCES test_plans(id),
    environment_id UUID REFERENCES environments(id),
    status VARCHAR(50) NOT NULL, -- pending, running, completed, failed, cancelled
    trigger_type VARCHAR(50), -- manual, scheduled, api, ci_cd
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    duration_ms INTEGER,
    config JSONB,
    executed_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Test results
CREATE TABLE test_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID REFERENCES test_executions(id) ON DELETE CASCADE,
    test_case_id UUID REFERENCES test_cases(id),
    status VARCHAR(50) NOT NULL, -- passed, failed, skipped, error
    duration_ms INTEGER,
    attempts INTEGER DEFAULT 1,
    error_message TEXT,
    error_stack_trace TEXT,
    actual_results JSONB,
    metadata JSONB,
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- Test steps results
CREATE TABLE test_step_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_result_id UUID REFERENCES test_results(id) ON DELETE CASCADE,
    step_index INTEGER NOT NULL,
    step_name VARCHAR(255),
    status VARCHAR(50) NOT NULL,
    duration_ms INTEGER,
    screenshot_url TEXT,
    error_details JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Retry attempts
CREATE TABLE retry_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_result_id UUID REFERENCES test_results(id) ON DELETE CASCADE,
    attempt_number INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL,
    error_message TEXT,
    retry_reason VARCHAR(100),
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

-- Indexes
CREATE INDEX idx_executions_status ON test_executions(status);
CREATE INDEX idx_executions_date ON test_executions(created_at DESC);
CREATE INDEX idx_executions_plan ON test_executions(test_plan_id);
CREATE INDEX idx_results_execution ON test_results(execution_id);
CREATE INDEX idx_results_status ON test_results(status);
CREATE INDEX idx_results_case ON test_results(test_case_id);
CREATE INDEX idx_step_results_result ON test_step_results(test_result_id);
```

### 4. Browser Automation

```sql
-- Browser sessions
CREATE TABLE browser_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID REFERENCES test_executions(id),
    browser_type VARCHAR(50) NOT NULL, -- chromium, firefox, webkit
    version VARCHAR(50),
    headless BOOLEAN DEFAULT true,
    viewport_width INTEGER,
    viewport_height INTEGER,
    user_agent TEXT,
    session_data JSONB,
    status VARCHAR(50), -- active, idle, closed, crashed
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP
);

-- Page interactions
CREATE TABLE page_interactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES browser_sessions(id) ON DELETE CASCADE,
    test_result_id UUID REFERENCES test_results(id),
    interaction_type VARCHAR(50), -- click, type, select, navigate
    selector TEXT,
    value TEXT,
    success BOOLEAN,
    duration_ms INTEGER,
    error_message TEXT,
    screenshot_before TEXT,
    screenshot_after TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Network logs
CREATE TABLE network_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES browser_sessions(id) ON DELETE CASCADE,
    request_id VARCHAR(255),
    method VARCHAR(10),
    url TEXT,
    status_code INTEGER,
    request_headers JSONB,
    response_headers JSONB,
    request_body TEXT,
    response_body TEXT,
    duration_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Console logs
CREATE TABLE console_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES browser_sessions(id) ON DELETE CASCADE,
    level VARCHAR(20), -- log, info, warn, error
    message TEXT,
    source TEXT,
    line_number INTEGER,
    timestamp TIMESTAMP
);

-- Indexes
CREATE INDEX idx_browser_sessions_execution ON browser_sessions(execution_id);
CREATE INDEX idx_browser_sessions_status ON browser_sessions(status);
CREATE INDEX idx_page_interactions_session ON page_interactions(session_id);
CREATE INDEX idx_network_logs_session ON network_logs(session_id);
CREATE INDEX idx_console_logs_session ON console_logs(session_id);
```

### 5. Evidence & Artifacts

```sql
-- Test artifacts
CREATE TABLE test_artifacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID REFERENCES test_executions(id) ON DELETE CASCADE,
    test_result_id UUID REFERENCES test_results(id),
    artifact_type VARCHAR(50) NOT NULL, -- screenshot, video, log, har, report
    name VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    file_size BIGINT,
    mime_type VARCHAR(100),
    metadata JSONB,
    retention_days INTEGER DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Visual baselines
CREATE TABLE visual_baselines (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_case_id UUID REFERENCES test_cases(id),
    environment_id UUID REFERENCES environments(id),
    name VARCHAR(255) NOT NULL,
    image_path TEXT NOT NULL,
    viewport_width INTEGER,
    viewport_height INTEGER,
    browser_type VARCHAR(50),
    is_active BOOLEAN DEFAULT true,
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Visual comparisons
CREATE TABLE visual_comparisons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_result_id UUID REFERENCES test_results(id),
    baseline_id UUID REFERENCES visual_baselines(id),
    similarity_score DECIMAL(5,4), -- 0.0000 to 1.0000
    diff_image_path TEXT,
    regions_compared JSONB,
    passed BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX idx_artifacts_execution ON test_artifacts(execution_id);
CREATE INDEX idx_artifacts_result ON test_artifacts(test_result_id);
CREATE INDEX idx_artifacts_type ON test_artifacts(artifact_type);
CREATE INDEX idx_artifacts_retention ON test_artifacts(created_at, retention_days);
CREATE INDEX idx_visual_baselines_case ON visual_baselines(test_case_id);
CREATE INDEX idx_visual_comparisons_result ON visual_comparisons(test_result_id);
```

### 6. Reporting & Analytics

```sql
-- Generated reports
CREATE TABLE generated_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    report_type VARCHAR(50) NOT NULL, -- execution, trend, summary, custom
    format VARCHAR(20) NOT NULL, -- html, pdf, json, csv
    file_path TEXT,
    parameters JSONB,
    generated_by UUID REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Test metrics (time-series data)
CREATE TABLE test_metrics (
    id BIGSERIAL PRIMARY KEY,
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL,
    tags JSONB,
    execution_id UUID REFERENCES test_executions(id),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Performance metrics
CREATE TABLE performance_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_result_id UUID REFERENCES test_results(id),
    page_load_time_ms INTEGER,
    first_contentful_paint_ms INTEGER,
    time_to_interactive_ms INTEGER,
    largest_contentful_paint_ms INTEGER,
    cumulative_layout_shift DECIMAL(10,4),
    first_input_delay_ms INTEGER,
    total_blocking_time_ms INTEGER,
    memory_usage_mb INTEGER,
    cpu_usage_percent DECIMAL(5,2),
    network_requests_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX idx_reports_type ON generated_reports(report_type);
CREATE INDEX idx_reports_created ON generated_reports(created_at DESC);
CREATE INDEX idx_metrics_name_time ON test_metrics(metric_name, timestamp DESC);
CREATE INDEX idx_metrics_execution ON test_metrics(execution_id);
CREATE INDEX idx_performance_result ON performance_metrics(test_result_id);
```

### 7. Human Collaboration

```sql
-- Review sessions
CREATE TABLE review_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID REFERENCES test_executions(id),
    test_result_id UUID REFERENCES test_results(id),
    status VARCHAR(50) NOT NULL, -- pending, in_progress, approved, rejected
    review_url TEXT,
    reviewer_id UUID REFERENCES users(id),
    comments TEXT,
    review_data JSONB,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Human observations
CREATE TABLE human_observations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID REFERENCES test_executions(id),
    test_result_id UUID REFERENCES test_results(id),
    observer_id UUID REFERENCES users(id) NOT NULL,
    observation_type VARCHAR(50), -- bug, suggestion, note, issue
    severity VARCHAR(20), -- critical, high, medium, low
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    screenshots TEXT[],
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Collaborative sessions
CREATE TABLE collaborative_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id UUID REFERENCES test_executions(id),
    session_type VARCHAR(50), -- debugging, review, training
    host_id UUID REFERENCES users(id),
    participant_ids UUID[],
    recording_url TEXT,
    notes TEXT,
    started_at TIMESTAMP,
    ended_at TIMESTAMP
);

-- Indexes
CREATE INDEX idx_review_sessions_execution ON review_sessions(execution_id);
CREATE INDEX idx_review_sessions_status ON review_sessions(status);
CREATE INDEX idx_observations_execution ON human_observations(execution_id);
CREATE INDEX idx_observations_type ON human_observations(observation_type);
CREATE INDEX idx_collaborative_execution ON collaborative_sessions(execution_id);
```

### 8. System Management

```sql
-- System health
CREATE TABLE system_health (
    id BIGSERIAL PRIMARY KEY,
    component VARCHAR(100) NOT NULL, -- backend, frontend, database, redis, browser
    status VARCHAR(50) NOT NULL, -- healthy, degraded, down
    response_time_ms INTEGER,
    error_rate DECIMAL(5,2),
    metrics JSONB,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Background jobs
CREATE TABLE background_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_type VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL, -- pending, running, completed, failed
    payload JSONB,
    result JSONB,
    error_message TEXT,
    attempts INTEGER DEFAULT 0,
    scheduled_at TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Configuration
CREATE TABLE system_config (
    key VARCHAR(255) PRIMARY KEY,
    value JSONB NOT NULL,
    description TEXT,
    updated_by UUID REFERENCES users(id),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX idx_health_component_time ON system_health(component, checked_at DESC);
CREATE INDEX idx_jobs_type_status ON background_jobs(job_type, status);
CREATE INDEX idx_jobs_scheduled ON background_jobs(scheduled_at) WHERE status = 'pending';
```

## Partitioning Strategy

For high-volume tables, implement partitioning:

```sql
-- Partition test_results by month
CREATE TABLE test_results_2025_09 PARTITION OF test_results
    FOR VALUES FROM ('2025-09-01') TO ('2025-10-01');

-- Partition test_metrics by day
CREATE TABLE test_metrics_2025_09_14 PARTITION OF test_metrics
    FOR VALUES FROM ('2025-09-14') TO ('2025-09-15');

-- Automated partition management
CREATE OR REPLACE FUNCTION create_monthly_partitions()
RETURNS void AS $$
DECLARE
    start_date date;
    end_date date;
    partition_name text;
BEGIN
    start_date := date_trunc('month', CURRENT_DATE + interval '1 month');
    end_date := start_date + interval '1 month';
    partition_name := 'test_results_' || to_char(start_date, 'YYYY_MM');
    
    EXECUTE format('CREATE TABLE IF NOT EXISTS %I PARTITION OF test_results FOR VALUES FROM (%L) TO (%L)',
                   partition_name, start_date, end_date);
END;
$$ LANGUAGE plpgsql;

-- Schedule monthly partition creation
SELECT cron.schedule('create-partitions', '0 0 25 * *', 'SELECT create_monthly_partitions()');
```

## Performance Optimizations

### Materialized Views

```sql
-- Test execution summary
CREATE MATERIALIZED VIEW mv_execution_summary AS
SELECT 
    e.id,
    e.test_plan_id,
    e.status,
    COUNT(DISTINCT r.id) as total_tests,
    COUNT(DISTINCT CASE WHEN r.status = 'passed' THEN r.id END) as passed_tests,
    COUNT(DISTINCT CASE WHEN r.status = 'failed' THEN r.id END) as failed_tests,
    AVG(r.duration_ms) as avg_duration_ms,
    e.created_at
FROM test_executions e
LEFT JOIN test_results r ON e.id = r.execution_id
GROUP BY e.id;

CREATE INDEX idx_mv_execution_summary_date ON mv_execution_summary(created_at DESC);

-- Refresh strategy
CREATE OR REPLACE FUNCTION refresh_execution_summary()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_execution_summary;
END;
$$ LANGUAGE plpgsql;
```

### Custom Indexes

```sql
-- Composite indexes for common queries
CREATE INDEX idx_results_execution_status ON test_results(execution_id, status);
CREATE INDEX idx_executions_plan_date ON test_executions(test_plan_id, created_at DESC);

-- Partial indexes for active records
CREATE INDEX idx_active_plans ON test_plans(id) WHERE deleted_at IS NULL;
CREATE INDEX idx_pending_jobs ON background_jobs(scheduled_at) WHERE status = 'pending';

-- GIN indexes for JSONB
CREATE INDEX idx_test_plans_config ON test_plans USING GIN(config);
CREATE INDEX idx_artifacts_metadata ON test_artifacts USING GIN(metadata);
```

## Database Functions

### Utility Functions

```sql
-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply to all tables with updated_at
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
-- Repeat for other tables...

-- Soft delete function
CREATE OR REPLACE FUNCTION soft_delete_test_plan(plan_id UUID)
RETURNS void AS $$
BEGIN
    UPDATE test_plans 
    SET deleted_at = CURRENT_TIMESTAMP 
    WHERE id = plan_id;
END;
$$ LANGUAGE plpgsql;

-- Calculate test metrics
CREATE OR REPLACE FUNCTION calculate_pass_rate(execution_id UUID)
RETURNS DECIMAL AS $$
DECLARE
    pass_rate DECIMAL;
BEGIN
    SELECT 
        CASE 
            WHEN COUNT(*) = 0 THEN 0
            ELSE COUNT(CASE WHEN status = 'passed' THEN 1 END)::DECIMAL / COUNT(*)
        END INTO pass_rate
    FROM test_results
    WHERE execution_id = execution_id;
    
    RETURN pass_rate;
END;
$$ LANGUAGE plpgsql;
```

## Migration Strategy

### Initial Setup

```sql
-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm"; -- For text search
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements"; -- For query analysis
CREATE EXTENSION IF NOT EXISTS "pg_cron"; -- For scheduled jobs

-- Create schemas
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS archive;
```

### Alembic Configuration

```python
# alembic.ini
[alembic]
script_location = migrations
sqlalchemy.url = postgresql://user:pass@localhost/wintestlab_v7

# migrations/env.py
from sqlalchemy import create_engine
from alembic import context
from app.models import Base

config = context.config
target_metadata = Base.metadata

def run_migrations_online():
    connectable = create_engine(
        config.get_main_option("sqlalchemy.url"),
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata
        )
        with context.begin_transaction():
            context.run_migrations()
```

## Backup Strategy

```sql
-- Backup script
#!/bin/bash
# backup.sh

DB_NAME="wintestlab_v7"
BACKUP_DIR="/backups/postgres"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Full backup
pg_dump -h localhost -U postgres -d $DB_NAME -Fc -f "$BACKUP_DIR/full_$TIMESTAMP.backup"

# Archive old test data
psql -h localhost -U postgres -d $DB_NAME -c "
    INSERT INTO archive.test_results 
    SELECT * FROM test_results 
    WHERE created_at < NOW() - INTERVAL '90 days';
    
    DELETE FROM test_results 
    WHERE created_at < NOW() - INTERVAL '90 days';
"

# Keep only last 7 days of backups
find $BACKUP_DIR -name "*.backup" -mtime +7 -delete
```

## Connection Pooling

```python
# database.py
from sqlalchemy import create_engine
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=40,
    pool_pre_ping=True,
    pool_recycle=3600
)
```

## Monitoring Queries

```sql
-- Slow query analysis
SELECT 
    query,
    calls,
    total_time,
    mean_time,
    max_time
FROM pg_stat_statements
WHERE mean_time > 100
ORDER BY mean_time DESC
LIMIT 20;

-- Table sizes
SELECT
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Active connections
SELECT
    pid,
    usename,
    application_name,
    client_addr,
    state,
    query_start,
    state_change,
    query
FROM pg_stat_activity
WHERE state != 'idle'
ORDER BY query_start;
```

---

**Document Version**: 1.0  
**Last Updated**: September 14, 2025  
**Database**: PostgreSQL 15  
**Status**: Ready for Implementation