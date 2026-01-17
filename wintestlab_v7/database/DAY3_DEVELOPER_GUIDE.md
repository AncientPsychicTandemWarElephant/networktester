# Day 3 Database Features - Developer Guide
**WinTestLab v7 - Quick Reference for ValidationRules and ScreenshotArtifacts**

## Quick Start

### ValidationRules Table

**Create a Simple Validation Rule**:
```sql
INSERT INTO validation_rules (name, rule_type, validation_logic, category)
VALUES (
    'Button Click Validation',
    'element',
    '{"selector": "#submit-btn", "action": "click", "wait_for": ".success-message"}',
    'ui_interaction'
);
```

**Create a Template Rule**:
```sql
INSERT INTO validation_rules (
    name, rule_type, validation_logic, is_template, template_variables
) VALUES (
    'API Response Time Template',
    'performance',
    '{"endpoint": "{{endpoint}}", "max_time_ms": {{threshold}}}',
    1,
    '["endpoint", "threshold"]'
);
```

**Create Instance from Template**:
```sql
INSERT INTO validation_rules (
    name, rule_type, validation_logic, parent_template_id
) VALUES (
    'Users API Response Check',
    'performance', 
    '{"endpoint": "/api/users", "max_time_ms": 500}',
    [template_id]
);
```

### ScreenshotArtifacts Table

**Store a Baseline Screenshot**:
```sql
INSERT INTO screenshot_artifacts (
    name, file_path, screenshot_type, width, height, page_url
) VALUES (
    'Login Page Baseline',
    '/screenshots/login_baseline.png',
    'comparison_baseline',
    1920, 1080,
    'https://app.example.com/login'
);
```

**Store a Comparison Result**:
```sql
INSERT INTO screenshot_artifacts (
    name, file_path, screenshot_type, baseline_id,
    diff_percentage, similarity_score, has_differences,
    difference_regions
) VALUES (
    'Login Page Comparison',
    '/screenshots/login_current.png',
    'comparison_actual',
    [baseline_id],
    2.3, 0.977, 1,
    '[{"x": 100, "y": 200, "width": 50, "height": 30}]'
);
```

## Useful Views

### Get Active Validation Rules with Usage Stats
```sql
SELECT name, rule_type, category, success_rate_display, last_used_display
FROM active_validation_rules
WHERE rule_type = 'performance'
ORDER BY usage_count DESC;
```

### Get Screenshot Comparisons with Differences
```sql
SELECT name, diff_percentage, similarity_score, test_case_name
FROM screenshot_comparison_summary
WHERE has_differences = 1
ORDER BY diff_percentage DESC;
```

### Get Validation Rule Analytics by Category
```sql
SELECT rule_type, category, total_rules, active_rules, avg_success_rate
FROM validation_rules_analytics
ORDER BY total_usage DESC;
```

### Get Execution Artifact Summary
```sql
SELECT execution_id, test_plan_name, total_artifacts, 
       total_screenshots, screenshots_with_differences,
       total_storage_bytes
FROM execution_artifacts_summary
WHERE screenshots_with_differences > 0;
```

## Common Queries

### Find Validation Rules by Type and Category
```sql
SELECT * FROM validation_rules 
WHERE rule_type = 'visual' 
  AND category = 'regression_testing'
  AND is_active = 1;
```

### Get Screenshot Artifacts for Execution
```sql
SELECT * FROM screenshot_artifacts 
WHERE execution_id = ?
  AND screenshot_type IN ('comparison_actual', 'comparison_baseline')
ORDER BY created_at DESC;
```

### Find Templates and Their Instances
```sql
-- Get templates
SELECT * FROM validation_rules WHERE is_template = 1;

-- Get instances of a template
SELECT * FROM validation_rules WHERE parent_template_id = ?;
```

### Visual Comparison Analysis
```sql
SELECT 
    sa1.name as baseline_name,
    sa2.name as comparison_name,
    sa2.diff_percentage,
    sa2.similarity_score,
    sa2.difference_regions
FROM screenshot_artifacts sa1
JOIN screenshot_artifacts sa2 ON sa1.id = sa2.baseline_id
WHERE sa2.has_differences = 1
  AND sa2.diff_percentage > 5.0;
```

## Configuration Values

### Get Current Settings
```sql
-- Screenshot settings
SELECT key, value FROM system_config 
WHERE key LIKE 'screenshot_%';

-- Validation rule settings  
SELECT key, value FROM system_config
WHERE key LIKE 'validation_rule_%';
```

### Update Configuration
```sql
-- Update visual diff threshold
UPDATE system_config 
SET value = '0.03' 
WHERE key = 'visual_diff_threshold';

-- Update default screenshot format
UPDATE system_config 
SET value = '"webp"' 
WHERE key = 'screenshot_default_format';
```

## Performance Tips

### Indexed Queries (Fast)
```sql
-- These use indexes and are fast:
SELECT * FROM validation_rules WHERE rule_type = 'element';
SELECT * FROM validation_rules WHERE is_active = 1;
SELECT * FROM screenshot_artifacts WHERE screenshot_type = 'comparison_baseline';
SELECT * FROM screenshot_artifacts WHERE execution_id = ?;
```

### Composite Index Queries (Fastest)
```sql
-- These use composite indexes for best performance:
SELECT * FROM validation_rules 
WHERE rule_type = 'performance' AND is_active = 1;

SELECT * FROM screenshot_artifacts 
WHERE execution_id = ? AND screenshot_type = 'full_page';
```

### Avoid Full Table Scans
```sql
-- Avoid these patterns (no index):
SELECT * FROM validation_rules WHERE validation_logic LIKE '%timeout%';
SELECT * FROM screenshot_artifacts WHERE file_path LIKE '/old/%';
```

## Trigger Behavior

### Automatic Updates
- `updated_at` columns are automatically updated on record changes
- Usage counters increment when validation rules are executed
- Screenshot cleanup flags are set based on retention policies

### Business Rule Enforcement
- Cannot delete baseline screenshots with active comparisons
- Cannot convert templates to regular rules if they have instances
- Validation logic must be valid JSON format

## JSON Data Structures

### Validation Logic Examples
```json
{
  "type": "element_visibility",
  "selector": "#main-content",
  "timeout": 5000,
  "wait_conditions": ["visible", "stable"]
}

{
  "type": "api_response",
  "endpoint": "/api/health",
  "method": "GET",
  "expected_status": 200,
  "max_response_time": 1000
}

{
  "type": "visual_comparison", 
  "baseline_id": 123,
  "threshold": 0.05,
  "ignore_regions": [
    {"x": 0, "y": 0, "width": 100, "height": 50}
  ]
}
```

### Screenshot Metadata Examples
```json
{
  "capture_settings": {
    "full_page": true,
    "device_scale_factor": 1.0,
    "is_mobile": false
  },
  "browser_info": {
    "name": "chromium",
    "version": "118.0.5993.88"
  }
}

{
  "comparison_results": {
    "algorithm": "ssim",
    "total_pixels": 2073600,
    "different_pixels": 1247,
    "similarity_index": 0.9876
  }
}
```

## Error Handling

### Common Issues and Solutions

**Invalid JSON in validation_logic**:
```sql
-- Check for invalid JSON
SELECT id, name FROM validation_rules 
WHERE json_valid(validation_logic) = 0;
```

**Missing baseline references**:
```sql
-- Find orphaned comparisons
SELECT * FROM screenshot_artifacts 
WHERE baseline_id IS NOT NULL 
  AND baseline_id NOT IN (SELECT id FROM screenshot_artifacts WHERE screenshot_type = 'comparison_baseline');
```

**Disk space from large screenshots**:
```sql
-- Find large screenshot files
SELECT name, file_path, file_size 
FROM screenshot_artifacts 
WHERE file_size > 5242880  -- > 5MB
ORDER BY file_size DESC;
```

## Integration Examples

### Python Usage
```python
import sqlite3
import json

def create_validation_rule(conn, name, rule_type, logic_dict, category="general"):
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO validation_rules (name, rule_type, validation_logic, category)
        VALUES (?, ?, ?, ?)
    """, (name, rule_type, json.dumps(logic_dict), category))
    return cursor.lastrowid

def store_screenshot_comparison(conn, name, file_path, baseline_id, diff_percent, regions):
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO screenshot_artifacts (
            name, file_path, screenshot_type, baseline_id,
            diff_percentage, has_differences, difference_regions
        ) VALUES (?, ?, 'comparison_actual', ?, ?, ?, ?)
    """, (name, file_path, baseline_id, diff_percent, 
          1 if diff_percent > 0 else 0, json.dumps(regions)))
    return cursor.lastrowid
```

### JavaScript/Node.js Usage
```javascript
const sqlite3 = require('sqlite3');

function getActiveValidationRules(db, ruleType) {
    return new Promise((resolve, reject) => {
        db.all(`
            SELECT * FROM active_validation_rules 
            WHERE rule_type = ?
            ORDER BY usage_count DESC
        `, [ruleType], (err, rows) => {
            if (err) reject(err);
            else resolve(rows);
        });
    });
}

function getScreenshotComparisons(db, executionId) {
    return new Promise((resolve, reject) => {
        db.all(`
            SELECT * FROM screenshot_comparison_summary
            WHERE execution_id = ?
            ORDER BY created_at DESC
        `, [executionId], (err, rows) => {
            if (err) reject(err);
            else resolve(rows);
        });
    });
}
```

## Maintenance Tasks

### Regular Cleanup
```sql
-- Remove old screenshot artifacts (older than retention period)
DELETE FROM screenshot_artifacts 
WHERE is_archived = 1 
  AND auto_cleanup_after < datetime('now');

-- Update validation rule success rates
UPDATE validation_rules 
SET success_rate = (
    SELECT CAST(SUM(CASE WHEN status = 'passed' THEN 1 ELSE 0 END) AS REAL) / COUNT(*)
    FROM test_results 
    WHERE validation_data IS NOT NULL
) WHERE usage_count > 0;
```

### Performance Monitoring
```sql
-- Check index usage
EXPLAIN QUERY PLAN SELECT * FROM validation_rules WHERE rule_type = 'performance';

-- Monitor table sizes
SELECT name, 
       (SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=m.name) as record_count
FROM sqlite_master m WHERE type='table' AND name IN ('validation_rules', 'screenshot_artifacts');
```

---

**Quick Reference Version**: 1.0  
**Last Updated**: September 14, 2025  
**Compatible with**: WinTestLab v7 Schema 1.2.0