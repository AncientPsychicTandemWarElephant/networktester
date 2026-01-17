"""
WinTestLab v7.0 - API Response Models
Standardized response models for desktop API
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field
import time
import uuid

class Meta(BaseModel):
    """Response metadata"""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    version: str = "1.0"

class ErrorDetail(BaseModel):
    """Error detail structure"""
    code: str = Field(..., description="Error code")
    message: str = Field(..., description="Human readable error message")
    field: Optional[str] = Field(None, description="Field that caused the error")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional error context")

class StandardResponse(BaseModel):
    """Standard API response wrapper"""
    success: bool = Field(..., description="Whether the request was successful")
    data: Optional[Any] = Field(None, description="Response data")
    meta: Meta = Field(default_factory=Meta, description="Response metadata")
    errors: List[ErrorDetail] = Field(default_factory=list, description="List of errors if any")

class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    data: Optional[Any] = None
    meta: Meta = Field(default_factory=Meta)
    errors: List[ErrorDetail] = Field(..., description="List of errors")

class SuccessResponse(BaseModel):
    """Success response model"""
    success: bool = True
    data: Any = Field(..., description="Response data")
    meta: Meta = Field(default_factory=Meta)
    errors: List[ErrorDetail] = Field(default_factory=list)

class PaginatedResponse(BaseModel):
    """Paginated response data"""
    items: List[Any] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    pages: int = Field(..., description="Total number of pages")
    limit: int = Field(..., description="Items per page")

# Authentication responses
class LoginResponse(BaseModel):
    """Login response data"""
    token: str = Field(..., description="Authentication token")
    user: Dict[str, Any] = Field(..., description="User information")
    expires_in: int = Field(..., description="Token expiration in seconds")

class AuthStatusResponse(BaseModel):
    """Authentication status response"""
    authenticated: bool = Field(..., description="Whether user is authenticated")
    user: Optional[Dict[str, Any]] = Field(None, description="User information if authenticated")
    session_expires: Optional[str] = Field(None, description="Session expiration time")

# Test plan responses
class TestPlanSummary(BaseModel):
    """Test plan summary for list responses"""
    id: int
    name: str
    status: str
    test_type: str
    tags: List[str] = Field(default_factory=list)
    created_at: str
    test_cases_count: int = 0
    last_execution: Optional[str] = None

class TestPlanDetail(BaseModel):
    """Detailed test plan information"""
    id: int
    name: str
    description: Optional[str] = None
    test_type: str
    status: str
    config: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)
    created_at: str
    updated_at: Optional[str] = None
    test_cases: List[Dict[str, Any]] = Field(default_factory=list)
    recent_executions: List[Dict[str, Any]] = Field(default_factory=list)
    statistics: Dict[str, Any] = Field(default_factory=dict)

# Execution responses
class ExecutionProgress(BaseModel):
    """Test execution progress"""
    total: int = Field(..., description="Total number of tests")
    completed: int = Field(..., description="Number of completed tests")
    passed: int = Field(..., description="Number of passed tests")
    failed: int = Field(..., description="Number of failed tests")
    skipped: int = Field(..., description="Number of skipped tests")

class ExecutionStatus(BaseModel):
    """Test execution status"""
    id: int
    status: str
    progress: ExecutionProgress
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    duration_ms: Optional[int] = None
    current_test: Optional[str] = None
    results: List[Dict[str, Any]] = Field(default_factory=list)

class ExecutionSummary(BaseModel):
    """Execution summary response"""
    execution_id: int
    status: str
    estimated_duration: Optional[int] = None
    websocket_url: Optional[str] = None

# Browser session responses
class BrowserSession(BaseModel):
    """Browser session information"""
    session_id: int
    browser_type: str
    status: str
    websocket_url: Optional[str] = None

class ScreenshotResponse(BaseModel):
    """Screenshot capture response"""
    screenshot_path: str
    size: int
    dimensions: Dict[str, int]
    url: str

# Validation responses
class ValidationResult(BaseModel):
    """Individual validation result"""
    selector: str
    passed: bool
    actual: Any
    expected: Any
    error: Optional[str] = None

class ElementValidationResponse(BaseModel):
    """Element validation response"""
    passed: bool
    results: List[ValidationResult]

class VisualValidationResponse(BaseModel):
    """Visual validation response"""
    similarity_score: float
    passed: bool
    diff_image_path: Optional[str] = None
    different_pixels: int = 0

class PerformanceValidationResponse(BaseModel):
    """Performance validation response"""
    passed: bool
    metrics: Dict[str, float]
    thresholds: Dict[str, float]
    violations: List[str] = Field(default_factory=list)

# Artifact responses
class ArtifactInfo(BaseModel):
    """Artifact information"""
    artifact_id: int
    file_path: str
    url: str
    size: int
    type: str
    name: Optional[str] = None
    created_at: Optional[str] = None

# Report responses
class ReportStatus(BaseModel):
    """Report generation status"""
    report_id: int
    status: str
    estimated_time: Optional[int] = None
    output_path: Optional[str] = None

class ReportInfo(BaseModel):
    """Report information"""
    report_id: int
    status: str
    format: str
    file_path: Optional[str] = None
    url: Optional[str] = None
    size: Optional[int] = None

class TrendData(BaseModel):
    """Trend analysis data point"""
    date: str
    pass_rate: float
    avg_duration: float
    total_executions: int

class TrendsResponse(BaseModel):
    """Trends analysis response"""
    period: Dict[str, str]
    trends: List[TrendData]

# System responses
class SystemCheck(BaseModel):
    """Individual system check"""
    component: str
    status: str
    details: Optional[Dict[str, Any]] = None

class HealthResponse(BaseModel):
    """System health response"""
    status: str
    checks: Dict[str, str]
    version: str
    uptime: int
    local_time: str
    disk_space: Dict[str, float]

class SystemInfo(BaseModel):
    """System information response"""
    os: str
    version: str
    architecture: str
    python_version: str
    app_version: str
    install_path: str
    data_path: str
    browsers: List[Dict[str, Any]] = Field(default_factory=list)

class BackupResponse(BaseModel):
    """Backup operation response"""
    backup_id: int
    status: str
    estimated_size_mb: Optional[float] = None
    backup_path: Optional[str] = None

class CleanupResponse(BaseModel):
    """Cleanup operation response"""
    files_deleted: int
    space_freed_mb: float
    database_records_cleaned: int

# Desktop integration responses
class NotificationResponse(BaseModel):
    """Desktop notification response"""
    sent: bool
    notification_id: Optional[str] = None

class FileAssociationInfo(BaseModel):
    """File association information"""
    extension: str
    registered: bool

class FileAssociationsResponse(BaseModel):
    """File associations response"""
    test_plans: FileAssociationInfo
    reports: FileAssociationInfo

# WebSocket message models
class WebSocketMessage(BaseModel):
    """Base WebSocket message"""
    type: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    data: Optional[Dict[str, Any]] = None

class ProgressMessage(WebSocketMessage):
    """Progress update message"""
    type: str = "progress"
    data: ExecutionProgress

class LogMessage(WebSocketMessage):
    """Log message"""
    type: str = "log"
    level: str
    message: str
    component: Optional[str] = None

class NotificationMessage(WebSocketMessage):
    """System notification message"""
    type: str = "notification"
    level: str  # info, warning, error
    message: str
    action_url: Optional[str] = None

# Environment responses
class EnvironmentResponse(BaseModel):
    """Environment information response"""
    id: int
    name: str
    description: Optional[str] = None
    environment_type: str
    base_url: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    variables: Dict[str, str] = Field(default_factory=dict)
    browser_config: Dict[str, Any] = Field(default_factory=dict)
    api_endpoints: Dict[str, str] = Field(default_factory=dict)
    is_active: bool
    is_default: bool
    created_by: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

# Validation Rule responses
class ValidationRuleResponse(BaseModel):
    """Validation rule information response"""
    id: int
    name: str
    description: Optional[str] = None
    rule_type: str
    category: str
    selector: Optional[str] = None
    validation_logic: Dict[str, Any] = Field(default_factory=dict)
    expected_value: Optional[str] = None
    threshold_config: Dict[str, Any] = Field(default_factory=dict)
    is_template: bool
    template_variables: List[str] = Field(default_factory=list)
    parent_template_id: Optional[int] = None
    custom_validator_code: Optional[str] = None
    validation_function: Optional[str] = None
    is_active: bool
    retry_count: int
    timeout_seconds: int
    execution_order: int
    failure_action: str
    failure_severity: str
    usage_count: int
    last_used_at: Optional[str] = None
    success_rate: float
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

class ValidationRuleExecutionResult(BaseModel):
    """Validation rule execution result"""
    rule_id: int
    rule_name: str
    status: str  # passed, failed, error, skipped
    execution_time_ms: Optional[int] = None
    actual_value: Optional[str] = None
    expected_value: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    context: Dict[str, Any] = Field(default_factory=dict)

class ValidationRuleExecutionResponse(BaseModel):
    """Validation rule execution response"""
    execution_id: str
    total_rules: int
    passed_rules: int
    failed_rules: int
    error_rules: int
    skipped_rules: int
    execution_time_ms: int
    results: List[ValidationRuleExecutionResult]
    summary: Dict[str, Any] = Field(default_factory=dict)

class ValidationRuleStatsResponse(BaseModel):
    """Validation rule usage statistics"""
    rule_id: int
    name: str
    rule_type: str
    category: str
    usage_count: int
    success_rate: float
    avg_execution_time_ms: Optional[float] = None
    last_used_at: Optional[str] = None
    failure_rate: float
    most_common_failures: List[str] = Field(default_factory=list)

# Screenshot Artifact responses
class ScreenshotArtifactResponse(BaseModel):
    """Screenshot artifact information response"""
    id: int
    name: str
    description: Optional[str] = None
    file_path: str
    relative_path: Optional[str] = None
    file_size: Optional[int] = None
    image_format: str
    image_quality: int
    width: Optional[int] = None
    height: Optional[int] = None
    color_depth: Optional[int] = None
    has_alpha: bool
    image_hash: Optional[str] = None
    execution_id: Optional[int] = None
    test_result_id: Optional[int] = None
    test_step_id: Optional[int] = None
    browser_session_id: Optional[int] = None
    page_url: Optional[str] = None
    element_selector: Optional[str] = None
    screenshot_type: str
    capture_method: str
    baseline_id: Optional[int] = None
    comparison_result: Dict[str, Any] = Field(default_factory=dict)
    diff_percentage: Optional[float] = None
    similarity_score: Optional[float] = None
    has_differences: bool
    difference_regions: List[Dict[str, Any]] = Field(default_factory=list)
    pixel_threshold: int
    region_threshold: float
    dominant_colors: List[str] = Field(default_factory=list)
    brightness_average: Optional[float] = None
    contrast_ratio: Optional[float] = None
    text_regions: List[Dict[str, Any]] = Field(default_factory=list)
    ui_elements: List[Dict[str, Any]] = Field(default_factory=list)
    storage_location: str
    retention_policy: str
    auto_cleanup_after: Optional[str] = None
    is_archived: bool
    archive_path: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    test_phase: Optional[str] = None
    importance_level: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    accessed_count: int
    last_accessed_at: Optional[str] = None

class ScreenshotComparisonResponse(BaseModel):
    """Screenshot comparison result response"""
    comparison_id: str
    baseline_id: int
    baseline_path: str
    compared_file_path: str
    diff_image_path: Optional[str] = None
    similarity_score: float
    diff_percentage: float
    has_differences: bool
    pixel_differences: int
    different_regions: List[Dict[str, Any]] = Field(default_factory=list)
    threshold_used: float
    pixel_threshold_used: int
    region_threshold_used: float
    comparison_time_ms: int
    status: str  # passed, failed, error
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ArtifactUploadResponse(BaseModel):
    """Artifact upload response"""
    artifact_id: int
    file_path: str
    relative_path: Optional[str] = None
    file_size: int
    checksum: Optional[str] = None
    uploaded_at: str
    status: str  # uploaded, processing, ready, error
    processing_info: Dict[str, Any] = Field(default_factory=dict)

# Enhanced Browser responses
class BrowserSessionDetailResponse(BaseModel):
    """Detailed browser session information"""
    session_id: int
    browser_type: str
    status: str
    headless: bool
    viewport: Dict[str, int]
    user_agent: Optional[str] = None
    current_url: Optional[str] = None
    created_at: str
    last_activity: Optional[str] = None
    navigation_history: List[Dict[str, Any]] = Field(default_factory=list)
    interactions: List[Dict[str, Any]] = Field(default_factory=list)
    screenshots: List[Dict[str, Any]] = Field(default_factory=list)
    recording_enabled: bool = False
    recording_info: Optional[Dict[str, Any]] = None
    network_capture_enabled: bool = False
    console_capture_enabled: bool = False
    performance_capture_enabled: bool = False
    websocket_url: Optional[str] = None

class BrowserRecordingResponse(BaseModel):
    """Browser recording response"""
    session_id: int
    recording_id: str
    status: str  # started, stopped, processing, ready, error
    recording_type: str
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    duration_seconds: Optional[float] = None
    quality: str
    fps: Optional[int] = None
    started_at: Optional[str] = None
    stopped_at: Optional[str] = None
    error_message: Optional[str] = None

class BrowserNetworkCaptureResponse(BaseModel):
    """Browser network capture response"""
    session_id: int
    capture_id: str
    status: str  # started, stopped, ready, error
    requests_captured: int = 0
    responses_captured: int = 0
    websocket_messages: int = 0
    data_size_bytes: int = 0
    started_at: Optional[str] = None
    stopped_at: Optional[str] = None
    export_path: Optional[str] = None
    filter_info: Dict[str, Any] = Field(default_factory=dict)

class BrowserConsoleResponse(BaseModel):
    """Browser console capture response"""
    session_id: int
    capture_id: str
    messages_captured: int = 0
    error_count: int = 0
    warning_count: int = 0
    info_count: int = 0
    log_count: int = 0
    debug_count: int = 0
    started_at: Optional[str] = None
    latest_messages: List[Dict[str, Any]] = Field(default_factory=list)
    export_path: Optional[str] = None

class BrowserPerformanceResponse(BaseModel):
    """Browser performance capture response"""
    session_id: int
    capture_id: str
    status: str  # started, stopped, ready, error
    metrics_captured: Dict[str, int] = Field(default_factory=dict)
    duration_seconds: int = 0
    started_at: Optional[str] = None
    stopped_at: Optional[str] = None
    export_path: Optional[str] = None
    performance_summary: Dict[str, Any] = Field(default_factory=dict)

# WebSocket message types for real-time updates
class ExecutionUpdateMessage(WebSocketMessage):
    """Test execution update message"""
    type: str = "execution_update"
    execution_id: int
    status: str
    progress: Optional[Dict[str, Any]] = None
    current_test: Optional[str] = None
    results_summary: Optional[Dict[str, int]] = None

class ValidationProgressMessage(WebSocketMessage):
    """Validation progress message"""
    type: str = "validation_progress"
    execution_id: Optional[str] = None
    rule_id: int
    rule_name: str
    status: str  # running, passed, failed, error
    progress_percent: float
    estimated_remaining_ms: Optional[int] = None

class BrowserEventMessage(WebSocketMessage):
    """Browser event message"""
    type: str = "browser_event"
    session_id: int
    event_type: str  # navigation, interaction, error, console
    event_data: Dict[str, Any] = Field(default_factory=dict)
    url: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())

class SystemStatusMessage(WebSocketMessage):
    """System status message"""
    type: str = "system_status"
    component: str  # database, filesystem, browser, network
    status: str  # healthy, warning, error
    details: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, float]] = None

# Analytics and Statistics responses
class ValidationAnalyticsResponse(BaseModel):
    """Validation analytics response"""
    total_rules: int
    active_rules: int
    template_rules: int
    categories: Dict[str, int] = Field(default_factory=dict)
    rule_types: Dict[str, int] = Field(default_factory=dict)
    average_success_rate: float
    most_used_rules: List[Dict[str, Any]] = Field(default_factory=list)
    recent_activity: List[Dict[str, Any]] = Field(default_factory=list)
    failure_analysis: Dict[str, Any] = Field(default_factory=dict)

class ArtifactAnalyticsResponse(BaseModel):
    """Artifact analytics response"""
    total_artifacts: int
    total_screenshots: int
    storage_usage_bytes: int
    storage_usage_mb: float
    by_type: Dict[str, int] = Field(default_factory=dict)
    by_execution: List[Dict[str, Any]] = Field(default_factory=list)
    comparison_stats: Dict[str, int] = Field(default_factory=dict)
    cleanup_candidates: int
    archived_count: int
    retention_summary: Dict[str, Any] = Field(default_factory=dict)