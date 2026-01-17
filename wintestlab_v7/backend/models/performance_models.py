"""
Performance monitoring and resource management models for WinTestLab v7.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, Text, JSON,
    ForeignKey, Enum, Index, CheckConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from core.database import Base


class MetricType(enum.Enum):
    """Types of performance metrics."""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    PROCESS = "process"
    CUSTOM = "custom"


class AlertLevel(enum.Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class AlertStatus(enum.Enum):
    """Alert status types."""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"


class ResourceType(enum.Enum):
    """Resource types for allocation."""
    CPU = "cpu"
    MEMORY = "memory"
    DISK = "disk"
    NETWORK = "network"
    PROCESS_SLOT = "process_slot"
    TEST_RUNNER = "test_runner"


class SystemHealthStatus(enum.Enum):
    """System health status levels."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CRITICAL = "critical"


class PerformanceMetric(Base):
    """Performance metrics collected from system monitoring."""
    
    __tablename__ = "performance_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    metric_type = Column(Enum(MetricType), nullable=False, index=True)
    metric_name = Column(String(100), nullable=False, index=True)
    metric_value = Column(Float, nullable=False)
    metric_unit = Column(String(20), nullable=True)
    source_component = Column(String(100), nullable=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=func.now(), index=True)
    tags = Column(JSON, nullable=True)
    extra_data = Column(JSON, nullable=True)
    
    # Relationships
    test_execution_id = Column(Integer, ForeignKey("test_executions.id"), nullable=True)
    
    __table_args__ = (
        Index('idx_metric_type_name_time', 'metric_type', 'metric_name', 'timestamp'),
        Index('idx_source_time', 'source_component', 'timestamp'),
    )


class ResourceUsage(Base):
    """Track resource usage over time."""
    
    __tablename__ = "resource_usage"
    
    id = Column(Integer, primary_key=True, index=True)
    resource_type = Column(Enum(ResourceType), nullable=False, index=True)
    resource_name = Column(String(100), nullable=False)
    used_amount = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)
    usage_percentage = Column(Float, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=func.now(), index=True)
    process_id = Column(Integer, nullable=True)
    process_name = Column(String(255), nullable=True)
    details = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_resource_type_time', 'resource_type', 'timestamp'),
        CheckConstraint('usage_percentage >= 0 AND usage_percentage <= 100', name='ck_resource_usage_percentage_range'),
    )


class PerformanceBaseline(Base):
    """Baseline performance metrics for comparison."""
    
    __tablename__ = "performance_baselines"
    
    id = Column(Integer, primary_key=True, index=True)
    baseline_name = Column(String(100), nullable=False, unique=True)
    metric_type = Column(Enum(MetricType), nullable=False)
    metric_name = Column(String(100), nullable=False)
    baseline_value = Column(Float, nullable=False)
    tolerance_percentage = Column(Float, nullable=False, default=10.0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=func.now(), onupdate=func.now())
    created_by = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    environment = Column(String(50), nullable=True)
    
    __table_args__ = (
        Index('idx_baseline_metric', 'metric_type', 'metric_name'),
    )


class SystemHealthSnapshot(Base):
    """Periodic system health snapshots."""
    
    __tablename__ = "system_health_snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=func.now(), index=True)
    overall_status = Column(Enum(SystemHealthStatus), nullable=False, index=True)
    cpu_usage = Column(Float, nullable=False)
    memory_usage = Column(Float, nullable=False)
    disk_usage = Column(Float, nullable=False)
    network_io = Column(Float, nullable=True)
    active_processes = Column(Integer, nullable=False)
    test_executions_running = Column(Integer, default=0)
    system_load = Column(Float, nullable=True)
    uptime_seconds = Column(Integer, nullable=True)
    temperature = Column(Float, nullable=True)
    health_score = Column(Float, nullable=False)  # 0-100
    details = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_health_status_time', 'overall_status', 'timestamp'),
        CheckConstraint('health_score >= 0 AND health_score <= 100', name='ck_system_health_snapshots_health_score_range'),
    )


class AlertThreshold(Base):
    """Configurable alert thresholds for metrics."""
    
    __tablename__ = "alert_thresholds"
    
    id = Column(Integer, primary_key=True, index=True)
    threshold_name = Column(String(100), nullable=False, unique=True)
    metric_type = Column(Enum(MetricType), nullable=False)
    metric_name = Column(String(100), nullable=False)
    warning_threshold = Column(Float, nullable=True)
    critical_threshold = Column(Float, nullable=True)
    emergency_threshold = Column(Float, nullable=True)
    threshold_operator = Column(String(10), nullable=False, default=">=")  # >=, <=, ==, !=
    is_enabled = Column(Boolean, default=True, nullable=False)
    cooldown_minutes = Column(Integer, default=5, nullable=False)
    escalation_minutes = Column(Integer, default=30, nullable=True)
    auto_resolve = Column(Boolean, default=True, nullable=False)
    notification_channels = Column(JSON, nullable=True)
    remediation_actions = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_threshold_metric', 'metric_type', 'metric_name'),
    )


class PerformanceAlert(Base):
    """Performance alerts and incidents."""
    
    __tablename__ = "performance_alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String(100), nullable=False, unique=True, index=True)
    threshold_id = Column(Integer, ForeignKey("alert_thresholds.id"), nullable=False)
    alert_level = Column(Enum(AlertLevel), nullable=False, index=True)
    status = Column(Enum(AlertStatus), nullable=False, default=AlertStatus.ACTIVE, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    metric_value = Column(Float, nullable=False)
    threshold_value = Column(Float, nullable=False)
    first_occurred = Column(DateTime(timezone=True), nullable=False, default=func.now())
    last_occurred = Column(DateTime(timezone=True), nullable=False, default=func.now())
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    acknowledged_by = Column(String(100), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(String(100), nullable=True)
    occurrence_count = Column(Integer, default=1, nullable=False)
    escalated = Column(Boolean, default=False, nullable=False)
    escalated_at = Column(DateTime(timezone=True), nullable=True)
    remediation_attempted = Column(Boolean, default=False, nullable=False)
    remediation_details = Column(JSON, nullable=True)
    extra_data = Column(JSON, nullable=True)
    
    # Relationships
    threshold = relationship("AlertThreshold", backref="alerts")
    
    __table_args__ = (
        Index('idx_alert_status_level', 'status', 'alert_level'),
        Index('idx_alert_time', 'first_occurred', 'last_occurred'),
    )


class ProcessMonitor(Base):
    """Monitor individual processes and their resource usage."""
    
    __tablename__ = "process_monitors"
    
    id = Column(Integer, primary_key=True, index=True)
    process_id = Column(Integer, nullable=False, index=True)
    process_name = Column(String(255), nullable=False, index=True)
    command_line = Column(Text, nullable=True)
    cpu_percent = Column(Float, nullable=False)
    memory_percent = Column(Float, nullable=False)
    memory_rss = Column(Integer, nullable=False)  # in bytes
    memory_vms = Column(Integer, nullable=False)  # in bytes
    disk_io_read = Column(Integer, nullable=True)  # in bytes
    disk_io_write = Column(Integer, nullable=True)  # in bytes
    network_io_sent = Column(Integer, nullable=True)  # in bytes
    network_io_recv = Column(Integer, nullable=True)  # in bytes
    thread_count = Column(Integer, nullable=True)
    file_descriptors = Column(Integer, nullable=True)
    status = Column(String(20), nullable=True)
    parent_pid = Column(Integer, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    monitored_at = Column(DateTime(timezone=True), nullable=False, default=func.now(), index=True)
    is_test_process = Column(Boolean, default=False, nullable=False)
    test_execution_id = Column(Integer, ForeignKey("test_executions.id"), nullable=True)
    tags = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_process_id_time', 'process_id', 'monitored_at'),
        Index('idx_process_name_time', 'process_name', 'monitored_at'),
    )


class OptimizationRecommendation(Base):
    """AI-generated optimization recommendations."""
    
    __tablename__ = "optimization_recommendations"
    
    id = Column(Integer, primary_key=True, index=True)
    recommendation_id = Column(String(100), nullable=False, unique=True)
    recommendation_type = Column(String(50), nullable=False, index=True)
    priority = Column(String(20), nullable=False, default="medium")  # low, medium, high, critical
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    problem_description = Column(Text, nullable=True)
    solution_steps = Column(JSON, nullable=True)
    expected_improvement = Column(String(255), nullable=True)
    effort_estimate = Column(String(50), nullable=True)
    risk_level = Column(String(20), nullable=False, default="low")
    affected_metrics = Column(JSON, nullable=True)
    baseline_values = Column(JSON, nullable=True)
    target_values = Column(JSON, nullable=True)
    implementation_status = Column(String(20), default="pending", nullable=False)
    implemented_at = Column(DateTime(timezone=True), nullable=True)
    implemented_by = Column(String(100), nullable=True)
    effectiveness_score = Column(Float, nullable=True)  # 0-100
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    extra_data = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_recommendation_type_priority', 'recommendation_type', 'priority'),
        Index('idx_implementation_status', 'implementation_status'),
    )


class ResourceReservation(Base):
    """Resource reservations for test executions and processes."""
    
    __tablename__ = "resource_reservations"
    
    id = Column(Integer, primary_key=True, index=True)
    reservation_id = Column(String(100), nullable=False, unique=True)
    resource_type = Column(Enum(ResourceType), nullable=False, index=True)
    resource_name = Column(String(100), nullable=False)
    reserved_amount = Column(Float, nullable=False)
    reserved_by = Column(String(100), nullable=False)
    reservation_purpose = Column(String(255), nullable=True)
    priority = Column(Integer, default=5, nullable=False)  # 1-10, 10 is highest
    status = Column(String(20), default="reserved", nullable=False)  # reserved, active, completed, cancelled
    created_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    starts_at = Column(DateTime(timezone=True), nullable=False)
    ends_at = Column(DateTime(timezone=True), nullable=True)
    released_at = Column(DateTime(timezone=True), nullable=True)
    test_execution_id = Column(Integer, ForeignKey("test_executions.id"), nullable=True)
    process_id = Column(Integer, nullable=True)
    auto_release = Column(Boolean, default=True, nullable=False)
    extra_data = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_reservation_type_status', 'resource_type', 'status'),
        Index('idx_reservation_time', 'starts_at', 'ends_at'),
        CheckConstraint('priority >= 1 AND priority <= 10', name='ck_resource_reservations_priority_range'),
    )


class PerformanceTestResult(Base):
    """Results from performance tests and benchmarks."""
    
    __tablename__ = "performance_test_results"
    
    id = Column(Integer, primary_key=True, index=True)
    test_execution_id = Column(Integer, ForeignKey("test_executions.id"), nullable=False)
    test_name = Column(String(255), nullable=False, index=True)
    test_type = Column(String(50), nullable=False)  # load, stress, volume, spike, endurance
    duration_seconds = Column(Float, nullable=False)
    throughput = Column(Float, nullable=True)  # operations per second
    response_time_avg = Column(Float, nullable=True)  # milliseconds
    response_time_p50 = Column(Float, nullable=True)
    response_time_p95 = Column(Float, nullable=True)
    response_time_p99 = Column(Float, nullable=True)
    error_rate = Column(Float, nullable=True)  # percentage
    resource_usage_peak = Column(JSON, nullable=True)
    resource_usage_avg = Column(JSON, nullable=True)
    baseline_comparison = Column(JSON, nullable=True)
    performance_score = Column(Float, nullable=True)  # 0-100
    passed = Column(Boolean, nullable=False)
    failure_reason = Column(Text, nullable=True)
    test_config = Column(JSON, nullable=True)
    environment_info = Column(JSON, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=False, default=func.now())
    metrics_snapshot_id = Column(Integer, ForeignKey("system_health_snapshots.id"), nullable=True)
    
    # Relationships
    metrics_snapshot = relationship("SystemHealthSnapshot", backref="performance_tests")
    
    __table_args__ = (
        Index('idx_test_name_type', 'test_name', 'test_type'),
        Index('idx_test_completion_time', 'completed_at'),
        CheckConstraint('duration_seconds > 0', name='ck_performance_test_results_duration_positive'),
        CheckConstraint('error_rate >= 0 AND error_rate <= 100', name='ck_performance_test_results_error_rate_range'),
    )