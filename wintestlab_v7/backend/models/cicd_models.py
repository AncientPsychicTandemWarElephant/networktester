"""
CI/CD Integration Models for WinTestLab v7

SQLAlchemy models for CI/CD integration, pipeline management, 
job queue processing, and build artifact storage.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, ForeignKey,
    JSON, Float, Index, CheckConstraint
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.ext.declarative import declarative_base

from core.database import Base


class CICDPlatform(Base):
    """CI/CD Platform configuration and management"""
    
    __tablename__ = "cicd_platforms"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    platform_type: Mapped[str] = mapped_column(String(50), nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    # Connection details
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    api_endpoint: Mapped[Optional[str]] = mapped_column(String(500))
    auth_type: Mapped[str] = mapped_column(String(50), nullable=False)
    auth_config: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    
    # Webhook configuration
    webhook_url: Mapped[Optional[str]] = mapped_column(String(500))
    webhook_secret: Mapped[Optional[str]] = mapped_column(String(255))
    
    # Capabilities
    supports_parallel_jobs: Mapped[bool] = mapped_column(Boolean, default=False)
    supports_test_reports: Mapped[bool] = mapped_column(Boolean, default=False)
    supports_artifacts: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Rate limiting
    rate_limit_per_hour: Mapped[Optional[int]] = mapped_column(Integer)
    concurrent_job_limit: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Status and health
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    health_status: Mapped[str] = mapped_column(String(20), default="unknown")
    last_health_check: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_successful_job: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    pipeline_configs: Mapped[list["PipelineConfig"]] = relationship("PipelineConfig", back_populates="platform")
    api_keys: Mapped[list["CICDApiKey"]] = relationship("CICDApiKey", back_populates="platform")
    
    # Indexes
    __table_args__ = (
        Index("idx_cicd_platforms_name", "name"),
        Index("idx_cicd_platforms_type", "platform_type"),
        Index("idx_cicd_platforms_active", "is_active"),
        Index("idx_cicd_platforms_health", "health_status"),
        CheckConstraint("platform_type IN ('jenkins', 'github', 'azure_devops', 'gitlab', 'circleci', 'aws_codebuild', 'custom')", name='ck_cicd_platforms_platform_type'),
        CheckConstraint("auth_type IN ('token', 'oauth', 'basic', 'certificate', 'ssh_key')", name='ck_cicd_platforms_auth_type'),
        CheckConstraint("health_status IN ('healthy', 'degraded', 'unhealthy', 'unknown')", name='ck_cicd_platforms_health_status')
    )


class PipelineConfig(Base):
    """Pipeline configuration and execution templates"""
    
    __tablename__ = "pipeline_configs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform_id: Mapped[int] = mapped_column(Integer, ForeignKey("cicd_platforms.id"), nullable=False)
    
    # Basic configuration
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    pipeline_type: Mapped[str] = mapped_column(String(50), nullable=False)
    
    # Pipeline definition
    config_data: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    environment_variables: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # Trigger configuration
    trigger_events: Mapped[list[str]] = mapped_column(JSON, default=list)
    trigger_branches: Mapped[list[str]] = mapped_column(JSON, default=list)
    trigger_paths: Mapped[Optional[list[str]]] = mapped_column(JSON)
    
    # Execution settings
    parallel_execution: Mapped[bool] = mapped_column(Boolean, default=False)
    max_parallel_jobs: Mapped[int] = mapped_column(Integer, default=1)
    timeout_minutes: Mapped[int] = mapped_column(Integer, default=60)
    retry_attempts: Mapped[int] = mapped_column(Integer, default=0)
    
    # Quality gates
    quality_gates: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    notification_settings: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_execution: Mapped[Optional[datetime]] = mapped_column(DateTime)
    success_rate: Mapped[Optional[float]] = mapped_column(Float)
    
    # Metadata
    created_by: Mapped[Optional[int]] = mapped_column(Integer)  # User ID
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    platform: Mapped["CICDPlatform"] = relationship("CICDPlatform", back_populates="pipeline_configs")
    executions: Mapped[list["PipelineExecution"]] = relationship("PipelineExecution", back_populates="pipeline_config")
    
    # Indexes
    __table_args__ = (
        Index("idx_pipeline_configs_platform", "platform_id"),
        Index("idx_pipeline_configs_name", "name"),
        Index("idx_pipeline_configs_type", "pipeline_type"),
        Index("idx_pipeline_configs_active", "is_active"),
        Index("idx_pipeline_configs_last_execution", "last_execution"),
        CheckConstraint("pipeline_type IN ('test_automation', 'build', 'deploy', 'security_scan', 'performance_test', 'custom')", name='ck_pipeline_configs_pipeline_type'),
        CheckConstraint("max_parallel_jobs > 0", name='ck_pipeline_configs_max_parallel_jobs_positive'),
        CheckConstraint("timeout_minutes > 0", name='ck_pipeline_configs_timeout_minutes_positive'),
        CheckConstraint("retry_attempts >= 0", name='ck_pipeline_configs_retry_attempts_non_negative')
    )


class JobQueue(Base):
    """Priority job queue for CI/CD pipeline execution"""
    
    __tablename__ = "job_queue"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Job identification
    job_type: Mapped[str] = mapped_column(String(50), nullable=False)
    job_name: Mapped[str] = mapped_column(String(300), nullable=False)
    job_id: Mapped[Optional[str]] = mapped_column(String(100))  # External job ID
    
    # Priority and scheduling
    priority: Mapped[int] = mapped_column(Integer, default=5)  # 1-10, 1 = highest
    scheduled_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Job data and configuration
    job_data: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    pipeline_config_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("pipeline_configs.id"))
    
    # Execution tracking
    status: Mapped[str] = mapped_column(String(20), default="pending")
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Retry and error handling
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    last_error: Mapped[Optional[str]] = mapped_column(Text)
    
    # Progress tracking
    progress_percentage: Mapped[Optional[int]] = mapped_column(Integer)
    current_step: Mapped[Optional[str]] = mapped_column(String(200))
    
    # Worker assignment
    worker_id: Mapped[Optional[str]] = mapped_column(String(100))
    worker_hostname: Mapped[Optional[str]] = mapped_column(String(200))
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    pipeline_config: Mapped[Optional["PipelineConfig"]] = relationship("PipelineConfig")
    
    # Indexes
    __table_args__ = (
        Index("idx_job_queue_status_priority", "status", "priority"),
        Index("idx_job_queue_type", "job_type"),
        Index("idx_job_queue_scheduled", "scheduled_time"),
        Index("idx_job_queue_worker", "worker_id"),
        Index("idx_job_queue_pipeline", "pipeline_config_id"),
        Index("idx_job_queue_created", "created_at"),
        CheckConstraint("status IN ('pending', 'running', 'completed', 'failed', 'cancelled', 'retrying')", name='ck_job_queue_status'),
        CheckConstraint("priority BETWEEN 1 AND 10", name='ck_job_queue_priority_range'),
        CheckConstraint("attempts >= 0", name='ck_job_queue_attempts_non_negative'),
        CheckConstraint("max_attempts >= 0", name='ck_job_queue_max_attempts_non_negative'),
        CheckConstraint("progress_percentage BETWEEN 0 AND 100", name='ck_job_queue_progress_percentage_range')
    )


class PipelineExecution(Base):
    """Pipeline execution tracking and results"""
    
    __tablename__ = "pipeline_executions"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pipeline_config_id: Mapped[int] = mapped_column(Integer, ForeignKey("pipeline_configs.id"), nullable=False)
    
    # Execution identification
    execution_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    external_execution_id: Mapped[Optional[str]] = mapped_column(String(200))
    
    # Trigger information
    trigger_type: Mapped[str] = mapped_column(String(50), nullable=False)
    trigger_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    
    # Source control information
    repository_url: Mapped[Optional[str]] = mapped_column(String(500))
    branch: Mapped[Optional[str]] = mapped_column(String(200))
    commit_hash: Mapped[Optional[str]] = mapped_column(String(100))
    commit_message: Mapped[Optional[str]] = mapped_column(Text)
    
    # Execution details
    status: Mapped[str] = mapped_column(String(20), default="pending")
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Results
    exit_code: Mapped[Optional[int]] = mapped_column(Integer)
    success: Mapped[Optional[bool]] = mapped_column(Boolean)
    test_results: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # Quality metrics
    tests_total: Mapped[Optional[int]] = mapped_column(Integer)
    tests_passed: Mapped[Optional[int]] = mapped_column(Integer)
    tests_failed: Mapped[Optional[int]] = mapped_column(Integer)
    tests_skipped: Mapped[Optional[int]] = mapped_column(Integer)
    coverage_percentage: Mapped[Optional[float]] = mapped_column(Float)
    
    # Environment and configuration
    environment: Mapped[Optional[str]] = mapped_column(String(50))
    environment_variables: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # Logs and artifacts
    logs_url: Mapped[Optional[str]] = mapped_column(String(500))
    artifacts_url: Mapped[Optional[str]] = mapped_column(String(500))
    
    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    error_details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    pipeline_config: Mapped["PipelineConfig"] = relationship("PipelineConfig", back_populates="executions")
    test_jobs: Mapped[list["TestExecutionJob"]] = relationship("TestExecutionJob", back_populates="pipeline_execution")
    artifacts: Mapped[list["BuildArtifact"]] = relationship("BuildArtifact", back_populates="pipeline_execution")
    
    # Indexes
    __table_args__ = (
        Index("idx_pipeline_executions_config", "pipeline_config_id"),
        Index("idx_pipeline_executions_status", "status"),
        Index("idx_pipeline_executions_started", "started_at"),
        Index("idx_pipeline_executions_trigger", "trigger_type"),
        Index("idx_pipeline_executions_branch", "branch"),
        Index("idx_pipeline_executions_success", "success"),
        CheckConstraint("status IN ('pending', 'running', 'completed', 'failed', 'cancelled', 'timeout')", name='ck_pipeline_executions_status'),
        CheckConstraint("trigger_type IN ('manual', 'push', 'pull_request', 'schedule', 'webhook', 'api')", name='ck_pipeline_executions_trigger_type'),
        CheckConstraint("tests_total >= 0", name='ck_pipeline_executions_tests_total_non_negative'),
        CheckConstraint("tests_passed >= 0", name='ck_pipeline_executions_tests_passed_non_negative'),
        CheckConstraint("tests_failed >= 0", name='ck_pipeline_executions_tests_failed_non_negative'),
        CheckConstraint("tests_skipped >= 0", name='ck_pipeline_executions_tests_skipped_non_negative'),
        CheckConstraint("coverage_percentage BETWEEN 0 AND 100", name='ck_pipeline_executions_coverage_percentage_range')
    )


class TestExecutionJob(Base):
    """Individual test execution job tracking within pipelines"""
    
    __tablename__ = "test_execution_jobs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pipeline_execution_id: Mapped[int] = mapped_column(Integer, ForeignKey("pipeline_executions.id"), nullable=False)
    
    # Job identification
    job_name: Mapped[str] = mapped_column(String(300), nullable=False)
    job_type: Mapped[str] = mapped_column(String(50), nullable=False)
    external_job_id: Mapped[Optional[str]] = mapped_column(String(200))
    
    # Test configuration
    test_suite: Mapped[Optional[str]] = mapped_column(String(200))
    test_environment: Mapped[Optional[str]] = mapped_column(String(100))
    test_parameters: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # Execution details
    status: Mapped[str] = mapped_column(String(20), default="pending")
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Results
    exit_code: Mapped[Optional[int]] = mapped_column(Integer)
    success: Mapped[Optional[bool]] = mapped_column(Boolean)
    
    # Test metrics
    tests_run: Mapped[Optional[int]] = mapped_column(Integer)
    tests_passed: Mapped[Optional[int]] = mapped_column(Integer)
    tests_failed: Mapped[Optional[int]] = mapped_column(Integer)
    tests_skipped: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Output and logs
    stdout_log: Mapped[Optional[str]] = mapped_column(Text)
    stderr_log: Mapped[Optional[str]] = mapped_column(Text)
    test_report_url: Mapped[Optional[str]] = mapped_column(String(500))
    
    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    pipeline_execution: Mapped["PipelineExecution"] = relationship("PipelineExecution", back_populates="test_jobs")
    
    # Indexes
    __table_args__ = (
        Index("idx_test_execution_jobs_pipeline", "pipeline_execution_id"),
        Index("idx_test_execution_jobs_status", "status"),
        Index("idx_test_execution_jobs_type", "job_type"),
        Index("idx_test_execution_jobs_suite", "test_suite"),
        Index("idx_test_execution_jobs_started", "started_at"),
        CheckConstraint("status IN ('pending', 'running', 'completed', 'failed', 'cancelled', 'timeout')", name='ck_test_execution_jobs_status'),
        CheckConstraint("job_type IN ('unit_test', 'integration_test', 'e2e_test', 'performance_test', 'security_test', 'smoke_test', 'regression_test')", name='ck_test_execution_jobs_job_type'),
        CheckConstraint("tests_run >= 0", name='ck_test_execution_jobs_tests_run_non_negative'),
        CheckConstraint("tests_passed >= 0", name='ck_test_execution_jobs_tests_passed_non_negative'),
        CheckConstraint("tests_failed >= 0", name='ck_test_execution_jobs_tests_failed_non_negative'),
        CheckConstraint("tests_skipped >= 0", name='ck_test_execution_jobs_tests_skipped_non_negative'),
        CheckConstraint("retry_count >= 0", name='ck_test_execution_jobs_retry_count_non_negative')
    )


class WebhookEvent(Base):
    """Webhook event processing and tracking"""
    
    __tablename__ = "webhook_events"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("cicd_platforms.id"))
    
    # Event identification
    event_id: Mapped[Optional[str]] = mapped_column(String(100))
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_platform: Mapped[str] = mapped_column(String(50), nullable=False)
    
    # Request details
    source_ip: Mapped[Optional[str]] = mapped_column(String(45))  # IPv6 support
    user_agent: Mapped[Optional[str]] = mapped_column(String(500))
    headers: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # Payload and processing
    payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    signature: Mapped[Optional[str]] = mapped_column(String(255))
    signature_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Processing status
    processing_status: Mapped[str] = mapped_column(String(20), default="pending")
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    processing_duration_ms: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Results
    pipeline_triggered: Mapped[bool] = mapped_column(Boolean, default=False)
    pipeline_execution_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("pipeline_executions.id"))
    job_created: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Error tracking
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Deduplication
    deduplication_key: Mapped[Optional[str]] = mapped_column(String(255))
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    original_event_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("webhook_events.id"))
    
    # Metadata
    received_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    platform: Mapped[Optional["CICDPlatform"]] = relationship("CICDPlatform")
    pipeline_execution: Mapped[Optional["PipelineExecution"]] = relationship("PipelineExecution")
    original_event: Mapped[Optional["WebhookEvent"]] = relationship("WebhookEvent", remote_side=[id])
    
    # Indexes
    __table_args__ = (
        Index("idx_webhook_events_platform", "platform_id"),
        Index("idx_webhook_events_type", "event_type"),
        Index("idx_webhook_events_status", "processing_status"),
        Index("idx_webhook_events_received", "received_at"),
        Index("idx_webhook_events_dedup", "deduplication_key"),
        Index("idx_webhook_events_signature", "signature_verified"),
        CheckConstraint("processing_status IN ('pending', 'processing', 'completed', 'failed', 'ignored')", name='ck_webhook_events_processing_status'),
        CheckConstraint("event_type IN ('push', 'pull_request', 'build_completed', 'deployment', 'release', 'ping', 'custom')", name='ck_webhook_events_event_type'),
        CheckConstraint("retry_count >= 0", name='ck_webhook_events_retry_count_non_negative')
    )


class BuildArtifact(Base):
    """Build artifact storage and management"""
    
    __tablename__ = "build_artifacts"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pipeline_execution_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("pipeline_executions.id"))
    
    # Artifact identification
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(300))
    artifact_type: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[Optional[str]] = mapped_column(String(100))
    
    # File information
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_name: Mapped[str] = mapped_column(String(300), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Storage details
    storage_backend: Mapped[str] = mapped_column(String(50), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    storage_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # Checksums and verification
    md5_hash: Mapped[Optional[str]] = mapped_column(String(32))
    sha256_hash: Mapped[Optional[str]] = mapped_column(String(64))
    
    # Access and lifecycle
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    last_accessed: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Retention and cleanup
    retention_days: Mapped[Optional[int]] = mapped_column(Integer)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Build context
    build_number: Mapped[Optional[str]] = mapped_column(String(100))
    branch: Mapped[Optional[str]] = mapped_column(String(200))
    commit_hash: Mapped[Optional[str]] = mapped_column(String(100))
    
    # Tags and metadata
    tags: Mapped[Optional[list[str]]] = mapped_column(JSON)
    description: Mapped[Optional[str]] = mapped_column(Text)
    artifact_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    pipeline_execution: Mapped[Optional["PipelineExecution"]] = relationship("PipelineExecution", back_populates="artifacts")
    
    # Indexes
    __table_args__ = (
        Index("idx_build_artifacts_pipeline", "pipeline_execution_id"),
        Index("idx_build_artifacts_type", "artifact_type"),
        Index("idx_build_artifacts_name", "name"),
        Index("idx_build_artifacts_created", "created_at"),
        Index("idx_build_artifacts_expires", "expires_at"),
        Index("idx_build_artifacts_archived", "archived"),
        Index("idx_build_artifacts_hash", "sha256_hash"),
        CheckConstraint("artifact_type IN ('binary', 'test_report', 'coverage_report', 'logs', 'documentation', 'container_image', 'package', 'custom')", name='ck_build_artifacts_artifact_type'),
        CheckConstraint("storage_backend IN ('local', 's3', 'azure_blob', 'gcs', 'ftp', 'custom')", name='ck_build_artifacts_storage_backend'),
        CheckConstraint("file_size_bytes >= 0", name='ck_build_artifacts_file_size_bytes_non_negative'),
        CheckConstraint("download_count >= 0", name='ck_build_artifacts_download_count_non_negative'),
        CheckConstraint("retention_days > 0", name='ck_build_artifacts_retention_days_positive')
    )


class CICDApiKey(Base):
    """Secure API key storage for CI/CD platform authentication"""
    
    __tablename__ = "cicd_api_keys"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform_id: Mapped[int] = mapped_column(Integer, ForeignKey("cicd_platforms.id"), nullable=False)
    
    # Key identification
    key_name: Mapped[str] = mapped_column(String(100), nullable=False)
    key_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    # Encrypted key data
    key_data_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    encryption_method: Mapped[str] = mapped_column(String(50), default="AES-256-GCM")
    key_salt: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Key metadata
    key_permissions: Mapped[Optional[list[str]]] = mapped_column(JSON)
    key_scopes: Mapped[Optional[list[str]]] = mapped_column(JSON)
    
    # Lifecycle management
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Rotation and security
    last_rotated_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    rotation_schedule_days: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Access tracking
    created_by: Mapped[Optional[int]] = mapped_column(Integer)  # User ID
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    platform: Mapped["CICDPlatform"] = relationship("CICDPlatform", back_populates="api_keys")
    
    # Indexes
    __table_args__ = (
        Index("idx_cicd_api_keys_platform", "platform_id"),
        Index("idx_cicd_api_keys_name", "key_name"),
        Index("idx_cicd_api_keys_active", "is_active"),
        Index("idx_cicd_api_keys_expires", "expires_at"),
        Index("idx_cicd_api_keys_last_used", "last_used_at"),
        CheckConstraint("key_type IN ('api_token', 'oauth_token', 'ssh_key', 'certificate', 'webhook_secret')", name='ck_cicd_api_keys_key_type'),
        CheckConstraint("usage_count >= 0", name='ck_cicd_api_keys_usage_count_non_negative'),
        CheckConstraint("rotation_schedule_days > 0", name='ck_cicd_api_keys_rotation_schedule_days_positive')
    )