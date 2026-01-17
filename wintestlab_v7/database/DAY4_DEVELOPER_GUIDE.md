# Day 4 Developer Guide - Reporting & Analytics

## Quick Reference for WinTestLab v7 Database Day 4 Features

---

## 🚀 Quick Start

### Apply Migration
```bash
# Apply Day 4 migration
python3 database/scripts/apply_day4_migration.py

# Run comprehensive tests  
python3 database/scripts/test_day4_reporting.py
```

### Verify Installation
```sql
-- Check schema version
SELECT value FROM system_config WHERE key = 'schema_version';
-- Should return: "1.3.0"

-- Verify new tables
SELECT name FROM sqlite_master WHERE type='table' 
AND name IN ('reports', 'report_metrics');

-- Verify new views
SELECT name FROM sqlite_master WHERE type='view'
AND name IN ('execution_summaries', 'test_coverage', 'performance_trends');
```

---

## 📊 Core Tables

### Reports Table
```sql
-- Create a custom report
INSERT INTO reports (
    name, description, report_category, report_type,
    template_config, query_definition, created_by
) VALUES (
    'My Custom Report',
    'Custom execution analysis',
    'execution',
    'adhoc', 
    '{"sections": ["summary", "charts"], "format": "html"}',
    'SELECT * FROM execution_summaries WHERE started_at >= ?',
    1
);
```

### ReportMetrics Table
```sql  
-- Log report execution
INSERT INTO report_metrics (
    report_id, execution_instance_id, execution_status,
    started_at, completed_at, execution_time_ms, records_processed
) VALUES (
    1, 'exec_20250914_120000', 'completed',
    datetime('now', '-30 seconds'), datetime('now'), 
    15000, 250
);
```

---

## 👁️ Analytics Views

### ExecutionSummaries View
```sql
-- Get execution overview
SELECT 
    execution_id,
    test_plan_name,
    total_test_cases,
    pass_rate_percent,
    total_duration_seconds,
    total_defects
FROM execution_summaries
WHERE started_at >= date('now', '-7 days')
ORDER BY started_at DESC;

-- Test plan health dashboard
SELECT 
    test_plan_name,
    COUNT(*) as executions,
    AVG(pass_rate_percent) as avg_pass_rate,
    SUM(total_defects) as total_defects,
    CASE 
        WHEN AVG(pass_rate_percent) >= 95 THEN 'Excellent'
        WHEN AVG(pass_rate_percent) >= 85 THEN 'Good' 
        WHEN AVG(pass_rate_percent) >= 70 THEN 'Fair'
        ELSE 'Needs Attention'
    END as health_status
FROM execution_summaries
WHERE started_at >= date('now', '-30 days')
GROUP BY test_plan_name
ORDER BY avg_pass_rate DESC;
```

### TestCoverage View
```sql
-- Coverage analysis by module
SELECT 
    test_plan_name,
    module_name,
    total_test_cases,
    executed_test_cases,
    execution_coverage_percent,
    automation_coverage_percent,
    never_executed_tests
FROM test_coverage
ORDER BY execution_coverage_percent DESC;

-- Find coverage gaps
SELECT 
    test_plan_name,
    module_name,
    never_executed_tests,
    ROUND(hours_since_last_execution / 24, 1) as days_stale
FROM test_coverage
WHERE never_executed_tests > 0 
   OR hours_since_last_execution > 168
ORDER BY never_executed_tests DESC;
```

### PerformanceTrends View
```sql
-- Performance regression detection
SELECT 
    test_case_name,
    trend_date,
    avg_execution_time_ms,
    performance_score,
    primary_bottleneck,
    performance_status
FROM performance_trends
WHERE trend_date >= date('now', '-14 days')
  AND performance_status != 'Stable'
ORDER BY trend_date DESC, avg_execution_time_ms DESC;

-- Daily performance summary
SELECT 
    DATE(trend_date) as date,
    COUNT(*) as tests,
    AVG(performance_score) as avg_score,
    COUNT(CASE WHEN primary_bottleneck != 'No Issues' THEN 1 END) as issues
FROM performance_trends
WHERE trend_date >= date('now', '-7 days')
GROUP BY DATE(trend_date)
ORDER BY date DESC;
```

---

## 🔍 Common Query Patterns

### Executive Dashboard Queries

#### Test Health Overview
```sql
WITH monthly_stats AS (
    SELECT 
        test_plan_name,
        COUNT(*) as executions,
        AVG(pass_rate_percent) as avg_pass_rate,
        AVG(total_duration_seconds) as avg_duration,
        SUM(total_defects) as defects
    FROM execution_summaries 
    WHERE started_at >= date('now', '-30 days')
    GROUP BY test_plan_name
)
SELECT 
    test_plan_name,
    executions,
    ROUND(avg_pass_rate, 1) as pass_rate,
    ROUND(avg_duration / 60, 1) as avg_minutes,
    defects,
    CASE 
        WHEN avg_pass_rate >= 95 AND defects <= 2 THEN '🟢 Excellent'
        WHEN avg_pass_rate >= 85 AND defects <= 5 THEN '🟡 Good'
        WHEN avg_pass_rate >= 70 THEN '🟠 Fair'
        ELSE '🔴 Attention Needed'
    END as status
FROM monthly_stats
ORDER BY avg_pass_rate DESC;
```

#### Performance Alert System
```sql
WITH performance_alerts AS (
    SELECT 
        test_case_name,
        trend_date,
        avg_execution_time_ms,
        LAG(avg_execution_time_ms) OVER (
            PARTITION BY test_case_name 
            ORDER BY trend_date
        ) as prev_time,
        performance_status
    FROM performance_trends
    WHERE trend_date >= date('now', '-7 days')
)
SELECT 
    test_case_name,
    trend_date,
    avg_execution_time_ms as current_ms,
    prev_time as previous_ms,
    ROUND(((avg_execution_time_ms - prev_time) * 100.0 / prev_time), 1) as change_percent,
    CASE 
        WHEN avg_execution_time_ms > prev_time * 1.5 THEN '🚨 CRITICAL: Major Regression'
        WHEN avg_execution_time_ms > prev_time * 1.2 THEN '⚠️ WARNING: Performance Drop'
        WHEN avg_execution_time_ms < prev_time * 0.8 THEN '✅ IMPROVEMENT: Performance Gain'
        ELSE '➡️ STABLE'
    END as alert_level
FROM performance_alerts
WHERE prev_time IS NOT NULL
  AND abs(avg_execution_time_ms - prev_time) > prev_time * 0.1
ORDER BY 
    CASE 
        WHEN avg_execution_time_ms > prev_time * 1.5 THEN 1
        WHEN avg_execution_time_ms > prev_time * 1.2 THEN 2
        ELSE 3
    END,
    change_percent DESC;
```

### Quality Metrics Analysis

#### Defect Correlation Analysis
```sql
SELECT 
    d.severity,
    COUNT(DISTINCT d.id) as defect_count,
    COUNT(DISTINCT tc.test_plan_id) as affected_plans,
    COUNT(DISTINCT d.test_case_id) as affected_tests,
    AVG(tr.duration_ms) as avg_failing_duration,
    ROUND(AVG(CASE WHEN tr.attempts > 1 THEN tr.attempts ELSE NULL END), 1) as avg_retry_attempts,
    GROUP_CONCAT(DISTINCT SUBSTR(tc.tags, 1, 20)) as common_patterns
FROM defects d
JOIN test_results tr ON d.test_result_id = tr.id
JOIN test_cases tc ON d.test_case_id = tc.id
WHERE d.created_at >= date('now', '-30 days')
GROUP BY d.severity
ORDER BY 
    CASE d.severity 
        WHEN 'critical' THEN 1 
        WHEN 'high' THEN 2 
        WHEN 'medium' THEN 3 
        ELSE 4 
    END;
```

#### Test Maintenance Priority
```sql
SELECT 
    tc.test_plan_name,
    tc.module_name,
    tc.total_test_cases,
    tc.never_executed_tests,
    tc.manual_not_executed,
    ROUND(tc.hours_since_last_execution / 24, 1) as days_stale,
    tc.recently_updated_tests,
    CASE 
        WHEN tc.never_executed_tests > 5 THEN '🔴 High Priority'
        WHEN tc.never_executed_tests > 0 OR tc.hours_since_last_execution > 168 THEN '🟡 Medium Priority'
        WHEN tc.test_maintenance_rate_percent < 10 THEN '🟠 Low Priority'
        ELSE '🟢 Up to Date'
    END as maintenance_priority,
    CASE 
        WHEN tc.never_executed_tests > 0 THEN 'Add to test runs'
        WHEN tc.hours_since_last_execution > 336 THEN 'Review relevance' -- 2 weeks
        WHEN tc.manual_not_executed > tc.never_executed_tests THEN 'Automate tests'
        ELSE 'Monitor'
    END as recommended_action
FROM test_coverage tc
WHERE tc.total_test_cases > 0
ORDER BY 
    CASE 
        WHEN tc.never_executed_tests > 5 THEN 1
        WHEN tc.never_executed_tests > 0 THEN 2
        WHEN tc.hours_since_last_execution > 168 THEN 3
        ELSE 4
    END,
    tc.never_executed_tests DESC;
```

---

## 📈 Report Templates

### Standard Report Queries

#### Daily Execution Report
```sql
-- Use with report template
SELECT 
    es.test_plan_name,
    COUNT(es.execution_id) as total_runs,
    ROUND(AVG(es.pass_rate_percent), 1) as avg_pass_rate,
    SUM(es.total_test_cases) as total_tests,
    SUM(es.failed_tests) as total_failures,
    ROUND(AVG(es.total_duration_seconds) / 60, 1) as avg_duration_minutes,
    COUNT(DISTINCT CASE WHEN es.total_defects > 0 THEN es.execution_id END) as runs_with_defects
FROM execution_summaries es
WHERE DATE(es.started_at) = DATE('now', '-1 day')  -- Yesterday's data
GROUP BY es.test_plan_name
ORDER BY avg_pass_rate ASC;  -- Show problematic plans first
```

#### Weekly Performance Summary
```sql
-- Weekly performance trends
WITH weekly_performance AS (
    SELECT 
        test_case_name,
        DATE(trend_date, 'weekday 0', '-6 days') as week_start,
        AVG(avg_execution_time_ms) as avg_time,
        AVG(performance_score) as avg_score,
        COUNT(*) as data_points,
        performance_status
    FROM performance_trends
    WHERE trend_date >= date('now', '-14 days')  -- Last 2 weeks
    GROUP BY test_case_name, week_start
)
SELECT 
    wp.test_case_name,
    wp.week_start,
    ROUND(wp.avg_time, 0) as avg_execution_ms,
    ROUND(wp.avg_score, 0) as performance_score,
    wp.data_points,
    wp.performance_status,
    ROUND((wp.avg_time - LAG(wp.avg_time) OVER (
        PARTITION BY wp.test_case_name ORDER BY wp.week_start
    )) * 100.0 / LAG(wp.avg_time) OVER (
        PARTITION BY wp.test_case_name ORDER BY wp.week_start
    ), 1) as week_over_week_change
FROM weekly_performance wp
ORDER BY wp.week_start DESC, wp.avg_time DESC;
```

### Custom Report Building

#### Parameterized Report Example
```sql
-- Template with parameters for flexible reporting
-- Parameters: @start_date, @end_date, @test_plan_filter, @min_executions

WITH filtered_data AS (
    SELECT *
    FROM execution_summaries 
    WHERE started_at >= COALESCE(@start_date, date('now', '-30 days'))
      AND started_at <= COALESCE(@end_date, date('now'))
      AND (@test_plan_filter IS NULL OR test_plan_name LIKE '%' || @test_plan_filter || '%')
),
summary_stats AS (
    SELECT 
        test_plan_name,
        COUNT(*) as execution_count,
        AVG(pass_rate_percent) as avg_pass_rate,
        MIN(pass_rate_percent) as min_pass_rate,
        MAX(pass_rate_percent) as max_pass_rate,
        AVG(total_duration_seconds) as avg_duration,
        SUM(total_defects) as total_defects
    FROM filtered_data
    GROUP BY test_plan_name
    HAVING execution_count >= COALESCE(@min_executions, 1)
)
SELECT 
    ss.*,
    CASE 
        WHEN ss.avg_pass_rate >= 95 THEN 'Excellent'
        WHEN ss.avg_pass_rate >= 85 THEN 'Good'
        WHEN ss.avg_pass_rate >= 70 THEN 'Fair'
        ELSE 'Needs Attention'
    END as quality_rating,
    ROUND((ss.max_pass_rate - ss.min_pass_rate), 1) as pass_rate_stability
FROM summary_stats ss
ORDER BY ss.avg_pass_rate DESC;
```

---

## 🔧 Performance Tips

### Indexing Best Practices
```sql
-- Key indexes for fast queries
CREATE INDEX idx_execution_summaries_plan_date 
ON execution_summaries(test_plan_name, started_at DESC);

-- For coverage analysis
CREATE INDEX idx_test_coverage_gaps 
ON test_coverage(never_executed_tests, hours_since_last_execution)
WHERE never_executed_tests > 0;

-- For performance trends  
CREATE INDEX idx_performance_trends_regression
ON performance_trends(performance_status, trend_date DESC)
WHERE performance_status != 'Stable';
```

### Query Optimization
```sql
-- Use EXPLAIN QUERY PLAN to verify index usage
EXPLAIN QUERY PLAN 
SELECT * FROM execution_summaries 
WHERE test_plan_name = 'My Plan' 
  AND started_at >= date('now', '-7 days');

-- Should show: USING INDEX idx_execution_summaries_plan_date
```

### Memory Management
```sql
-- For large datasets, use LIMIT and pagination
SELECT * FROM performance_trends 
WHERE trend_date >= date('now', '-30 days')
ORDER BY trend_date DESC, avg_execution_time_ms DESC
LIMIT 1000 OFFSET 0;

-- Use aggregation to reduce data transfer
SELECT 
    DATE(trend_date) as date,
    COUNT(*) as trend_count,
    AVG(avg_execution_time_ms) as daily_avg
FROM performance_trends 
GROUP BY DATE(trend_date)
ORDER BY date DESC;
```

---

## 🚨 Troubleshooting

### Common Issues

#### Migration Problems
```bash
# Check migration status
python3 -c "
import sqlite3
conn = sqlite3.connect('wintestlab.db')
cursor = conn.cursor()
cursor.execute('SELECT key, value FROM system_config WHERE key LIKE \"migration_%\"')
for row in cursor.fetchall(): print(f'{row[0]}: {row[1]}')
"

# Verify table structure
sqlite3 wintestlab.db ".schema reports"
sqlite3 wintestlab.db ".schema report_metrics"
```

#### Performance Issues
```sql
-- Check for missing indexes
SELECT 
    name, 
    sql 
FROM sqlite_master 
WHERE type = 'index' 
  AND name LIKE 'idx_report%'
ORDER BY name;

-- Analyze query performance
.timer on
SELECT COUNT(*) FROM execution_summaries;
```

#### Data Consistency
```sql
-- Verify view data consistency
SELECT 
    'execution_summaries' as view_name,
    COUNT(*) as record_count
FROM execution_summaries
UNION ALL
SELECT 
    'test_coverage' as view_name,
    COUNT(*) as record_count
FROM test_coverage
UNION ALL
SELECT 
    'performance_trends' as view_name, 
    COUNT(*) as record_count
FROM performance_trends;
```

### Error Recovery
```sql
-- Rebuild indexes if needed
DROP INDEX IF EXISTS idx_reports_category;
CREATE INDEX idx_reports_category ON reports(report_category);
ANALYZE reports;

-- Refresh view data
-- Views are automatically updated, but you can verify:
SELECT COUNT(*) FROM execution_summaries;
```

---

## 📱 Integration Examples

### API Integration
```python
# Python example for report generation
import sqlite3
import json

def generate_daily_report(db_path, date_filter=None):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    query = """
    SELECT 
        test_plan_name,
        COUNT(*) as executions,
        AVG(pass_rate_percent) as avg_pass_rate,
        SUM(total_defects) as defects
    FROM execution_summaries 
    WHERE DATE(started_at) = COALESCE(?, DATE('now', '-1 day'))
    GROUP BY test_plan_name
    ORDER BY avg_pass_rate ASC
    """
    
    cursor.execute(query, (date_filter,))
    results = cursor.fetchall()
    
    report_data = []
    for row in results:
        report_data.append({
            'test_plan': row[0],
            'executions': row[1], 
            'pass_rate': round(row[2], 1),
            'defects': row[3]
        })
    
    conn.close()
    return report_data
```

### Webhook Integration
```python
# Webhook for performance alerts
def check_performance_alerts(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    query = """
    SELECT 
        test_case_name,
        avg_execution_time_ms,
        performance_status
    FROM performance_trends 
    WHERE trend_date = DATE('now')
      AND performance_status LIKE '%Regression%'
    """
    
    cursor.execute(query)
    alerts = cursor.fetchall()
    
    for test_case, duration, status in alerts:
        # Send webhook notification
        webhook_payload = {
            'alert_type': 'performance_regression',
            'test_case': test_case,
            'duration_ms': duration,
            'status': status,
            'timestamp': datetime.now().isoformat()
        }
        # send_webhook(webhook_payload)
    
    conn.close()
    return len(alerts)
```

---

## 📚 Quick References

### Report Categories
- `execution` - Test execution analysis
- `performance` - Performance and timing metrics
- `coverage` - Test coverage analysis  
- `trend` - Historical trend analysis
- `summary` - High-level summaries
- `custom` - Custom analytical reports
- `compliance` - Compliance and audit reports

### Performance Status Values
- `Stable` - No significant changes
- `Performance Regression` - Execution time increased
- `High Variance` - Inconsistent performance
- `Insufficient Data` - Not enough data points

### Health Status Indicators  
- `Excellent` - Pass rate ≥95%, defects ≤2
- `Good` - Pass rate ≥85%, defects ≤5
- `Fair` - Pass rate ≥70%
- `Needs Attention` - Pass rate <70% or high defects

### Useful PRAGMA Commands
```sql
-- Performance monitoring
PRAGMA cache_size = 10000;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

-- Database analysis
PRAGMA table_info(reports);
PRAGMA index_list(reports);
PRAGMA foreign_key_check;
```

---

## 🎯 Next Steps

1. **Explore the views** - Start with `execution_summaries` 
2. **Create custom reports** - Use the report templates
3. **Set up monitoring** - Implement performance alerts
4. **Build dashboards** - Integrate with your UI framework
5. **Automate reporting** - Schedule regular report generation

**Happy analyzing! 🚀**