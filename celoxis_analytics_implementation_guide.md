# Celoxis Analytics Database Implementation Guide

## Overview

This schema is designed for optimal analytics and reporting performance with Celoxis project management data. It follows a dimensional modeling approach with slowly changing dimensions (SCD Type 2) and partitioned fact tables for scalability.

## Key Design Decisions

### 1. **Dimensional Model with SCD Type 2**
- **Why**: Projects and tasks change over time (status, dates, assignments)
- **Benefit**: Maintains full history for accurate point-in-time reporting
- **Implementation**: `valid_from`, `valid_to`, and `is_current` fields

### 2. **Partitioning Strategy**
- **Time Entries**: Monthly partitions for optimal query performance
- **Project Snapshots**: Monthly or quarterly partitions based on volume
- **Benefit**: Faster queries, easier maintenance, efficient data purging

### 3. **Hierarchical Data Handling**
- **Materialized Path**: Stores full hierarchy path for fast queries
- **Example**: Project path: "/ROOT/Program1/Project1/Subproject1"
- **Benefit**: Efficient roll-up calculations without recursive queries

### 4. **Pre-calculated Metrics**
- **Tables**: `calc_team_velocity`, `calc_resource_utilization`
- **Update Frequency**: Daily or after each sync
- **Benefit**: Instant dashboard performance for common metrics

### 5. **JSON Fields for Flexibility**
- **Usage**: Store custom fields from Celoxis
- **Query Example**: `custom_fields->>'budget_category'`
- **Benefit**: Adapt to schema changes without DDL modifications

## Implementation Steps

### Phase 1: Initial Setup (Week 1)
1. Create database and schema
2. Install required extensions
3. Create dimension tables
4. Populate date dimension (5 years)
5. Set up user roles and permissions

### Phase 2: Core Fact Tables (Week 2)
1. Create partitioned fact tables
2. Set up partition management procedures
3. Initial data load from Celoxis
4. Validate foreign key relationships
5. Create indexes

### Phase 3: ETL Pipeline (Weeks 3-4)
1. Implement incremental sync logic
2. SCD Type 2 change detection
3. Calculate derived metrics
4. Set up error handling and logging
5. Schedule automated syncs

### Phase 4: Analytics Layer (Week 5)
1. Create materialized views
2. Implement analytical functions
3. Build common query templates
4. Performance tuning
5. Documentation

## ETL Best Practices

### Incremental Updates
```sql
-- Example: Update projects with change detection
WITH source_data AS (
    SELECT * FROM staging.celoxis_projects
),
changes AS (
    SELECT 
        s.*,
        MD5(ROW(s.*)::TEXT) as new_hash
    FROM source_data s
    JOIN dim_projects p ON s.project_id = p.project_id AND p.is_current = TRUE
    WHERE MD5(ROW(s.*)::TEXT) != p.record_hash
)
-- Insert new versions for changed records
INSERT INTO dim_projects (project_id, project_name, ..., record_hash)
SELECT project_id, project_name, ..., new_hash
FROM changes;
```

### Daily Snapshot Generation
```sql
-- Generate project snapshots
INSERT INTO fact_project_daily_snapshots
SELECT 
    CURRENT_DATE as snapshot_date,
    d.date_key,
    p.project_key,
    p.percent_complete,
    p.actual_hours,
    p.planned_hours - p.actual_hours as remaining_hours,
    -- Calculate earned value metrics
    p.planned_budget * (p.percent_complete / 100) as earned_value,
    p.planned_budget * (EXTRACT(EPOCH FROM CURRENT_DATE - p.planned_start_date) / 
                        EXTRACT(EPOCH FROM p.planned_end_date - p.planned_start_date)) as planned_value,
    p.actual_cost,
    -- ... other metrics
FROM dim_projects p
CROSS JOIN dim_date d
WHERE p.is_current = TRUE
    AND p.project_status = 'Active'
    AND d.full_date = CURRENT_DATE;
```

## Query Optimization Tips

### 1. **Use Partition Pruning**
```sql
-- Good: Partition pruning enabled
SELECT * FROM fact_time_entries 
WHERE entry_date >= '2024-01-01' AND entry_date < '2024-02-01';

-- Bad: No partition pruning
SELECT * FROM fact_time_entries 
WHERE EXTRACT(YEAR FROM entry_date) = 2024;
```

### 2. **Leverage Covering Indexes**
```sql
-- This query uses covering index idx_time_entries_resource
SELECT resource_key, SUM(hours_logged) 
FROM fact_time_entries 
WHERE entry_date >= CURRENT_DATE - 30
GROUP BY resource_key;
```

### 3. **Use Materialized Views for Complex Calculations**
```sql
-- Refresh materialized views during off-peak hours
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_project_burndown;
```

## Maintenance Procedures

### 1. **Partition Management**
```sql
-- Schedule monthly to create future partitions
DO $$
DECLARE
    v_date DATE;
BEGIN
    FOR v_date IN 
        SELECT generate_series(
            DATE_TRUNC('month', CURRENT_DATE),
            DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '3 months',
            INTERVAL '1 month'
        )::DATE
    LOOP
        CALL create_time_entry_partition(v_date);
    END LOOP;
END $$;
```

### 2. **Statistics Updates**
```sql
-- Run after major data loads
ANALYZE fact_time_entries;
ANALYZE fact_project_daily_snapshots;
ANALYZE dim_projects;
ANALYZE dim_tasks;
```

### 3. **Archive Old Data**
```sql
-- Move old partitions to archive schema
ALTER TABLE fact_time_entries_2020_01 SET SCHEMA archive;
```

## Common Analytics Queries

### 1. **Project Health Dashboard**
```sql
SELECT 
    p.project_name,
    p.percent_complete,
    ps.schedule_performance_index,
    ps.cost_performance_index,
    CASE 
        WHEN ps.schedule_performance_index < 0.8 THEN 'At Risk'
        WHEN ps.schedule_performance_index < 0.95 THEN 'Warning'
        ELSE 'On Track'
    END as schedule_health,
    CASE 
        WHEN ps.cost_performance_index < 0.8 THEN 'Over Budget'
        WHEN ps.cost_performance_index < 0.95 THEN 'Warning'
        ELSE 'On Budget'
    END as cost_health
FROM dim_projects p
JOIN fact_project_daily_snapshots ps ON p.project_key = ps.project_key
WHERE p.is_current = TRUE
    AND ps.snapshot_date = CURRENT_DATE - 1
    AND p.project_status = 'Active'
ORDER BY ps.schedule_performance_index;
```

### 2. **Resource Utilization Trends**
```sql
WITH weekly_utilization AS (
    SELECT 
        r.resource_name,
        r.department,
        DATE_TRUNC('week', u.calculation_date) as week_start,
        AVG(u.utilization_percentage) as avg_utilization,
        AVG(u.billable_percentage) as avg_billable
    FROM calc_resource_utilization u
    JOIN dim_resources r ON u.resource_key = r.resource_key
    WHERE u.calculation_date >= CURRENT_DATE - INTERVAL '3 months'
        AND r.is_current = TRUE
    GROUP BY r.resource_name, r.department, DATE_TRUNC('week', u.calculation_date)
)
SELECT 
    resource_name,
    department,
    week_start,
    avg_utilization,
    avg_billable,
    avg_utilization - LAG(avg_utilization) OVER (PARTITION BY resource_name ORDER BY week_start) as utilization_change
FROM weekly_utilization
ORDER BY resource_name, week_start;
```

### 3. **Sprint Velocity Analysis**
```sql
SELECT 
    v.sprint_start_date,
    v.sprint_end_date,
    v.completed_story_points,
    v.velocity,
    v.rolling_avg_velocity,
    v.velocity - v.rolling_avg_velocity as velocity_variance,
    CASE 
        WHEN v.velocity > v.rolling_avg_velocity * 1.1 THEN 'Above Average'
        WHEN v.velocity < v.rolling_avg_velocity * 0.9 THEN 'Below Average'
        ELSE 'Normal'
    END as performance
FROM calc_team_velocity v
WHERE v.team_id = 'TEAM-001'
    AND v.sprint_start_date >= CURRENT_DATE - INTERVAL '6 months'
ORDER BY v.sprint_start_date DESC;
```

## Performance Benchmarks

Expected query performance with proper indexing:
- Time entry aggregations: <100ms for 1 month
- Project dashboard: <200ms for 50 projects
- Resource utilization: <150ms for 100 resources
- Burndown charts: <50ms (using materialized view)

## Monitoring Queries

### 1. **Table Sizes**
```sql
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
    n_live_tup as row_count
FROM pg_stat_user_tables
WHERE schemaname = 'celoxis_analytics'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### 2. **Sync Health**
```sql
SELECT 
    entity_type,
    COUNT(*) as sync_count,
    AVG(EXTRACT(EPOCH FROM (sync_end_time - sync_start_time))) as avg_duration_seconds,
    SUM(records_processed) as total_records,
    MAX(sync_end_time) as last_sync,
    COUNT(CASE WHEN sync_status = 'Failed' THEN 1 END) as failed_syncs
FROM sync_history
WHERE sync_start_time >= CURRENT_DATE - 7
GROUP BY entity_type;
```

## Security Considerations

1. **Row-Level Security** (if needed):
```sql
ALTER TABLE fact_time_entries ENABLE ROW LEVEL SECURITY;

CREATE POLICY time_entry_policy ON fact_time_entries
    FOR SELECT
    USING (resource_key IN (
        SELECT resource_key FROM dim_resources 
        WHERE resource_id = current_user 
           OR department IN (SELECT department FROM user_departments WHERE user_id = current_user)
    ));
```

2. **Audit Trail**:
- All changes tracked in `sync_history`
- Data lineage maintained for compliance
- Deleted records archived with metadata

## Next Steps

1. **Advanced Analytics**:
   - Predictive models for project completion
   - Resource demand forecasting
   - Risk scoring algorithms

2. **Integration Points**:
   - Real-time streaming with Kafka
   - BI tool connections (Tableau, Power BI)
   - API layer for custom applications

3. **Scalability**:
   - Consider TimescaleDB for time-series optimization
   - Implement read replicas for reporting
   - Archive strategy for data >2 years old