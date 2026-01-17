"""
Test Types and Enums for WinTestLab
Defines test types, priorities, and related constants
"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import List, Dict, Any, Optional


class TestType(Enum):
    """Enumeration of supported test types"""
    BASIC_LOAD = "basic_load"
    PERFORMANCE = "performance"
    ACCESSIBILITY = "accessibility"
    SCREENSHOT_ONLY = "screenshot_only"
    MOBILE_RESPONSIVE = "mobile_responsive"
    CUSTOM_SCRIPT = "custom_script"
    POSITION_FIX = "position_fix"
    SECURITY_SCAN = "security_scan"
    SEO_AUDIT = "seo_audit"
    LIGHTHOUSE = "lighthouse"
    PLAN_DSL = "plan_dsl"


class TestPriority(Enum):
    """Test execution priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class TestStatus(Enum):
    """Test execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"
    ERROR = "error"


class BrowserType(Enum):
    """Supported browser types"""
    CHROMIUM = "chromium"
    FIREFOX = "firefox"
    WEBKIT = "webkit"


@dataclass
class TestConfiguration:
    """Test configuration data structure"""
    test_id: str
    url: str
    test_type: TestType
    browser: BrowserType = BrowserType.CHROMIUM
    timeout: int = 30000  # milliseconds
    screenshots: bool = True
    capture_console: bool = True
    capture_network: bool = False
    mobile_viewport: bool = False
    priority: TestPriority = TestPriority.NORMAL
    
    # Advanced options
    viewport_width: int = 1280
    viewport_height: int = 720
    user_agent: Optional[str] = None
    wait_after_load: int = 1000
    ignore_https_errors: bool = False
    javascript_enabled: bool = True
    
    # Custom script options
    custom_script: Optional[str] = None
    wait_for_selector: Optional[str] = None
    
    # Resource blocking
    block_images: bool = False
    block_css: bool = False
    block_fonts: bool = False
    
    # Additional metadata
    description: Optional[str] = None
    tags: List[str] = None
    created_by: Optional[str] = None
    
    def __post_init__(self):
        """Post-initialization processing"""
        if self.tags is None:
            self.tags = []
            
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'test_id': self.test_id,
            'url': self.url,
            'test_type': self.test_type.value,
            'browser': self.browser.value,
            'timeout': self.timeout,
            'screenshots': self.screenshots,
            'capture_console': self.capture_console,
            'capture_network': self.capture_network,
            'mobile_viewport': self.mobile_viewport,
            'priority': self.priority.value,
            'viewport': {
                'width': self.viewport_width,
                'height': self.viewport_height
            },
            'user_agent': self.user_agent,
            'wait_after_load': self.wait_after_load,
            'ignore_https_errors': self.ignore_https_errors,
            'javascript_enabled': self.javascript_enabled,
            'custom_script': self.custom_script,
            'wait_for_selector': self.wait_for_selector,
            'block_resources': {
                'images': self.block_images,
                'css': self.block_css,
                'fonts': self.block_fonts
            },
            'description': self.description,
            'tags': self.tags,
            'created_by': self.created_by
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TestConfiguration':
        """Create from dictionary format"""
        viewport = data.get('viewport', {})
        block_resources = data.get('block_resources', {})
        
        return cls(
            test_id=data['test_id'],
            url=data['url'],
            test_type=TestType(data['test_type']),
            browser=BrowserType(data.get('browser', 'chromium')),
            timeout=data.get('timeout', 30000),
            screenshots=data.get('screenshots', True),
            capture_console=data.get('capture_console', True),
            capture_network=data.get('capture_network', False),
            mobile_viewport=data.get('mobile_viewport', False),
            priority=TestPriority(data.get('priority', 'normal')),
            viewport_width=viewport.get('width', 1280),
            viewport_height=viewport.get('height', 720),
            user_agent=data.get('user_agent'),
            wait_after_load=data.get('wait_after_load', 1000),
            ignore_https_errors=data.get('ignore_https_errors', False),
            javascript_enabled=data.get('javascript_enabled', True),
            custom_script=data.get('custom_script'),
            wait_for_selector=data.get('wait_for_selector'),
            block_images=block_resources.get('images', False),
            block_css=block_resources.get('css', False),
            block_fonts=block_resources.get('fonts', False),
            description=data.get('description'),
            tags=data.get('tags', []),
            created_by=data.get('created_by')
        )


@dataclass
class TestResult:
    """Test result data structure"""
    test_id: str
    status: TestStatus
    passed: bool = False
    message: str = ""
    error: Optional[str] = None
    duration: float = 0.0  # seconds
    timestamp: Optional[str] = None
    
    # Result data
    screenshot_path: Optional[str] = None
    console_logs: List[Dict[str, Any]] = None
    network_data: Dict[str, Any] = None
    performance_metrics: Dict[str, Any] = None
    custom_data: Dict[str, Any] = None
    
    def __post_init__(self):
        """Post-initialization processing"""
        if self.console_logs is None:
            self.console_logs = []
        if self.network_data is None:
            self.network_data = {}
        if self.performance_metrics is None:
            self.performance_metrics = {}
        if self.custom_data is None:
            self.custom_data = {}
            
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format"""
        return {
            'test_id': self.test_id,
            'status': self.status.value,
            'passed': self.passed,
            'message': self.message,
            'error': self.error,
            'duration': self.duration,
            'timestamp': self.timestamp,
            'screenshot': self.screenshot_path,
            'console_logs': self.console_logs,
            'network_data': self.network_data,
            'performance_metrics': self.performance_metrics,
            'custom_data': self.custom_data
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TestResult':
        """Create from dictionary format"""
        return cls(
            test_id=data['test_id'],
            status=TestStatus(data['status']),
            passed=data.get('passed', False),
            message=data.get('message', ''),
            error=data.get('error'),
            duration=data.get('duration', 0.0),
            timestamp=data.get('timestamp'),
            screenshot_path=data.get('screenshot'),
            console_logs=data.get('console_logs', []),
            network_data=data.get('network_data', {}),
            performance_metrics=data.get('performance_metrics', {}),
            custom_data=data.get('custom_data', {})
        )


# Test type descriptions and configurations
TEST_TYPE_INFO = {
    TestType.BASIC_LOAD: {
        'name': 'Basic Load Test',
        'description': 'Basic page loading test with screenshot',
        'default_timeout': 30000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': True
    },
    TestType.PERFORMANCE: {
        'name': 'Performance Test',
        'description': 'Comprehensive performance analysis using Lighthouse',
        'default_timeout': 60000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': True
    },
    TestType.ACCESSIBILITY: {
        'name': 'Accessibility Test',
        'description': 'Accessibility compliance testing',
        'default_timeout': 45000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': False
    },
    TestType.SCREENSHOT_ONLY: {
        'name': 'Screenshot Only',
        'description': 'Simple screenshot capture',
        'default_timeout': 15000,
        'supports_screenshots': True,
        'supports_console': False,
        'supports_network': False
    },
    TestType.MOBILE_RESPONSIVE: {
        'name': 'Mobile Responsive',
        'description': 'Mobile viewport responsiveness test',
        'default_timeout': 30000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': True
    },
    TestType.CUSTOM_SCRIPT: {
        'name': 'Custom Script',
        'description': 'Execute custom JavaScript code',
        'default_timeout': 45000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': True
    },
    TestType.POSITION_FIX: {
        'name': 'Position Fix Test',
        'description': 'D3.js node positioning validation',
        'default_timeout': 30000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': False
    },
    TestType.SECURITY_SCAN: {
        'name': 'Security Scan',
        'description': 'Basic security vulnerability scan',
        'default_timeout': 60000,
        'supports_screenshots': False,
        'supports_console': True,
        'supports_network': True
    },
    TestType.SEO_AUDIT: {
        'name': 'SEO Audit',
        'description': 'Search engine optimization analysis',
        'default_timeout': 45000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': True
    },
    TestType.LIGHTHOUSE: {
        'name': 'Lighthouse Audit',
        'description': 'Full Lighthouse performance audit',
        'default_timeout': 90000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': True
    },
    TestType.PLAN_DSL: {
        'name': 'Plan DSL Workflow',
        'description': 'Multi-step automated workflow',
        'default_timeout': 120000,
        'supports_screenshots': True,
        'supports_console': True,
        'supports_network': True
    }
}


def get_test_type_info(test_type: TestType) -> Dict[str, Any]:
    """Get information about a test type"""
    return TEST_TYPE_INFO.get(test_type, {})


def get_supported_test_types() -> List[TestType]:
    """Get list of all supported test types"""
    return list(TestType)


def get_supported_browsers() -> List[BrowserType]:
    """Get list of all supported browsers"""
    return list(BrowserType)


def create_default_test_config(url: str, test_type: TestType = TestType.BASIC_LOAD) -> TestConfiguration:
    """Create a default test configuration"""
    import uuid
    
    test_id = f"test_{int(__import__('time').time())}_{str(uuid.uuid4())[:8]}"
    
    return TestConfiguration(
        test_id=test_id,
        url=url,
        test_type=test_type,
        timeout=TEST_TYPE_INFO[test_type]['default_timeout']
    )


# Status color mapping for UI
STATUS_COLORS = {
    TestStatus.PENDING: '#FFA500',      # Orange
    TestStatus.RUNNING: '#FFD700',      # Gold
    TestStatus.COMPLETED: '#008000',    # Green
    TestStatus.FAILED: '#FF0000',       # Red
    TestStatus.CANCELLED: '#808080',    # Gray
    TestStatus.TIMEOUT: '#FF6347',      # Tomato
    TestStatus.ERROR: '#DC143C'         # Crimson
}


def get_status_color(status: TestStatus) -> str:
    """Get color code for test status"""
    return STATUS_COLORS.get(status, '#000000')  # Default to black