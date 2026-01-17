"""
WinTestLab v7 - Test Management Models
Core test management models for WinTestLab v7 system.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON, Float
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

from core.database import Base


class TestPlan(Base):
    """Test plan model"""
    __tablename__ = "test_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    version = Column(String(50), default="1.0")
    
    # Test plan metadata
    status = Column(String(50), default="draft", index=True)
    priority = Column(String(20), default="normal")
    
    # Ownership and assignment
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"))
    
    # Scheduling
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    estimated_duration_hours = Column(Float)
    
    # Configuration
    environment = Column(String(100))
    test_data_location = Column(String(500))
    prerequisites = Column(Text)
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])
    assignee = relationship("User", foreign_keys=[assigned_to])
    test_cases = relationship("TestCase", back_populates="test_plan", cascade="all, delete-orphan")
    executions = relationship("TestExecution", back_populates="test_plan", cascade="all, delete-orphan")
    
    # Real-time collaboration relationships
    activities = relationship("ActivityFeed", foreign_keys="ActivityFeed.project_id", back_populates="project")
    comments = relationship("TestComment", foreign_keys="TestComment.test_plan_id", cascade="all, delete-orphan")
    messages = relationship("Message", foreign_keys="Message.test_plan_id", cascade="all, delete-orphan")


class TestCase(Base):
    """Test case model"""
    __tablename__ = "test_cases"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    
    # Test case details
    test_plan_id = Column(Integer, ForeignKey("test_plans.id"), nullable=False, index=True)
    test_type = Column(String(50), default="functional")
    priority = Column(String(20), default="normal")
    
    # Test steps and expected results
    preconditions = Column(Text)
    test_steps = Column(Text)  # JSON array of steps
    expected_results = Column(Text)
    test_data = Column(Text)
    
    # Automation
    is_automated = Column(Boolean, default=False)
    automation_script = Column(String(500))
    automation_framework = Column(String(100))
    
    # Status and assignment
    status = Column(String(50), default="draft", index=True)
    assigned_to = Column(Integer, ForeignKey("users.id"))
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Execution metadata
    estimated_duration_minutes = Column(Integer)
    complexity = Column(String(20), default="medium")
    
    # Tags and categories
    tags = Column(Text)  # JSON array
    category = Column(String(100))
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    test_plan = relationship("TestPlan", back_populates="test_cases")
    creator = relationship("User", foreign_keys=[created_by])
    assignee = relationship("User", foreign_keys=[assigned_to])
    executions = relationship("TestExecution", back_populates="test_case", cascade="all, delete-orphan")
    results = relationship("TestResult", back_populates="test_case", cascade="all, delete-orphan")
    
    # Real-time collaboration relationships
    comments = relationship("TestComment", foreign_keys="TestComment.test_case_id", cascade="all, delete-orphan")
    messages = relationship("Message", foreign_keys="Message.test_case_id", cascade="all, delete-orphan")


class TestExecution(Base):
    """Test execution model"""
    __tablename__ = "test_executions"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Execution context
    test_plan_id = Column(Integer, ForeignKey("test_plans.id"), nullable=False, index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), index=True)
    
    # Execution details
    status = Column(String(50), default="pending", index=True)
    executed_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    execution_type = Column(String(50), default="manual")
    
    # Timing
    started_at = Column(DateTime, index=True)
    completed_at = Column(DateTime)
    duration_ms = Column(Integer)
    estimated_duration_ms = Column(Integer)
    
    # Environment and configuration
    environment = Column(String(100))
    browser_name = Column(String(50))
    browser_version = Column(String(50))
    os_name = Column(String(50))
    os_version = Column(String(50))
    
    # Execution results
    result = Column(String(50), index=True)  # passed, failed, skipped, blocked
    error_message = Column(Text)
    failure_reason = Column(Text)
    
    # Artifacts and evidence
    logs_location = Column(String(500))
    screenshots_location = Column(String(500))
    video_location = Column(String(500))
    
    # Automation details
    automation_run_id = Column(String(255))
    automation_tool = Column(String(100))
    automation_logs = Column(Text)
    
    # Progress tracking
    progress_percentage = Column(Float, default=0.0)
    current_step = Column(Integer, default=0)
    total_steps = Column(Integer, default=1)
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    test_plan = relationship("TestPlan", back_populates="executions")
    test_case = relationship("TestCase", back_populates="executions")
    executor = relationship("User", foreign_keys=[executed_by])
    results = relationship("TestResult", back_populates="execution", cascade="all, delete-orphan")
    
    # Real-time collaboration relationships
    comments = relationship("TestComment", foreign_keys="TestComment.test_execution_id", cascade="all, delete-orphan")
    messages = relationship("Message", foreign_keys="Message.test_execution_id", cascade="all, delete-orphan")


class TestResult(Base):
    """Test result model"""
    __tablename__ = "test_results"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Result context
    test_execution_id = Column(Integer, ForeignKey("test_executions.id"), nullable=False, index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), nullable=False, index=True)
    
    # Result details
    status = Column(String(50), nullable=False, index=True)  # passed, failed, skipped, blocked
    result_message = Column(Text)
    error_details = Column(Text)
    
    # Execution metrics
    execution_time_ms = Column(Integer)
    step_number = Column(Integer)
    step_name = Column(String(255))
    
    # Evidence and artifacts
    screenshot_path = Column(String(500))
    log_entries = Column(Text)  # JSON array
    performance_metrics = Column(Text)  # JSON object
    
    # Verification details
    expected_value = Column(String(1000))
    actual_value = Column(String(1000))
    verification_method = Column(String(100))
    
    # Automation details
    automation_element_id = Column(String(255))
    automation_action = Column(String(100))
    automation_data = Column(Text)  # JSON object
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    execution = relationship("TestExecution", back_populates="results")
    test_case = relationship("TestCase", back_populates="results")
    
    # Real-time collaboration relationships
    comments = relationship("TestComment", foreign_keys="TestComment.test_result_id", cascade="all, delete-orphan")


class TestDefect(Base):
    """Test defect/bug tracking model"""
    __tablename__ = "test_defects"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Defect identification
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String(20), default="medium", index=True)
    priority = Column(String(20), default="normal", index=True)
    
    # Defect context
    test_execution_id = Column(Integer, ForeignKey("test_executions.id"), index=True)
    test_case_id = Column(Integer, ForeignKey("test_cases.id"), index=True)
    
    # Status tracking
    status = Column(String(50), default="open", index=True)
    reported_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"))
    
    # Environment details
    environment = Column(String(100))
    browser_info = Column(String(255))
    os_info = Column(String(255))
    
    # Reproduction details
    steps_to_reproduce = Column(Text)
    expected_behavior = Column(Text)
    actual_behavior = Column(Text)
    
    # Resolution details
    resolution = Column(String(50))
    resolution_notes = Column(Text)
    resolved_by = Column(Integer, ForeignKey("users.id"))
    resolved_at = Column(DateTime)
    
    # External tracking
    external_id = Column(String(100))  # Jira, GitHub issue, etc.
    external_url = Column(String(500))
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    reporter = relationship("User", foreign_keys=[reported_by])
    assignee = relationship("User", foreign_keys=[assigned_to])
    resolver = relationship("User", foreign_keys=[resolved_by])
    test_execution = relationship("TestExecution")
    test_case = relationship("TestCase")


class TestEnvironment(Base):
    """Test environment configuration model"""
    __tablename__ = "test_environments"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Environment identification
    name = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(Text)
    environment_type = Column(String(50), default="test")  # dev, test, staging, prod
    
    # Environment status
    status = Column(String(50), default="available", index=True)
    is_active = Column(Boolean, default=True)
    
    # Configuration
    base_url = Column(String(500))
    database_connection = Column(String(500))
    api_endpoints = Column(Text)  # JSON object
    
    # Browser configurations
    supported_browsers = Column(Text)  # JSON array
    default_browser = Column(String(50), default="chrome")
    
    # Access and credentials
    access_credentials = Column(Text)  # Encrypted JSON
    vpn_required = Column(Boolean, default=False)
    
    # Maintenance
    maintenance_window = Column(String(100))
    backup_schedule = Column(String(100))
    
    # Ownership
    owner = Column(Integer, ForeignKey("users.id"))
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_health_check = Column(DateTime)
    
    # Relationships
    environment_owner = relationship("User", foreign_keys=[owner])
    creator = relationship("User", foreign_keys=[created_by])


# System configuration model for storing application settings
class SystemConfig(Base):
    """System configuration and settings"""
    __tablename__ = "system_config"
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)
    description = Column(Text)
    
    # Configuration metadata
    config_type = Column(String(50), default="string")  # string, json, boolean, integer
    is_encrypted = Column(Boolean, default=False)
    is_public = Column(Boolean, default=True)  # Can be read by non-admin users
    
    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("users.id"))
    
    # Relationships
    creator = relationship("User", foreign_keys=[created_by])