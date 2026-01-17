-- Migration: 010_performance_monitoring.sql
-- Description: Performance Monitoring & Resource Management schema for WinTestLab v7
-- Date: 2024
-- Sprint 1 Day 10

-- Table: Performance metrics storage
CREATE TABLE IF NOT EXISTS performance_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_type VARCHAR(50) NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_value FLOAT NOT NULL,
    unit VARCHAR(20),
    component VARCHAR(100),
    test_id INTEGER,
    process_id INTEGER,
    thread_id INTEGER,
    context JSON,
    tags JSON,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE SET NULL
);

-- Table: Resource usage tracking
CREATE TABLE IF NOT EXISTS resource_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resource_type VARCHAR(50) NOT NULL, -- cpu, memory, disk, network
    usage_percentage FLOAT,
    used_amount FLOAT,
    available_amount FLOAT,
    total_amount FLOAT,
    process_id INTEGER,
    process_name VARCHAR(255),
    test_suite_id INTEGER,
    test_id INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_suite_id) REFERENCES test_suites(id) ON DELETE SET NULL,
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE SET NULL
);

-- Table: Performance baselines
CREATE TABLE IF NOT EXISTS performance_baselines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    baseline_name VARCHAR(100) NOT NULL,
    test_suite_id INTEGER,
    test_id INTEGER,
    metric_type VARCHAR(50) NOT NULL,
    avg_value FLOAT,
    min_value FLOAT,
    max_value FLOAT,
    std_deviation FLOAT,
    sample_count INTEGER,
    baseline_date DATE,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_suite_id) REFERENCES test_suites(id) ON DELETE CASCADE,
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE
);

-- Table: System health snapshots
CREATE TABLE IF NOT EXISTS system_health_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cpu_usage_percent FLOAT,
    memory_usage_percent FLOAT,
    memory_available_mb FLOAT,
    disk_usage_percent FLOAT,
    disk_io_read_mbps FLOAT,
    disk_io_write_mbps FLOAT,
    network_sent_mbps FLOAT,
    network_recv_mbps FLOAT,
    active_processes INTEGER,
    active_threads INTEGER,
    system_uptime_seconds INTEGER,
    snapshot_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Alert thresholds and configurations
CREATE TABLE IF NOT EXISTS alert_thresholds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    threshold_name VARCHAR(100) NOT NULL,
    metric_type VARCHAR(50) NOT NULL,
    resource_type VARCHAR(50),
    threshold_value FLOAT NOT NULL,
    comparison_operator VARCHAR(10) NOT NULL, -- >, <, >=, <=, ==, !=
    alert_level VARCHAR(20) NOT NULL, -- info, warning, critical
    action_type VARCHAR(50), -- notify, auto_cleanup, throttle, restart
    action_config JSON,
    cooldown_seconds INTEGER DEFAULT 300,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Alert history
CREATE TABLE IF NOT EXISTS performance_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    threshold_id INTEGER NOT NULL,
    alert_level VARCHAR(20) NOT NULL,
    metric_value FLOAT NOT NULL,
    threshold_value FLOAT NOT NULL,
    alert_message TEXT,
    action_taken VARCHAR(100),
    action_result TEXT,
    acknowledged BOOLEAN DEFAULT 0,
    acknowledged_by VARCHAR(100),
    acknowledged_at DATETIME,
    triggered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME,
    
    FOREIGN KEY (threshold_id) REFERENCES alert_thresholds(id) ON DELETE CASCADE
);

-- Table: Process monitoring
CREATE TABLE IF NOT EXISTS process_monitor (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    process_id INTEGER NOT NULL,
    process_name VARCHAR(255) NOT NULL,
    parent_process_id INTEGER,
    cpu_percent FLOAT,
    memory_mb FLOAT,
    memory_percent FLOAT,
    threads_count INTEGER,
    handles_count INTEGER,
    status VARCHAR(50),
    create_time DATETIME,
    test_id INTEGER,
    is_test_process BOOLEAN DEFAULT 0,
    monitored_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE SET NULL
);

-- Table: Performance optimization recommendations
CREATE TABLE IF NOT EXISTS optimization_recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recommendation_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    component VARCHAR(100),
    issue_description TEXT,
    recommendation TEXT,
    potential_impact VARCHAR(255),
    metric_data JSON,
    is_applied BOOLEAN DEFAULT 0,
    applied_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Table: Resource reservations
CREATE TABLE IF NOT EXISTS resource_reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_type VARCHAR(50) NOT NULL, -- cpu, memory, disk
    reserved_amount FLOAT NOT NULL,
    reserved_for VARCHAR(100) NOT NULL,
    test_suite_id INTEGER,
    priority INTEGER DEFAULT 5,
    reservation_start DATETIME NOT NULL,
    reservation_end DATETIME,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_suite_id) REFERENCES test_suites(id) ON DELETE CASCADE
);

-- Table: Performance test results
CREATE TABLE IF NOT EXISTS performance_test_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_id INTEGER NOT NULL,
    execution_time_ms FLOAT NOT NULL,
    cpu_usage_avg FLOAT,
    cpu_usage_peak FLOAT,
    memory_usage_avg_mb FLOAT,
    memory_usage_peak_mb FLOAT,
    disk_io_read_mb FLOAT,
    disk_io_write_mb FLOAT,
    network_sent_mb FLOAT,
    network_recv_mb FLOAT,
    thread_count_avg INTEGER,
    thread_count_peak INTEGER,
    performance_score FLOAT,
    recorded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (test_id) REFERENCES tests(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_performance_metrics_timestamp ON performance_metrics(timestamp);
CREATE INDEX IF NOT EXISTS idx_performance_metrics_type ON performance_metrics(metric_type);
CREATE INDEX IF NOT EXISTS idx_performance_metrics_test ON performance_metrics(test_id);

CREATE INDEX IF NOT EXISTS idx_resource_usage_timestamp ON resource_usage(timestamp);
CREATE INDEX IF NOT EXISTS idx_resource_usage_type ON resource_usage(resource_type);
CREATE INDEX IF NOT EXISTS idx_resource_usage_process ON resource_usage(process_id);

CREATE INDEX IF NOT EXISTS idx_system_health_timestamp ON system_health_snapshots(snapshot_timestamp);

CREATE INDEX IF NOT EXISTS idx_performance_alerts_triggered ON performance_alerts(triggered_at);
CREATE INDEX IF NOT EXISTS idx_performance_alerts_level ON performance_alerts(alert_level);
CREATE INDEX IF NOT EXISTS idx_performance_alerts_acknowledged ON performance_alerts(acknowledged);

CREATE INDEX IF NOT EXISTS idx_process_monitor_pid ON process_monitor(process_id);
CREATE INDEX IF NOT EXISTS idx_process_monitor_test ON process_monitor(test_id);

CREATE INDEX IF NOT EXISTS idx_performance_test_results_test ON performance_test_results(test_id);
CREATE INDEX IF NOT EXISTS idx_performance_test_results_time ON performance_test_results(recorded_at);

-- Views for monitoring
CREATE VIEW IF NOT EXISTS current_system_health AS
SELECT 
    cpu_usage_percent,
    memory_usage_percent,
    disk_usage_percent,
    active_processes,
    active_threads,
    snapshot_timestamp
FROM system_health_snapshots
ORDER BY snapshot_timestamp DESC
LIMIT 1;

CREATE VIEW IF NOT EXISTS recent_performance_alerts AS
SELECT 
    pa.*,
    at.threshold_name,
    at.metric_type,
    at.resource_type
FROM performance_alerts pa
JOIN alert_thresholds at ON pa.threshold_id = at.id
WHERE pa.triggered_at > datetime('now', '-24 hours')
ORDER BY pa.triggered_at DESC;

CREATE VIEW IF NOT EXISTS resource_usage_summary AS
SELECT 
    resource_type,
    AVG(usage_percentage) as avg_usage,
    MAX(usage_percentage) as peak_usage,
    MIN(usage_percentage) as min_usage,
    COUNT(*) as sample_count,
    DATE(timestamp) as date
FROM resource_usage
WHERE timestamp > datetime('now', '-7 days')
GROUP BY resource_type, DATE(timestamp);

CREATE VIEW IF NOT EXISTS test_performance_comparison AS
SELECT 
    t.id as test_id,
    t.name as test_name,
    AVG(ptr.execution_time_ms) as avg_execution_time,
    MIN(ptr.execution_time_ms) as best_execution_time,
    MAX(ptr.execution_time_ms) as worst_execution_time,
    AVG(ptr.cpu_usage_avg) as avg_cpu_usage,
    AVG(ptr.memory_usage_avg_mb) as avg_memory_usage,
    COUNT(*) as execution_count
FROM tests t
LEFT JOIN performance_test_results ptr ON t.id = ptr.test_id
WHERE ptr.recorded_at > datetime('now', '-30 days')
GROUP BY t.id, t.name;

-- Triggers for automatic updates
CREATE TRIGGER IF NOT EXISTS update_baseline_timestamp
AFTER UPDATE ON performance_baselines
BEGIN
    UPDATE performance_baselines 
    SET updated_at = CURRENT_TIMESTAMP 
    WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS update_threshold_timestamp
AFTER UPDATE ON alert_thresholds
BEGIN
    UPDATE alert_thresholds 
    SET updated_at = CURRENT_TIMESTAMP 
    WHERE id = NEW.id;
END;

-- Trigger for automatic alert resolution
CREATE TRIGGER IF NOT EXISTS auto_resolve_alerts
AFTER INSERT ON performance_metrics
BEGIN
    UPDATE performance_alerts
    SET resolved_at = CURRENT_TIMESTAMP
    WHERE resolved_at IS NULL
    AND threshold_id IN (
        SELECT id FROM alert_thresholds
        WHERE metric_type = NEW.metric_type
        AND (
            (comparison_operator = '>' AND NEW.metric_value <= threshold_value) OR
            (comparison_operator = '<' AND NEW.metric_value >= threshold_value) OR
            (comparison_operator = '>=' AND NEW.metric_value < threshold_value) OR
            (comparison_operator = '<=' AND NEW.metric_value > threshold_value)
        )
    );
END;

-- Sample data for alert thresholds
INSERT INTO alert_thresholds (threshold_name, metric_type, resource_type, threshold_value, comparison_operator, alert_level, action_type)
VALUES 
    ('High CPU Usage', 'cpu_usage', 'cpu', 80, '>', 'warning', 'notify'),
    ('Critical CPU Usage', 'cpu_usage', 'cpu', 95, '>', 'critical', 'throttle'),
    ('High Memory Usage', 'memory_usage', 'memory', 85, '>', 'warning', 'notify'),
    ('Critical Memory Usage', 'memory_usage', 'memory', 95, '>', 'critical', 'auto_cleanup'),
    ('Low Disk Space', 'disk_usage', 'disk', 90, '>', 'warning', 'notify'),
    ('Critical Disk Space', 'disk_usage', 'disk', 95, '>', 'critical', 'auto_cleanup'),
    ('Slow Test Execution', 'execution_time', NULL, 5000, '>', 'info', 'notify'),
    ('Process Count High', 'process_count', NULL, 100, '>', 'warning', 'notify');

-- Cleanup old metrics (keep last 30 days)
CREATE TRIGGER IF NOT EXISTS cleanup_old_metrics
AFTER INSERT ON performance_metrics
WHEN (SELECT COUNT(*) FROM performance_metrics) > 100000
BEGIN
    DELETE FROM performance_metrics 
    WHERE timestamp < datetime('now', '-30 days')
    AND id NOT IN (
        SELECT id FROM performance_metrics 
        ORDER BY timestamp DESC 
        LIMIT 50000
    );
END;