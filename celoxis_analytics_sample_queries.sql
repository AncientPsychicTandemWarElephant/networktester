-- =====================================================
-- CELOXIS ANALYTICS - SAMPLE QUERIES COLLECTION
-- =====================================================
-- This file contains production-ready queries for common
-- analytics use cases with the Celoxis data warehouse

-- =====================================================
-- EXECUTIVE DASHBOARD QUERIES
-- =====================================================

-- 1. Portfolio Health Summary
WITH project_health AS (
    SELECT 
        p.project_key,
        p.project_name,
        p.project_status,
        ps.snapshot_date,
        ps.schedule_performance_index as spi,
        ps.cost_performance_index as cpi,
        ps.percent_complete,
        CASE 
            WHEN ps.schedule_performance_index < 0.8 OR ps.cost_performance_index < 0.8 THEN 'Red'
            WHEN ps.schedule_performance_index < 0.95 OR ps.cost_performance_index < 0.95 THEN 'Yellow'
            ELSE 'Green'
        END as health_status,
        p.planned_end_date,
        CURRENT_DATE - p.planned_end_date as days_overdue
    FROM dim_projects p
    JOIN fact_project_daily_snapshots ps ON p.project_key = ps.project_key
    WHERE p.is_current = TRUE
        AND ps.snapshot_date = (
            SELECT MAX(snapshot_date) 
            FROM fact_project_daily_snapshots 
            WHERE project_key = p.project_key
        )
        AND p.project_status = 'Active'
)
SELECT 
    health_status,
    COUNT(*) as project_count,
    ROUND(AVG(percent_complete), 1) as avg_completion,
    ROUND(AVG(spi), 2) as avg_spi,
    ROUND(AVG(cpi), 2) as avg_cpi,
    COUNT(CASE WHEN days_overdue > 0 THEN 1 END) as overdue_projects
FROM project_health
GROUP BY health_status
ORDER BY 
    CASE health_status 
        WHEN 'Red' THEN 1 
        WHEN 'Yellow' THEN 2 
        WHEN 'Green' THEN 3 
    END;

-- =====================================================
-- RESOURCE MANAGEMENT QUERIES
-- =====================================================

-- 2. Resource Allocation vs Capacity (Current Month)
WITH current_month_allocation AS (
    SELECT 
        r.resource_key,
        r.resource_name,
        r.department,
        r.team,
        r.capacity_hours_per_day * 22 as monthly_capacity, -- Assuming 22 working days
        COALESCE(SUM(ra.allocated_hours), 0) as allocated_hours,
        COALESCE(SUM(te.hours_logged), 0) as actual_hours
    FROM dim_resources r
    LEFT JOIN fact_resource_allocations ra 
        ON r.resource_key = ra.resource_key
        AND ra.allocation_date >= DATE_TRUNC('month', CURRENT_DATE)
        AND ra.allocation_date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month'
        AND ra.allocation_type = 'Planned'
    LEFT JOIN fact_time_entries te
        ON r.resource_key = te.resource_key
        AND te.entry_date >= DATE_TRUNC('month', CURRENT_DATE)
        AND te.entry_date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month'
    WHERE r.is_current = TRUE
        AND r.is_active = TRUE
    GROUP BY r.resource_key, r.resource_name, r.department, r.team, r.capacity_hours_per_day
)
SELECT 
    department,
    COUNT(DISTINCT resource_key) as resource_count,
    ROUND(SUM(monthly_capacity), 0) as total_capacity,
    ROUND(SUM(allocated_hours), 0) as total_allocated,
    ROUND(SUM(actual_hours), 0) as total_actual,
    ROUND(AVG(allocated_hours / NULLIF(monthly_capacity, 0) * 100), 1) as avg_allocation_pct,
    ROUND(AVG(actual_hours / NULLIF(monthly_capacity, 0) * 100), 1) as avg_utilization_pct,
    COUNT(CASE WHEN allocated_hours > monthly_capacity * 1.1 THEN 1 END) as overallocated_resources
FROM current_month_allocation
GROUP BY department
ORDER BY avg_utilization_pct DESC;

-- 3. Resource Utilization Trend (Last 12 Weeks)
WITH weekly_metrics AS (
    SELECT 
        DATE_TRUNC('week', te.entry_date) as week_start,
        r.department,
        COUNT(DISTINCT te.resource_key) as active_resources,
        SUM(te.hours_logged) as total_hours,
        SUM(te.billable_hours) as billable_hours,
        SUM(te.overtime_hours) as overtime_hours,
        COUNT(DISTINCT te.project_key) as projects_worked
    FROM fact_time_entries te
    JOIN dim_resources r ON te.resource_key = r.resource_key AND r.is_current = TRUE
    WHERE te.entry_date >= CURRENT_DATE - INTERVAL '12 weeks'
    GROUP BY DATE_TRUNC('week', te.entry_date), r.department
)
SELECT 
    TO_CHAR(week_start, 'YYYY-MM-DD') as week,
    department,
    active_resources,
    ROUND(total_hours, 0) as total_hours,
    ROUND(billable_hours / NULLIF(total_hours, 0) * 100, 1) as billability_pct,
    ROUND(overtime_hours, 0) as overtime_hours,
    ROUND(total_hours / NULLIF(active_resources * 40, 0) * 100, 1) as utilization_pct,
    projects_worked
FROM weekly_metrics
ORDER BY week_start DESC, department;

-- =====================================================
-- PROJECT PERFORMANCE QUERIES
-- =====================================================

-- 4. Project Burndown with Forecast
WITH project_burndown AS (
    SELECT 
        ps.snapshot_date,
        ps.remaining_hours,
        ps.percent_complete,
        p.planned_end_date,
        p.planned_hours
    FROM fact_project_daily_snapshots ps
    JOIN dim_projects p ON ps.project_key = p.project_key
    WHERE p.project_id = 'PROJ-001'  -- Replace with actual project ID
        AND p.is_current = TRUE
        AND ps.snapshot_date >= CURRENT_DATE - INTERVAL '30 days'
),
burndown_rate AS (
    SELECT 
        AVG(LAG(remaining_hours) OVER (ORDER BY snapshot_date) - remaining_hours) as daily_burn_rate
    FROM project_burndown
    WHERE snapshot_date >= CURRENT_DATE - INTERVAL '14 days'
)
SELECT 
    pb.snapshot_date,
    pb.remaining_hours,
    pb.percent_complete,
    br.daily_burn_rate,
    CASE 
        WHEN br.daily_burn_rate > 0 
        THEN pb.snapshot_date + (pb.remaining_hours / br.daily_burn_rate * INTERVAL '1 day')
        ELSE NULL 
    END as forecast_completion_date,
    pb.planned_end_date,
    pb.planned_hours
FROM project_burndown pb
CROSS JOIN burndown_rate br
ORDER BY pb.snapshot_date;

-- 5. Critical Path Analysis with Float Calculation
WITH RECURSIVE task_network AS (
    -- Start with project end milestones
    SELECT 
        t.task_key,
        t.task_id,
        t.task_name,
        t.planned_start_date,
        t.planned_end_date,
        t.planned_hours,
        0 as total_float,
        t.planned_end_date as late_finish,
        t.planned_start_date as late_start,
        ARRAY[t.task_key] as path
    FROM dim_tasks t
    WHERE t.is_current = TRUE
        AND t.project_id = 'PROJ-001'  -- Replace with actual project ID
        AND t.is_milestone = TRUE
        AND NOT EXISTS (
            SELECT 1 FROM fact_task_dependencies td 
            WHERE td.predecessor_task_key = t.task_key
        )
    
    UNION ALL
    
    -- Work backwards through dependencies
    SELECT 
        t.task_key,
        t.task_id,
        t.task_name,
        t.planned_start_date,
        t.planned_end_date,
        t.planned_hours,
        EXTRACT(DAY FROM (tn.late_start - dep.lag_days * INTERVAL '1 day' - t.planned_end_date))::INT as total_float,
        tn.late_start - dep.lag_days * INTERVAL '1 day' as late_finish,
        tn.late_start - dep.lag_days * INTERVAL '1 day' - (t.planned_end_date - t.planned_start_date) as late_start,
        t.task_key || tn.path as path
    FROM dim_tasks t
    JOIN fact_task_dependencies dep ON t.task_key = dep.predecessor_task_key
    JOIN task_network tn ON dep.successor_task_key = tn.task_key
    WHERE t.is_current = TRUE
        AND NOT t.task_key = ANY(tn.path)  -- Prevent cycles
)
SELECT DISTINCT ON (task_key)
    task_id,
    task_name,
    TO_CHAR(planned_start_date, 'YYYY-MM-DD') as start_date,
    TO_CHAR(planned_end_date, 'YYYY-MM-DD') as end_date,
    planned_hours,
    total_float,
    CASE WHEN total_float = 0 THEN TRUE ELSE FALSE END as is_critical,
    TO_CHAR(late_start, 'YYYY-MM-DD') as late_start,
    TO_CHAR(late_finish, 'YYYY-MM-DD') as late_finish
FROM task_network
ORDER BY task_key, total_float
LIMIT 50;

-- =====================================================
-- FINANCIAL ANALYTICS QUERIES
-- =====================================================

-- 6. Project Budget vs Actual with EVM Metrics
SELECT 
    p.project_name,
    p.project_code,
    p.planned_budget,
    ps.actual_cost,
    ps.earned_value,
    ps.planned_value,
    ps.cost_variance,
    ps.schedule_variance,
    ROUND(ps.cost_performance_index, 2) as cpi,
    ROUND(ps.schedule_performance_index, 2) as spi,
    ps.estimate_at_completion as eac,
    ps.estimate_at_completion - p.planned_budget as variance_at_completion,
    CASE 
        WHEN ps.cost_performance_index < 0.9 THEN 'Significantly Over'
        WHEN ps.cost_performance_index < 1.0 THEN 'Slightly Over'
        WHEN ps.cost_performance_index > 1.1 THEN 'Under Budget'
        ELSE 'On Budget'
    END as budget_status
FROM dim_projects p
JOIN fact_project_daily_snapshots ps ON p.project_key = ps.project_key
WHERE p.is_current = TRUE
    AND p.project_status = 'Active'
    AND ps.snapshot_date = (
        SELECT MAX(snapshot_date) 
        FROM fact_project_daily_snapshots 
        WHERE project_key = p.project_key
    )
ORDER BY ps.cost_variance;

-- 7. Monthly Revenue Recognition (Based on % Complete)
WITH monthly_progress AS (
    SELECT 
        p.project_key,
        p.project_name,
        p.planned_budget,
        DATE_TRUNC('month', ps.snapshot_date) as month,
        FIRST_VALUE(ps.percent_complete) OVER (
            PARTITION BY p.project_key, DATE_TRUNC('month', ps.snapshot_date) 
            ORDER BY ps.snapshot_date
        ) as month_start_pct,
        LAST_VALUE(ps.percent_complete) OVER (
            PARTITION BY p.project_key, DATE_TRUNC('month', ps.snapshot_date) 
            ORDER BY ps.snapshot_date
            RANGE BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
        ) as month_end_pct
    FROM dim_projects p
    JOIN fact_project_daily_snapshots ps ON p.project_key = ps.project_key
    WHERE p.is_current = TRUE
        AND ps.snapshot_date >= DATE_TRUNC('month', CURRENT_DATE) - INTERVAL '6 months'
)
SELECT 
    TO_CHAR(month, 'YYYY-MM') as month,
    COUNT(DISTINCT project_key) as active_projects,
    ROUND(SUM(planned_budget * (month_end_pct - month_start_pct) / 100), 0) as revenue_recognized,
    ROUND(AVG(month_end_pct - month_start_pct), 1) as avg_progress_pct
FROM monthly_progress
GROUP BY month
ORDER BY month DESC;

-- =====================================================
-- VELOCITY AND PRODUCTIVITY QUERIES
-- =====================================================

-- 8. Team Velocity Trend with Predictability
WITH sprint_metrics AS (
    SELECT 
        team_id,
        sprint_start_date,
        completed_story_points,
        velocity,
        rolling_avg_velocity,
        ABS(velocity - rolling_avg_velocity) / NULLIF(rolling_avg_velocity, 0) as variance_from_avg
    FROM calc_team_velocity
    WHERE sprint_start_date >= CURRENT_DATE - INTERVAL '6 months'
),
velocity_stats AS (
    SELECT 
        team_id,
        AVG(velocity) as avg_velocity,
        STDDEV(velocity) as stddev_velocity,
        MIN(velocity) as min_velocity,
        MAX(velocity) as max_velocity,
        COUNT(*) as sprint_count
    FROM sprint_metrics
    GROUP BY team_id
)
SELECT 
    sm.team_id,
    TO_CHAR(sm.sprint_start_date, 'YYYY-MM-DD') as sprint_start,
    sm.completed_story_points,
    sm.velocity,
    sm.rolling_avg_velocity,
    ROUND(sm.variance_from_avg * 100, 1) as variance_pct,
    vs.avg_velocity,
    ROUND(vs.stddev_velocity, 1) as velocity_stddev,
    CASE 
        WHEN sm.velocity >= vs.avg_velocity - vs.stddev_velocity 
         AND sm.velocity <= vs.avg_velocity + vs.stddev_velocity 
        THEN 'Predictable'
        ELSE 'Unpredictable'
    END as predictability
FROM sprint_metrics sm
JOIN velocity_stats vs ON sm.team_id = vs.team_id
ORDER BY sm.team_id, sm.sprint_start_date DESC;

-- 9. Individual Productivity Analysis
WITH individual_metrics AS (
    SELECT 
        r.resource_name,
        r.department,
        r.team,
        DATE_TRUNC('week', te.entry_date) as week,
        SUM(te.hours_logged) as total_hours,
        SUM(te.billable_hours) as billable_hours,
        COUNT(DISTINCT te.project_key) as projects_touched,
        COUNT(DISTINCT te.task_key) as tasks_worked
    FROM fact_time_entries te
    JOIN dim_resources r ON te.resource_key = r.resource_key
    WHERE te.entry_date >= CURRENT_DATE - INTERVAL '4 weeks'
        AND r.is_current = TRUE
    GROUP BY r.resource_name, r.department, r.team, DATE_TRUNC('week', te.entry_date)
),
productivity_score AS (
    SELECT 
        resource_name,
        department,
        team,
        AVG(total_hours) as avg_weekly_hours,
        AVG(billable_hours / NULLIF(total_hours, 0)) as avg_billability,
        AVG(projects_touched) as avg_projects,
        AVG(tasks_worked) as avg_tasks,
        -- Simple productivity score
        (AVG(billable_hours) / 40) * 0.5 +  -- Billable utilization (50% weight)
        (AVG(tasks_worked) / 10) * 0.3 +    -- Task throughput (30% weight)
        (AVG(total_hours) / 40) * 0.2       -- Total utilization (20% weight)
        as productivity_score
    FROM individual_metrics
    GROUP BY resource_name, department, team
)
SELECT 
    resource_name,
    department,
    team,
    ROUND(avg_weekly_hours, 1) as avg_hours_per_week,
    ROUND(avg_billability * 100, 1) as billability_pct,
    ROUND(avg_projects, 1) as avg_projects_per_week,
    ROUND(avg_tasks, 1) as avg_tasks_per_week,
    ROUND(productivity_score, 2) as productivity_score,
    RANK() OVER (PARTITION BY department ORDER BY productivity_score DESC) as dept_rank
FROM productivity_score
ORDER BY department, productivity_score DESC;

-- =====================================================
-- RISK AND ISSUE QUERIES
-- =====================================================

-- 10. At-Risk Projects Dashboard
WITH project_risks AS (
    SELECT 
        p.project_key,
        p.project_name,
        p.project_status,
        p.planned_end_date,
        ps.percent_complete,
        ps.schedule_performance_index as spi,
        ps.cost_performance_index as cpi,
        -- Calculate days until deadline
        p.planned_end_date - CURRENT_DATE as days_remaining,
        -- Calculate required daily progress
        (100 - ps.percent_complete) / NULLIF(p.planned_end_date - CURRENT_DATE, 0) as required_daily_progress,
        -- Recent progress rate (last 7 days)
        ps.percent_complete - LAG(ps.percent_complete, 7) OVER (PARTITION BY p.project_key ORDER BY ps.snapshot_date) as weekly_progress,
        -- Task completion rate
        (SELECT COUNT(*) FROM dim_tasks t 
         WHERE t.project_id = p.project_id 
           AND t.is_current = TRUE 
           AND t.actual_end_date >= CURRENT_DATE - 7) as tasks_completed_week,
        -- Overdue tasks
        (SELECT COUNT(*) FROM dim_tasks t 
         WHERE t.project_id = p.project_id 
           AND t.is_current = TRUE 
           AND t.planned_end_date < CURRENT_DATE 
           AND t.actual_end_date IS NULL) as overdue_tasks
    FROM dim_projects p
    JOIN fact_project_daily_snapshots ps ON p.project_key = ps.project_key
    WHERE p.is_current = TRUE
        AND p.project_status = 'Active'
        AND ps.snapshot_date = CURRENT_DATE - 1
)
SELECT 
    project_name,
    days_remaining,
    ROUND(percent_complete, 1) as percent_complete,
    ROUND(required_daily_progress, 2) as required_daily_progress_pct,
    ROUND(weekly_progress, 1) as last_week_progress_pct,
    tasks_completed_week,
    overdue_tasks,
    ROUND(spi, 2) as spi,
    ROUND(cpi, 2) as cpi,
    CASE 
        WHEN days_remaining < 0 THEN 'Overdue'
        WHEN spi < 0.8 OR cpi < 0.8 THEN 'High Risk'
        WHEN spi < 0.95 OR cpi < 0.95 OR overdue_tasks > 5 THEN 'Medium Risk'
        WHEN weekly_progress < required_daily_progress * 7 THEN 'Low Risk'
        ELSE 'On Track'
    END as risk_level
FROM project_risks
WHERE days_remaining < 30  -- Focus on projects ending soon
   OR spi < 0.95 
   OR cpi < 0.95
   OR overdue_tasks > 0
ORDER BY 
    CASE 
        WHEN days_remaining < 0 THEN 0
        ELSE days_remaining 
    END,
    spi;

-- =====================================================
-- DATA QUALITY MONITORING QUERIES
-- =====================================================

-- 11. Data Quality Dashboard
WITH data_quality_checks AS (
    -- Check for missing time entries
    SELECT 
        'Missing Time Entries' as check_type,
        COUNT(*) as issue_count,
        'Resources with no time entries in last 7 days' as description
    FROM dim_resources r
    WHERE r.is_current = TRUE
        AND r.is_active = TRUE
        AND NOT EXISTS (
            SELECT 1 FROM fact_time_entries te
            WHERE te.resource_key = r.resource_key
                AND te.entry_date >= CURRENT_DATE - 7
        )
    
    UNION ALL
    
    -- Check for orphaned tasks
    SELECT 
        'Orphaned Tasks',
        COUNT(*),
        'Tasks without valid project reference'
    FROM dim_tasks t
    WHERE t.is_current = TRUE
        AND NOT EXISTS (
            SELECT 1 FROM dim_projects p
            WHERE p.project_id = t.project_id
                AND p.is_current = TRUE
        )
    
    UNION ALL
    
    -- Check for invalid dependencies
    SELECT 
        'Invalid Dependencies',
        COUNT(*),
        'Task dependencies creating circular references'
    FROM fact_task_dependencies d1
    WHERE EXISTS (
        SELECT 1 FROM fact_task_dependencies d2
        WHERE d1.predecessor_task_key = d2.successor_task_key
            AND d1.successor_task_key = d2.predecessor_task_key
    )
    
    UNION ALL
    
    -- Check for sync delays
    SELECT 
        'Sync Delays',
        COUNT(*),
        'Entities not synced in last 24 hours'
    FROM (
        SELECT entity_type, MAX(sync_end_time) as last_sync
        FROM sync_history
        WHERE sync_status = 'Completed'
        GROUPองค์กรBY entity_type
        HAVING MAX(sync_end_time) < CURRENT_TIMESTAMP - INTERVAL '24 hours'
    ) s
)
SELECT 
    check_type,
    issue_count,
    description,
    CASE 
        WHEN issue_count = 0 THEN 'Pass'
        WHEN issue_count < 5 THEN 'Warning'
        ELSE 'Fail'
    END as status
FROM data_quality_checks
ORDER BY issue_count DESC;

-- 12. Sync Performance Monitoring
SELECT 
    entity_type,
    DATE_TRUNC('day', sync_start_time) as sync_date,
    COUNT(*) as sync_count,
    AVG(EXTRACT(EPOCH FROM (sync_end_time - sync_start_time))) as avg_duration_seconds,
    MAX(EXTRACT(EPOCH FROM (sync_end_time - sync_start_time))) as max_duration_seconds,
    SUM(records_processed) as total_records_processed,
    SUM(records_inserted) as total_inserted,
    SUM(records_updated) as total_updated,
    SUM(records_deleted) as total_deleted,
    COUNT(CASE WHEN sync_status = 'Failed' THEN 1 END) as failed_syncs,
    COUNT(CASE WHEN sync_status = 'Completed' THEN 1 END) as successful_syncs
FROM sync_history
WHERE sync_start_time >= CURRENT_TIMESTAMP - INTERVAL '7 days'
GROUP BY entity_type, DATE_TRUNC('day', sync_start_time)
ORDER BY sync_date DESC, entity_type;

-- =====================================================
-- FORECASTING QUERIES
-- =====================================================

-- 13. Resource Demand Forecast
WITH historical_demand AS (
    SELECT 
        DATE_TRUNC('week', allocation_date) as week,
        department,
        SUM(allocated_hours) as weekly_hours,
        COUNT(DISTINCT resource_key) as resources_needed
    FROM fact_resource_allocations ra
    JOIN dim_resources r ON ra.resource_key = r.resource_key
    WHERE allocation_date >= CURRENT_DATE - INTERVAL '12 weeks'
        AND allocation_date < CURRENT_DATE
        AND allocation_type = 'Actual'
        AND r.is_current = TRUE
    GROUP BY DATE_TRUNC('week', allocation_date), department
),
trend_analysis AS (
    SELECT 
        department,
        REGR_SLOPE(weekly_hours, EXTRACT(EPOCH FROM week)) as hour_trend,
        REGR_INTERCEPT(weekly_hours, EXTRACT(EPOCH FROM week)) as hour_intercept,
        REGR_R2(weekly_hours, EXTRACT(EPOCH FROM week)) as r_squared,
        AVG(weekly_hours) as avg_weekly_hours,
        STDDEV(weekly_hours) as stddev_hours
    FROM historical_demand
    GROUP BY department
)
SELECT 
    t.department,
    generate_series(
        DATE_TRUNC('week', CURRENT_DATE),
        DATE_TRUNC('week', CURRENT_DATE) + INTERVAL '4 weeks',
        INTERVAL '1 week'
    )::DATE as forecast_week,
    ROUND(
        t.hour_intercept + 
        t.hour_trend * EXTRACT(EPOCH FROM generate_series(
            DATE_TRUNC('week', CURRENT_DATE),
            DATE_TRUNC('week', CURRENT_DATE) + INTERVAL '4 weeks',
            INTERVAL '1 week'
        ))
    , 0) as forecast_hours,
    ROUND(t.avg_weekly_hours, 0) as historical_avg,
    ROUND(t.r_squared, 3) as model_fit,
    CASE 
        WHEN t.r_squared > 0.7 THEN 'High'
        WHEN t.r_squared > 0.4 THEN 'Medium'
        ELSE 'Low'
    END as confidence
FROM trend_analysis t
WHERE t.avg_weekly_hours > 0
ORDER BY t.department, forecast_week;