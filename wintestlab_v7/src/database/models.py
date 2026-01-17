"""
WinTestLab v7.0 - Database Models
SQLite-based ORM models for Windows desktop application
"""

import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)

class TestStatus(Enum):
    """Test execution status"""
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PASSED = "passed"
    SKIPPED = "skipped"
    ERROR = "error"

class TestType(Enum):
    """Test type classification"""
    UNIT = "UNIT"
    INTEGRATION = "INTEGRATION"
    E2E = "E2E"
    PERFORMANCE = "PERFORMANCE"

class UserRole(Enum):
    """User role types"""
    USER = "user"
    ADMIN = "admin"

@dataclass
class User:
    """User model for desktop application"""
    id: Optional[int] = None
    username: str = ""
    email: Optional[str] = None
    full_name: Optional[str] = None
    password_hash: Optional[str] = None
    role: UserRole = UserRole.USER
    is_active: bool = True
    last_login: Optional[datetime] = None
    preferences: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'password_hash': self.password_hash,
            'role': self.role.value,
            'is_active': 1 if self.is_active else 0,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'preferences': json.dumps(self.preferences),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'User':
        """Create User from database row"""
        return cls(
            id=row['id'],
            username=row['username'],
            email=row['email'],
            full_name=row['full_name'],
            password_hash=row['password_hash'],
            role=UserRole(row['role']),
            is_active=bool(row['is_active']),
            last_login=datetime.fromisoformat(row['last_login']) if row['last_login'] else None,
            preferences=json.loads(row['preferences']) if row['preferences'] else {},
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
        )

@dataclass
class Project:
    """Project model - equivalent to test_plans in schema"""
    id: Optional[int] = None
    name: str = ""
    description: Optional[str] = None
    test_type: TestType = TestType.UNIT
    status: TestStatus = TestStatus.DRAFT
    config: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'test_type': self.test_type.value,
            'status': self.status.value,
            'config': json.dumps(self.config),
            'tags': ','.join(self.tags) if self.tags else None,
            'created_by': self.created_by,
            'updated_by': self.updated_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'deleted_at': self.deleted_at.isoformat() if self.deleted_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'Project':
        """Create Project from database row"""
        return cls(
            id=row['id'],
            name=row['name'],
            description=row['description'],
            test_type=TestType(row['test_type']),
            status=TestStatus(row['status']),
            config=json.loads(row['config']) if row['config'] else {},
            tags=row['tags'].split(',') if row['tags'] else [],
            created_by=row['created_by'],
            updated_by=row['updated_by'],
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None,
            deleted_at=datetime.fromisoformat(row['deleted_at']) if row['deleted_at'] else None
        )

@dataclass
class TestSuite:
    """TestSuite model - equivalent to environments in schema"""
    id: Optional[int] = None
    name: str = ""
    suite_type: str = "development"  # development, staging, production
    base_url: Optional[str] = None
    config: Dict[str, Any] = field(default_factory=dict)
    is_active: bool = True
    created_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.suite_type,
            'base_url': self.base_url,
            'config': json.dumps(self.config),
            'is_active': 1 if self.is_active else 0,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'TestSuite':
        """Create TestSuite from database row"""
        return cls(
            id=row['id'],
            name=row['name'],
            suite_type=row['type'],
            base_url=row['base_url'],
            config=json.loads(row['config']) if row['config'] else {},
            is_active=bool(row['is_active']),
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None
        )

@dataclass
class TestCase:
    """TestCase model"""
    id: Optional[int] = None
    test_plan_id: int = 0
    name: str = ""
    description: Optional[str] = None
    priority: int = 5  # 1-10 scale
    estimated_duration: Optional[int] = None  # seconds
    preconditions: Dict[str, Any] = field(default_factory=dict)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    expected_results: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    is_automated: bool = False
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'test_plan_id': self.test_plan_id,
            'name': self.name,
            'description': self.description,
            'priority': self.priority,
            'estimated_duration': self.estimated_duration,
            'preconditions': json.dumps(self.preconditions),
            'steps': json.dumps(self.steps),
            'expected_results': json.dumps(self.expected_results),
            'tags': ','.join(self.tags) if self.tags else None,
            'is_automated': 1 if self.is_automated else 0,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'TestCase':
        """Create TestCase from database row"""
        return cls(
            id=row['id'],
            test_plan_id=row['test_plan_id'],
            name=row['name'],
            description=row['description'],
            priority=row['priority'],
            estimated_duration=row['estimated_duration'],
            preconditions=json.loads(row['preconditions']) if row['preconditions'] else {},
            steps=json.loads(row['steps']) if row['steps'] else [],
            expected_results=json.loads(row['expected_results']) if row['expected_results'] else {},
            tags=row['tags'].split(',') if row['tags'] else [],
            is_automated=bool(row['is_automated']),
            created_by=row['created_by'],
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
        )

@dataclass
class Test:
    """Test model - represents test_executions"""
    id: Optional[int] = None
    test_plan_id: int = 0
    environment_id: Optional[int] = None
    status: TestStatus = TestStatus.PENDING
    trigger_type: Optional[str] = None  # manual, scheduled, api
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    config: Dict[str, Any] = field(default_factory=dict)
    executed_by: Optional[int] = None
    created_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'test_plan_id': self.test_plan_id,
            'environment_id': self.environment_id,
            'status': self.status.value,
            'trigger_type': self.trigger_type,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'duration_ms': self.duration_ms,
            'config': json.dumps(self.config),
            'executed_by': self.executed_by,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'Test':
        """Create Test from database row"""
        return cls(
            id=row['id'],
            test_plan_id=row['test_plan_id'],
            environment_id=row['environment_id'],
            status=TestStatus(row['status']),
            trigger_type=row['trigger_type'],
            started_at=datetime.fromisoformat(row['started_at']) if row['started_at'] else None,
            completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None,
            duration_ms=row['duration_ms'],
            config=json.loads(row['config']) if row['config'] else {},
            executed_by=row['executed_by'],
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None
        )

@dataclass
class TestResult:
    """TestResult model"""
    id: Optional[int] = None
    execution_id: int = 0
    test_case_id: int = 0
    status: TestStatus = TestStatus.PENDING
    duration_ms: Optional[int] = None
    attempts: int = 1
    error_message: Optional[str] = None
    error_stack_trace: Optional[str] = None
    actual_results: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'execution_id': self.execution_id,
            'test_case_id': self.test_case_id,
            'status': self.status.value,
            'duration_ms': self.duration_ms,
            'attempts': self.attempts,
            'error_message': self.error_message,
            'error_stack_trace': self.error_stack_trace,
            'actual_results': json.dumps(self.actual_results),
            'metadata': json.dumps(self.metadata),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'TestResult':
        """Create TestResult from database row"""
        return cls(
            id=row['id'],
            execution_id=row['execution_id'],
            test_case_id=row['test_case_id'],
            status=TestStatus(row['status']),
            duration_ms=row['duration_ms'],
            attempts=row['attempts'],
            error_message=row['error_message'],
            error_stack_trace=row['error_stack_trace'],
            actual_results=json.loads(row['actual_results']) if row['actual_results'] else {},
            metadata=json.loads(row['metadata']) if row['metadata'] else {},
            started_at=datetime.fromisoformat(row['started_at']) if row['started_at'] else None,
            completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None
        )

@dataclass
class TestStep:
    """TestStep model - represents individual test steps and results"""
    id: Optional[int] = None
    test_result_id: int = 0
    step_index: int = 0
    step_name: Optional[str] = None
    status: TestStatus = TestStatus.PENDING
    duration_ms: Optional[int] = None
    screenshot_path: Optional[str] = None
    error_details: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'test_result_id': self.test_result_id,
            'step_index': self.step_index,
            'step_name': self.step_name,
            'status': self.status.value,
            'duration_ms': self.duration_ms,
            'screenshot_path': self.screenshot_path,
            'error_details': json.dumps(self.error_details),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'TestStep':
        """Create TestStep from database row"""
        return cls(
            id=row['id'],
            test_result_id=row['test_result_id'],
            step_index=row['step_index'],
            step_name=row['step_name'],
            status=TestStatus(row['status']),
            duration_ms=row['duration_ms'],
            screenshot_path=row['screenshot_path'],
            error_details=json.loads(row['error_details']) if row['error_details'] else {},
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None
        )

class ValidationRuleType(Enum):
    """Validation rule types"""
    ELEMENT = "element"
    VISUAL = "visual"
    PERFORMANCE = "performance"
    CONTENT = "content"
    BEHAVIOR = "behavior"
    CUSTOM = "custom"

class ValidationRuleCategory(Enum):
    """Validation rule categories"""
    GENERAL = "general"
    UI_VALIDATION = "ui_validation"
    PERFORMANCE = "performance"
    VISUAL_TESTING = "visual_testing"
    FUNCTIONAL = "functional"

class FailureAction(Enum):
    """Failure action types"""
    CONTINUE = "continue"
    STOP = "stop"
    RETRY = "retry"
    SKIP_REMAINING = "skip_remaining"

class FailureSeverity(Enum):
    """Failure severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

class ScreenshotType(Enum):
    """Screenshot types"""
    FULL_PAGE = "full_page"
    VIEWPORT = "viewport"
    ELEMENT = "element"
    COMPARISON_BASELINE = "comparison_baseline"
    COMPARISON_ACTUAL = "comparison_actual"
    DIFF_RESULT = "diff_result"

class CaptureMethod(Enum):
    """Screenshot capture methods"""
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    ON_FAILURE = "on_failure"
    SCHEDULED = "scheduled"

class StorageLocation(Enum):
    """Storage location types"""
    LOCAL = "local"
    S3 = "s3"
    GCS = "gcs"
    AZURE = "azure"

class ImportanceLevel(Enum):
    """Importance levels"""
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"

class TestPhase(Enum):
    """Test execution phases"""
    SETUP = "setup"
    EXECUTION = "execution"
    VALIDATION = "validation"
    TEARDOWN = "teardown"
    COMPARISON = "comparison"

class DefectSeverity(Enum):
    """Defect severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class DefectStatus(Enum):
    """Defect status types"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    REJECTED = "rejected"
    REOPEN = "reopen"

class ReportCategory(Enum):
    """Report category types"""
    EXECUTION = "execution"
    PERFORMANCE = "performance"
    COVERAGE = "coverage"
    TREND = "trend"
    SUMMARY = "summary"
    CUSTOM = "custom"
    COMPLIANCE = "compliance"

class ReportType(Enum):
    """Report types"""
    TEMPLATE = "template"
    GENERATED = "generated"
    SCHEDULED = "scheduled"
    ADHOC = "adhoc"

class ReportFormat(Enum):
    """Report output formats"""
    HTML = "html"
    PDF = "pdf"
    EXCEL = "excel"
    CSV = "csv"
    JSON = "json"

class AccessLevel(Enum):
    """Access level types"""
    PRIVATE = "private"
    TEAM = "team"
    ORGANIZATION = "organization"
    PUBLIC = "public"

class ReportStatus(Enum):
    """Report status types"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"
    DEPRECATED = "deprecated"

@dataclass
class Defect:
    """Defect model - bug tracking integration"""
    id: Optional[int] = None
    title: str = ""
    description: str = ""
    severity: DefectSeverity = DefectSeverity.MEDIUM
    status: DefectStatus = DefectStatus.OPEN
    test_result_id: Optional[int] = None
    test_case_id: Optional[int] = None
    execution_id: Optional[int] = None
    reported_by: Optional[int] = None
    assigned_to: Optional[int] = None
    external_id: Optional[str] = None  # Integration with external bug trackers
    external_url: Optional[str] = None
    steps_to_reproduce: List[str] = field(default_factory=list)
    expected_behavior: Optional[str] = None
    actual_behavior: Optional[str] = None
    environment_info: Dict[str, Any] = field(default_factory=dict)
    attachments: List[str] = field(default_factory=list)  # File paths
    tags: List[str] = field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'severity': self.severity.value,
            'status': self.status.value,
            'test_result_id': self.test_result_id,
            'test_case_id': self.test_case_id,
            'execution_id': self.execution_id,
            'reported_by': self.reported_by,
            'assigned_to': self.assigned_to,
            'external_id': self.external_id,
            'external_url': self.external_url,
            'steps_to_reproduce': json.dumps(self.steps_to_reproduce),
            'expected_behavior': self.expected_behavior,
            'actual_behavior': self.actual_behavior,
            'environment_info': json.dumps(self.environment_info),
            'attachments': json.dumps(self.attachments),
            'tags': ','.join(self.tags) if self.tags else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'Defect':
        """Create Defect from database row"""
        return cls(
            id=row['id'],
            title=row['title'],
            description=row['description'],
            severity=DefectSeverity(row['severity']),
            status=DefectStatus(row['status']),
            test_result_id=row['test_result_id'],
            test_case_id=row['test_case_id'],
            execution_id=row['execution_id'],
            reported_by=row['reported_by'],
            assigned_to=row['assigned_to'],
            external_id=row['external_id'],
            external_url=row['external_url'],
            steps_to_reproduce=json.loads(row['steps_to_reproduce']) if row['steps_to_reproduce'] else [],
            expected_behavior=row['expected_behavior'],
            actual_behavior=row['actual_behavior'],
            environment_info=json.loads(row['environment_info']) if row['environment_info'] else {},
            attachments=json.loads(row['attachments']) if row['attachments'] else [],
            tags=row['tags'].split(',') if row['tags'] else [],
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None,
            resolved_at=datetime.fromisoformat(row['resolved_at']) if row['resolved_at'] else None
        )

@dataclass
class ValidationRule:
    """ValidationRule model for validation rules table"""
    id: Optional[int] = None
    name: str = ""
    description: Optional[str] = None
    rule_type: ValidationRuleType = ValidationRuleType.ELEMENT
    category: ValidationRuleCategory = ValidationRuleCategory.GENERAL
    selector: Optional[str] = None
    validation_logic: Dict[str, Any] = field(default_factory=dict)
    expected_value: Optional[str] = None
    threshold_config: Dict[str, Any] = field(default_factory=dict)
    is_template: bool = False
    template_variables: List[str] = field(default_factory=list)
    parent_template_id: Optional[int] = None
    custom_validator_code: Optional[str] = None
    validation_function: Optional[str] = None
    is_active: bool = True
    retry_count: int = 0
    timeout_seconds: int = 30
    execution_order: int = 0
    failure_action: FailureAction = FailureAction.CONTINUE
    failure_severity: FailureSeverity = FailureSeverity.MEDIUM
    usage_count: int = 0
    last_used_at: Optional[datetime] = None
    success_rate: float = 0.0
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'rule_type': self.rule_type.value,
            'category': self.category.value,
            'selector': self.selector,
            'validation_logic': json.dumps(self.validation_logic),
            'expected_value': self.expected_value,
            'threshold_config': json.dumps(self.threshold_config),
            'is_template': 1 if self.is_template else 0,
            'template_variables': json.dumps(self.template_variables),
            'parent_template_id': self.parent_template_id,
            'custom_validator_code': self.custom_validator_code,
            'validation_function': self.validation_function,
            'is_active': 1 if self.is_active else 0,
            'retry_count': self.retry_count,
            'timeout_seconds': self.timeout_seconds,
            'execution_order': self.execution_order,
            'failure_action': self.failure_action.value,
            'failure_severity': self.failure_severity.value,
            'usage_count': self.usage_count,
            'last_used_at': self.last_used_at.isoformat() if self.last_used_at else None,
            'success_rate': self.success_rate,
            'created_by': self.created_by,
            'updated_by': self.updated_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'ValidationRule':
        """Create ValidationRule from database row"""
        return cls(
            id=row['id'],
            name=row['name'],
            description=row['description'],
            rule_type=ValidationRuleType(row['rule_type']),
            category=ValidationRuleCategory(row['category']),
            selector=row['selector'],
            validation_logic=json.loads(row['validation_logic']) if row['validation_logic'] else {},
            expected_value=row['expected_value'],
            threshold_config=json.loads(row['threshold_config']) if row['threshold_config'] else {},
            is_template=bool(row['is_template']),
            template_variables=json.loads(row['template_variables']) if row['template_variables'] else [],
            parent_template_id=row['parent_template_id'],
            custom_validator_code=row['custom_validator_code'],
            validation_function=row['validation_function'],
            is_active=bool(row['is_active']),
            retry_count=row['retry_count'],
            timeout_seconds=row['timeout_seconds'],
            execution_order=row['execution_order'],
            failure_action=FailureAction(row['failure_action']),
            failure_severity=FailureSeverity(row['failure_severity']),
            usage_count=row['usage_count'],
            last_used_at=datetime.fromisoformat(row['last_used_at']) if row['last_used_at'] else None,
            success_rate=row['success_rate'],
            created_by=row['created_by'],
            updated_by=row['updated_by'],
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None
        )

@dataclass
class ScreenshotArtifact:
    """ScreenshotArtifact model for screenshot artifacts table"""
    id: Optional[int] = None
    name: str = ""
    description: Optional[str] = None
    file_path: str = ""
    relative_path: Optional[str] = None
    file_size: Optional[int] = None
    image_format: str = "png"
    image_quality: int = 90
    width: Optional[int] = None
    height: Optional[int] = None
    color_depth: Optional[int] = None
    has_alpha: bool = False
    image_hash: Optional[str] = None
    execution_id: Optional[int] = None
    test_result_id: Optional[int] = None
    test_step_id: Optional[int] = None
    browser_session_id: Optional[int] = None
    page_url: Optional[str] = None
    element_selector: Optional[str] = None
    screenshot_type: ScreenshotType = ScreenshotType.FULL_PAGE
    capture_method: CaptureMethod = CaptureMethod.AUTOMATIC
    baseline_id: Optional[int] = None
    comparison_result: Dict[str, Any] = field(default_factory=dict)
    diff_percentage: Optional[float] = None
    similarity_score: Optional[float] = None
    has_differences: bool = False
    difference_regions: List[Dict[str, Any]] = field(default_factory=list)
    pixel_threshold: int = 0
    region_threshold: float = 0.01
    dominant_colors: List[str] = field(default_factory=list)
    brightness_average: Optional[float] = None
    contrast_ratio: Optional[float] = None
    text_regions: List[Dict[str, Any]] = field(default_factory=list)
    ui_elements: List[Dict[str, Any]] = field(default_factory=list)
    storage_location: StorageLocation = StorageLocation.LOCAL
    retention_policy: str = "default"
    auto_cleanup_after: Optional[datetime] = None
    is_archived: bool = False
    archive_path: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    test_phase: Optional[TestPhase] = None
    importance_level: ImportanceLevel = ImportanceLevel.NORMAL
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    accessed_count: int = 0
    last_accessed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'file_path': self.file_path,
            'relative_path': self.relative_path,
            'file_size': self.file_size,
            'image_format': self.image_format,
            'image_quality': self.image_quality,
            'width': self.width,
            'height': self.height,
            'color_depth': self.color_depth,
            'has_alpha': 1 if self.has_alpha else 0,
            'image_hash': self.image_hash,
            'execution_id': self.execution_id,
            'test_result_id': self.test_result_id,
            'test_step_id': self.test_step_id,
            'browser_session_id': self.browser_session_id,
            'page_url': self.page_url,
            'element_selector': self.element_selector,
            'screenshot_type': self.screenshot_type.value,
            'capture_method': self.capture_method.value,
            'baseline_id': self.baseline_id,
            'comparison_result': json.dumps(self.comparison_result),
            'diff_percentage': self.diff_percentage,
            'similarity_score': self.similarity_score,
            'has_differences': 1 if self.has_differences else 0,
            'difference_regions': json.dumps(self.difference_regions),
            'pixel_threshold': self.pixel_threshold,
            'region_threshold': self.region_threshold,
            'dominant_colors': json.dumps(self.dominant_colors),
            'brightness_average': self.brightness_average,
            'contrast_ratio': self.contrast_ratio,
            'text_regions': json.dumps(self.text_regions),
            'ui_elements': json.dumps(self.ui_elements),
            'storage_location': self.storage_location.value,
            'retention_policy': self.retention_policy,
            'auto_cleanup_after': self.auto_cleanup_after.isoformat() if self.auto_cleanup_after else None,
            'is_archived': 1 if self.is_archived else 0,
            'archive_path': self.archive_path,
            'tags': ','.join(self.tags) if self.tags else None,
            'test_phase': self.test_phase.value if self.test_phase else None,
            'importance_level': self.importance_level.value,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'accessed_count': self.accessed_count,
            'last_accessed_at': self.last_accessed_at.isoformat() if self.last_accessed_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'ScreenshotArtifact':
        """Create ScreenshotArtifact from database row"""
        return cls(
            id=row['id'],
            name=row['name'],
            description=row['description'],
            file_path=row['file_path'],
            relative_path=row['relative_path'],
            file_size=row['file_size'],
            image_format=row['image_format'],
            image_quality=row['image_quality'],
            width=row['width'],
            height=row['height'],
            color_depth=row['color_depth'],
            has_alpha=bool(row['has_alpha']),
            image_hash=row['image_hash'],
            execution_id=row['execution_id'],
            test_result_id=row['test_result_id'],
            test_step_id=row['test_step_id'],
            browser_session_id=row['browser_session_id'],
            page_url=row['page_url'],
            element_selector=row['element_selector'],
            screenshot_type=ScreenshotType(row['screenshot_type']),
            capture_method=CaptureMethod(row['capture_method']),
            baseline_id=row['baseline_id'],
            comparison_result=json.loads(row['comparison_result']) if row['comparison_result'] else {},
            diff_percentage=row['diff_percentage'],
            similarity_score=row['similarity_score'],
            has_differences=bool(row['has_differences']),
            difference_regions=json.loads(row['difference_regions']) if row['difference_regions'] else [],
            pixel_threshold=row['pixel_threshold'],
            region_threshold=row['region_threshold'],
            dominant_colors=json.loads(row['dominant_colors']) if row['dominant_colors'] else [],
            brightness_average=row['brightness_average'],
            contrast_ratio=row['contrast_ratio'],
            text_regions=json.loads(row['text_regions']) if row['text_regions'] else [],
            ui_elements=json.loads(row['ui_elements']) if row['ui_elements'] else [],
            storage_location=StorageLocation(row['storage_location']),
            retention_policy=row['retention_policy'],
            auto_cleanup_after=datetime.fromisoformat(row['auto_cleanup_after']) if row['auto_cleanup_after'] else None,
            is_archived=bool(row['is_archived']),
            archive_path=row['archive_path'],
            tags=row['tags'].split(',') if row['tags'] else [],
            test_phase=TestPhase(row['test_phase']) if row['test_phase'] else None,
            importance_level=ImportanceLevel(row['importance_level']),
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row['updated_at'] else None,
            accessed_count=row['accessed_count'],
            last_accessed_at=datetime.fromisoformat(row['last_accessed_at']) if row['last_accessed_at'] else None
        )

@dataclass
class Environment:
    """Environment model for test environments"""
    id: Optional[int] = None
    name: str = ""
    description: Optional[str] = None
    environment_type: str = "development"  # development, staging, production
    base_url: Optional[str] = None
    config: Dict[str, Any] = field(default_factory=dict)
    variables: Dict[str, str] = field(default_factory=dict)
    browser_config: Dict[str, Any] = field(default_factory=dict)
    api_endpoints: Dict[str, str] = field(default_factory=dict)
    is_active: bool = True
    is_default: bool = False
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'type': self.environment_type,
            'base_url': self.base_url,
            'config': json.dumps(self.config),
            'variables': json.dumps(self.variables),
            'browser_config': json.dumps(self.browser_config),
            'api_endpoints': json.dumps(self.api_endpoints),
            'is_active': 1 if self.is_active else 0,
            'is_default': 1 if self.is_default else 0,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'Environment':
        """Create Environment from database row"""
        return cls(
            id=row['id'],
            name=row['name'],
            description=row['description'],
            environment_type=row['type'],
            base_url=row['base_url'],
            config=json.loads(row['config']) if row['config'] else {},
            variables=json.loads(row['variables']) if row.get('variables') else {},
            browser_config=json.loads(row['browser_config']) if row.get('browser_config') else {},
            api_endpoints=json.loads(row['api_endpoints']) if row.get('api_endpoints') else {},
            is_active=bool(row['is_active']),
            is_default=bool(row.get('is_default', 0)),
            created_by=row.get('created_by'),
            created_at=datetime.fromisoformat(row['created_at']) if row['created_at'] else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row.get('updated_at') else None
        )

@dataclass
class Report:
    """Report model for report generation and scheduling"""
    id: Optional[int] = None
    name: str = ""
    description: Optional[str] = None
    report_category: ReportCategory = ReportCategory.EXECUTION
    report_type: ReportType = ReportType.ADHOC
    template_config: Dict[str, Any] = field(default_factory=dict)
    query_definition: Optional[str] = None
    visualization_config: Dict[str, Any] = field(default_factory=dict)
    parameters: List[Dict[str, Any]] = field(default_factory=list)
    default_filters: Dict[str, Any] = field(default_factory=dict)
    parameter_validation: Dict[str, Any] = field(default_factory=dict)
    supported_formats: List[ReportFormat] = field(default_factory=lambda: [ReportFormat.HTML])
    default_format: ReportFormat = ReportFormat.HTML
    layout_template: Optional[str] = None
    styling_config: Dict[str, Any] = field(default_factory=dict)
    is_scheduled: bool = False
    schedule_expression: Optional[str] = None
    schedule_enabled: bool = False
    next_execution: Optional[datetime] = None
    last_execution: Optional[datetime] = None
    schedule_timezone: str = "UTC"
    email_recipients: List[str] = field(default_factory=list)
    notification_config: Dict[str, Any] = field(default_factory=dict)
    auto_distribute: bool = False
    distribution_list: List[Dict[str, Any]] = field(default_factory=list)
    is_public: bool = False
    access_level: AccessLevel = AccessLevel.PRIVATE
    allowed_users: List[int] = field(default_factory=list)
    allowed_roles: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    data_sources: List[str] = field(default_factory=list)
    dependencies: List[int] = field(default_factory=list)
    execution_timeout: int = 300
    cache_duration: int = 0
    execution_count: int = 0
    last_executed_by: Optional[int] = None
    average_execution_time: Optional[int] = None
    success_rate: float = 0.0
    error_count: int = 0
    last_error_message: Optional[str] = None
    last_error_at: Optional[datetime] = None
    created_by: int = 0
    updated_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    status: ReportStatus = ReportStatus.ACTIVE
    version: int = 1
    is_template: bool = False
    parent_template_id: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'report_category': self.report_category.value,
            'report_type': self.report_type.value,
            'template_config': json.dumps(self.template_config),
            'query_definition': self.query_definition,
            'visualization_config': json.dumps(self.visualization_config),
            'parameters': json.dumps([p for p in self.parameters]),
            'default_filters': json.dumps(self.default_filters),
            'parameter_validation': json.dumps(self.parameter_validation),
            'supported_formats': json.dumps([f.value for f in self.supported_formats]),
            'default_format': self.default_format.value,
            'layout_template': self.layout_template,
            'styling_config': json.dumps(self.styling_config),
            'is_scheduled': 1 if self.is_scheduled else 0,
            'schedule_expression': self.schedule_expression,
            'schedule_enabled': 1 if self.schedule_enabled else 0,
            'next_execution': self.next_execution.isoformat() if self.next_execution else None,
            'last_execution': self.last_execution.isoformat() if self.last_execution else None,
            'schedule_timezone': self.schedule_timezone,
            'email_recipients': json.dumps(self.email_recipients),
            'notification_config': json.dumps(self.notification_config),
            'auto_distribute': 1 if self.auto_distribute else 0,
            'distribution_list': json.dumps(self.distribution_list),
            'is_public': 1 if self.is_public else 0,
            'access_level': self.access_level.value,
            'allowed_users': json.dumps(self.allowed_users),
            'allowed_roles': json.dumps(self.allowed_roles),
            'tags': ','.join(self.tags),
            'data_sources': json.dumps(self.data_sources),
            'dependencies': json.dumps(self.dependencies),
            'execution_timeout': self.execution_timeout,
            'cache_duration': self.cache_duration,
            'execution_count': self.execution_count,
            'last_executed_by': self.last_executed_by,
            'average_execution_time': self.average_execution_time,
            'success_rate': self.success_rate,
            'error_count': self.error_count,
            'last_error_message': self.last_error_message,
            'last_error_at': self.last_error_at.isoformat() if self.last_error_at else None,
            'created_by': self.created_by,
            'updated_by': self.updated_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'status': self.status.value,
            'version': self.version,
            'is_template': 1 if self.is_template else 0,
            'parent_template_id': self.parent_template_id
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'Report':
        """Create Report from database row"""
        return cls(
            id=row['id'],
            name=row['name'],
            description=row.get('description'),
            report_category=ReportCategory(row['report_category']),
            report_type=ReportType(row['report_type']),
            template_config=json.loads(row['template_config']) if row['template_config'] else {},
            query_definition=row.get('query_definition'),
            visualization_config=json.loads(row['visualization_config']) if row.get('visualization_config') else {},
            parameters=json.loads(row['parameters']) if row.get('parameters') else [],
            default_filters=json.loads(row['default_filters']) if row.get('default_filters') else {},
            parameter_validation=json.loads(row['parameter_validation']) if row.get('parameter_validation') else {},
            supported_formats=[ReportFormat(f) for f in json.loads(row['supported_formats'])] if row.get('supported_formats') else [ReportFormat.HTML],
            default_format=ReportFormat(row.get('default_format', 'html')),
            layout_template=row.get('layout_template'),
            styling_config=json.loads(row['styling_config']) if row.get('styling_config') else {},
            is_scheduled=bool(row.get('is_scheduled', 0)),
            schedule_expression=row.get('schedule_expression'),
            schedule_enabled=bool(row.get('schedule_enabled', 0)),
            next_execution=datetime.fromisoformat(row['next_execution']) if row.get('next_execution') else None,
            last_execution=datetime.fromisoformat(row['last_execution']) if row.get('last_execution') else None,
            schedule_timezone=row.get('schedule_timezone', 'UTC'),
            email_recipients=json.loads(row['email_recipients']) if row.get('email_recipients') else [],
            notification_config=json.loads(row['notification_config']) if row.get('notification_config') else {},
            auto_distribute=bool(row.get('auto_distribute', 0)),
            distribution_list=json.loads(row['distribution_list']) if row.get('distribution_list') else [],
            is_public=bool(row.get('is_public', 0)),
            access_level=AccessLevel(row.get('access_level', 'private')),
            allowed_users=json.loads(row['allowed_users']) if row.get('allowed_users') else [],
            allowed_roles=json.loads(row['allowed_roles']) if row.get('allowed_roles') else [],
            tags=row['tags'].split(',') if row.get('tags') else [],
            data_sources=json.loads(row['data_sources']) if row.get('data_sources') else [],
            dependencies=json.loads(row['dependencies']) if row.get('dependencies') else [],
            execution_timeout=row.get('execution_timeout', 300),
            cache_duration=row.get('cache_duration', 0),
            execution_count=row.get('execution_count', 0),
            last_executed_by=row.get('last_executed_by'),
            average_execution_time=row.get('average_execution_time'),
            success_rate=row.get('success_rate', 0.0),
            error_count=row.get('error_count', 0),
            last_error_message=row.get('last_error_message'),
            last_error_at=datetime.fromisoformat(row['last_error_at']) if row.get('last_error_at') else None,
            created_by=row['created_by'],
            updated_by=row.get('updated_by'),
            created_at=datetime.fromisoformat(row['created_at']) if row.get('created_at') else None,
            updated_at=datetime.fromisoformat(row['updated_at']) if row.get('updated_at') else None,
            status=ReportStatus(row.get('status', 'active')),
            version=row.get('version', 1),
            is_template=bool(row.get('is_template', 0)),
            parent_template_id=row.get('parent_template_id')
        )

@dataclass
class ReportMetric:
    """Report metrics model for execution analytics"""
    id: Optional[int] = None
    report_id: int = 0
    execution_timestamp: Optional[datetime] = None
    execution_duration_ms: int = 0
    data_points_processed: int = 0
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    io_operations: int = 0
    network_requests: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    query_execution_time_ms: int = 0
    render_time_ms: int = 0
    export_time_ms: int = 0
    success: bool = True
    error_message: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    quality_score: float = 0.0
    completeness_score: float = 0.0
    freshness_score: float = 0.0
    accuracy_score: float = 0.0
    created_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database operations"""
        return {
            'id': self.id,
            'report_id': self.report_id,
            'execution_timestamp': self.execution_timestamp.isoformat() if self.execution_timestamp else None,
            'execution_duration_ms': self.execution_duration_ms,
            'data_points_processed': self.data_points_processed,
            'memory_usage_mb': self.memory_usage_mb,
            'cpu_usage_percent': self.cpu_usage_percent,
            'io_operations': self.io_operations,
            'network_requests': self.network_requests,
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'query_execution_time_ms': self.query_execution_time_ms,
            'render_time_ms': self.render_time_ms,
            'export_time_ms': self.export_time_ms,
            'success': 1 if self.success else 0,
            'error_message': self.error_message,
            'warnings': json.dumps(self.warnings),
            'quality_score': self.quality_score,
            'completeness_score': self.completeness_score,
            'freshness_score': self.freshness_score,
            'accuracy_score': self.accuracy_score,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> 'ReportMetric':
        """Create ReportMetric from database row"""
        return cls(
            id=row['id'],
            report_id=row['report_id'],
            execution_timestamp=datetime.fromisoformat(row['execution_timestamp']) if row.get('execution_timestamp') else None,
            execution_duration_ms=row.get('execution_duration_ms', 0),
            data_points_processed=row.get('data_points_processed', 0),
            memory_usage_mb=row.get('memory_usage_mb', 0.0),
            cpu_usage_percent=row.get('cpu_usage_percent', 0.0),
            io_operations=row.get('io_operations', 0),
            network_requests=row.get('network_requests', 0),
            cache_hits=row.get('cache_hits', 0),
            cache_misses=row.get('cache_misses', 0),
            query_execution_time_ms=row.get('query_execution_time_ms', 0),
            render_time_ms=row.get('render_time_ms', 0),
            export_time_ms=row.get('export_time_ms', 0),
            success=bool(row.get('success', 1)),
            error_message=row.get('error_message'),
            warnings=json.loads(row['warnings']) if row.get('warnings') else [],
            quality_score=row.get('quality_score', 0.0),
            completeness_score=row.get('completeness_score', 0.0),
            freshness_score=row.get('freshness_score', 0.0),
            accuracy_score=row.get('accuracy_score', 0.0),
            created_at=datetime.fromisoformat(row['created_at']) if row.get('created_at') else None
        )

# Model registry for dynamic operations
MODEL_REGISTRY = {
    'User': User,
    'Project': Project,
    'TestSuite': TestSuite,
    'TestCase': TestCase,
    'Test': Test,
    'TestResult': TestResult,
    'TestStep': TestStep,
    'Defect': Defect,
    'ValidationRule': ValidationRule,
    'ScreenshotArtifact': ScreenshotArtifact,
    'Environment': Environment,
    'Report': Report,
    'ReportMetric': ReportMetric
}

def get_model_class(model_name: str):
    """Get model class by name"""
    return MODEL_REGISTRY.get(model_name)