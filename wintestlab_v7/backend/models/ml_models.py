"""
ML Analytics models for WinTestLab v7 Day 7.
SQLAlchemy models for machine learning and analytics tables.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Text, Boolean, 
    ForeignKey, Index, CheckConstraint, JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from core.database import Base


class TestExecutionMetric(Base):
    """Test execution metrics for ML analysis."""
    __tablename__ = "test_execution_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(Integer, ForeignKey("test_executions.id"), nullable=False, index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), nullable=False, index=True)
    
    # Performance metrics
    duration_ms = Column(Integer, nullable=False)
    cpu_usage_percent = Column(Float)
    memory_usage_mb = Column(Float)
    network_requests_count = Column(Integer)
    
    # Test characteristics
    test_complexity_score = Column(Float)  # 0.0-1.0 complexity measure
    step_count = Column(Integer)
    assertion_count = Column(Integer)
    retry_count = Column(Integer, default=0)
    
    # Environment factors
    browser_type = Column(String(50))
    browser_version = Column(String(50))
    viewport_width = Column(Integer)
    viewport_height = Column(Integer)
    
    # Feature vector for ML (JSON format)
    feature_vector = Column(JSON)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Indexes
    __table_args__ = (
        Index('ix_metrics_execution_case', 'execution_id', 'test_case_id'),
        Index('ix_metrics_duration', 'duration_ms'),
        Index('ix_metrics_created', 'created_at'),
    )


class MLPrediction(Base):
    """ML model predictions for test outcomes."""
    __tablename__ = "ml_predictions"
    
    id = Column(Integer, primary_key=True, index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), nullable=False, index=True)
    execution_id = Column(Integer, ForeignKey("test_executions.id"), index=True)
    
    # Prediction details
    model_name = Column(String(100), nullable=False, index=True)
    model_version = Column(String(50), nullable=False)
    prediction_type = Column(
        String(50), 
        nullable=False,
        index=True
    )  # 'failure_risk', 'duration_estimate', 'success_probability'
    
    # Predictions
    predicted_value = Column(Float, nullable=False)
    confidence_score = Column(Float, CheckConstraint('confidence_score BETWEEN 0.0 AND 1.0', name='ck_ml_prediction_confidence'))
    predicted_duration_ms = Column(Integer)
    predicted_success_probability = Column(Float, CheckConstraint('predicted_success_probability BETWEEN 0.0 AND 1.0', name='ck_ml_prediction_success_prob'))
    
    # Model input features
    input_features = Column(JSON)
    
    # Validation (when actual result is available)
    actual_value = Column(Float)
    actual_duration_ms = Column(Integer)
    actual_success = Column(Boolean)
    prediction_accuracy = Column(Float)
    
    # Timestamps
    predicted_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    validated_at = Column(DateTime(timezone=True))
    
    # Indexes
    __table_args__ = (
        Index('ix_predictions_model_type', 'model_name', 'prediction_type'),
        Index('ix_predictions_accuracy', 'prediction_accuracy'),
    )


class AnalyticsAggregation(Base):
    """Pre-computed analytics aggregations for dashboards."""
    __tablename__ = "analytics_aggregations"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Aggregation metadata
    metric_name = Column(String(100), nullable=False, index=True)
    aggregation_type = Column(
        String(50), 
        nullable=False,
        index=True
    )  # 'daily', 'weekly', 'monthly', 'test_plan', 'environment'
    aggregation_key = Column(String(200), nullable=False, index=True)  # e.g., 'test_plan_123', '2024-01-01'
    
    # Aggregated values
    total_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    avg_duration_ms = Column(Float)
    median_duration_ms = Column(Float)
    p95_duration_ms = Column(Float)
    
    # Additional metrics
    success_rate = Column(Float, CheckConstraint('success_rate BETWEEN 0.0 AND 1.0', name='ck_analytics_success_rate'))
    trend_direction = Column(String(20))  # 'improving', 'declining', 'stable'
    trend_score = Column(Float)
    
    # Detailed metrics (JSON format)
    detailed_metrics = Column(JSON)
    
    # Time period
    period_start = Column(DateTime(timezone=True), nullable=False, index=True)
    period_end = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # Timestamps
    computed_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), index=True)
    
    # Indexes
    __table_args__ = (
        Index('ix_aggregations_metric_key', 'metric_name', 'aggregation_key'),
        Index('ix_aggregations_period', 'period_start', 'period_end'),
        Index('ix_aggregations_expires', 'expires_at'),
    )


class MLModelHistory(Base):
    """History of ML model training and performance."""
    __tablename__ = "ml_model_history"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Model identification
    model_name = Column(String(100), nullable=False, index=True)
    model_version = Column(String(50), nullable=False)
    model_type = Column(String(50), nullable=False)  # 'RandomForest', 'LinearRegression', etc.
    
    # Training details
    training_data_size = Column(Integer, nullable=False)
    training_features = Column(JSON)  # List of feature names
    hyperparameters = Column(JSON)
    
    # Performance metrics
    accuracy_score = Column(Float)
    precision_score = Column(Float)
    recall_score = Column(Float)
    f1_score = Column(Float)
    mean_squared_error = Column(Float)
    r2_score = Column(Float)
    
    # Cross-validation results
    cv_scores = Column(JSON)
    cv_mean = Column(Float)
    cv_std = Column(Float)
    
    # Model status
    is_active = Column(Boolean, default=False, index=True)
    is_production = Column(Boolean, default=False, index=True)
    
    # File paths (for model serialization)
    model_file_path = Column(String(500))
    feature_scaler_path = Column(String(500))
    
    # Timestamps
    trained_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    deployed_at = Column(DateTime(timezone=True))
    retired_at = Column(DateTime(timezone=True))
    
    # Indexes
    __table_args__ = (
        Index('ix_model_history_name_version', 'model_name', 'model_version'),
        Index('ix_model_history_active', 'is_active', 'is_production'),
    )


class AnomalyDetectionResult(Base):
    """Results from anomaly detection algorithms."""
    __tablename__ = "anomaly_detection_results"
    
    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(Integer, ForeignKey("test_executions.id"), index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), index=True)
    
    # Anomaly detection details
    detector_name = Column(String(100), nullable=False, index=True)
    detector_version = Column(String(50))
    
    # Anomaly assessment
    is_anomaly = Column(Boolean, nullable=False, index=True)
    anomaly_score = Column(Float, nullable=False)  # Higher = more anomalous
    confidence_level = Column(Float, CheckConstraint('confidence_level BETWEEN 0.0 AND 1.0', name='ck_anomaly_confidence'))
    
    # Anomaly characteristics
    anomaly_type = Column(String(100))  # 'performance', 'behavior', 'pattern', 'environment'
    anomaly_description = Column(Text)
    affected_metrics = Column(JSON)  # List of metric names that were anomalous
    
    # Context data
    baseline_data = Column(JSON)
    observed_data = Column(JSON)
    deviation_magnitude = Column(Float)
    
    # Investigation status
    investigation_status = Column(
        String(50), 
        default='pending',
        index=True
    )  # 'pending', 'investigating', 'confirmed', 'false_positive', 'resolved'
    investigation_notes = Column(Text)
    investigated_by = Column(Integer, ForeignKey("users.id"))
    
    # Timestamps
    detected_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    investigated_at = Column(DateTime(timezone=True))
    resolved_at = Column(DateTime(timezone=True))
    
    # Indexes
    __table_args__ = (
        Index('ix_anomalies_detector_type', 'detector_name', 'anomaly_type'),
        Index('ix_anomalies_status', 'investigation_status'),
        Index('ix_anomalies_severity', 'is_anomaly', 'anomaly_score'),
    )


class TestPatternAnalysis(Base):
    """Results from test pattern recognition and clustering."""
    __tablename__ = "test_pattern_analysis"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Analysis metadata
    analysis_name = Column(String(100), nullable=False, index=True)
    analysis_type = Column(
        String(50), 
        nullable=False,
        index=True
    )  # 'clustering', 'sequence_analysis', 'correlation_analysis'
    algorithm_used = Column(String(100))
    
    # Data scope
    test_plan_ids = Column(JSON)  # List of test plan IDs analyzed
    date_range_start = Column(DateTime(timezone=True), index=True)
    date_range_end = Column(DateTime(timezone=True), index=True)
    sample_size = Column(Integer)
    
    # Pattern results
    patterns_found = Column(JSON)  # Detailed pattern information
    cluster_assignments = Column(JSON)  # Test case ID -> cluster mappings
    pattern_strength = Column(Float)  # Statistical strength of patterns
    significance_level = Column(Float)
    
    # Insights and recommendations
    key_insights = Column(JSON)
    recommendations = Column(JSON)
    risk_factors = Column(JSON)
    optimization_opportunities = Column(JSON)
    
    # Analysis quality metrics
    confidence_score = Column(Float, CheckConstraint('confidence_score BETWEEN 0.0 AND 1.0', name='ck_pattern_confidence'))
    statistical_power = Column(Float)
    data_quality_score = Column(Float)
    
    # Status and lifecycle
    status = Column(
        String(50), 
        default='completed',
        index=True
    )  # 'running', 'completed', 'failed', 'archived'
    
    # Timestamps
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    archived_at = Column(DateTime(timezone=True))
    
    # Indexes
    __table_args__ = (
        Index('ix_patterns_analysis_type', 'analysis_type', 'status'),
        Index('ix_patterns_date_range', 'date_range_start', 'date_range_end'),
        Index('ix_patterns_confidence', 'confidence_score'),
    )


class MLFeatureVector(Base):
    """Stored feature vectors for ML models."""
    __tablename__ = "ml_feature_vectors"
    
    id = Column(Integer, primary_key=True, index=True)
    execution_id = Column(Integer, ForeignKey("test_executions.id"), index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), nullable=False, index=True)
    
    # Feature vector metadata
    feature_set_name = Column(String(100), nullable=False, index=True)
    feature_set_version = Column(String(50), nullable=False)
    
    # Raw features
    raw_features = Column(JSON, nullable=False)
    
    # Processed features (normalized, scaled, etc.)
    processed_features = Column(JSON)
    
    # Feature statistics
    feature_count = Column(Integer)
    missing_features = Column(JSON)  # List of missing feature names
    feature_quality_score = Column(Float)
    
    # Processing metadata
    processing_pipeline = Column(JSON)  # Steps used to process features
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Indexes
    __table_args__ = (
        Index('ix_features_set_version', 'feature_set_name', 'feature_set_version'),
        Index('ix_features_test_case', 'test_case_id', 'created_at'),
    )