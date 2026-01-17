"""
WinTestLab v7.0 - API Request Models
Request validation models for desktop API
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, validator
from enum import Enum

# Authentication requests
class LoginRequest(BaseModel):
    """User login request"""
    username: str = Field(..., min_length=1, max_length=50, description="Username")
    password: str = Field(..., min_length=1, description="Password")

# Test plan requests
class TestPlanCreate(BaseModel):
    """Create test plan request"""
    name: str = Field(..., min_length=1, max_length=200, description="Test plan name")
    description: Optional[str] = Field(None, max_length=1000, description="Test plan description")
    test_type: str = Field(..., pattern="^(UNIT|INTEGRATION|E2E|PERFORMANCE)$", description="Test type")
    config: Dict[str, Any] = Field(default_factory=dict, description="Test configuration")
    tags: List[str] = Field(default_factory=list, description="Test plan tags")

    @validator('tags')
    def validate_tags(cls, v):
        if len(v) > 10:
            raise ValueError("Maximum 10 tags allowed")
        return [tag.strip().lower() for tag in v if tag.strip()]

class TestPlanUpdate(BaseModel):
    """Update test plan request"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    status: Optional[str] = Field(None, pattern="^(draft|active|archived)$")
    config: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None

    @validator('tags')
    def validate_tags(cls, v):
        if v and len(v) > 10:
            raise ValueError("Maximum 10 tags allowed")
        return [tag.strip().lower() for tag in v if tag.strip()] if v else v

# Test case requests
class TestStepCreate(BaseModel):
    """Test step for test case"""
    action: str = Field(..., min_length=1, max_length=500, description="Action to perform")
    expected: str = Field(..., min_length=1, max_length=500, description="Expected result")

class TestCaseCreate(BaseModel):
    """Create test case request"""
    test_plan_id: int = Field(..., ge=1, description="Test plan ID")
    name: str = Field(..., min_length=1, max_length=200, description="Test case name")
    description: Optional[str] = Field(None, max_length=1000, description="Test case description")
    priority: int = Field(5, ge=1, le=10, description="Priority (1-10 scale)")
    estimated_duration: Optional[int] = Field(None, ge=1, description="Estimated duration in seconds")
    preconditions: Dict[str, Any] = Field(default_factory=dict, description="Test preconditions")
    steps: List[TestStepCreate] = Field(..., min_items=1, description="Test steps")
    expected_results: Dict[str, Any] = Field(default_factory=dict, description="Expected results")
    tags: List[str] = Field(default_factory=list, description="Test case tags")

    @validator('steps')
    def validate_steps(cls, v):
        if len(v) > 50:
            raise ValueError("Maximum 50 steps allowed per test case")
        return v

# Execution requests
class ExecutionConfig(BaseModel):
    """Execution configuration"""
    parallel_workers: int = Field(2, ge=1, le=10, description="Number of parallel workers")
    continue_on_failure: bool = Field(True, description="Continue execution on test failure")
    retry_failed: bool = Field(True, description="Retry failed tests")
    max_retries: int = Field(2, ge=0, le=5, description="Maximum number of retries")
    timeout_seconds: int = Field(3600, ge=60, le=14400, description="Execution timeout in seconds")
    browser_type: str = Field("chromium", pattern="^(chromium|firefox|webkit)$", description="Browser type")
    headless: bool = Field(True, description="Run browser in headless mode")

class ExecutionCreate(BaseModel):
    """Create test execution request"""
    test_plan_id: int = Field(..., ge=1, description="Test plan ID")
    config: ExecutionConfig = Field(default_factory=ExecutionConfig, description="Execution configuration")
    notify_desktop: bool = Field(True, description="Send desktop notifications")

class ExecutionRetry(BaseModel):
    """Retry failed tests request"""
    only_failed: bool = Field(True, description="Only retry failed tests")
    max_retries: int = Field(2, ge=0, le=5, description="Maximum retries per test")

# Browser session requests
class ViewportConfig(BaseModel):
    """Browser viewport configuration"""
    width: int = Field(1920, ge=800, le=3840)
    height: int = Field(1080, ge=600, le=2160)

class RecordingConfig(BaseModel):
    """Browser recording configuration"""
    enabled: bool = Field(False, description="Enable session recording")
    save_path: str = Field(..., min_length=1, description="Recording save path")

class BrowserSessionCreate(BaseModel):
    """Create browser session request"""
    browser_type: str = Field("chromium", pattern="^(chromium|firefox|webkit)$")
    headless: bool = Field(True)
    viewport: ViewportConfig = Field(default_factory=ViewportConfig)
    user_agent: Optional[str] = Field(None, max_length=500)
    recording: Optional[RecordingConfig] = None

class NavigationRequest(BaseModel):
    """Browser navigation request"""
    url: str = Field(..., pattern=r"https?://.*", description="URL to navigate to")
    wait_until: str = Field("networkidle", pattern="^(load|domcontentloaded|networkidle)$")
    timeout: int = Field(30000, ge=1000, le=120000, description="Navigation timeout in milliseconds")

class InteractionRequest(BaseModel):
    """Browser interaction request"""
    selector: str = Field(..., min_length=1, max_length=200, description="CSS selector")
    action: str = Field(..., pattern="^(click|fill|select|hover|focus|clear)$", description="Action type")
    value: Optional[str] = Field(None, max_length=1000, description="Value for fill/select actions")
    wait_for: str = Field("visible", pattern="^(visible|hidden|attached|detached)$")
    timeout: int = Field(5000, ge=100, le=30000, description="Action timeout in milliseconds")

class ScreenshotRequest(BaseModel):
    """Screenshot capture request"""
    full_page: bool = Field(True, description="Capture full page")
    save_path: str = Field(..., min_length=1, description="Screenshot save path")
    quality: Optional[int] = Field(None, ge=1, le=100, description="JPEG quality (1-100)")

# Validation requests
class ElementValidation(BaseModel):
    """Element validation rule"""
    selector: str = Field(..., min_length=1, max_length=200)
    property: str = Field(..., pattern="^(text|value|attribute|style)$")
    expected: str = Field(..., min_length=1, max_length=1000)
    comparison: str = Field("equals", pattern="^(equals|contains|regex|greater_than|less_than)$")
    attribute_name: Optional[str] = Field(None, max_length=100)

class ElementValidationRequest(BaseModel):
    """Element validation request"""
    session_id: int = Field(..., ge=1)
    validations: List[ElementValidation] = Field(..., min_items=1, max_items=20)

class IgnoreRegion(BaseModel):
    """Visual comparison ignore region"""
    x: int = Field(..., ge=0)
    y: int = Field(..., ge=0)
    width: int = Field(..., ge=1)
    height: int = Field(..., ge=1)

class VisualValidationRequest(BaseModel):
    """Visual validation request"""
    session_id: int = Field(..., ge=1)
    baseline_path: str = Field(..., min_length=1, description="Path to baseline image")
    threshold: float = Field(0.95, ge=0.0, le=1.0, description="Similarity threshold")
    ignore_regions: List[IgnoreRegion] = Field(default_factory=list, max_items=10)

class PerformanceThresholds(BaseModel):
    """Performance validation thresholds"""
    page_load_time: int = Field(3000, ge=100, le=60000, description="Max page load time in ms")
    first_contentful_paint: int = Field(1500, ge=100, le=30000, description="Max FCP time in ms")
    time_to_interactive: int = Field(5000, ge=100, le=60000, description="Max TTI time in ms")

class PerformanceValidationRequest(BaseModel):
    """Performance validation request"""
    session_id: int = Field(..., ge=1)
    thresholds: PerformanceThresholds = Field(default_factory=PerformanceThresholds)

# Artifact requests
class ArtifactUpload(BaseModel):
    """Artifact upload request"""
    type: str = Field(..., pattern="^(screenshot|video|log|report)$", description="Artifact type")
    name: str = Field(..., min_length=1, max_length=200, description="Artifact name")
    file_path: Optional[str] = Field(None, min_length=1, description="Local file path")
    test_id: Optional[int] = Field(None, ge=1, description="Associated test ID")
    step: Optional[int] = Field(None, ge=1, description="Test step number")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

# Report requests
class ReportCreate(BaseModel):
    """Report generation request"""
    execution_id: int = Field(..., ge=1, description="Execution ID")
    format: str = Field("html", pattern="^(html|pdf|json)$", description="Report format")
    template: str = Field("detailed", pattern="^(summary|detailed|minimal)$", description="Report template")
    output_path: str = Field(..., min_length=1, description="Output directory path")
    include_sections: List[str] = Field(
        default_factory=lambda: ["summary", "test_results", "screenshots"],
        description="Sections to include"
    )

    @validator('include_sections')
    def validate_sections(cls, v):
        valid_sections = ["summary", "test_results", "screenshots", "performance_metrics", "errors", "logs"]
        invalid = [s for s in v if s not in valid_sections]
        if invalid:
            raise ValueError(f"Invalid sections: {invalid}")
        return v

# System requests
class BackupRequest(BaseModel):
    """Database backup request"""
    backup_path: str = Field(..., min_length=1, description="Backup directory path")
    include_artifacts: bool = Field(False, description="Include artifact files in backup")

class CleanupRequest(BaseModel):
    """Data cleanup request"""
    older_than_days: int = Field(30, ge=1, le=365, description="Delete data older than X days")
    cleanup_artifacts: bool = Field(True, description="Clean up artifact files")
    cleanup_logs: bool = Field(True, description="Clean up log files")
    dry_run: bool = Field(False, description="Preview changes without executing")

# Desktop integration requests
class NotificationRequest(BaseModel):
    """Desktop notification request"""
    title: str = Field(..., min_length=1, max_length=100, description="Notification title")
    message: str = Field(..., min_length=1, max_length=500, description="Notification message")
    icon: str = Field("info", pattern="^(info|success|warning|error)$", description="Notification icon")
    duration: int = Field(5000, ge=1000, le=30000, description="Display duration in milliseconds")
    action_url: Optional[str] = Field(None, max_length=500, description="Action URL")

class FileAssociationRequest(BaseModel):
    """File association request"""
    extensions: List[str] = Field(..., min_items=1, description="File extensions to register")
    register: bool = Field(True, description="Register or unregister associations")

    @validator('extensions')
    def validate_extensions(cls, v):
        for ext in v:
            if not ext.startswith('.'):
                raise ValueError("Extensions must start with a dot")
            if len(ext) > 10:
                raise ValueError("Extension too long")
        return v

# Environment Management requests
class EnvironmentCreate(BaseModel):
    """Create environment request"""
    name: str = Field(..., min_length=1, max_length=200, description="Environment name")
    description: Optional[str] = Field(None, max_length=1000, description="Environment description")
    environment_type: str = Field("development", pattern="^(development|staging|production)$", description="Environment type")
    base_url: Optional[str] = Field(None, description="Base URL for the environment")
    config: Dict[str, Any] = Field(default_factory=dict, description="Environment configuration")
    variables: Dict[str, str] = Field(default_factory=dict, description="Environment variables")
    browser_config: Dict[str, Any] = Field(default_factory=dict, description="Browser configuration")
    api_endpoints: Dict[str, str] = Field(default_factory=dict, description="API endpoints")
    is_default: bool = Field(False, description="Set as default environment")

class EnvironmentUpdate(BaseModel):
    """Update environment request"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    environment_type: Optional[str] = Field(None, pattern="^(development|staging|production)$")
    base_url: Optional[str] = None
    config: Optional[Dict[str, Any]] = None
    variables: Optional[Dict[str, str]] = None
    browser_config: Optional[Dict[str, Any]] = None
    api_endpoints: Optional[Dict[str, str]] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None

# Validation Rules requests
class ValidationRuleCreate(BaseModel):
    """Create validation rule request"""
    name: str = Field(..., min_length=1, max_length=200, description="Rule name")
    description: Optional[str] = Field(None, max_length=1000, description="Rule description")
    rule_type: str = Field(..., pattern="^(element|visual|performance|content|behavior|custom)$", description="Rule type")
    category: str = Field("general", description="Rule category")
    selector: Optional[str] = Field(None, max_length=500, description="CSS selector")
    validation_logic: Dict[str, Any] = Field(..., description="Validation logic configuration")
    expected_value: Optional[str] = Field(None, max_length=1000, description="Expected value")
    threshold_config: Dict[str, Any] = Field(default_factory=dict, description="Threshold configuration")
    is_template: bool = Field(False, description="Is this a template rule")
    template_variables: List[str] = Field(default_factory=list, description="Template variables")
    custom_validator_code: Optional[str] = Field(None, description="Custom validation code")
    validation_function: Optional[str] = Field(None, max_length=200, description="Validation function name")
    retry_count: int = Field(0, ge=0, le=10, description="Retry count on failure")
    timeout_seconds: int = Field(30, ge=1, le=300, description="Timeout in seconds")
    execution_order: int = Field(0, ge=0, description="Execution order")
    failure_action: str = Field("continue", pattern="^(continue|stop|retry|skip_remaining)$", description="Action on failure")
    failure_severity: str = Field("medium", pattern="^(critical|high|medium|low|info)$", description="Failure severity")

class ValidationRuleUpdate(BaseModel):
    """Update validation rule request"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    rule_type: Optional[str] = Field(None, pattern="^(element|visual|performance|content|behavior|custom)$")
    category: Optional[str] = None
    selector: Optional[str] = Field(None, max_length=500)
    validation_logic: Optional[Dict[str, Any]] = None
    expected_value: Optional[str] = Field(None, max_length=1000)
    threshold_config: Optional[Dict[str, Any]] = None
    custom_validator_code: Optional[str] = None
    validation_function: Optional[str] = Field(None, max_length=200)
    is_active: Optional[bool] = None
    retry_count: Optional[int] = Field(None, ge=0, le=10)
    timeout_seconds: Optional[int] = Field(None, ge=1, le=300)
    execution_order: Optional[int] = Field(None, ge=0)
    failure_action: Optional[str] = Field(None, pattern="^(continue|stop|retry|skip_remaining)$")
    failure_severity: Optional[str] = Field(None, pattern="^(critical|high|medium|low|info)$")

class ValidationRuleTemplate(BaseModel):
    """Validation rule template creation request"""
    template_id: int = Field(..., ge=1, description="Template rule ID")
    variable_values: Dict[str, str] = Field(..., description="Template variable values")
    name: str = Field(..., min_length=1, max_length=200, description="Instance name")
    description: Optional[str] = Field(None, max_length=1000, description="Instance description")

class ValidationRuleExecute(BaseModel):
    """Execute validation rule request"""
    rule_ids: List[int] = Field(..., min_items=1, max_items=50, description="Rule IDs to execute")
    session_id: Optional[int] = Field(None, ge=1, description="Browser session ID")
    execution_id: Optional[int] = Field(None, ge=1, description="Test execution ID")
    test_result_id: Optional[int] = Field(None, ge=1, description="Test result ID")
    context: Dict[str, Any] = Field(default_factory=dict, description="Execution context")

# Artifact Management requests
class ArtifactFilter(BaseModel):
    """Artifact filtering request"""
    artifact_type: Optional[str] = Field(None, pattern="^(screenshot|video|log|report)$")
    execution_id: Optional[int] = Field(None, ge=1)
    test_result_id: Optional[int] = Field(None, ge=1)
    browser_session_id: Optional[int] = Field(None, ge=1)
    has_differences: Optional[bool] = None
    date_from: Optional[str] = Field(None, description="Filter from date (ISO format)")
    date_to: Optional[str] = Field(None, description="Filter to date (ISO format)")
    tags: Optional[List[str]] = Field(None, max_items=10, description="Filter by tags")

class ScreenshotUpload(BaseModel):
    """Screenshot upload request"""
    name: str = Field(..., min_length=1, max_length=200, description="Screenshot name")
    description: Optional[str] = Field(None, max_length=1000, description="Screenshot description")
    file_path: str = Field(..., min_length=1, description="Local file path")
    screenshot_type: str = Field("full_page", pattern="^(full_page|viewport|element|comparison_baseline|comparison_actual|diff_result)$")
    capture_method: str = Field("manual", pattern="^(automatic|manual|on_failure|scheduled)$")
    execution_id: Optional[int] = Field(None, ge=1, description="Associated execution ID")
    test_result_id: Optional[int] = Field(None, ge=1, description="Associated test result ID")
    browser_session_id: Optional[int] = Field(None, ge=1, description="Browser session ID")
    page_url: Optional[str] = Field(None, description="Page URL when screenshot was taken")
    element_selector: Optional[str] = Field(None, max_length=500, description="Element selector for element screenshots")
    tags: List[str] = Field(default_factory=list, max_items=10, description="Screenshot tags")
    importance_level: str = Field("normal", pattern="^(critical|high|normal|low)$", description="Importance level")
    retention_days: Optional[int] = Field(None, ge=1, le=3650, description="Retention period in days")

class ScreenshotCompare(BaseModel):
    """Screenshot comparison request"""
    baseline_id: int = Field(..., ge=1, description="Baseline screenshot ID")
    compare_file_path: str = Field(..., min_length=1, description="File to compare with baseline")
    threshold: float = Field(0.05, ge=0.0, le=1.0, description="Difference threshold (0.0 to 1.0)")
    ignore_regions: List[Dict[str, int]] = Field(default_factory=list, max_items=20, description="Regions to ignore")
    pixel_threshold: int = Field(0, ge=0, le=255, description="Pixel-level threshold")
    region_threshold: float = Field(0.01, ge=0.0, le=1.0, description="Region-based threshold")
    save_diff_image: bool = Field(True, description="Save difference image")

    @validator('ignore_regions')
    def validate_ignore_regions(cls, v):
        if not v:
            return v
        for region in v:
            required_keys = ['x', 'y', 'width', 'height']
            if not all(key in region for key in required_keys):
                raise ValueError(f"Each ignore region must have keys: {required_keys}")
            if any(region[key] < 0 for key in required_keys):
                raise ValueError("Region coordinates and dimensions must be non-negative")
        return v

# Browser enhancements
class BrowserRecordingStart(BaseModel):
    """Start browser recording request"""
    session_id: int = Field(..., ge=1, description="Browser session ID")
    recording_type: str = Field("video", pattern="^(video|screenshots|both)$", description="Recording type")
    quality: str = Field("medium", pattern="^(low|medium|high)$", description="Recording quality")
    fps: int = Field(15, ge=5, le=60, description="Frames per second for video")
    save_path: str = Field(..., min_length=1, description="Recording save path")

class BrowserRecordingStop(BaseModel):
    """Stop browser recording request"""
    session_id: int = Field(..., ge=1, description="Browser session ID")

class BrowserNetworkCapture(BaseModel):
    """Browser network traffic capture request"""
    session_id: int = Field(..., ge=1, description="Browser session ID")
    capture_requests: bool = Field(True, description="Capture HTTP requests")
    capture_responses: bool = Field(True, description="Capture HTTP responses")
    capture_websockets: bool = Field(False, description="Capture WebSocket traffic")
    filter_domains: Optional[List[str]] = Field(None, max_items=10, description="Domain filter")
    capture_body: bool = Field(False, description="Capture request/response bodies")

    @validator('filter_domains')
    def validate_filter_domains(cls, v):
        if not v:
            return v
        for domain in v:
            if not isinstance(domain, str) or len(domain.strip()) == 0:
                raise ValueError("Domain names must be non-empty strings")
        return v

class BrowserConsoleCapture(BaseModel):
    """Browser console log capture request"""
    session_id: int = Field(..., ge=1, description="Browser session ID")
    log_levels: List[str] = Field(
        default_factory=lambda: ["error", "warn", "info"],
        description="Console log levels to capture"
    )
    include_stack_traces: bool = Field(True, description="Include stack traces for errors")

    @validator('log_levels')
    def validate_log_levels(cls, v):
        valid_levels = ['error', 'warn', 'info', 'log', 'debug']
        for level in v:
            if level not in valid_levels:
                raise ValueError(f"Invalid log level: {level}. Valid levels: {valid_levels}")
        return v

class BrowserPerformanceCapture(BaseModel):
    """Browser performance metrics capture request"""
    session_id: int = Field(..., ge=1, description="Browser session ID")
    metrics: List[str] = Field(
        default_factory=lambda: ["navigation", "paint", "layout", "script"],
        description="Performance metrics to capture"
    )
    duration_seconds: int = Field(60, ge=5, le=600, description="Capture duration in seconds")

    @validator('metrics')
    def validate_performance_metrics(cls, v):
        valid_metrics = ['navigation', 'paint', 'layout', 'script', 'resource', 'memory']
        for metric in v:
            if metric not in valid_metrics:
                raise ValueError(f"Invalid metric: {metric}. Valid metrics: {valid_metrics}")
        return v

# WebSocket requests
class WebSocketMessage(BaseModel):
    """WebSocket message structure"""
    type: str = Field(..., pattern="^(execution_update|validation_progress|browser_event|system_status)$")
    data: Dict[str, Any] = Field(..., description="Message data")
    timestamp: Optional[str] = Field(None, description="Message timestamp")
    session_id: Optional[str] = Field(None, description="Session identifier")