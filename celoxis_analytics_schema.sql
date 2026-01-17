-- Celoxis Analytics Database Schema
-- Designed for optimal analytics and reporting performance
-- Supports PostgreSQL 14+ for advanced features like partitioning and JSON

-- =====================================================
-- CORE SCHEMA SETUP
-- =====================================================

-- Create schema for better organization
CREATE SCHEMA IF NOT EXISTS celoxis_analytics;
SET search_path TO celoxis_analytics, public;

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "btree_gist";  -- For exclusion constraints

-- =====================================================
-- DIMENSION TABLES (Slowly Changing Dimensions)
-- =====================================================

-- Projects dimension with hierarchy support
CREATE TABLE dim_projects (
    project_key SERIAL PRIMARY KEY,
    project_id VARCHAR(50) NOT NULL,
    project_name VARCHAR(255) NOT NULL,
    project_code VARCHAR(100),
    parent_project_id VARCHAR(50),
    hierarchy_level INT NOT NULL DEFAULT 0,
    hierarchy_path TEXT, -- Materialized path for efficient hierarchy queries
    project_type VARCHAR(100),
    project_status VARCHAR(50),
    project_state VARCHAR(50),
    project_priority VARCHAR(50),
    planned_start_date DATE,
    planned_end_date DATE,
    actual_start_date DATE,
    actual_end_date DATE,
    planned_budget DECIMAL(15,2),
    actual_budget DECIMAL(15,2),
    planned_hours DECIMAL(10,2),
    actual_hours DECIMAL(10,2),
    percent_complete DECIMAL(5,2),
    health_indicator VARCHAR(20),
    custom_fields JSONB,
    -- SCD Type 2 fields
    valid_from TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    valid_to TIMESTAMP,
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    record_hash VARCHAR(64), -- For change detection
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uk_project_current UNIQUE (project_id, is_current) WHERE is_current = TRUE
);

-- Tasks dimension with WBS support
CREATE TABLE dim_tasks (
    task_key SERIAL PRIMARY KEY,
    task_id VARCHAR(50) NOT NULL,
    project_id VARCHAR(50) NOT NULL,
    task_name VARCHAR(500) NOT NULL,
    task_code VARCHAR(100),
    parent_task_id VARCHAR(50),
    wbs_code VARCHAR(100),
    wbs_level INT NOT NULL DEFAULT 0,
    wbs_path TEXT, -- Materialized path for WBS queries
    task_type VARCHAR(100),
    task_status VARCHAR(50),
    task_state VARCHAR(50),
    priority INT,
    is_milestone BOOLEAN DEFAULT FALSE,
    is_summary BOOLEAN DEFAULT FALSE,
    planned_start_date TIMESTAMP,
    planned_end_date TIMESTAMP,
    actual_start_date TIMESTAMP,
    actual_end_date TIMESTAMP,
    baseline_start_date TIMESTAMP,
    baseline_end_date TIMESTAMP,
    planned_hours DECIMAL(10,2),
    actual_hours DECIMAL(10,2),
    remaining_hours DECIMAL(10,2),
    percent_complete DECIMAL(5,2),
    planned_cost DECIMAL(15,2),
    actual_cost DECIMAL(15,2),
    custom_fields JSONB,
    -- SCD Type 2 fields
    valid_from TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    valid_to TIMESTAMP,
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    record_hash VARCHAR(64),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uk_task_current UNIQUE (task_id, is_current) WHERE is_current = TRUE
);

-- Resources/Users dimension
CREATE TABLE dim_resources (
    resource_key SERIAL PRIMARY KEY,
    resource_id VARCHAR(50) NOT NULL,
    resource_name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    resource_type VARCHAR(50), -- User, Equipment, Material
    department VARCHAR(100),
    team VARCHAR(100),
    role VARCHAR(100),
    skill_set TEXT[],
    standard_rate DECIMAL(10,2),
    overtime_rate DECIMAL(10,2),
    cost_rate DECIMAL(10,2),
    capacity_hours_per_day DECIMAL(4,2) DEFAULT 8,
    efficiency_factor DECIMAL(3,2) DEFAULT 1.0,
    is_active BOOLEAN DEFAULT TRUE,
    custom_fields JSONB,
    -- SCD Type 2 fields
    valid_from TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    valid_to TIMESTAMP,
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    record_hash VARCHAR(64),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uk_resource_current UNIQUE (resource_id, is_current) WHERE is_current = TRUE
);

-- Date dimension for time series analysis
CREATE TABLE dim_date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year INT NOT NULL,
    quarter INT NOT NULL,
    month INT NOT NULL,
    week INT NOT NULL,
    day_of_month INT NOT NULL,
    day_of_week INT NOT NULL,
    day_name VARCHAR(10) NOT NULL,
    month_name VARCHAR(10) NOT NULL,
    is_weekend BOOLEAN NOT NULL,
    is_holiday BOOLEAN DEFAULT FALSE,
    fiscal_year INT,
    fiscal_quarter INT,
    fiscal_month INT,
    fiscal_week INT
);

-- =====================================================
-- FACT TABLES
-- =====================================================

-- Time entries fact table (partitioned by month)
CREATE TABLE fact_time_entries (
    time_entry_id VARCHAR(50) NOT NULL,
    entry_date DATE NOT NULL,
    date_key INT NOT NULL,
    resource_key INT NOT NULL,
    project_key INT NOT NULL,
    task_key INT NOT NULL,
    hours_logged DECIMAL(10,2) NOT NULL,
    billable_hours DECIMAL(10,2),
    non_billable_hours DECIMAL(10,2),
    overtime_hours DECIMAL(10,2),
    work_type VARCHAR(50),
    billing_status VARCHAR(50),
    approval_status VARCHAR(50),
    approved_by VARCHAR(50),
    approved_date TIMESTAMP,
    cost_amount DECIMAL(15,2),
    bill_amount DECIMAL(15,2),
    description TEXT,
    location VARCHAR(100),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    sync_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_time_entries PRIMARY KEY (time_entry_id, entry_date)
) PARTITION BY RANGE (entry_date);

-- Create monthly partitions for time entries (example for 2024)
CREATE TABLE fact_time_entries_2024_01 PARTITION OF fact_time_entries
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
CREATE TABLE fact_time_entries_2024_02 PARTITION OF fact_time_entries
    FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');
-- Continue for all months...

-- Daily project snapshots for trend analysis
CREATE TABLE fact_project_daily_snapshots (
    snapshot_date DATE NOT NULL,
    date_key INT NOT NULL,
    project_key INT NOT NULL,
    percent_complete DECIMAL(5,2),
    actual_hours DECIMAL(10,2),
    remaining_hours DECIMAL(10,2),
    earned_value DECIMAL(15,2),
    planned_value DECIMAL(15,2),
    actual_cost DECIMAL(15,2),
    schedule_variance DECIMAL(15,2),
    cost_variance DECIMAL(15,2),
    schedule_performance_index DECIMAL(5,3),
    cost_performance_index DECIMAL(5,3),
    estimate_at_completion DECIMAL(15,2),
    resource_count INT,
    active_task_count INT,
    completed_task_count INT,
    overdue_task_count INT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_project_snapshots PRIMARY KEY (snapshot_date, project_key)
) PARTITION BY RANGE (snapshot_date);

-- Task dependencies fact table
CREATE TABLE fact_task_dependencies (
    dependency_id SERIAL PRIMARY KEY,
    predecessor_task_key INT NOT NULL,
    successor_task_key INT NOT NULL,
    dependency_type VARCHAR(20) NOT NULL, -- FS, FF, SF, SS
    lag_days INT DEFAULT 0,
    is_critical_path BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Resource allocation fact table
CREATE TABLE fact_resource_allocations (
    allocation_id SERIAL PRIMARY KEY,
    resource_key INT NOT NULL,
    project_key INT NOT NULL,
    task_key INT,
    allocation_date DATE NOT NULL,
    date_key INT NOT NULL,
    allocated_hours DECIMAL(10,2) NOT NULL,
    allocation_percentage DECIMAL(5,2),
    allocation_type VARCHAR(50), -- Planned, Actual, Forecast
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_allocations UNIQUE (resource_key, project_key, task_key, allocation_date, allocation_type)
);

-- =====================================================
-- BASELINE TABLES
-- =====================================================

-- Project baselines
CREATE TABLE fact_project_baselines (
    baseline_id SERIAL PRIMARY KEY,
    project_key INT NOT NULL,
    baseline_name VARCHAR(100) NOT NULL,
    baseline_date DATE NOT NULL,
    baseline_type VARCHAR(50), -- Original, Revised, Current
    planned_start_date DATE,
    planned_end_date DATE,
    planned_duration_days INT,
    planned_hours DECIMAL(10,2),
    planned_cost DECIMAL(15,2),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(50)
);

-- Task baselines
CREATE TABLE fact_task_baselines (
    baseline_id SERIAL PRIMARY KEY,
    task_key INT NOT NULL,
    project_baseline_id INT NOT NULL,
    baseline_start_date TIMESTAMP,
    baseline_end_date TIMESTAMP,
    baseline_duration_days INT,
    baseline_hours DECIMAL(10,2),
    baseline_cost DECIMAL(15,2),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- CALCULATED METRICS TABLES
-- =====================================================

-- Pre-calculated velocity metrics
CREATE TABLE calc_team_velocity (
    velocity_id SERIAL PRIMARY KEY,
    team_id VARCHAR(50),
    sprint_start_date DATE NOT NULL,
    sprint_end_date DATE NOT NULL,
    planned_story_points INT,
    completed_story_points INT,
    velocity DECIMAL(10,2),
    rolling_avg_velocity DECIMAL(10,2), -- 3-sprint average
    capacity_hours DECIMAL(10,2),
    utilization_rate DECIMAL(5,2),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Pre-calculated resource utilization
CREATE TABLE calc_resource_utilization (
    utilization_id SERIAL PRIMARY KEY,
    resource_key INT NOT NULL,
    calculation_date DATE NOT NULL,
    date_key INT NOT NULL,
    available_hours DECIMAL(10,2),
    allocated_hours DECIMAL(10,2),
    logged_hours DECIMAL(10,2),
    billable_hours DECIMAL(10,2),
    utilization_percentage DECIMAL(5,2),
    billable_percentage DECIMAL(5,2),
    overtime_hours DECIMAL(10,2),
    week_number INT,
    month_number INT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uk_resource_date UNIQUE (resource_key, calculation_date)
);

-- =====================================================
-- SYNC AND AUDIT TABLES
-- =====================================================

-- Sync history tracking
CREATE TABLE sync_history (
    sync_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sync_type VARCHAR(50) NOT NULL, -- Full, Incremental, Delta
    entity_type VARCHAR(50) NOT NULL, -- Project, Task, TimeEntry, etc.
    sync_start_time TIMESTAMP NOT NULL,
    sync_end_time TIMESTAMP,
    records_processed INT DEFAULT 0,
    records_inserted INT DEFAULT 0,
    records_updated INT DEFAULT 0,
    records_deleted INT DEFAULT 0,
    sync_status VARCHAR(20) NOT NULL, -- Running, Completed, Failed
    error_message TEXT,
    sync_metadata JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Data lineage tracking
CREATE TABLE data_lineage (
    lineage_id SERIAL PRIMARY KEY,
    source_system VARCHAR(50) NOT NULL,
    source_entity VARCHAR(50) NOT NULL,
    source_id VARCHAR(100) NOT NULL,
    target_table VARCHAR(100) NOT NULL,
    target_id VARCHAR(100) NOT NULL,
    transformation_type VARCHAR(50),
    sync_id UUID,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Deleted records archive
CREATE TABLE archived_records (
    archive_id SERIAL PRIMARY KEY,
    entity_type VARCHAR(50) NOT NULL,
    entity_id VARCHAR(100) NOT NULL,
    entity_data JSONB NOT NULL,
    deleted_date TIMESTAMP NOT NULL,
    deleted_by VARCHAR(50),
    reason VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =====================================================
-- INDEXES
-- =====================================================

-- Dimension table indexes
CREATE INDEX idx_dim_projects_project_id ON dim_projects(project_id) WHERE is_current = TRUE;
CREATE INDEX idx_dim_projects_parent ON dim_projects(parent_project_id) WHERE is_current = TRUE;
CREATE INDEX idx_dim_projects_hierarchy ON dim_projects USING GIST(hierarchy_path gist_trgm_ops) WHERE is_current = TRUE;
CREATE INDEX idx_dim_projects_dates ON dim_projects(planned_start_date, planned_end_date) WHERE is_current = TRUE;
CREATE INDEX idx_dim_projects_status ON dim_projects(project_status, project_state) WHERE is_current = TRUE;

CREATE INDEX idx_dim_tasks_task_id ON dim_tasks(task_id) WHERE is_current = TRUE;
CREATE INDEX idx_dim_tasks_project ON dim_tasks(project_id) WHERE is_current = TRUE;
CREATE INDEX idx_dim_tasks_parent ON dim_tasks(parent_task_id) WHERE is_current = TRUE;
CREATE INDEX idx_dim_tasks_wbs ON dim_tasks USING GIST(wbs_path gist_trgm_ops) WHERE is_current = TRUE;
CREATE INDEX idx_dim_tasks_dates ON dim_tasks(planned_start_date, planned_end_date) WHERE is_current = TRUE;
CREATE INDEX idx_dim_tasks_status ON dim_tasks(task_status, task_state) WHERE is_current = TRUE;

CREATE INDEX idx_dim_resources_resource_id ON dim_resources(resource_id) WHERE is_current = TRUE;
CREATE INDEX idx_dim_resources_type ON dim_resources(resource_type) WHERE is_current = TRUE;
CREATE INDEX idx_dim_resources_dept_team ON dim_resources(department, team) WHERE is_current = TRUE;

-- Fact table indexes
CREATE INDEX idx_time_entries_date ON fact_time_entries(entry_date, date_key);
CREATE INDEX idx_time_entries_resource ON fact_time_entries(resource_key, entry_date);
CREATE INDEX idx_time_entries_project ON fact_time_entries(project_key, entry_date);
CREATE INDEX idx_time_entries_task ON fact_time_entries(task_key, entry_date);
CREATE INDEX idx_time_entries_approval ON fact_time_entries(approval_status) WHERE approval_status != 'Approved';

CREATE INDEX idx_project_snapshots_project ON fact_project_daily_snapshots(project_key, snapshot_date);
CREATE INDEX idx_project_snapshots_date ON fact_project_daily_snapshots(date_key);

CREATE INDEX idx_task_deps_predecessor ON fact_task_dependencies(predecessor_task_key);
CREATE INDEX idx_task_deps_successor ON fact_task_dependencies(successor_task_key);
CREATE INDEX idx_task_deps_critical ON fact_task_dependencies(is_critical_path) WHERE is_critical_path = TRUE;

CREATE INDEX idx_allocations_resource_date ON fact_resource_allocations(resource_key, allocation_date);
CREATE INDEX idx_allocations_project_date ON fact_resource_allocations(project_key, allocation_date);
CREATE INDEX idx_allocations_type ON fact_resource_allocations(allocation_type);

-- Calculated metrics indexes
CREATE INDEX idx_velocity_team_date ON calc_team_velocity(team_id, sprint_start_date);
CREATE INDEX idx_utilization_resource_date ON calc_resource_utilization(resource_key, calculation_date);
CREATE INDEX idx_utilization_week ON calc_resource_utilization(week_number, resource_key);
CREATE INDEX idx_utilization_month ON calc_resource_utilization(month_number, resource_key);

-- =====================================================
-- FOREIGN KEY CONSTRAINTS
-- =====================================================

-- Time entries foreign keys
ALTER TABLE fact_time_entries
    ADD CONSTRAINT fk_time_entries_date FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    ADD CONSTRAINT fk_time_entries_resource FOREIGN KEY (resource_key) REFERENCES dim_resources(resource_key),
    ADD CONSTRAINT fk_time_entries_project FOREIGN KEY (project_key) REFERENCES dim_projects(project_key),
    ADD CONSTRAINT fk_time_entries_task FOREIGN KEY (task_key) REFERENCES dim_tasks(task_key);

-- Project snapshots foreign keys
ALTER TABLE fact_project_daily_snapshots
    ADD CONSTRAINT fk_snapshots_date FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    ADD CONSTRAINT fk_snapshots_project FOREIGN KEY (project_key) REFERENCES dim_projects(project_key);

-- Task dependencies foreign keys
ALTER TABLE fact_task_dependencies
    ADD CONSTRAINT fk_deps_predecessor FOREIGN KEY (predecessor_task_key) REFERENCES dim_tasks(task_key),
    ADD CONSTRAINT fk_deps_successor FOREIGN KEY (successor_task_key) REFERENCES dim_tasks(task_key);

-- Resource allocations foreign keys
ALTER TABLE fact_resource_allocations
    ADD CONSTRAINT fk_allocations_resource FOREIGN KEY (resource_key) REFERENCES dim_resources(resource_key),
    ADD CONSTRAINT fk_allocations_project FOREIGN KEY (project_key) REFERENCES dim_projects(project_key),
    ADD CONSTRAINT fk_allocations_task FOREIGN KEY (task_key) REFERENCES dim_tasks(task_key),
    ADD CONSTRAINT fk_allocations_date FOREIGN KEY (date_key) REFERENCES dim_date(date_key);

-- Baseline foreign keys
ALTER TABLE fact_project_baselines
    ADD CONSTRAINT fk_project_baselines_project FOREIGN KEY (project_key) REFERENCES dim_projects(project_key);

ALTER TABLE fact_task_baselines
    ADD CONSTRAINT fk_task_baselines_task FOREIGN KEY (task_key) REFERENCES dim_tasks(task_key),
    ADD CONSTRAINT fk_task_baselines_project_baseline FOREIGN KEY (project_baseline_id) REFERENCES fact_project_baselines(baseline_id);

-- =====================================================
-- VIEWS FOR COMMON QUERIES
-- =====================================================

-- Current project hierarchy view
CREATE VIEW v_current_project_hierarchy AS
SELECT 
    p1.project_id,
    p1.project_name,
    p1.project_code,
    p1.hierarchy_level,
    p1.hierarchy_path,
    p2.project_name as parent_project_name,
    p1.project_status,
    p1.planned_start_date,
    p1.planned_end_date,
    p1.percent_complete,
    p1.actual_hours,
    p1.planned_hours
FROM dim_projects p1
LEFT JOIN dim_projects p2 ON p1.parent_project_id = p2.project_id AND p2.is_current = TRUE
WHERE p1.is_current = TRUE;

-- Current task WBS view
CREATE VIEW v_current_task_wbs AS
SELECT 
    t1.task_id,
    t1.task_name,
    t1.wbs_code,
    t1.wbs_level,
    t1.wbs_path,
    t2.task_name as parent_task_name,
    p.project_name,
    t1.task_status,
    t1.planned_start_date,
    t1.planned_end_date,
    t1.percent_complete,
    t1.actual_hours,
    t1.planned_hours,
    t1.remaining_hours
FROM dim_tasks t1
LEFT JOIN dim_tasks t2 ON t1.parent_task_id = t2.task_id AND t2.is_current = TRUE
JOIN dim_projects p ON t1.project_id = p.project_id AND p.is_current = TRUE
WHERE t1.is_current = TRUE;

-- Resource utilization summary view
CREATE VIEW v_resource_utilization_summary AS
SELECT 
    r.resource_name,
    r.department,
    r.team,
    u.calculation_date,
    u.available_hours,
    u.allocated_hours,
    u.logged_hours,
    u.utilization_percentage,
    u.billable_percentage,
    u.overtime_hours,
    d.month_name,
    d.year
FROM calc_resource_utilization u
JOIN dim_resources r ON u.resource_key = r.resource_key AND r.is_current = TRUE
JOIN dim_date d ON u.date_key = d.date_key
ORDER BY u.calculation_date DESC;

-- =====================================================
-- FUNCTIONS FOR ANALYTICS
-- =====================================================

-- Function to calculate project velocity
CREATE OR REPLACE FUNCTION calculate_project_velocity(
    p_project_id VARCHAR,
    p_start_date DATE,
    p_end_date DATE
) RETURNS TABLE (
    period_start DATE,
    period_end DATE,
    planned_tasks INT,
    completed_tasks INT,
    velocity DECIMAL(10,2)
) AS $$
BEGIN
    RETURN QUERY
    WITH task_completions AS (
        SELECT 
            DATE_TRUNC('week', t.actual_end_date) as week_start,
            COUNT(*) as completed_count
        FROM dim_tasks t
        JOIN dim_projects p ON t.project_id = p.project_id
        WHERE p.project_id = p_project_id
            AND p.is_current = TRUE
            AND t.is_current = TRUE
            AND t.actual_end_date BETWEEN p_start_date AND p_end_date
            AND t.is_milestone = FALSE
        GROUP BY DATE_TRUNC('week', t.actual_end_date)
    )
    SELECT 
        week_start::DATE as period_start,
        (week_start + INTERVAL '6 days')::DATE as period_end,
        0 as planned_tasks, -- Would need planned completion data
        completed_count::INT as completed_tasks,
        completed_count::DECIMAL(10,2) as velocity
    FROM task_completions
    ORDER BY week_start;
END;
$$ LANGUAGE plpgsql;

-- Function to calculate resource capacity vs allocation
CREATE OR REPLACE FUNCTION get_resource_capacity_analysis(
    p_start_date DATE,
    p_end_date DATE,
    p_department VARCHAR DEFAULT NULL
) RETURNS TABLE (
    resource_name VARCHAR,
    department VARCHAR,
    total_capacity_hours DECIMAL(10,2),
    total_allocated_hours DECIMAL(10,2),
    total_logged_hours DECIMAL(10,2),
    allocation_percentage DECIMAL(5,2),
    utilization_percentage DECIMAL(5,2)
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        r.resource_name,
        r.department,
        SUM(u.available_hours) as total_capacity_hours,
        SUM(u.allocated_hours) as total_allocated_hours,
        SUM(u.logged_hours) as total_logged_hours,
        CASE 
            WHEN SUM(u.available_hours) > 0 
            THEN (SUM(u.allocated_hours) / SUM(u.available_hours) * 100)::DECIMAL(5,2)
            ELSE 0::DECIMAL(5,2)
        END as allocation_percentage,
        CASE 
            WHEN SUM(u.available_hours) > 0 
            THEN (SUM(u.logged_hours) / SUM(u.available_hours) * 100)::DECIMAL(5,2)
            ELSE 0::DECIMAL(5,2)
        END as utilization_percentage
    FROM calc_resource_utilization u
    JOIN dim_resources r ON u.resource_key = r.resource_key AND r.is_current = TRUE
    WHERE u.calculation_date BETWEEN p_start_date AND p_end_date
        AND (p_department IS NULL OR r.department = p_department)
    GROUP BY r.resource_name, r.department
    ORDER BY utilization_percentage DESC;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- MATERIALIZED VIEWS FOR PERFORMANCE
-- =====================================================

-- Materialized view for project burndown data
CREATE MATERIALIZED VIEW mv_project_burndown AS
SELECT 
    ps.project_key,
    p.project_id,
    p.project_name,
    ps.snapshot_date,
    ps.planned_value,
    ps.earned_value,
    ps.actual_cost,
    ps.remaining_hours,
    ps.percent_complete,
    SUM(ps.remaining_hours) OVER (
        PARTITION BY ps.project_key 
        ORDER BY ps.snapshot_date 
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) as cumulative_remaining_hours
FROM fact_project_daily_snapshots ps
JOIN dim_projects p ON ps.project_key = p.project_key AND p.is_current = TRUE
ORDER BY ps.project_key, ps.snapshot_date;

CREATE INDEX idx_mv_burndown_project_date ON mv_project_burndown(project_id, snapshot_date);

-- =====================================================
-- EXAMPLE QUERIES
-- =====================================================

-- 1. Project burndown chart data
/*
SELECT 
    project_name,
    snapshot_date,
    planned_value,
    earned_value,
    actual_cost,
    remaining_hours,
    percent_complete
FROM mv_project_burndown
WHERE project_id = 'PROJ-001'
    AND snapshot_date >= CURRENT_DATE - INTERVAL '30 days'
ORDER BY snapshot_date;
*/

-- 2. Resource utilization heatmap
/*
SELECT 
    r.resource_name,
    d.week,
    d.year,
    AVG(u.utilization_percentage) as avg_utilization,
    SUM(u.logged_hours) as total_hours,
    SUM(u.overtime_hours) as overtime_hours
FROM calc_resource_utilization u
JOIN dim_resources r ON u.resource_key = r.resource_key AND r.is_current = TRUE
JOIN dim_date d ON u.date_key = d.date_key
WHERE u.calculation_date >= CURRENT_DATE - INTERVAL '3 months'
GROUP BY r.resource_name, d.week, d.year
ORDER BY d.year DESC, d.week DESC, avg_utilization DESC;
*/

-- 3. Task variance analysis
/*
SELECT 
    t.task_name,
    t.planned_hours,
    t.actual_hours,
    t.actual_hours - t.planned_hours as hour_variance,
    CASE 
        WHEN t.planned_hours > 0 
        THEN ((t.actual_hours - t.planned_hours) / t.planned_hours * 100)::DECIMAL(5,2)
        ELSE 0 
    END as variance_percentage,
    t.planned_end_date,
    t.actual_end_date,
    t.actual_end_date - t.planned_end_date as schedule_variance_days
FROM dim_tasks t
JOIN dim_projects p ON t.project_id = p.project_id AND p.is_current = TRUE
WHERE t.is_current = TRUE
    AND t.actual_end_date IS NOT NULL
    AND p.project_id = 'PROJ-001'
ORDER BY ABS(t.actual_hours - t.planned_hours) DESC;
*/

-- 4. Time series forecast
/*
WITH historical_velocity AS (
    SELECT 
        DATE_TRUNC('week', entry_date) as week,
        SUM(hours_logged) as total_hours,
        COUNT(DISTINCT resource_key) as resource_count,
        SUM(hours_logged) / COUNT(DISTINCT resource_key) as hours_per_resource
    FROM fact_time_entries
    WHERE entry_date >= CURRENT_DATE - INTERVAL '3 months'
    GROUP BY DATE_TRUNC('week', entry_date)
),
trend_analysis AS (
    SELECT 
        week,
        total_hours,
        hours_per_resource,
        AVG(total_hours) OVER (ORDER BY week ROWS BETWEEN 3 PRECEDING AND CURRENT ROW) as moving_avg,
        REGR_SLOPE(total_hours, EXTRACT(EPOCH FROM week)) OVER (ORDER BY week ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) as trend_slope
    FROM historical_velocity
)
SELECT 
    week,
    total_hours,
    moving_avg,
    -- Simple linear forecast
    total_hours + (trend_slope * 7 * 86400) as next_week_forecast
FROM trend_analysis
ORDER BY week DESC
LIMIT 12;
*/

-- 5. Critical path analysis
/*
WITH RECURSIVE critical_path AS (
    -- Start with tasks that have no successors
    SELECT 
        t.task_key,
        t.task_id,
        t.task_name,
        t.planned_duration_days,
        t.planned_duration_days as total_duration,
        ARRAY[t.task_id] as path
    FROM dim_tasks t
    WHERE t.is_current = TRUE
        AND NOT EXISTS (
            SELECT 1 FROM fact_task_dependencies d 
            WHERE d.predecessor_task_key = t.task_key
        )
    
    UNION ALL
    
    -- Recursively add predecessors
    SELECT 
        t.task_key,
        t.task_id,
        t.task_name,
        t.planned_duration_days,
        cp.total_duration + t.planned_duration_days + COALESCE(d.lag_days, 0),
        t.task_id || cp.path
    FROM dim_tasks t
    JOIN fact_task_dependencies d ON t.task_key = d.predecessor_task_key
    JOIN critical_path cp ON d.successor_task_key = cp.task_key
    WHERE t.is_current = TRUE
)
SELECT 
    task_id,
    task_name,
    planned_duration_days,
    total_duration,
    path
FROM critical_path
WHERE total_duration = (SELECT MAX(total_duration) FROM critical_path)
ORDER BY array_length(path, 1) DESC;
*/

-- =====================================================
-- MAINTENANCE PROCEDURES
-- =====================================================

-- Procedure to create new time entry partitions
CREATE OR REPLACE PROCEDURE create_time_entry_partition(
    p_start_date DATE
) AS $$
DECLARE
    v_partition_name TEXT;
    v_end_date DATE;
BEGIN
    v_partition_name := 'fact_time_entries_' || TO_CHAR(p_start_date, 'YYYY_MM');
    v_end_date := p_start_date + INTERVAL '1 month';
    
    EXECUTE format(
        'CREATE TABLE IF NOT EXISTS %I PARTITION OF fact_time_entries
         FOR VALUES FROM (%L) TO (%L)',
        v_partition_name, p_start_date, v_end_date
    );
    
    -- Create indexes on the new partition
    EXECUTE format(
        'CREATE INDEX IF NOT EXISTS idx_%I_date ON %I(entry_date, date_key)',
        v_partition_name, v_partition_name
    );
    EXECUTE format(
        'CREATE INDEX IF NOT EXISTS idx_%I_resource ON %I(resource_key, entry_date)',
        v_partition_name, v_partition_name
    );
    EXECUTE format(
        'CREATE INDEX IF NOT EXISTS idx_%I_project ON %I(project_key, entry_date)',
        v_partition_name, v_partition_name
    );
END;
$$ LANGUAGE plpgsql;

-- Procedure to maintain SCD Type 2 dimensions
CREATE OR REPLACE PROCEDURE update_dimension_scd2(
    p_table_name TEXT,
    p_entity_id VARCHAR,
    p_new_hash VARCHAR
) AS $$
BEGIN
    -- Close out the current record
    EXECUTE format(
        'UPDATE %I SET valid_to = CURRENT_TIMESTAMP, is_current = FALSE
         WHERE %I = %L AND is_current = TRUE AND record_hash != %L',
        p_table_name, 
        CASE p_table_name 
            WHEN 'dim_projects' THEN 'project_id'
            WHEN 'dim_tasks' THEN 'task_id'
            WHEN 'dim_resources' THEN 'resource_id'
        END,
        p_entity_id, p_new_hash
    );
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- GRANTS (adjust based on your user roles)
-- =====================================================

-- Create roles
CREATE ROLE celoxis_etl_role;
CREATE ROLE celoxis_analyst_role;
CREATE ROLE celoxis_viewer_role;

-- ETL role permissions
GRANT ALL ON SCHEMA celoxis_analytics TO celoxis_etl_role;
GRANT ALL ON ALL TABLES IN SCHEMA celoxis_analytics TO celoxis_etl_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA celoxis_analytics TO celoxis_etl_role;

-- Analyst role permissions
GRANT USAGE ON SCHEMA celoxis_analytics TO celoxis_analyst_role;
GRANT SELECT ON ALL TABLES IN SCHEMA celoxis_analytics TO celoxis_analyst_role;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA celoxis_analytics TO celoxis_analyst_role;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA celoxis_analytics TO celoxis_analyst_role;

-- Viewer role permissions
GRANT USAGE ON SCHEMA celoxis_analytics TO celoxis_viewer_role;
GRANT SELECT ON ALL TABLES IN SCHEMA celoxis_analytics TO celoxis_viewer_role;