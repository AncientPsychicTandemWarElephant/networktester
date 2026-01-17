-- Migration: 007_advanced_analytics_ml.sql
-- Description: Day 7 Sprint 1 - Advanced Test Analytics & Machine Learning
-- Author: Database Administrator
-- Date: 2025-09-14
-- Version: 1.6.0

BEGIN TRANSACTION;

-- ============================================================================
-- TEST EXECUTION METRICS TABLE
-- ============================================================================
-- Detailed runtime metrics for test executions including performance data

CREATE TABLE IF NOT EXISTS test_execution_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Core associations
    test_execution_id INTEGER NOT NULL,
    test_case_id INTEGER,
    browser_session_id INTEGER,
    
    -- Execution timing metrics
    startup_time_ms INTEGER DEFAULT 0, -- Time to start test execution
    setup_time_ms INTEGER DEFAULT 0, -- Time for test setup
    execution_time_ms INTEGER DEFAULT 0, -- Core test execution time
    teardown_time_ms INTEGER DEFAULT 0, -- Time for cleanup
    total_duration_ms INTEGER DEFAULT 0, -- Total end-to-end time
    
    -- Resource utilization metrics
    peak_memory_mb REAL DEFAULT 0.0, -- Peak memory usage in MB
    avg_memory_mb REAL DEFAULT 0.0, -- Average memory usage
    peak_cpu_percent REAL DEFAULT 0.0, -- Peak CPU utilization
    avg_cpu_percent REAL DEFAULT 0.0, -- Average CPU utilization
    disk_io_read_mb REAL DEFAULT 0.0, -- Disk read in MB
    disk_io_write_mb REAL DEFAULT 0.0, -- Disk write in MB
    network_bytes_sent INTEGER DEFAULT 0, -- Network bytes sent
    network_bytes_received INTEGER DEFAULT 0, -- Network bytes received
    
    -- Browser-specific metrics
    dom_content_loaded_ms INTEGER, -- DOMContentLoaded time
    page_load_complete_ms INTEGER, -- Page load complete time
    first_paint_ms INTEGER, -- First paint time
    first_contentful_paint_ms INTEGER, -- First contentful paint
    largest_contentful_paint_ms INTEGER, -- LCP metric
    cumulative_layout_shift REAL, -- CLS metric
    first_input_delay_ms INTEGER, -- FID metric
    
    -- Test execution quality metrics
    steps_total INTEGER DEFAULT 0,
    steps_passed INTEGER DEFAULT 0,
    steps_failed INTEGER DEFAULT 0,
    steps_skipped INTEGER DEFAULT 0,
    assertions_total INTEGER DEFAULT 0,
    assertions_passed INTEGER DEFAULT 0,
    assertions_failed INTEGER DEFAULT 0,
    
    -- Failure analysis
    failure_reason TEXT, -- Primary failure reason
    failure_category TEXT CHECK (
        failure_category IN ('timeout', 'assertion', 'element_not_found', 
                            'network', 'browser_crash', 'script_error',
                            'environment', 'data', 'infrastructure', 'unknown')
    ),
    error_count INTEGER DEFAULT 0,
    warning_count INTEGER DEFAULT 0,
    
    -- Stability indicators
    is_flaky INTEGER DEFAULT 0, -- Marked as flaky test
    retry_count INTEGER DEFAULT 0, -- Number of retries performed
    consistency_score REAL DEFAULT 1.0, -- 0.0-1.0 consistency rating
    stability_rating TEXT DEFAULT 'stable' CHECK (
        stability_rating IN ('stable', 'intermittent', 'flaky', 'unreliable')
    ),
    
    -- Environment context
    environment_id INTEGER,
    browser_version TEXT,
    os_info TEXT,
    screen_resolution TEXT,
    timezone TEXT,
    locale TEXT,
    
    -- Timestamps
    collected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
    FOREIGN KEY (browser_session_id) REFERENCES browser_sessions(id) ON DELETE SET NULL,
    FOREIGN KEY (environment_id) REFERENCES environments(id) ON DELETE SET NULL
);

-- ============================================================================
-- ML PREDICTIONS TABLE
-- ============================================================================
-- Machine learning model predictions for test outcomes and performance

CREATE TABLE IF NOT EXISTS ml_predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Target identification
    test_case_id INTEGER,
    test_execution_id INTEGER,
    prediction_scope TEXT NOT NULL CHECK (
        prediction_scope IN ('test_case', 'execution', 'suite', 'environment')
    ),
    target_identifier TEXT NOT NULL, -- ID of the target being predicted
    
    -- Prediction details
    model_name TEXT NOT NULL,
    model_version TEXT NOT NULL,
    prediction_type TEXT NOT NULL CHECK (
        prediction_type IN ('failure_risk', 'execution_time', 'flakiness_score',
                           'resource_usage', 'stability_rating', 'pass_probability')
    ),
    
    -- Prediction values
    predicted_value REAL, -- Numeric prediction value
    predicted_category TEXT, -- Categorical prediction
    confidence_score REAL CHECK (confidence_score >= 0.0 AND confidence_score <= 1.0),
    prediction_range_min REAL, -- Minimum predicted value
    prediction_range_max REAL, -- Maximum predicted value
    
    -- Probability distributions
    probability_pass REAL DEFAULT 0.0,
    probability_fail REAL DEFAULT 0.0,
    probability_skip REAL DEFAULT 0.0,
    probability_timeout REAL DEFAULT 0.0,
    
    -- Feature importance
    top_features TEXT, -- JSON array of most important features
    feature_weights TEXT, -- JSON object with feature weights
    
    -- Prediction context
    training_data_size INTEGER, -- Number of samples used for training
    feature_count INTEGER, -- Number of features used
    prediction_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Validation and accuracy tracking
    actual_value REAL, -- Actual outcome value (filled post-execution)
    actual_category TEXT, -- Actual outcome category
    prediction_error REAL, -- Absolute prediction error
    is_accurate INTEGER, -- 1 if prediction was accurate, 0 otherwise
    accuracy_threshold REAL DEFAULT 0.1, -- Threshold for accuracy calculation
    
    -- Model performance metadata
    model_accuracy REAL, -- Overall model accuracy
    model_precision REAL, -- Model precision score
    model_recall REAL, -- Model recall score
    model_f1_score REAL, -- F1 score
    
    -- Status and lifecycle
    status TEXT DEFAULT 'pending' CHECK (
        status IN ('pending', 'validated', 'accurate', 'inaccurate', 'expired')
    ),
    is_active INTEGER DEFAULT 1,
    expires_at DATETIME,
    
    -- Timestamps
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign keys
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id) ON DELETE CASCADE,
    FOREIGN KEY (test_execution_id) REFERENCES test_executions(id) ON DELETE CASCADE
);

-- ============================================================================
-- ANALYTICS AGGREGATIONS TABLE
-- ============================================================================
-- Pre-calculated metrics for different time periods and dimensions

CREATE TABLE IF NOT EXISTS analytics_aggregations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Aggregation configuration
    aggregation_type TEXT NOT NULL CHECK (
        aggregation_type IN ('daily', 'weekly', 'monthly', 'quarterly', 'custom')
    ),
    aggregation_level TEXT NOT NULL CHECK (
        aggregation_level IN ('global', 'test_plan', 'test_case', 'environment', 
                              'browser', 'user', 'project')
    ),
    dimension_id TEXT, -- ID of the dimension being aggregated (e.g., test_plan_id)
    dimension_name TEXT, -- Name of the dimension
    
    -- Time period
    period_start DATETIME NOT NULL,
    period_end DATETIME NOT NULL,
    period_label TEXT, -- Human-readable period label (e.g., "2025-09-14", "Week 37")
    
    -- Execution metrics
    total_executions INTEGER DEFAULT 0,
    passed_executions INTEGER DEFAULT 0,
    failed_executions INTEGER DEFAULT 0,
    skipped_executions INTEGER DEFAULT 0,
    timeout_executions INTEGER DEFAULT 0,
    
    -- Performance aggregations
    avg_execution_time_ms REAL DEFAULT 0.0,
    median_execution_time_ms REAL DEFAULT 0.0,
    p95_execution_time_ms REAL DEFAULT 0.0,
    min_execution_time_ms REAL DEFAULT 0.0,
    max_execution_time_ms REAL DEFAULT 0.0,
    
    -- Resource utilization aggregations
    avg_memory_usage_mb REAL DEFAULT 0.0,
    peak_memory_usage_mb REAL DEFAULT 0.0,
    avg_cpu_usage_percent REAL DEFAULT 0.0,
    peak_cpu_usage_percent REAL DEFAULT 0.0,
    total_network_io_mb REAL DEFAULT 0.0,
    total_disk_io_mb REAL DEFAULT 0.0,
    
    -- Quality metrics
    pass_rate REAL DEFAULT 0.0, -- Percentage of passed tests
    failure_rate REAL DEFAULT 0.0, -- Percentage of failed tests
    flaky_test_count INTEGER DEFAULT 0,
    flaky_rate REAL DEFAULT 0.0, -- Percentage of flaky tests
    avg_retry_count REAL DEFAULT 0.0,
    
    -- Stability indicators
    consistency_score REAL DEFAULT 1.0, -- Average consistency score
    stability_trend TEXT DEFAULT 'stable' CHECK (
        stability_trend IN ('improving', 'stable', 'declining', 'volatile')
    ),
    error_trend REAL DEFAULT 0.0, -- Change in error rate (positive = increasing)
    
    -- Browser and environment metrics
    browser_distribution TEXT, -- JSON object with browser usage distribution
    environment_distribution TEXT, -- JSON object with environment usage
    failure_categories TEXT, -- JSON object with failure category distribution
    
    -- Comparison with previous period
    previous_period_comparison TEXT, -- JSON with comparison metrics
    trend_direction TEXT CHECK (
        trend_direction IN ('up', 'down', 'stable', 'unknown')
    ),
    trend_magnitude REAL DEFAULT 0.0, -- Percentage change from previous period
    
    -- Evidence and artifacts
    total_evidence_files INTEGER DEFAULT 0,
    total_evidence_size_mb REAL DEFAULT 0.0,
    screenshot_count INTEGER DEFAULT 0,
    video_count INTEGER DEFAULT 0,
    log_file_count INTEGER DEFAULT 0,
    
    -- Data quality indicators
    data_completeness REAL DEFAULT 1.0, -- 0.0-1.0 completeness score
    sample_size INTEGER DEFAULT 0, -- Number of samples in aggregation
    confidence_interval TEXT, -- JSON with confidence intervals
    
    -- Status and metadata
    calculation_status TEXT DEFAULT 'pending' CHECK (
        calculation_status IN ('pending', 'calculating', 'completed', 'failed', 'stale')
    ),
    last_calculated_at DATETIME,
    calculation_duration_ms INTEGER,
    
    -- Timestamps
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- ML MODEL HISTORY TABLE
-- ============================================================================
-- Version control and performance tracking for ML models

CREATE TABLE IF NOT EXISTS ml_model_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Model identification
    model_name TEXT NOT NULL,
    model_version TEXT NOT NULL,
    model_type TEXT NOT NULL CHECK (
        model_type IN ('classification', 'regression', 'clustering', 'anomaly_detection',
                      'time_series', 'ensemble', 'neural_network', 'decision_tree',
                      'random_forest', 'gradient_boosting', 'linear_model')
    ),
    algorithm TEXT, -- Specific algorithm used (e.g., 'XGBoost', 'RandomForest')
    
    -- Model purpose
    prediction_target TEXT NOT NULL, -- What the model predicts
    use_case TEXT, -- Description of the use case
    target_audience TEXT, -- Who uses this model
    
    -- Training information
    training_start_date DATETIME,
    training_end_date DATETIME,
    training_duration_ms INTEGER,
    training_data_size INTEGER, -- Number of training samples
    validation_data_size INTEGER, -- Number of validation samples
    test_data_size INTEGER, -- Number of test samples
    feature_count INTEGER, -- Number of features used
    
    -- Model architecture and parameters
    model_parameters TEXT, -- JSON with model hyperparameters
    feature_list TEXT, -- JSON array of feature names
    feature_engineering TEXT, -- JSON with feature engineering steps
    preprocessing_steps TEXT, -- JSON with data preprocessing steps
    
    -- Performance metrics
    accuracy REAL,
    precision REAL,
    recall REAL,
    f1_score REAL,
    auc_score REAL,
    mse REAL, -- Mean squared error for regression
    rmse REAL, -- Root mean squared error
    mae REAL, -- Mean absolute error
    r2_score REAL, -- R-squared for regression
    
    -- Cross-validation results
    cv_scores TEXT, -- JSON array of cross-validation scores
    cv_mean REAL, -- Mean cross-validation score
    cv_std REAL, -- Standard deviation of CV scores
    cv_folds INTEGER DEFAULT 5, -- Number of CV folds used
    
    -- Feature importance
    feature_importance TEXT, -- JSON object with feature importance scores
    top_features TEXT, -- JSON array of most important features
    feature_correlation TEXT, -- JSON with feature correlation matrix
    
    -- Model validation
    validation_metrics TEXT, -- JSON with detailed validation metrics
    confusion_matrix TEXT, -- JSON representation of confusion matrix
    roc_curve_data TEXT, -- JSON with ROC curve data points
    pr_curve_data TEXT, -- JSON with precision-recall curve data
    
    -- Production performance
    production_start_date DATETIME,
    production_end_date DATETIME,
    total_predictions INTEGER DEFAULT 0,
    correct_predictions INTEGER DEFAULT 0,
    production_accuracy REAL,
    drift_detected INTEGER DEFAULT 0, -- 1 if model drift detected
    drift_score REAL, -- Measure of model drift
    
    -- Model artifacts and storage
    model_file_path TEXT, -- Path to serialized model file
    model_size_bytes INTEGER, -- Size of model file
    model_checksum TEXT, -- SHA-256 hash of model file
    training_script_path TEXT, -- Path to training script
    config_file_path TEXT, -- Path to configuration file
    
    -- Deployment information
    deployment_environment TEXT DEFAULT 'development' CHECK (
        deployment_environment IN ('development', 'staging', 'production')
    ),
    is_active INTEGER DEFAULT 0, -- 1 if currently active model
    deployment_date DATETIME,
    retirement_date DATETIME,
    retirement_reason TEXT,
    
    -- Metadata and tracking
    created_by TEXT, -- User who created the model
    training_job_id TEXT, -- Reference to training job
    experiment_id TEXT, -- Reference to ML experiment
    tags TEXT, -- JSON array of tags
    notes TEXT, -- Additional notes about the model
    
    -- Status
    status TEXT DEFAULT 'trained' CHECK (
        status IN ('training', 'trained', 'validating', 'validated', 
                  'deploying', 'deployed', 'retired', 'failed')
    ),
    
    -- Timestamps
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Unique constraint to prevent duplicate versions
    UNIQUE(model_name, model_version)
);

-- ============================================================================
-- ANOMALY DETECTION RESULTS TABLE
-- ============================================================================
-- Results from anomaly detection algorithms on test data

CREATE TABLE IF NOT EXISTS anomaly_detection_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Detection target
    target_type TEXT NOT NULL CHECK (
        target_type IN ('test_execution', 'test_case', 'performance_metric', 
                       'resource_usage', 'failure_pattern', 'time_series')
    ),
    target_id TEXT NOT NULL, -- ID of the target being analyzed
    
    -- Anomaly detection configuration
    detector_name TEXT NOT NULL,
    detector_version TEXT NOT NULL,
    detection_algorithm TEXT CHECK (
        detection_algorithm IN ('isolation_forest', 'one_class_svm', 'local_outlier_factor',
                               'elliptic_envelope', 'z_score', 'iqr', 'dbscan',
                               'autoencoder', 'statistical', 'custom')
    ),
    
    -- Anomaly details
    anomaly_score REAL NOT NULL, -- Anomaly score (higher = more anomalous)
    is_anomaly INTEGER NOT NULL DEFAULT 0, -- 1 if classified as anomaly
    anomaly_threshold REAL, -- Threshold used for classification
    confidence_level REAL CHECK (confidence_level >= 0.0 AND confidence_level <= 1.0),
    
    -- Anomaly characteristics
    anomaly_type TEXT CHECK (
        anomaly_type IN ('performance', 'behavioral', 'resource', 'temporal',
                        'frequency', 'pattern', 'statistical', 'contextual')
    ),
    anomaly_severity TEXT DEFAULT 'medium' CHECK (
        anomaly_severity IN ('critical', 'high', 'medium', 'low', 'info')
    ),
    anomaly_category TEXT, -- Custom category based on domain knowledge
    
    -- Detection context
    detection_window_start DATETIME,
    detection_window_end DATETIME,
    baseline_period_start DATETIME,
    baseline_period_end DATETIME,
    sample_size INTEGER, -- Number of samples analyzed
    
    -- Anomalous features
    anomalous_features TEXT, -- JSON array of features that contributed to anomaly
    feature_contributions TEXT, -- JSON object with contribution scores
    outlier_values TEXT, -- JSON object with specific outlier values
    expected_ranges TEXT, -- JSON object with expected value ranges
    
    -- Statistical information
    z_score REAL, -- Z-score if applicable
    percentile_rank REAL, -- Percentile rank of the anomalous value
    distance_to_normal REAL, -- Distance from normal behavior
    local_density REAL, -- Local density factor
    
    -- Temporal patterns
    time_of_occurrence DATETIME,
    day_of_week INTEGER, -- 0-6 (Monday=0)
    hour_of_day INTEGER, -- 0-23
    is_recurring INTEGER DEFAULT 0, -- 1 if anomaly recurs
    recurrence_pattern TEXT, -- Pattern description if recurring
    
    -- Impact assessment
    business_impact TEXT DEFAULT 'unknown' CHECK (
        business_impact IN ('critical', 'high', 'medium', 'low', 'none', 'unknown')
    ),
    affected_tests TEXT, -- JSON array of affected test IDs
    cascade_effects TEXT, -- JSON description of cascade effects
    estimated_cost REAL, -- Estimated cost of the anomaly
    
    -- Investigation and resolution
    investigation_status TEXT DEFAULT 'pending' CHECK (
        investigation_status IN ('pending', 'investigating', 'resolved', 'false_positive', 'ignored')
    ),
    assigned_to TEXT, -- User assigned to investigate
    investigation_notes TEXT,
    resolution_action TEXT,
    resolution_date DATETIME,
    
    -- Validation
    is_validated INTEGER DEFAULT 0, -- 1 if human-validated
    validated_by TEXT, -- User who validated
    validation_date DATETIME,
    false_positive INTEGER DEFAULT 0, -- 1 if confirmed false positive
    
    -- Related anomalies
    related_anomalies TEXT, -- JSON array of related anomaly IDs
    anomaly_group_id TEXT, -- ID for grouping related anomalies
    root_cause_id INTEGER, -- Reference to root cause anomaly
    
    -- Metadata
    detection_metadata TEXT, -- JSON with additional detector-specific data
    raw_data TEXT, -- JSON with raw data that triggered the anomaly
    
    -- Timestamps
    detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign key to self for root cause reference
    FOREIGN KEY (root_cause_id) REFERENCES anomaly_detection_results(id) ON DELETE SET NULL
);

-- ============================================================================
-- TEST PATTERN ANALYSIS TABLE
-- ============================================================================
-- Pattern recognition results for test behaviors and trends

CREATE TABLE IF NOT EXISTS test_pattern_analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Pattern identification
    pattern_name TEXT NOT NULL,
    pattern_type TEXT NOT NULL CHECK (
        pattern_type IN ('failure_sequence', 'performance_trend', 'resource_pattern',
                        'temporal_pattern', 'dependency_pattern', 'flakiness_pattern',
                        'success_pattern', 'behavioral_pattern', 'environmental_pattern')
    ),
    pattern_category TEXT DEFAULT 'general',
    
    -- Pattern scope
    scope_type TEXT NOT NULL CHECK (
        scope_type IN ('global', 'test_plan', 'test_case', 'test_suite', 'environment',
                      'browser', 'time_period', 'user_defined')
    ),
    scope_identifier TEXT, -- ID of the scope (e.g., test_plan_id)
    scope_description TEXT,
    
    -- Pattern detection
    detection_algorithm TEXT NOT NULL,
    detection_confidence REAL CHECK (detection_confidence >= 0.0 AND detection_confidence <= 1.0),
    pattern_strength REAL, -- Measure of how strong/consistent the pattern is
    statistical_significance REAL, -- p-value or similar measure
    
    -- Pattern characteristics
    pattern_description TEXT NOT NULL,
    pattern_rules TEXT, -- JSON with pattern rules and conditions
    trigger_conditions TEXT, -- JSON with conditions that trigger the pattern
    pattern_frequency REAL, -- How often the pattern occurs
    pattern_duration TEXT, -- Typical duration of the pattern
    
    -- Temporal aspects
    first_observed DATETIME,
    last_observed DATETIME,
    observation_count INTEGER DEFAULT 1,
    active_periods TEXT, -- JSON array of time periods when pattern is active
    seasonal_component INTEGER DEFAULT 0, -- 1 if pattern has seasonal component
    
    -- Pattern metrics
    affected_test_count INTEGER DEFAULT 0,
    success_correlation REAL, -- Correlation with test success
    failure_correlation REAL, -- Correlation with test failures
    performance_impact REAL, -- Impact on performance metrics
    resource_impact REAL, -- Impact on resource usage
    
    -- Pattern examples
    example_executions TEXT, -- JSON array of example execution IDs
    representative_data TEXT, -- JSON with representative data points
    pattern_visualization TEXT, -- JSON with data for visualization
    
    -- Prediction capabilities
    predictive_power REAL, -- How well this pattern predicts outcomes
    prediction_accuracy REAL, -- Historical prediction accuracy
    prediction_horizon_hours INTEGER, -- How far ahead pattern can predict
    early_warning_capability INTEGER DEFAULT 0, -- 1 if can provide early warnings
    
    -- Business impact
    impact_assessment TEXT, -- Description of business impact
    cost_implications TEXT, -- Cost implications of the pattern
    recommended_actions TEXT, -- JSON array of recommended actions
    prevention_strategies TEXT, -- JSON array of prevention strategies
    
    -- Pattern relationships
    related_patterns TEXT, -- JSON array of related pattern IDs
    parent_pattern_id INTEGER, -- Reference to parent pattern if this is a sub-pattern
    child_patterns TEXT, -- JSON array of child pattern IDs
    conflicting_patterns TEXT, -- JSON array of conflicting pattern IDs
    
    -- Validation and review
    validation_status TEXT DEFAULT 'pending' CHECK (
        validation_status IN ('pending', 'validated', 'rejected', 'needs_review')
    ),
    validated_by TEXT, -- User who validated the pattern
    validation_date DATETIME,
    validation_notes TEXT,
    review_cycle_days INTEGER DEFAULT 30, -- How often to review the pattern
    next_review_date DATETIME,
    
    -- Pattern evolution
    pattern_version INTEGER DEFAULT 1,
    evolution_history TEXT, -- JSON array of pattern changes over time
    stability_score REAL DEFAULT 0.0, -- How stable the pattern is over time
    adaptation_rate REAL DEFAULT 0.0, -- How quickly pattern adapts/changes
    
    -- Machine learning integration
    ml_model_used TEXT, -- ML model used for pattern detection
    feature_importance TEXT, -- JSON with feature importance for pattern
    training_data_size INTEGER, -- Size of training data
    model_accuracy REAL, -- Accuracy of ML model for this pattern
    
    -- Status and lifecycle
    status TEXT DEFAULT 'active' CHECK (
        status IN ('active', 'inactive', 'archived', 'deprecated', 'investigating')
    ),
    is_actionable INTEGER DEFAULT 1, -- 1 if pattern suggests actionable insights
    priority_level TEXT DEFAULT 'medium' CHECK (
        priority_level IN ('critical', 'high', 'medium', 'low')
    ),
    
    -- Metadata
    tags TEXT, -- JSON array of tags
    notes TEXT, -- Additional notes
    created_by TEXT, -- User who created/discovered the pattern
    
    -- Timestamps
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Foreign key to self for parent pattern
    FOREIGN KEY (parent_pattern_id) REFERENCES test_pattern_analysis(id) ON DELETE SET NULL
);

-- ============================================================================
-- PERFORMANCE INDEXES FOR ANALYTICS TABLES
-- ============================================================================

-- Test execution metrics indexes
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_execution ON test_execution_metrics(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_test_case ON test_execution_metrics(test_case_id);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_collected ON test_execution_metrics(collected_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_duration ON test_execution_metrics(total_duration_ms DESC);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_memory ON test_execution_metrics(peak_memory_mb DESC);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_cpu ON test_execution_metrics(peak_cpu_percent DESC);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_flaky ON test_execution_metrics(is_flaky) WHERE is_flaky = 1;
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_failed ON test_execution_metrics(failure_category) WHERE failure_category IS NOT NULL;

-- Composite indexes for common queries
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_case_collected ON test_execution_metrics(test_case_id, collected_at DESC);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_execution_duration ON test_execution_metrics(test_execution_id, total_duration_ms);
CREATE INDEX IF NOT EXISTS idx_test_execution_metrics_stability ON test_execution_metrics(consistency_score DESC, stability_rating);

-- ML predictions indexes
CREATE INDEX IF NOT EXISTS idx_ml_predictions_test_case ON ml_predictions(test_case_id);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_execution ON ml_predictions(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_model ON ml_predictions(model_name, model_version);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_type ON ml_predictions(prediction_type);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_timestamp ON ml_predictions(prediction_timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_confidence ON ml_predictions(confidence_score DESC);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_active ON ml_predictions(is_active) WHERE is_active = 1;
CREATE INDEX IF NOT EXISTS idx_ml_predictions_status ON ml_predictions(status);

-- Composite indexes for ML predictions
CREATE INDEX IF NOT EXISTS idx_ml_predictions_model_type ON ml_predictions(model_name, prediction_type);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_case_type ON ml_predictions(test_case_id, prediction_type);
CREATE INDEX IF NOT EXISTS idx_ml_predictions_accuracy ON ml_predictions(is_accurate, confidence_score DESC) WHERE is_accurate IS NOT NULL;

-- Analytics aggregations indexes
CREATE INDEX IF NOT EXISTS idx_analytics_aggregations_type_level ON analytics_aggregations(aggregation_type, aggregation_level);
CREATE INDEX IF NOT EXISTS idx_analytics_aggregations_period ON analytics_aggregations(period_start, period_end);
CREATE INDEX IF NOT EXISTS idx_analytics_aggregations_dimension ON analytics_aggregations(dimension_id) WHERE dimension_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_analytics_aggregations_calculated ON analytics_aggregations(last_calculated_at DESC);
CREATE INDEX IF NOT EXISTS idx_analytics_aggregations_status ON analytics_aggregations(calculation_status);

-- Composite indexes for aggregations
CREATE INDEX IF NOT EXISTS idx_analytics_aggregations_type_period ON analytics_aggregations(aggregation_type, period_start DESC);
CREATE INDEX IF NOT EXISTS idx_analytics_aggregations_dimension_period ON analytics_aggregations(dimension_id, period_start DESC);

-- ML model history indexes
CREATE INDEX IF NOT EXISTS idx_ml_model_history_name_version ON ml_model_history(model_name, model_version);
CREATE INDEX IF NOT EXISTS idx_ml_model_history_type ON ml_model_history(model_type);
CREATE INDEX IF NOT EXISTS idx_ml_model_history_active ON ml_model_history(is_active) WHERE is_active = 1;
CREATE INDEX IF NOT EXISTS idx_ml_model_history_status ON ml_model_history(status);
CREATE INDEX IF NOT EXISTS idx_ml_model_history_created ON ml_model_history(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ml_model_history_production ON ml_model_history(production_start_date DESC) WHERE production_start_date IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_ml_model_history_accuracy ON ml_model_history(accuracy DESC) WHERE accuracy IS NOT NULL;

-- Anomaly detection results indexes
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_target ON anomaly_detection_results(target_type, target_id);
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_detector ON anomaly_detection_results(detector_name, detector_version);
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_score ON anomaly_detection_results(anomaly_score DESC);
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_is_anomaly ON anomaly_detection_results(is_anomaly) WHERE is_anomaly = 1;
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_detected ON anomaly_detection_results(detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_severity ON anomaly_detection_results(anomaly_severity);
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_status ON anomaly_detection_results(investigation_status);
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_validated ON anomaly_detection_results(is_validated) WHERE is_validated = 1;
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_false_positive ON anomaly_detection_results(false_positive) WHERE false_positive = 1;

-- Composite indexes for anomaly detection
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_type_severity ON anomaly_detection_results(anomaly_type, anomaly_severity);
CREATE INDEX IF NOT EXISTS idx_anomaly_detection_target_detected ON anomaly_detection_results(target_id, detected_at DESC);

-- Test pattern analysis indexes
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_type ON test_pattern_analysis(pattern_type);
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_scope ON test_pattern_analysis(scope_type, scope_identifier);
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_confidence ON test_pattern_analysis(detection_confidence DESC);
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_strength ON test_pattern_analysis(pattern_strength DESC);
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_observed ON test_pattern_analysis(last_observed DESC);
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_status ON test_pattern_analysis(status);
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_priority ON test_pattern_analysis(priority_level);
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_actionable ON test_pattern_analysis(is_actionable) WHERE is_actionable = 1;

-- Composite indexes for pattern analysis
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_type_scope ON test_pattern_analysis(pattern_type, scope_type);
CREATE INDEX IF NOT EXISTS idx_test_pattern_analysis_status_priority ON test_pattern_analysis(status, priority_level);

-- ============================================================================
-- VIEWS FOR COMMON ANALYTICS QUERIES
-- ============================================================================

-- Test execution performance summary
CREATE VIEW IF NOT EXISTS test_execution_performance_summary AS
SELECT 
    tem.test_case_id,
    tc.name as test_case_name,
    tc.test_plan_id,
    tp.name as test_plan_name,
    COUNT(*) as execution_count,
    AVG(tem.total_duration_ms) as avg_duration_ms,
    MIN(tem.total_duration_ms) as min_duration_ms,
    MAX(tem.total_duration_ms) as max_duration_ms,
    PERCENTILE_90(tem.total_duration_ms) as p90_duration_ms,
    AVG(tem.peak_memory_mb) as avg_memory_mb,
    MAX(tem.peak_memory_mb) as max_memory_mb,
    AVG(tem.avg_cpu_percent) as avg_cpu_percent,
    MAX(tem.peak_cpu_percent) as max_cpu_percent,
    COUNT(CASE WHEN tem.is_flaky = 1 THEN 1 END) as flaky_execution_count,
    ROUND(COUNT(CASE WHEN tem.is_flaky = 1 THEN 1 END) * 100.0 / COUNT(*), 2) as flaky_percentage,
    AVG(tem.consistency_score) as avg_consistency_score,
    MIN(tem.collected_at) as first_execution,
    MAX(tem.collected_at) as last_execution
FROM test_execution_metrics tem
JOIN test_cases tc ON tem.test_case_id = tc.id
JOIN test_plans tp ON tc.test_plan_id = tp.id
GROUP BY tem.test_case_id, tc.name, tc.test_plan_id, tp.name
ORDER BY execution_count DESC;

-- ML prediction accuracy summary
CREATE VIEW IF NOT EXISTS ml_prediction_accuracy_summary AS
SELECT 
    mp.model_name,
    mp.model_version,
    mp.prediction_type,
    COUNT(*) as total_predictions,
    COUNT(CASE WHEN mp.actual_value IS NOT NULL THEN 1 END) as validated_predictions,
    COUNT(CASE WHEN mp.is_accurate = 1 THEN 1 END) as accurate_predictions,
    ROUND(COUNT(CASE WHEN mp.is_accurate = 1 THEN 1 END) * 100.0 / 
          NULLIF(COUNT(CASE WHEN mp.actual_value IS NOT NULL THEN 1 END), 0), 2) as accuracy_percentage,
    AVG(mp.confidence_score) as avg_confidence,
    AVG(mp.prediction_error) as avg_prediction_error,
    MIN(mp.prediction_timestamp) as first_prediction,
    MAX(mp.prediction_timestamp) as last_prediction,
    AVG(mp.model_accuracy) as model_reported_accuracy
FROM ml_predictions mp
WHERE mp.is_active = 1
GROUP BY mp.model_name, mp.model_version, mp.prediction_type
ORDER BY accuracy_percentage DESC;

-- Current active anomalies summary
CREATE VIEW IF NOT EXISTS active_anomalies_summary AS
SELECT 
    adr.target_type,
    adr.anomaly_type,
    adr.anomaly_severity,
    COUNT(*) as anomaly_count,
    AVG(adr.anomaly_score) as avg_anomaly_score,
    MAX(adr.anomaly_score) as max_anomaly_score,
    COUNT(CASE WHEN adr.is_validated = 1 THEN 1 END) as validated_count,
    COUNT(CASE WHEN adr.false_positive = 1 THEN 1 END) as false_positive_count,
    COUNT(CASE WHEN adr.investigation_status = 'resolved' THEN 1 END) as resolved_count,
    MIN(adr.detected_at) as first_detected,
    MAX(adr.detected_at) as last_detected
FROM anomaly_detection_results adr
WHERE adr.investigation_status NOT IN ('resolved', 'false_positive', 'ignored')
GROUP BY adr.target_type, adr.anomaly_type, adr.anomaly_severity
ORDER BY 
    CASE adr.anomaly_severity 
        WHEN 'critical' THEN 1 
        WHEN 'high' THEN 2 
        WHEN 'medium' THEN 3 
        WHEN 'low' THEN 4 
        ELSE 5 
    END,
    anomaly_count DESC;

-- Test pattern insights
CREATE VIEW IF NOT EXISTS test_pattern_insights AS
SELECT 
    tpa.pattern_type,
    tpa.pattern_category,
    tpa.scope_type,
    COUNT(*) as pattern_count,
    AVG(tpa.detection_confidence) as avg_confidence,
    AVG(tpa.pattern_strength) as avg_strength,
    COUNT(CASE WHEN tpa.status = 'active' THEN 1 END) as active_patterns,
    COUNT(CASE WHEN tpa.is_actionable = 1 THEN 1 END) as actionable_patterns,
    AVG(tpa.affected_test_count) as avg_affected_tests,
    AVG(tpa.success_correlation) as avg_success_correlation,
    AVG(tpa.failure_correlation) as avg_failure_correlation,
    MIN(tpa.first_observed) as earliest_pattern,
    MAX(tpa.last_observed) as latest_pattern
FROM test_pattern_analysis tpa
GROUP BY tpa.pattern_type, tpa.pattern_category, tpa.scope_type
ORDER BY pattern_count DESC;

-- Daily analytics aggregation view
CREATE VIEW IF NOT EXISTS daily_analytics_summary AS
SELECT 
    aa.period_label as date,
    aa.aggregation_level,
    aa.dimension_name,
    aa.total_executions,
    aa.passed_executions,
    aa.failed_executions,
    ROUND(aa.pass_rate, 2) as pass_rate_percent,
    ROUND(aa.avg_execution_time_ms / 1000.0, 2) as avg_execution_time_sec,
    ROUND(aa.p95_execution_time_ms / 1000.0, 2) as p95_execution_time_sec,
    ROUND(aa.avg_memory_usage_mb, 2) as avg_memory_mb,
    ROUND(aa.avg_cpu_usage_percent, 2) as avg_cpu_percent,
    aa.flaky_test_count,
    ROUND(aa.flaky_rate, 2) as flaky_rate_percent,
    aa.total_evidence_files,
    ROUND(aa.total_evidence_size_mb, 2) as evidence_size_mb,
    aa.trend_direction,
    ROUND(aa.trend_magnitude, 2) as trend_magnitude_percent
FROM analytics_aggregations aa
WHERE aa.aggregation_type = 'daily' 
  AND aa.calculation_status = 'completed'
  AND aa.period_start >= date('now', '-30 days')
ORDER BY aa.period_start DESC, aa.aggregation_level, aa.dimension_name;

-- ============================================================================
-- TRIGGERS FOR AUTOMATIC DATA AGGREGATION
-- ============================================================================

-- Auto-update timestamp triggers
CREATE TRIGGER IF NOT EXISTS test_execution_metrics_updated_at 
AFTER UPDATE ON test_execution_metrics
FOR EACH ROW
BEGIN
    UPDATE test_execution_metrics SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS ml_predictions_updated_at 
AFTER UPDATE ON ml_predictions
FOR EACH ROW
BEGIN
    UPDATE ml_predictions SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS analytics_aggregations_updated_at 
AFTER UPDATE ON analytics_aggregations
FOR EACH ROW
BEGIN
    UPDATE analytics_aggregations SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS ml_model_history_updated_at 
AFTER UPDATE ON ml_model_history
FOR EACH ROW
BEGIN
    UPDATE ml_model_history SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS anomaly_detection_results_updated_at 
AFTER UPDATE ON anomaly_detection_results
FOR EACH ROW
BEGIN
    UPDATE anomaly_detection_results SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS test_pattern_analysis_updated_at 
AFTER UPDATE ON test_pattern_analysis
FOR EACH ROW
BEGIN
    UPDATE test_pattern_analysis SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Trigger to automatically calculate prediction accuracy when actual values are set
CREATE TRIGGER IF NOT EXISTS ml_predictions_calculate_accuracy
AFTER UPDATE OF actual_value ON ml_predictions
FOR EACH ROW
WHEN NEW.actual_value IS NOT NULL AND OLD.actual_value IS NULL
BEGIN
    UPDATE ml_predictions 
    SET 
        prediction_error = ABS(NEW.predicted_value - NEW.actual_value),
        is_accurate = CASE 
            WHEN ABS(NEW.predicted_value - NEW.actual_value) <= NEW.accuracy_threshold THEN 1 
            ELSE 0 
        END,
        status = CASE 
            WHEN ABS(NEW.predicted_value - NEW.actual_value) <= NEW.accuracy_threshold THEN 'accurate'
            ELSE 'inaccurate'
        END
    WHERE id = NEW.id;
END;

-- Trigger to mark stale aggregations when new execution metrics are added
CREATE TRIGGER IF NOT EXISTS mark_stale_aggregations
AFTER INSERT ON test_execution_metrics
FOR EACH ROW
BEGIN
    -- Mark daily aggregations as stale for the execution date
    UPDATE analytics_aggregations 
    SET calculation_status = 'stale' 
    WHERE aggregation_type = 'daily' 
      AND calculation_status = 'completed'
      AND date(period_start) = date(NEW.collected_at);
      
    -- Mark weekly aggregations as stale for the execution week
    UPDATE analytics_aggregations 
    SET calculation_status = 'stale' 
    WHERE aggregation_type = 'weekly' 
      AND calculation_status = 'completed'
      AND NEW.collected_at BETWEEN period_start AND period_end;
END;

-- Trigger to automatically detect potential anomalies on new metrics
CREATE TRIGGER IF NOT EXISTS auto_anomaly_detection_trigger
AFTER INSERT ON test_execution_metrics
FOR EACH ROW
WHEN NEW.total_duration_ms > 0
BEGIN
    -- Insert anomaly detection result if execution time is significantly higher than average
    INSERT INTO anomaly_detection_results (
        target_type, target_id, detector_name, detector_version, 
        detection_algorithm, anomaly_score, is_anomaly, anomaly_type,
        anomaly_severity, time_of_occurrence, raw_data
    )
    SELECT 
        'test_execution',
        NEW.test_execution_id,
        'auto_performance_detector',
        '1.0',
        'statistical',
        -- Simple anomaly score based on deviation from recent average
        CASE 
            WHEN avg_duration > 0 THEN (NEW.total_duration_ms - avg_duration) / avg_duration
            ELSE 0
        END,
        CASE 
            WHEN avg_duration > 0 AND NEW.total_duration_ms > (avg_duration * 2) THEN 1 
            ELSE 0 
        END,
        'performance',
        CASE 
            WHEN avg_duration > 0 AND NEW.total_duration_ms > (avg_duration * 3) THEN 'high'
            WHEN avg_duration > 0 AND NEW.total_duration_ms > (avg_duration * 2) THEN 'medium'
            ELSE 'low'
        END,
        NEW.collected_at,
        json_object(
            'execution_time_ms', NEW.total_duration_ms,
            'recent_average_ms', avg_duration,
            'deviation_factor', CASE WHEN avg_duration > 0 THEN NEW.total_duration_ms / avg_duration ELSE 1 END
        )
    FROM (
        SELECT AVG(total_duration_ms) as avg_duration
        FROM test_execution_metrics 
        WHERE test_case_id = NEW.test_case_id 
          AND collected_at >= datetime('now', '-7 days')
          AND id != NEW.id
    )
    WHERE avg_duration > 0 AND NEW.total_duration_ms > (avg_duration * 1.5);
END;

-- ============================================================================
-- SAMPLE CONFIGURATION DATA
-- ============================================================================

-- ML model configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('ml_prediction_retention_days', '365', 'Retention period for ML predictions'),
('ml_model_accuracy_threshold', '0.80', 'Minimum accuracy threshold for production models'),
('anomaly_detection_enabled', 'true', 'Enable automatic anomaly detection'),
('anomaly_detection_threshold', '2.0', 'Standard deviation threshold for anomaly detection'),
('pattern_analysis_enabled', 'true', 'Enable automatic pattern analysis'),
('pattern_analysis_min_samples', '10', 'Minimum samples required for pattern analysis'),
('analytics_aggregation_schedule', '"0 2 * * *"', 'Cron schedule for analytics aggregation (daily at 2 AM)'),
('ml_training_schedule', '"0 1 * * 0"', 'Cron schedule for ML model retraining (weekly on Sunday at 1 AM)');

-- Analytics configuration
INSERT OR IGNORE INTO system_config (key, value, description) VALUES
('analytics_retention_daily', '90', 'Retention days for daily analytics aggregations'),
('analytics_retention_weekly', '365', 'Retention days for weekly analytics aggregations'),
('analytics_retention_monthly', '1095', 'Retention days for monthly analytics aggregations (3 years)'),
('performance_baseline_window_days', '30', 'Window for calculating performance baselines'),
('flaky_test_threshold', '0.8', 'Success rate threshold below which tests are marked as flaky'),
('execution_timeout_percentile', '95', 'Percentile used for execution timeout calculations');

-- Record migration completion
INSERT INTO system_config (key, value, description, updated_at) 
VALUES (
    'migration_007_applied', 
    'true', 
    'Day 7 Advanced Analytics & ML migration applied - Analytics tables and ML infrastructure',
    CURRENT_TIMESTAMP
);

-- Update schema version
UPDATE system_config 
SET value = '"1.6.0"', updated_at = CURRENT_TIMESTAMP
WHERE key = 'schema_version';

COMMIT;

-- ============================================================================
-- POST-MIGRATION OPTIMIZATION
-- ============================================================================

-- Analyze new tables for query optimization
ANALYZE test_execution_metrics;
ANALYZE ml_predictions;
ANALYZE analytics_aggregations;
ANALYZE ml_model_history;
ANALYZE anomaly_detection_results;
ANALYZE test_pattern_analysis;

-- Update statistics for all tables
ANALYZE;

-- Display completion message
SELECT 'Migration 007: Day 7 Advanced Analytics & ML completed successfully!' as message,
       'Added comprehensive analytics and machine learning infrastructure for test intelligence' as details,
       '6 new tables: test_execution_metrics, ml_predictions, analytics_aggregations, ml_model_history, anomaly_detection_results, test_pattern_analysis' as tables_added,
       'Performance indexes, views, and automated triggers configured' as features_enabled;