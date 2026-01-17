"""
Unit tests for Database Models - Testing model serialization, validation, and conversions
"""

import pytest
import json
import sqlite3
from datetime import datetime
from unittest.mock import MagicMock

from src.database.models import (
    User, Project, TestCase, Test, TestResult, TestStep,
    TestSuite, Environment, Defect, ValidationRule, ScreenshotArtifact,
    UserRole, TestStatus, TestType, DefectSeverity, DefectStatus,
    ValidationRuleType, ValidationRuleCategory, FailureAction, FailureSeverity,
    ScreenshotType, CaptureMethod, StorageLocation, ImportanceLevel, TestPhase,
    MODEL_REGISTRY, get_model_class
)


@pytest.mark.unit
@pytest.mark.database
class TestUserModel:
    """Test User model functionality."""

    def test_user_creation_with_defaults(self):
        """Test creating user with default values."""
        user = User(username="test_user")
        
        assert user.username == "test_user"
        assert user.email is None
        assert user.role == UserRole.USER
        assert user.is_active is True
        assert user.preferences == {}

    def test_user_creation_with_all_fields(self):
        """Test creating user with all fields."""
        now = datetime.now()
        preferences = {"theme": "dark", "language": "en"}
        
        user = User(
            id=1,
            username="full_user",
            email="user@example.com",
            full_name="Full User Name",
            password_hash="$2b$12$hash",
            role=UserRole.ADMIN,
            is_active=False,
            last_login=now,
            preferences=preferences,
            created_at=now,
            updated_at=now
        )
        
        assert user.id == 1
        assert user.username == "full_user"
        assert user.email == "user@example.com"
        assert user.full_name == "Full User Name"
        assert user.password_hash == "$2b$12$hash"
        assert user.role == UserRole.ADMIN
        assert user.is_active is False
        assert user.last_login == now
        assert user.preferences == preferences
        assert user.created_at == now
        assert user.updated_at == now

    def test_user_to_dict(self):
        """Test User to_dict conversion."""
        now = datetime.now()
        user = User(
            id=1,
            username="dict_user",
            email="dict@example.com",
            role=UserRole.ADMIN,
            is_active=True,
            last_login=now,
            preferences={"key": "value"},
            created_at=now,
            updated_at=now
        )
        
        result = user.to_dict()
        
        assert result['id'] == 1
        assert result['username'] == "dict_user"
        assert result['email'] == "dict@example.com"
        assert result['role'] == "admin"
        assert result['is_active'] == 1
        assert result['last_login'] == now.isoformat()
        assert result['preferences'] == json.dumps({"key": "value"})
        assert result['created_at'] == now.isoformat()
        assert result['updated_at'] == now.isoformat()

    def test_user_to_dict_with_none_values(self):
        """Test User to_dict with None values."""
        user = User(username="minimal_user")
        
        result = user.to_dict()
        
        assert result['username'] == "minimal_user"
        assert result['email'] is None
        assert result['last_login'] is None
        assert result['created_at'] is None
        assert result['updated_at'] is None

    def test_user_from_row(self):
        """Test User from_row creation."""
        # Mock sqlite3.Row
        mock_row = MagicMock(spec=sqlite3.Row)
        now_iso = datetime.now().isoformat()
        
        mock_row.__getitem__.side_effect = lambda key: {
            'id': 1,
            'username': 'row_user',
            'email': 'row@example.com',
            'full_name': 'Row User',
            'password_hash': 'hash123',
            'role': 'user',
            'is_active': 1,
            'last_login': now_iso,
            'preferences': json.dumps({"theme": "light"}),
            'created_at': now_iso,
            'updated_at': now_iso
        }[key]
        
        user = User.from_row(mock_row)
        
        assert user.id == 1
        assert user.username == 'row_user'
        assert user.email == 'row@example.com'
        assert user.role == UserRole.USER
        assert user.is_active is True
        assert user.preferences == {"theme": "light"}
        assert isinstance(user.last_login, datetime)
        assert isinstance(user.created_at, datetime)

    def test_user_from_row_with_nulls(self):
        """Test User from_row with NULL values."""
        mock_row = MagicMock(spec=sqlite3.Row)
        mock_row.__getitem__.side_effect = lambda key: {
            'id': 1,
            'username': 'minimal_row_user',
            'email': None,
            'full_name': None,
            'password_hash': 'hash123',
            'role': 'user',
            'is_active': 1,
            'last_login': None,
            'preferences': None,
            'created_at': None,
            'updated_at': None
        }[key]
        
        user = User.from_row(mock_row)
        
        assert user.id == 1
        assert user.username == 'minimal_row_user'
        assert user.email is None
        assert user.last_login is None
        assert user.preferences == {}
        assert user.created_at is None


@pytest.mark.unit
@pytest.mark.database
class TestProjectModel:
    """Test Project model functionality."""

    def test_project_creation_with_defaults(self):
        """Test creating project with default values."""
        project = Project(name="Test Project")
        
        assert project.name == "Test Project"
        assert project.description is None
        assert project.test_type == TestType.UNIT
        assert project.status == TestStatus.DRAFT
        assert project.config == {}
        assert project.tags == []

    def test_project_to_dict(self):
        """Test Project to_dict conversion."""
        now = datetime.now()
        project = Project(
            id=1,
            name="Dict Project",
            description="Test description",
            test_type=TestType.INTEGRATION,
            status=TestStatus.ACTIVE,
            config={"timeout": 300},
            tags=["api", "integration"],
            created_by=1,
            created_at=now
        )
        
        result = project.to_dict()
        
        assert result['id'] == 1
        assert result['name'] == "Dict Project"
        assert result['test_type'] == "INTEGRATION"
        assert result['status'] == "active"
        assert result['config'] == json.dumps({"timeout": 300})
        assert result['tags'] == "api,integration"
        assert result['created_by'] == 1
        assert result['created_at'] == now.isoformat()

    def test_project_from_row(self):
        """Test Project from_row creation."""
        mock_row = MagicMock(spec=sqlite3.Row)
        now_iso = datetime.now().isoformat()
        
        mock_row.__getitem__.side_effect = lambda key: {
            'id': 1,
            'name': 'Row Project',
            'description': 'From row',
            'test_type': 'E2E',
            'status': 'active',
            'config': json.dumps({"browser": "chrome"}),
            'tags': 'ui,e2e,smoke',
            'created_by': 2,
            'updated_by': 3,
            'created_at': now_iso,
            'updated_at': now_iso,
            'deleted_at': None
        }[key]
        
        project = Project.from_row(mock_row)
        
        assert project.id == 1
        assert project.name == 'Row Project'
        assert project.test_type == TestType.E2E
        assert project.status == TestStatus.ACTIVE
        assert project.config == {"browser": "chrome"}
        assert project.tags == ['ui', 'e2e', 'smoke']


@pytest.mark.unit
@pytest.mark.database
class TestTestCaseModel:
    """Test TestCase model functionality."""

    def test_test_case_creation_with_defaults(self):
        """Test creating test case with default values."""
        test_case = TestCase(name="Test Case")
        
        assert test_case.name == "Test Case"
        assert test_case.test_plan_id == 0
        assert test_case.priority == 5
        assert test_case.preconditions == {}
        assert test_case.steps == []
        assert test_case.expected_results == {}
        assert test_case.is_automated is False

    def test_test_case_to_dict(self):
        """Test TestCase to_dict conversion."""
        now = datetime.now()
        preconditions = {"user_logged_in": True}
        steps = [
            {"action": "click", "element": "#login"},
            {"action": "type", "element": "#username", "value": "test"}
        ]
        expected_results = {"status": "success", "redirect": "/dashboard"}
        
        test_case = TestCase(
            id=1,
            test_plan_id=5,
            name="Login Test",
            description="Test user login",
            priority=8,
            estimated_duration=120,
            preconditions=preconditions,
            steps=steps,
            expected_results=expected_results,
            tags=["login", "auth"],
            is_automated=True,
            created_at=now
        )
        
        result = test_case.to_dict()
        
        assert result['id'] == 1
        assert result['test_plan_id'] == 5
        assert result['name'] == "Login Test"
        assert result['priority'] == 8
        assert result['estimated_duration'] == 120
        assert result['preconditions'] == json.dumps(preconditions)
        assert result['steps'] == json.dumps(steps)
        assert result['expected_results'] == json.dumps(expected_results)
        assert result['tags'] == "login,auth"
        assert result['is_automated'] == 1

    def test_test_case_from_row(self):
        """Test TestCase from_row creation."""
        mock_row = MagicMock(spec=sqlite3.Row)
        now_iso = datetime.now().isoformat()
        
        preconditions = {"setup": "required"}
        steps = [{"step": 1, "action": "navigate"}]
        expected = {"result": "pass"}
        
        mock_row.__getitem__.side_effect = lambda key: {
            'id': 1,
            'test_plan_id': 3,
            'name': 'Row Test Case',
            'description': 'From row',
            'priority': 7,
            'estimated_duration': 300,
            'preconditions': json.dumps(preconditions),
            'steps': json.dumps(steps),
            'expected_results': json.dumps(expected),
            'tags': 'unit,fast',
            'is_automated': 1,
            'created_by': 1,
            'created_at': now_iso,
            'updated_at': now_iso
        }[key]
        
        test_case = TestCase.from_row(mock_row)
        
        assert test_case.id == 1
        assert test_case.test_plan_id == 3
        assert test_case.name == 'Row Test Case'
        assert test_case.priority == 7
        assert test_case.preconditions == preconditions
        assert test_case.steps == steps
        assert test_case.expected_results == expected
        assert test_case.tags == ['unit', 'fast']
        assert test_case.is_automated is True


@pytest.mark.unit
@pytest.mark.database
class TestTestResultModel:
    """Test TestResult model functionality."""

    def test_test_result_creation_with_defaults(self):
        """Test creating test result with default values."""
        test_result = TestResult()
        
        assert test_result.execution_id == 0
        assert test_result.test_case_id == 0
        assert test_result.status == TestStatus.PENDING
        assert test_result.attempts == 1
        assert test_result.actual_results == {}
        assert test_result.metadata == {}

    def test_test_result_to_dict_with_error(self):
        """Test TestResult to_dict with error information."""
        now = datetime.now()
        actual_results = {"error": "Element not found"}
        metadata = {"browser": "chrome", "os": "windows"}
        
        test_result = TestResult(
            id=1,
            execution_id=10,
            test_case_id=5,
            status=TestStatus.FAILED,
            duration_ms=1500,
            attempts=3,
            error_message="Element not found: #submit-button",
            error_stack_trace="Traceback...",
            actual_results=actual_results,
            metadata=metadata,
            started_at=now,
            completed_at=now
        )
        
        result = test_result.to_dict()
        
        assert result['id'] == 1
        assert result['execution_id'] == 10
        assert result['test_case_id'] == 5
        assert result['status'] == "failed"
        assert result['duration_ms'] == 1500
        assert result['attempts'] == 3
        assert result['error_message'] == "Element not found: #submit-button"
        assert result['error_stack_trace'] == "Traceback..."
        assert result['actual_results'] == json.dumps(actual_results)
        assert result['metadata'] == json.dumps(metadata)

    def test_test_result_from_row(self):
        """Test TestResult from_row creation."""
        mock_row = MagicMock(spec=sqlite3.Row)
        now_iso = datetime.now().isoformat()
        
        mock_row.__getitem__.side_effect = lambda key: {
            'id': 1,
            'execution_id': 5,
            'test_case_id': 10,
            'status': 'passed',
            'duration_ms': 2000,
            'attempts': 1,
            'error_message': None,
            'error_stack_trace': None,
            'actual_results': json.dumps({"status": "success"}),
            'metadata': json.dumps({"browser": "firefox"}),
            'started_at': now_iso,
            'completed_at': now_iso
        }[key]
        
        test_result = TestResult.from_row(mock_row)
        
        assert test_result.id == 1
        assert test_result.execution_id == 5
        assert test_result.test_case_id == 10
        assert test_result.status == TestStatus.PASSED
        assert test_result.duration_ms == 2000
        assert test_result.actual_results == {"status": "success"}
        assert test_result.metadata == {"browser": "firefox"}


@pytest.mark.unit
@pytest.mark.database
class TestDefectModel:
    """Test Defect model functionality."""

    def test_defect_creation_with_defaults(self):
        """Test creating defect with default values."""
        defect = Defect(title="Test Bug")
        
        assert defect.title == "Test Bug"
        assert defect.description == ""
        assert defect.severity == DefectSeverity.MEDIUM
        assert defect.status == DefectStatus.OPEN
        assert defect.steps_to_reproduce == []
        assert defect.environment_info == {}
        assert defect.attachments == []
        assert defect.tags == []

    def test_defect_to_dict_complete(self):
        """Test Defect to_dict with complete information."""
        now = datetime.now()
        steps = ["Step 1: Login", "Step 2: Navigate", "Step 3: Click submit"]
        env_info = {"browser": "Chrome 96", "os": "Windows 10"}
        attachments = ["/path/to/screenshot.png", "/path/to/log.txt"]
        tags = ["ui", "regression"]
        
        defect = Defect(
            id=1,
            title="Login Button Not Working",
            description="Submit button does not respond to clicks",
            severity=DefectSeverity.HIGH,
            status=DefectStatus.IN_PROGRESS,
            test_result_id=5,
            test_case_id=10,
            reported_by=1,
            assigned_to=2,
            external_id="JIRA-123",
            external_url="https://jira.company.com/JIRA-123",
            steps_to_reproduce=steps,
            expected_behavior="Button should submit form",
            actual_behavior="Button does nothing",
            environment_info=env_info,
            attachments=attachments,
            tags=tags,
            created_at=now,
            updated_at=now
        )
        
        result = defect.to_dict()
        
        assert result['id'] == 1
        assert result['title'] == "Login Button Not Working"
        assert result['severity'] == "high"
        assert result['status'] == "in_progress"
        assert result['test_result_id'] == 5
        assert result['external_id'] == "JIRA-123"
        assert result['external_url'] == "https://jira.company.com/JIRA-123"
        assert result['steps_to_reproduce'] == json.dumps(steps)
        assert result['expected_behavior'] == "Button should submit form"
        assert result['actual_behavior'] == "Button does nothing"
        assert result['environment_info'] == json.dumps(env_info)
        assert result['attachments'] == json.dumps(attachments)
        assert result['tags'] == "ui,regression"

    def test_defect_from_row(self):
        """Test Defect from_row creation."""
        mock_row = MagicMock(spec=sqlite3.Row)
        now_iso = datetime.now().isoformat()
        
        mock_row.__getitem__.side_effect = lambda key: {
            'id': 1,
            'title': 'Critical Bug',
            'description': 'System crash',
            'severity': 'critical',
            'status': 'open',
            'test_result_id': None,
            'test_case_id': None,
            'execution_id': None,
            'reported_by': 1,
            'assigned_to': None,
            'external_id': None,
            'external_url': None,
            'steps_to_reproduce': json.dumps(["Step 1", "Step 2"]),
            'expected_behavior': "No crash",
            'actual_behavior': "System crashes",
            'environment_info': json.dumps({"os": "linux"}),
            'attachments': json.dumps([]),
            'tags': "crash,critical",
            'created_at': now_iso,
            'updated_at': now_iso,
            'resolved_at': None
        }[key]
        
        defect = Defect.from_row(mock_row)
        
        assert defect.id == 1
        assert defect.title == 'Critical Bug'
        assert defect.severity == DefectSeverity.CRITICAL
        assert defect.status == DefectStatus.OPEN
        assert defect.steps_to_reproduce == ["Step 1", "Step 2"]
        assert defect.environment_info == {"os": "linux"}
        assert defect.tags == ["crash", "critical"]


@pytest.mark.unit
@pytest.mark.database
class TestValidationRuleModel:
    """Test ValidationRule model functionality."""

    def test_validation_rule_creation_with_defaults(self):
        """Test creating validation rule with default values."""
        rule = ValidationRule(name="Test Rule")
        
        assert rule.name == "Test Rule"
        assert rule.rule_type == ValidationRuleType.ELEMENT
        assert rule.category == ValidationRuleCategory.GENERAL
        assert rule.validation_logic == {}
        assert rule.threshold_config == {}
        assert rule.is_template is False
        assert rule.template_variables == []
        assert rule.is_active is True
        assert rule.retry_count == 0
        assert rule.timeout_seconds == 30
        assert rule.execution_order == 0
        assert rule.failure_action == FailureAction.CONTINUE
        assert rule.failure_severity == FailureSeverity.MEDIUM

    def test_validation_rule_to_dict_complete(self):
        """Test ValidationRule to_dict with complete configuration."""
        now = datetime.now()
        validation_logic = {"operator": "exists", "wait": True}
        threshold_config = {"min": 0.8, "max": 1.0}
        template_vars = ["url", "element"]
        
        rule = ValidationRule(
            id=1,
            name="Element Visibility Rule",
            description="Check if element is visible",
            rule_type=ValidationRuleType.VISUAL,
            category=ValidationRuleCategory.UI_VALIDATION,
            selector="#submit-btn",
            validation_logic=validation_logic,
            expected_value="visible",
            threshold_config=threshold_config,
            is_template=True,
            template_variables=template_vars,
            custom_validator_code="return element.is_visible()",
            validation_function="check_visibility",
            retry_count=3,
            timeout_seconds=10,
            execution_order=5,
            failure_action=FailureAction.STOP,
            failure_severity=FailureSeverity.HIGH,
            usage_count=50,
            last_used_at=now,
            success_rate=0.95,
            created_by=1,
            created_at=now
        )
        
        result = rule.to_dict()
        
        assert result['id'] == 1
        assert result['name'] == "Element Visibility Rule"
        assert result['rule_type'] == "visual"
        assert result['category'] == "ui_validation"
        assert result['selector'] == "#submit-btn"
        assert result['validation_logic'] == json.dumps(validation_logic)
        assert result['expected_value'] == "visible"
        assert result['threshold_config'] == json.dumps(threshold_config)
        assert result['is_template'] == 1
        assert result['template_variables'] == json.dumps(template_vars)
        assert result['custom_validator_code'] == "return element.is_visible()"
        assert result['validation_function'] == "check_visibility"
        assert result['retry_count'] == 3
        assert result['timeout_seconds'] == 10
        assert result['execution_order'] == 5
        assert result['failure_action'] == "stop"
        assert result['failure_severity'] == "high"
        assert result['usage_count'] == 50
        assert result['success_rate'] == 0.95

    def test_validation_rule_from_row(self):
        """Test ValidationRule from_row creation."""
        mock_row = MagicMock(spec=sqlite3.Row)
        now_iso = datetime.now().isoformat()
        
        mock_row.__getitem__.side_effect = lambda key: {
            'id': 1,
            'name': 'Performance Rule',
            'description': 'Check page load time',
            'rule_type': 'performance',
            'category': 'performance',
            'selector': None,
            'validation_logic': json.dumps({"metric": "load_time"}),
            'expected_value': "< 3000",
            'threshold_config': json.dumps({"max_ms": 3000}),
            'is_template': 0,
            'template_variables': json.dumps([]),
            'parent_template_id': None,
            'custom_validator_code': None,
            'validation_function': 'check_performance',
            'is_active': 1,
            'retry_count': 1,
            'timeout_seconds': 30,
            'execution_order': 0,
            'failure_action': 'continue',
            'failure_severity': 'medium',
            'usage_count': 10,
            'last_used_at': now_iso,
            'success_rate': 0.85,
            'created_by': 1,
            'updated_by': None,
            'created_at': now_iso,
            'updated_at': now_iso
        }[key]
        
        rule = ValidationRule.from_row(mock_row)
        
        assert rule.id == 1
        assert rule.name == 'Performance Rule'
        assert rule.rule_type == ValidationRuleType.PERFORMANCE
        assert rule.category == ValidationRuleCategory.PERFORMANCE
        assert rule.validation_logic == {"metric": "load_time"}
        assert rule.threshold_config == {"max_ms": 3000}
        assert rule.is_template is False
        assert rule.template_variables == []
        assert rule.validation_function == 'check_performance'
        assert rule.success_rate == 0.85


@pytest.mark.unit
@pytest.mark.database
class TestScreenshotArtifactModel:
    """Test ScreenshotArtifact model functionality."""

    def test_screenshot_artifact_creation_with_defaults(self):
        """Test creating screenshot artifact with default values."""
        artifact = ScreenshotArtifact(name="Test Screenshot", file_path="/path/to/screenshot.png")
        
        assert artifact.name == "Test Screenshot"
        assert artifact.file_path == "/path/to/screenshot.png"
        assert artifact.image_format == "png"
        assert artifact.image_quality == 90
        assert artifact.has_alpha is False
        assert artifact.screenshot_type == ScreenshotType.FULL_PAGE
        assert artifact.capture_method == CaptureMethod.AUTOMATIC
        assert artifact.comparison_result == {}
        assert artifact.has_differences is False
        assert artifact.difference_regions == []
        assert artifact.storage_location == StorageLocation.LOCAL
        assert artifact.importance_level == ImportanceLevel.NORMAL

    def test_screenshot_artifact_to_dict_complete(self):
        """Test ScreenshotArtifact to_dict with complete information."""
        now = datetime.now()
        comparison_result = {"similarity": 0.95, "diff_pixels": 1024}
        difference_regions = [{"x": 100, "y": 200, "width": 50, "height": 30}]
        dominant_colors = ["#FF0000", "#00FF00", "#0000FF"]
        text_regions = [{"text": "Login", "x": 10, "y": 20}]
        ui_elements = [{"type": "button", "selector": "#submit"}]
        tags = ["baseline", "regression"]
        
        artifact = ScreenshotArtifact(
            id=1,
            name="Regression Test Screenshot",
            description="Baseline for login page",
            file_path="/screenshots/login_baseline.png",
            relative_path="login_baseline.png",
            file_size=1024000,
            image_format="png",
            image_quality=95,
            width=1920,
            height=1080,
            color_depth=24,
            has_alpha=False,
            image_hash="abc123def456",
            execution_id=5,
            test_result_id=10,
            page_url="https://app.example.com/login",
            element_selector="#login-form",
            screenshot_type=ScreenshotType.ELEMENT,
            capture_method=CaptureMethod.MANUAL,
            baseline_id=1,
            comparison_result=comparison_result,
            diff_percentage=5.2,
            similarity_score=0.948,
            has_differences=True,
            difference_regions=difference_regions,
            pixel_threshold=10,
            region_threshold=0.05,
            dominant_colors=dominant_colors,
            brightness_average=128.5,
            contrast_ratio=4.2,
            text_regions=text_regions,
            ui_elements=ui_elements,
            storage_location=StorageLocation.S3,
            tags=tags,
            test_phase=TestPhase.VALIDATION,
            importance_level=ImportanceLevel.HIGH,
            created_at=now
        )
        
        result = artifact.to_dict()
        
        assert result['id'] == 1
        assert result['name'] == "Regression Test Screenshot"
        assert result['file_path'] == "/screenshots/login_baseline.png"
        assert result['relative_path'] == "login_baseline.png"
        assert result['file_size'] == 1024000
        assert result['image_format'] == "png"
        assert result['image_quality'] == 95
        assert result['width'] == 1920
        assert result['height'] == 1080
        assert result['color_depth'] == 24
        assert result['has_alpha'] == 0
        assert result['image_hash'] == "abc123def456"
        assert result['execution_id'] == 5
        assert result['page_url'] == "https://app.example.com/login"
        assert result['element_selector'] == "#login-form"
        assert result['screenshot_type'] == "element"
        assert result['capture_method'] == "manual"
        assert result['baseline_id'] == 1
        assert result['comparison_result'] == json.dumps(comparison_result)
        assert result['diff_percentage'] == 5.2
        assert result['similarity_score'] == 0.948
        assert result['has_differences'] == 1
        assert result['difference_regions'] == json.dumps(difference_regions)
        assert result['pixel_threshold'] == 10
        assert result['region_threshold'] == 0.05
        assert result['dominant_colors'] == json.dumps(dominant_colors)
        assert result['brightness_average'] == 128.5
        assert result['contrast_ratio'] == 4.2
        assert result['text_regions'] == json.dumps(text_regions)
        assert result['ui_elements'] == json.dumps(ui_elements)
        assert result['storage_location'] == "s3"
        assert result['tags'] == "baseline,regression"
        assert result['test_phase'] == "validation"
        assert result['importance_level'] == "high"


@pytest.mark.unit
@pytest.mark.database
class TestEnvironmentModel:
    """Test Environment model functionality."""

    def test_environment_creation_with_defaults(self):
        """Test creating environment with default values."""
        env = Environment(name="Test Environment")
        
        assert env.name == "Test Environment"
        assert env.environment_type == "development"
        assert env.config == {}
        assert env.variables == {}
        assert env.browser_config == {}
        assert env.api_endpoints == {}
        assert env.is_active is True
        assert env.is_default is False

    def test_environment_to_dict_complete(self):
        """Test Environment to_dict with complete configuration."""
        now = datetime.now()
        config = {"timeout": 30, "retries": 3}
        variables = {"DB_HOST": "localhost", "API_KEY": "secret"}
        browser_config = {"browser": "chrome", "headless": True}
        api_endpoints = {"auth": "/api/auth", "users": "/api/users"}
        
        env = Environment(
            id=1,
            name="Production Environment",
            description="Production testing environment",
            environment_type="production",
            base_url="https://prod.example.com",
            config=config,
            variables=variables,
            browser_config=browser_config,
            api_endpoints=api_endpoints,
            is_active=True,
            is_default=True,
            created_by=1,
            created_at=now,
            updated_at=now
        )
        
        result = env.to_dict()
        
        assert result['id'] == 1
        assert result['name'] == "Production Environment"
        assert result['description'] == "Production testing environment"
        assert result['type'] == "production"
        assert result['base_url'] == "https://prod.example.com"
        assert result['config'] == json.dumps(config)
        assert result['variables'] == json.dumps(variables)
        assert result['browser_config'] == json.dumps(browser_config)
        assert result['api_endpoints'] == json.dumps(api_endpoints)
        assert result['is_active'] == 1
        assert result['is_default'] == 1
        assert result['created_by'] == 1


@pytest.mark.unit
@pytest.mark.database
class TestModelRegistry:
    """Test model registry and utility functions."""

    def test_model_registry_contains_all_models(self):
        """Test that model registry contains all expected models."""
        expected_models = [
            'User', 'Project', 'TestSuite', 'TestCase', 'Test', 
            'TestResult', 'TestStep', 'Defect', 'ValidationRule', 
            'ScreenshotArtifact', 'Environment'
        ]
        
        for model_name in expected_models:
            assert model_name in MODEL_REGISTRY
            assert MODEL_REGISTRY[model_name] is not None

    def test_get_model_class_existing(self):
        """Test getting existing model class."""
        user_class = get_model_class('User')
        assert user_class == User
        
        project_class = get_model_class('Project')
        assert project_class == Project

    def test_get_model_class_nonexistent(self):
        """Test getting non-existent model class."""
        result = get_model_class('NonExistentModel')
        assert result is None

    def test_all_models_have_to_dict_method(self):
        """Test that all models have to_dict method."""
        for model_name, model_class in MODEL_REGISTRY.items():
            # Create instance with minimal required fields
            if model_name == 'User':
                instance = model_class(username="test")
            elif model_name == 'Project':
                instance = model_class(name="test")
            elif model_name == 'TestCase':
                instance = model_class(name="test")
            elif model_name == 'ScreenshotArtifact':
                instance = model_class(name="test", file_path="/test.png")
            elif model_name == 'Environment':
                instance = model_class(name="test")
            elif model_name == 'ValidationRule':
                instance = model_class(name="test")
            elif model_name == 'Defect':
                instance = model_class(title="test")
            else:
                instance = model_class()
            
            assert hasattr(instance, 'to_dict')
            assert callable(instance.to_dict)
            
            # Test that to_dict returns a dictionary
            result = instance.to_dict()
            assert isinstance(result, dict)

    def test_all_models_have_from_row_method(self):
        """Test that all models have from_row class method."""
        for model_name, model_class in MODEL_REGISTRY.items():
            assert hasattr(model_class, 'from_row')
            assert callable(model_class.from_row)


@pytest.mark.unit
@pytest.mark.database
class TestModelEnums:
    """Test model enums and their values."""

    def test_user_role_enum(self):
        """Test UserRole enum values."""
        assert UserRole.USER.value == "user"
        assert UserRole.ADMIN.value == "admin"
        
        # Test enum can be created from string
        assert UserRole("user") == UserRole.USER
        assert UserRole("admin") == UserRole.ADMIN

    def test_test_status_enum(self):
        """Test TestStatus enum has expected values."""
        expected_statuses = [
            "draft", "active", "archived", "pending", "running",
            "completed", "failed", "cancelled", "passed", "skipped", "error"
        ]
        
        for status in expected_statuses:
            # Should not raise exception
            TestStatus(status)

    def test_test_type_enum(self):
        """Test TestType enum values."""
        assert TestType.UNIT.value == "UNIT"
        assert TestType.INTEGRATION.value == "INTEGRATION"
        assert TestType.E2E.value == "E2E"
        assert TestType.PERFORMANCE.value == "PERFORMANCE"

    def test_defect_severity_enum(self):
        """Test DefectSeverity enum values."""
        assert DefectSeverity.CRITICAL.value == "critical"
        assert DefectSeverity.HIGH.value == "high"
        assert DefectSeverity.MEDIUM.value == "medium"
        assert DefectSeverity.LOW.value == "low"

    def test_defect_status_enum(self):
        """Test DefectStatus enum values."""
        expected_statuses = ["open", "in_progress", "resolved", "closed", "rejected", "reopen"]
        
        for status in expected_statuses:
            DefectStatus(status)  # Should not raise

    def test_validation_rule_type_enum(self):
        """Test ValidationRuleType enum values."""
        expected_types = ["element", "visual", "performance", "content", "behavior", "custom"]
        
        for rule_type in expected_types:
            ValidationRuleType(rule_type)

    def test_screenshot_type_enum(self):
        """Test ScreenshotType enum values."""
        expected_types = [
            "full_page", "viewport", "element", "comparison_baseline",
            "comparison_actual", "diff_result"
        ]
        
        for screenshot_type in expected_types:
            ScreenshotType(screenshot_type)

    def test_storage_location_enum(self):
        """Test StorageLocation enum values."""
        assert StorageLocation.LOCAL.value == "local"
        assert StorageLocation.S3.value == "s3"
        assert StorageLocation.GCS.value == "gcs"
        assert StorageLocation.AZURE.value == "azure"