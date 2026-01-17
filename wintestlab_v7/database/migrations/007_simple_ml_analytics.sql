-- Simple Day 7 ML Analytics Migration
-- WinTestLab v7 - Advanced Test Analytics & Machine Learning

CREATE TABLE IF NOT EXISTS test_execution_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_execution_id INTEGER NOT NULL,
    test_case_id INTEGER,
    execution_time_ms INTEGER DEFAULT 0,
    memory_usage_mb REAL DEFAULT 0.0,
    cpu_usage_percent REAL DEFAULT 0.0,
    failure_reason TEXT,
    environment_factors TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id),
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
);

CREATE TABLE IF NOT EXISTS ml_predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_case_id INTEGER NOT NULL,
    prediction_type TEXT NOT NULL,
    predicted_value REAL,
    confidence_score REAL,
    model_version TEXT,
    features_used TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
);

CREATE TABLE IF NOT EXISTS analytics_aggregations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_type TEXT NOT NULL,
    time_period TEXT NOT NULL,
    aggregated_data TEXT,
    calculated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS ml_model_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_type TEXT NOT NULL,
    model_name TEXT NOT NULL,
    training_data_size INTEGER,
    accuracy_score REAL,
    model_parameters TEXT,
    trained_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS anomaly_detection_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    anomaly_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT,
    affected_components TEXT,
    status TEXT DEFAULT 'new',
    metadata TEXT,
    detected_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS test_pattern_analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pattern_name TEXT NOT NULL,
    pattern_type TEXT NOT NULL,
    frequency_score REAL,
    impact_level TEXT,
    examples TEXT,
    recommendation TEXT,
    analyzed_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_test_case ON test_execution_metrics(test_case_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_execution ON test_execution_metrics(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_test_case ON ml_predictions(test_case_id);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_type ON ml_predictions(prediction_type);
CREATE INDEX IF NOT EXISTS idx_anomalies_severity ON anomaly_detection_results(severity);
CREATE INDEX IF NOT EXISTS idx_anomalies_status ON anomaly_detection_results(status);

-- Create views
CREATE VIEW IF NOT EXISTS test_execution_performance_summary AS
SELECT 
    tc.id as test_case_id,
    tc.name as test_name,
    AVG(tem.execution_time_ms) as avg_execution_time,
    AVG(tem.memory_usage_mb) as avg_memory_usage,
    COUNT(*) as execution_count
FROM test_cases tc
LEFT JOIN test_execution_metrics tem ON tc.id = tem.test_case_id
GROUP BY tc.id, tc.name;

CREATE VIEW IF NOT EXISTS ml_prediction_accuracy_summary AS
SELECT 
    model_version,
    prediction_type,
    AVG(confidence_score) as avg_confidence,
    COUNT(*) as prediction_count
FROM ml_predictions
GROUP BY model_version, prediction_type;

CREATE VIEW IF NOT EXISTS active_anomalies_summary AS
SELECT 
    severity,
    COUNT(*) as count
FROM anomaly_detection_results
WHERE status != 'resolved'
GROUP BY severity;