"""
WinTestLab v7 - Browser Automation Models
Pydantic models for browser automation and test execution
"""

import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from pydantic import BaseModel, Field, validator


class BrowserType(str, Enum):
    """Supported browser types"""
    CHROMIUM = "chromium"
    FIREFOX = "firefox"
    WEBKIT = "webkit"
    CHROME = "chrome"
    EDGE = "edge"


class SessionStatus(str, Enum):
    """Browser session status"""
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"
    STARTING = "starting"
    STOPPING = "stopping"
    CLOSED = "closed"


class ExecutionStatus(str, Enum):
    """Test execution status"""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class StepType(str, Enum):
    """Test step types"""
    NAVIGATE = "navigate"
    CLICK = "click"
    TYPE = "type"
    WAIT = "wait"
    ASSERT = "assert"
    EXTRACT = "extract"
    SCREENSHOT = "screenshot"
    SCROLL = "scroll"
    HOVER = "hover"
    SELECT = "select"
    UPLOAD = "upload"
    DOWNLOAD = "download"
    CUSTOM = "custom"


class StepStatus(str, Enum):
    """Test step status"""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"


class EvidenceType(str, Enum):
    """Evidence types"""
    SCREENSHOT = "screenshot"
    VIDEO = "video"
    HAR = "har"
    LOG = "log"
    TRACE = "trace"
    NETWORK = "network"
    CONSOLE = "console"
    PERFORMANCE = "performance"
    COVERAGE = "coverage"
    HEAP_SNAPSHOT = "heap_snapshot"
    TIMELINE = "timeline"
    PDF = "pdf"


class TargetType(str, Enum):
    """Element target types"""
    CSS = "css"
    XPATH = "xpath"
    ID = "id"
    CLASS = "class"
    NAME = "name"
    TAG = "tag"
    TEXT = "text"
    PLACEHOLDER = "placeholder"
    LABEL = "label"
    ROLE = "role"
    DATA_TESTID = "data-testid"


# ==============================================================================
# BROWSER POOL MODELS
# ==============================================================================

class BrowserPoolConfigBase(BaseModel):
    """Base browser pool configuration"""
    pool_name: str = Field(..., min_length=1, max_length=100)
    browser_type: BrowserType
    max_instances: int = Field(default=5, ge=1, le=50)
    launch_options: Optional[Dict[str, Any]] = Field(default_factory=dict)
    is_active: bool = Field(default=True)
    idle_timeout_ms: int = Field(default=60000, ge=1000)
    startup_timeout_ms: int = Field(default=30000, ge=1000)
    health_check_interval_ms: int = Field(default=10000, ge=1000)
    memory_limit_mb: int = Field(default=1024, ge=256)
    cpu_limit_percent: int = Field(default=80, ge=10, le=100)
    concurrent_limit: int = Field(default=3, ge=1, le=20)
    description: Optional[str] = None
    tags: Optional[str] = None
    environment_specific: bool = Field(default=False)

    @validator('pool_name')
    def validate_pool_name(cls, v):
        """Validate pool name format"""
        if not v.replace('-', '').replace('_', '').replace(' ', '').isalnum():
            raise ValueError('Pool name must contain only alphanumeric characters, spaces, hyphens and underscores')
        return v


class BrowserPoolConfigCreate(BrowserPoolConfigBase):
    """Create browser pool configuration"""
    pass


class BrowserPoolConfigUpdate(BaseModel):
    """Update browser pool configuration"""
    max_instances: Optional[int] = Field(None, ge=1, le=50)
    launch_options: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None
    idle_timeout_ms: Optional[int] = Field(None, ge=1000)
    startup_timeout_ms: Optional[int] = Field(None, ge=1000)
    health_check_interval_ms: Optional[int] = Field(None, ge=1000)
    memory_limit_mb: Optional[int] = Field(None, ge=256)
    cpu_limit_percent: Optional[int] = Field(None, ge=10, le=100)
    concurrent_limit: Optional[int] = Field(None, ge=1, le=20)
    description: Optional[str] = None
    tags: Optional[str] = None
    environment_specific: Optional[bool] = None


class BrowserPoolConfigResponse(BrowserPoolConfigBase):
    """Browser pool configuration response"""
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    created_by: Optional[int] = None

    class Config:
        from_attributes = True


# ==============================================================================
# BROWSER SESSION MODELS
# ==============================================================================

class BrowserSessionBase(BaseModel):
    """Base browser session model"""
    browser_type: BrowserType
    status: SessionStatus = Field(default=SessionStatus.IDLE)
    session_id: Optional[str] = None
    configuration: Optional[Dict[str, Any]] = Field(default_factory=dict)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class BrowserSessionCreate(BrowserSessionBase):
    """Create browser session"""
    pool_config_id: Optional[int] = None


class BrowserSessionUpdate(BaseModel):
    """Update browser session"""
    status: Optional[SessionStatus] = None
    configuration: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class BrowserSessionResponse(BrowserSessionBase):
    """Browser session response"""
    id: int
    pool_config_id: Optional[int] = None
    context_id: Optional[str] = None
    page_count: int = Field(default=0)
    error_count: int = Field(default=0)
    last_error: Optional[str] = None
    last_activity: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==============================================================================
# TEST EXECUTION MODELS
# ==============================================================================

class TestExecutionSessionBase(BaseModel):
    """Base test execution session"""
    test_case_id: int
    test_suite_id: Optional[int] = None
    browser_session_id: int
    status: ExecutionStatus = Field(default=ExecutionStatus.PENDING)
    test_environment: Optional[str] = None
    base_url: Optional[str] = None
    test_data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    configuration: Optional[Dict[str, Any]] = Field(default_factory=dict)
    max_retries: int = Field(default=3, ge=0, le=10)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    tags: Optional[str] = None


class TestExecutionSessionCreate(TestExecutionSessionBase):
    """Create test execution session"""
    pass


class TestExecutionSessionUpdate(BaseModel):
    """Update test execution session"""
    status: Optional[ExecutionStatus] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    error_stack: Optional[str] = None
    retry_count: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class TestExecutionSessionResponse(TestExecutionSessionBase):
    """Test execution session response"""
    id: int
    session_id: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    error_stack: Optional[str] = None
    retry_count: int = Field(default=0)
    
    # Step counters
    steps_total: int = Field(default=0)
    steps_passed: int = Field(default=0)
    steps_failed: int = Field(default=0)
    steps_skipped: int = Field(default=0)
    
    # Evidence counters
    screenshots_captured: int = Field(default=0)
    videos_recorded: int = Field(default=0)
    har_files_created: int = Field(default=0)
    logs_collected: int = Field(default=0)
    
    # Performance counters
    page_loads: int = Field(default=0)
    network_requests: int = Field(default=0)
    console_errors: int = Field(default=0)
    js_exceptions: int = Field(default=0)
    
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==============================================================================
# TEST EXECUTION STEP MODELS
# ==============================================================================

class TestExecutionStepBase(BaseModel):
    """Base test execution step"""
    step_number: int = Field(ge=1)
    step_type: StepType
    step_name: Optional[str] = None
    step_description: Optional[str] = None
    target_selector: Optional[str] = None
    target_type: Optional[TargetType] = None
    target_element_info: Optional[Dict[str, Any]] = Field(default_factory=dict)
    action_data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    expected_result: Optional[str] = None
    wait_time_ms: int = Field(default=0, ge=0)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    tags: Optional[str] = None


class TestExecutionStepCreate(TestExecutionStepBase):
    """Create test execution step"""
    execution_session_id: int


class TestExecutionStepUpdate(BaseModel):
    """Update test execution step"""
    status: Optional[StepStatus] = None
    actual_result: Optional[str] = None
    executed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    screenshot_path: Optional[str] = None
    screenshot_before_path: Optional[str] = None
    screenshot_after_path: Optional[str] = None
    error_message: Optional[str] = None
    error_type: Optional[str] = None
    error_stack: Optional[str] = None
    retry_attempt: Optional[int] = None
    element_found: Optional[bool] = None
    element_visible: Optional[bool] = None
    element_enabled: Optional[bool] = None
    element_text: Optional[str] = None
    element_attributes: Optional[Dict[str, Any]] = None
    validation_results: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class TestExecutionStepResponse(TestExecutionStepBase):
    """Test execution step response"""
    id: int
    execution_session_id: int
    status: StepStatus = Field(default=StepStatus.PENDING)
    actual_result: Optional[str] = None
    executed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    
    # Screenshots
    screenshot_path: Optional[str] = None
    screenshot_before_path: Optional[str] = None
    screenshot_after_path: Optional[str] = None
    video_segment_path: Optional[str] = None
    
    # Error information
    error_message: Optional[str] = None
    error_type: Optional[str] = None
    error_stack: Optional[str] = None
    retry_attempt: int = Field(default=0)
    
    # Element interaction details
    element_found: Optional[bool] = None
    element_visible: Optional[bool] = None
    element_enabled: Optional[bool] = None
    element_text: Optional[str] = None
    element_attributes: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    # Performance metrics
    network_activity_start: int = Field(default=0)
    network_activity_end: int = Field(default=0)
    dom_mutations: int = Field(default=0)
    style_recalculations: int = Field(default=0)
    
    # Validation
    validation_rules: Optional[Dict[str, Any]] = Field(default_factory=dict)
    validation_results: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    created_at: datetime

    class Config:
        from_attributes = True


# ==============================================================================
# TEST EVIDENCE MODELS
# ==============================================================================

class TestEvidenceBase(BaseModel):
    """Base test evidence model"""
    evidence_type: EvidenceType
    evidence_subtype: Optional[str] = None
    file_path: str
    file_name: str
    file_size: Optional[int] = None
    file_extension: Optional[str] = None
    mime_type: Optional[str] = None
    content_hash: Optional[str] = None
    capture_trigger: Optional[str] = None
    page_url: Optional[str] = None
    page_title: Optional[str] = None
    viewport_size: Optional[Dict[str, Any]] = Field(default_factory=dict)
    device_info: Optional[Dict[str, Any]] = Field(default_factory=dict)
    description: Optional[str] = None
    annotations: Optional[Dict[str, Any]] = Field(default_factory=dict)
    quality_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    relevance_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    tags: Optional[str] = None


class TestEvidenceCreate(TestEvidenceBase):
    """Create test evidence"""
    execution_session_id: int
    step_id: Optional[int] = None


class TestEvidenceUpdate(BaseModel):
    """Update test evidence"""
    description: Optional[str] = None
    annotations: Optional[Dict[str, Any]] = None
    quality_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    relevance_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    processing_status: Optional[str] = None
    processed_at: Optional[datetime] = None
    storage_tier: Optional[str] = None
    analysis_results: Optional[Dict[str, Any]] = None
    ai_insights: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class TestEvidenceResponse(TestEvidenceBase):
    """Test evidence response"""
    id: int
    execution_session_id: int
    step_id: Optional[int] = None
    thumbnail_path: Optional[str] = None
    captured_at: datetime
    processing_status: str = Field(default="raw")
    processed_at: Optional[datetime] = None
    storage_tier: str = Field(default="hot")
    retention_policy: Optional[Dict[str, Any]] = Field(default_factory=dict)
    expiry_date: Optional[datetime] = None
    analysis_results: Optional[Dict[str, Any]] = Field(default_factory=dict)
    ai_insights: Optional[Dict[str, Any]] = Field(default_factory=dict)
    similarity_hash: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==============================================================================
# AUTOMATION CONFIG MODELS
# ==============================================================================

class AutomationConfigBase(BaseModel):
    """Base automation configuration"""
    config_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    browser_type: BrowserType
    browser_channel: Optional[str] = None
    browser_executable_path: Optional[str] = None
    
    # Viewport settings
    viewport_width: int = Field(default=1280, ge=320, le=3840)
    viewport_height: int = Field(default=720, ge=240, le=2160)
    device_scale_factor: float = Field(default=1.0, ge=0.5, le=4.0)
    is_mobile: bool = Field(default=False)
    has_touch: bool = Field(default=False)
    
    # Execution settings
    headless: bool = Field(default=True)
    slow_mo_ms: int = Field(default=0, ge=0, le=10000)
    timeout_ms: int = Field(default=30000, ge=1000, le=300000)
    navigation_timeout_ms: int = Field(default=30000, ge=1000, le=300000)
    
    # Recording settings
    record_video: bool = Field(default=False)
    video_size: Optional[Dict[str, int]] = None
    video_fps: int = Field(default=25, ge=10, le=60)
    record_har: bool = Field(default=False)
    screenshot_on_failure: bool = Field(default=True)
    screenshot_mode: str = Field(default="viewport", regex="^(viewport|fullPage)$")
    
    # Network settings
    proxy_server: Optional[str] = None
    proxy_username: Optional[str] = None
    proxy_password: Optional[str] = None
    ignore_https_errors: bool = Field(default=False)
    
    # Locale settings
    permissions: Optional[List[str]] = Field(default_factory=list)
    geolocation: Optional[Dict[str, float]] = None
    locale: str = Field(default="en-US")
    timezone: str = Field(default="UTC")
    color_scheme: Optional[str] = Field(None, regex="^(light|dark|no-preference)$")
    
    # Advanced settings
    args: Optional[List[str]] = Field(default_factory=list)
    env: Optional[Dict[str, str]] = Field(default_factory=dict)
    downloads_path: Optional[str] = None
    user_data_dir: Optional[str] = None
    
    # Performance settings
    cpu_throttling_rate: int = Field(default=1, ge=1, le=100)
    network_throttling: Optional[Dict[str, Any]] = None
    memory_limit_mb: Optional[int] = Field(None, ge=256)
    
    # Testing features
    accept_downloads: bool = Field(default=False)
    bypass_csp: bool = Field(default=False)
    java_script_enabled: bool = Field(default=True)
    offline: bool = Field(default=False)
    
    # Retry settings
    retry_on_failure: bool = Field(default=True)
    retry_count: int = Field(default=3, ge=0, le=10)
    retry_delay_ms: int = Field(default=1000, ge=0, le=60000)
    
    # Custom settings
    settings: Optional[Dict[str, Any]] = Field(default_factory=dict)
    tags: Optional[str] = None
    environment_compatibility: Optional[List[str]] = Field(default_factory=list)
    test_type_compatibility: Optional[List[str]] = Field(default_factory=list)
    is_active: bool = Field(default=True)
    is_default: bool = Field(default=False)

    @validator('config_name')
    def validate_config_name(cls, v):
        """Validate config name format"""
        if not v.replace('-', '').replace('_', '').replace(' ', '').isalnum():
            raise ValueError('Config name must contain only alphanumeric characters, spaces, hyphens and underscores')
        return v


class AutomationConfigCreate(AutomationConfigBase):
    """Create automation configuration"""
    pass


class AutomationConfigUpdate(BaseModel):
    """Update automation configuration"""
    description: Optional[str] = None
    browser_channel: Optional[str] = None
    browser_executable_path: Optional[str] = None
    viewport_width: Optional[int] = Field(None, ge=320, le=3840)
    viewport_height: Optional[int] = Field(None, ge=240, le=2160)
    device_scale_factor: Optional[float] = Field(None, ge=0.5, le=4.0)
    is_mobile: Optional[bool] = None
    has_touch: Optional[bool] = None
    headless: Optional[bool] = None
    slow_mo_ms: Optional[int] = Field(None, ge=0, le=10000)
    timeout_ms: Optional[int] = Field(None, ge=1000, le=300000)
    navigation_timeout_ms: Optional[int] = Field(None, ge=1000, le=300000)
    record_video: Optional[bool] = None
    video_size: Optional[Dict[str, int]] = None
    video_fps: Optional[int] = Field(None, ge=10, le=60)
    record_har: Optional[bool] = None
    screenshot_on_failure: Optional[bool] = None
    screenshot_mode: Optional[str] = Field(None, regex="^(viewport|fullPage)$")
    proxy_server: Optional[str] = None
    proxy_username: Optional[str] = None
    proxy_password: Optional[str] = None
    ignore_https_errors: Optional[bool] = None
    permissions: Optional[List[str]] = None
    geolocation: Optional[Dict[str, float]] = None
    locale: Optional[str] = None
    timezone: Optional[str] = None
    color_scheme: Optional[str] = Field(None, regex="^(light|dark|no-preference)$")
    args: Optional[List[str]] = None
    env: Optional[Dict[str, str]] = None
    downloads_path: Optional[str] = None
    user_data_dir: Optional[str] = None
    cpu_throttling_rate: Optional[int] = Field(None, ge=1, le=100)
    network_throttling: Optional[Dict[str, Any]] = None
    memory_limit_mb: Optional[int] = Field(None, ge=256)
    accept_downloads: Optional[bool] = None
    bypass_csp: Optional[bool] = None
    java_script_enabled: Optional[bool] = None
    offline: Optional[bool] = None
    retry_on_failure: Optional[bool] = None
    retry_count: Optional[int] = Field(None, ge=0, le=10)
    retry_delay_ms: Optional[int] = Field(None, ge=0, le=60000)
    settings: Optional[Dict[str, Any]] = None
    tags: Optional[str] = None
    environment_compatibility: Optional[List[str]] = None
    test_type_compatibility: Optional[List[str]] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None


class AutomationConfigResponse(AutomationConfigBase):
    """Automation configuration response"""
    id: int
    usage_count: int = Field(default=0)
    last_used_at: Optional[datetime] = None
    success_rate: float = Field(default=0.0)
    created_by: Optional[int] = None
    updated_by: Optional[int] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==============================================================================
# REQUEST/RESPONSE MODELS
# ==============================================================================

class BrowserActionRequest(BaseModel):
    """Browser action request"""
    action_type: str = Field(..., regex="^(navigate|click|type|wait|screenshot|scroll|hover)$")
    target_selector: Optional[str] = None
    target_type: Optional[TargetType] = None
    action_data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    wait_timeout_ms: int = Field(default=5000, ge=0, le=60000)
    screenshot_before: bool = Field(default=False)
    screenshot_after: bool = Field(default=False)


class BrowserActionResponse(BaseModel):
    """Browser action response"""
    success: bool
    action_type: str
    duration_ms: int
    screenshot_path: Optional[str] = None
    screenshot_before_path: Optional[str] = None
    screenshot_after_path: Optional[str] = None
    element_found: bool = Field(default=False)
    element_text: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class TestExecutionRequest(BaseModel):
    """Test execution request"""
    test_case_id: int
    browser_config_id: Optional[int] = None
    automation_config_id: Optional[int] = None
    test_data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    environment: Optional[str] = None
    priority: int = Field(default=5, ge=1, le=10)
    max_retries: int = Field(default=3, ge=0, le=10)
    tags: Optional[str] = None
    notify_on_completion: bool = Field(default=False)
    evidence_settings: Optional[Dict[str, Any]] = Field(default_factory=dict)


class TestExecutionProgress(BaseModel):
    """Test execution progress"""
    execution_id: int
    session_id: str
    status: ExecutionStatus
    current_step: Optional[int] = None
    total_steps: int = Field(default=0)
    completed_steps: int = Field(default=0)
    failed_steps: int = Field(default=0)
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    estimated_remaining_ms: Optional[int] = None
    current_step_name: Optional[str] = None
    last_screenshot_path: Optional[str] = None
    error_message: Optional[str] = None
    started_at: datetime
    updated_at: datetime


class BrowserPoolStatus(BaseModel):
    """Browser pool status"""
    pool_id: int
    pool_name: str
    browser_type: BrowserType
    max_instances: int
    active_instances: int = Field(default=0)
    idle_instances: int = Field(default=0)
    busy_instances: int = Field(default=0)
    error_instances: int = Field(default=0)
    is_healthy: bool = Field(default=True)
    last_health_check: Optional[datetime] = None
    resource_usage: Optional[Dict[str, Any]] = Field(default_factory=dict)


class EvidenceFileUpload(BaseModel):
    """Evidence file upload request"""
    execution_session_id: int
    step_id: Optional[int] = None
    evidence_type: EvidenceType
    evidence_subtype: Optional[str] = None
    description: Optional[str] = None
    capture_trigger: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class EvidenceDownloadResponse(BaseModel):
    """Evidence download response"""
    file_url: str
    file_name: str
    file_size: int
    mime_type: str
    expires_at: datetime


# ==============================================================================
# PAGINATION AND FILTERING MODELS
# ==============================================================================

class PaginatedResponse(BaseModel):
    """Paginated response wrapper"""
    items: List[Any]
    total: int
    page: int = Field(ge=1)
    size: int = Field(ge=1, le=100)
    pages: int
    has_next: bool
    has_prev: bool


class BrowserSessionFilter(BaseModel):
    """Browser session filter parameters"""
    browser_type: Optional[BrowserType] = None
    status: Optional[SessionStatus] = None
    pool_config_id: Optional[int] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
    last_activity_after: Optional[datetime] = None
    last_activity_before: Optional[datetime] = None


class TestExecutionFilter(BaseModel):
    """Test execution filter parameters"""
    test_case_id: Optional[int] = None
    test_suite_id: Optional[int] = None
    status: Optional[ExecutionStatus] = None
    browser_type: Optional[BrowserType] = None
    started_after: Optional[datetime] = None
    started_before: Optional[datetime] = None
    completed_after: Optional[datetime] = None
    completed_before: Optional[datetime] = None
    tags: Optional[str] = None


class EvidenceFilter(BaseModel):
    """Evidence filter parameters"""
    execution_session_id: Optional[int] = None
    evidence_type: Optional[EvidenceType] = None
    evidence_subtype: Optional[str] = None
    processing_status: Optional[str] = None
    storage_tier: Optional[str] = None
    captured_after: Optional[datetime] = None
    captured_before: Optional[datetime] = None
    quality_score_min: Optional[float] = Field(None, ge=0.0, le=1.0)
    quality_score_max: Optional[float] = Field(None, ge=0.0, le=1.0)


# ==============================================================================
# WEBSOCKET MODELS
# ==============================================================================

class WebSocketMessage(BaseModel):
    """WebSocket message structure"""
    type: str = Field(..., regex="^(execution_status|step_update|evidence_captured|error|heartbeat)$")
    execution_id: Optional[int] = None
    session_id: Optional[str] = None
    data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ExecutionStatusUpdate(BaseModel):
    """Execution status update for WebSocket"""
    execution_id: int
    session_id: str
    status: ExecutionStatus
    progress: TestExecutionProgress
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class StepExecutionUpdate(BaseModel):
    """Step execution update for WebSocket"""
    execution_id: int
    step_id: int
    step_number: int
    step_name: Optional[str] = None
    status: StepStatus
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    screenshot_path: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)