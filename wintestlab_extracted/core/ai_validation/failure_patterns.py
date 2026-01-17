"""
Common Failure Patterns for Smart Categorization
Defines patterns for identifying and categorizing test failures
"""

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum, auto


class FailureCategory(Enum):
    """Categories of test failures"""
    ELEMENT_NOT_FOUND = "Element Not Found"
    TIMEOUT = "Timeout"
    ASSERTION_FAILED = "Assertion Failed"
    NETWORK_ERROR = "Network Error"
    JAVASCRIPT_ERROR = "JavaScript Error"
    VISUAL_MISMATCH = "Visual Mismatch"
    PERFORMANCE = "Performance Issue"
    CONFIGURATION = "Configuration Error"
    UNKNOWN = "Unknown"


@dataclass
class FailurePattern:
    """Represents a failure pattern with matching rules"""
    name: str
    category: FailureCategory
    patterns: List[str]  # Regex patterns
    keywords: List[str]  # Keywords to look for
    indicators: List[str]  # Specific indicators
    suggested_fixes: List[str]
    priority: int = 5  # 1-10, higher is more specific
    root_cause_extractor: Optional[str] = None  # Regex to extract root cause


# Common failure patterns
COMMON_PATTERNS = [
    # Element Not Found Patterns
    FailurePattern(
        name="Selenium Element Not Found",
        category=FailureCategory.ELEMENT_NOT_FOUND,
        patterns=[
            r"NoSuchElementException",
            r"Unable to locate element",
            r"Element.*not found",
            r"Cannot find element"
        ],
        keywords=["element", "locate", "find", "selector"],
        indicators=["NoSuchElementException", "ElementNotFound"],
        suggested_fixes=[
            "Verify the element selector (CSS/XPath) is correct",
            "Add explicit wait for element to appear",
            "Check if element is inside an iframe",
            "Ensure page is fully loaded before accessing element"
        ],
        priority=8,
        root_cause_extractor=r"[\"']([^\"']+)[\"']"
    ),
    
    FailurePattern(
        name="Playwright Element Not Found",
        category=FailureCategory.ELEMENT_NOT_FOUND,
        patterns=[
            r"locator\..*expected to",
            r"Timeout.*waiting for selector",
            r"Element is not visible"
        ],
        keywords=["locator", "selector", "visible"],
        indicators=["TimeoutError", "selector"],
        suggested_fixes=[
            "Increase timeout for element visibility",
            "Use more specific selector",
            "Wait for page navigation to complete",
            "Check element visibility state"
        ],
        priority=8
    ),
    
    # Timeout Patterns
    FailurePattern(
        name="Generic Timeout",
        category=FailureCategory.TIMEOUT,
        patterns=[
            r"TimeoutException",
            r"Timeout.*exceeded",
            r"Timed out after \d+ seconds",
            r"Wait timed out"
        ],
        keywords=["timeout", "wait", "exceeded", "seconds"],
        indicators=["TimeoutException", "TimeoutError"],
        suggested_fixes=[
            "Increase timeout duration",
            "Add retry mechanism",
            "Check network latency",
            "Verify element wait conditions"
        ],
        priority=7,
        root_cause_extractor=r"after (\d+) (?:seconds|ms)"
    ),
    
    FailurePattern(
        name="Page Load Timeout",
        category=FailureCategory.TIMEOUT,
        patterns=[
            r"Page load timeout",
            r"Navigation timeout",
            r"Document.*not ready"
        ],
        keywords=["page", "load", "navigation", "document"],
        indicators=["PageLoadTimeout", "NavigationTimeout"],
        suggested_fixes=[
            "Increase page load timeout",
            "Check for blocking resources",
            "Verify URL is accessible",
            "Monitor page load performance"
        ],
        priority=8
    ),
    
    # Assertion Failed Patterns
    FailurePattern(
        name="Text Assertion Failed",
        category=FailureCategory.ASSERTION_FAILED,
        patterns=[
            r"AssertionError.*expected.*but.*was",
            r"Expected.*to contain.*but",
            r"Text.*does not match"
        ],
        keywords=["expected", "actual", "assert", "match"],
        indicators=["AssertionError", "expect"],
        suggested_fixes=[
            "Verify expected text is correct",
            "Check for dynamic content",
            "Add wait before assertion",
            "Use partial text matching if appropriate"
        ],
        priority=7,
        root_cause_extractor=r"expected[:\s]+[\"']([^\"']+)[\"'].*(?:but|was|got)[:\s]+[\"']([^\"']+)[\"']"
    ),
    
    FailurePattern(
        name="Value Assertion Failed",
        category=FailureCategory.ASSERTION_FAILED,
        patterns=[
            r"Expected.*value.*but got",
            r"Assert.*equals.*failed",
            r"Values do not match"
        ],
        keywords=["value", "equals", "match", "compare"],
        indicators=["assertEquals", "assertEqual"],
        suggested_fixes=[
            "Check test data setup",
            "Verify calculation logic",
            "Account for floating point precision",
            "Consider using range assertions"
        ],
        priority=7
    ),
    
    # Network Error Patterns
    FailurePattern(
        name="Connection Error",
        category=FailureCategory.NETWORK_ERROR,
        patterns=[
            r"ConnectionError",
            r"Connection refused",
            r"Network.*unreachable",
            r"ERR_CONNECTION"
        ],
        keywords=["connection", "network", "refused", "unreachable"],
        indicators=["ConnectionError", "NetworkError"],
        suggested_fixes=[
            "Check service availability",
            "Verify network connectivity",
            "Check firewall rules",
            "Validate URL/endpoint"
        ],
        priority=9
    ),
    
    FailurePattern(
        name="HTTP Error",
        category=FailureCategory.NETWORK_ERROR,
        patterns=[
            r"HTTP.*[4-5]\d{2}",
            r"Status code.*[4-5]\d{2}",
            r"Request failed with status"
        ],
        keywords=["http", "status", "404", "500", "error"],
        indicators=["HTTPError", "RequestException"],
        suggested_fixes=[
            "Check API endpoint URL",
            "Verify authentication credentials",
            "Check request payload format",
            "Monitor server health"
        ],
        priority=8,
        root_cause_extractor=r"(?:status|code)[:\s]+(\d{3})"
    ),
    
    # JavaScript Error Patterns
    FailurePattern(
        name="JavaScript Runtime Error",
        category=FailureCategory.JAVASCRIPT_ERROR,
        patterns=[
            r"JavascriptException",
            r"JavaScript error",
            r"Uncaught.*Error",
            r"ReferenceError"
        ],
        keywords=["javascript", "script", "error", "undefined"],
        indicators=["JavascriptException", "JSError"],
        suggested_fixes=[
            "Check browser console for errors",
            "Verify JavaScript syntax",
            "Ensure dependencies are loaded",
            "Add error handling in scripts"
        ],
        priority=8,
        root_cause_extractor=r"(?:ReferenceError|TypeError|SyntaxError):\s*(.+)"
    ),
    
    FailurePattern(
        name="Script Execution Failed",
        category=FailureCategory.JAVASCRIPT_ERROR,
        patterns=[
            r"Script.*failed",
            r"execute.*script.*error",
            r"evaluate.*failed"
        ],
        keywords=["script", "execute", "evaluate", "failed"],
        indicators=["ScriptException", "EvaluateError"],
        suggested_fixes=[
            "Check script syntax",
            "Verify element references in script",
            "Add try-catch in JavaScript",
            "Check browser compatibility"
        ],
        priority=7
    ),
    
    # Visual Mismatch Patterns
    FailurePattern(
        name="Screenshot Comparison Failed",
        category=FailureCategory.VISUAL_MISMATCH,
        patterns=[
            r"Screenshot.*comparison.*failed",
            r"Visual.*diff.*exceeded",
            r"Image.*mismatch"
        ],
        keywords=["screenshot", "visual", "diff", "mismatch"],
        indicators=["VisualMismatch", "ScreenshotDiff"],
        suggested_fixes=[
            "Update baseline screenshots",
            "Check for dynamic content",
            "Verify browser window size",
            "Add visual diff threshold"
        ],
        priority=8
    ),
    
    FailurePattern(
        name="Layout Shift Detected",
        category=FailureCategory.VISUAL_MISMATCH,
        patterns=[
            r"Layout.*shift.*detected",
            r"Element.*position.*changed",
            r"Unexpected.*layout.*change"
        ],
        keywords=["layout", "shift", "position", "change"],
        indicators=["LayoutShift", "PositionChange"],
        suggested_fixes=[
            "Wait for animations to complete",
            "Check for lazy-loaded content",
            "Stabilize dynamic elements",
            "Add explicit dimensions to images"
        ],
        priority=7
    ),
    
    # Performance Patterns
    FailurePattern(
        name="Performance Threshold Exceeded",
        category=FailureCategory.PERFORMANCE,
        patterns=[
            r"Performance.*threshold.*exceeded",
            r"Load time.*too high",
            r"Response.*time.*limit"
        ],
        keywords=["performance", "threshold", "slow", "latency"],
        indicators=["PerformanceError", "ThresholdExceeded"],
        suggested_fixes=[
            "Optimize page resources",
            "Check server response times",
            "Enable caching",
            "Profile performance bottlenecks"
        ],
        priority=7,
        root_cause_extractor=r"(?:time|latency|duration)[:\s]+(\d+(?:\.\d+)?)\s*(?:ms|seconds)"
    ),
    
    FailurePattern(
        name="Memory Limit Exceeded",
        category=FailureCategory.PERFORMANCE,
        patterns=[
            r"Memory.*limit.*exceeded",
            r"Out of memory",
            r"Heap.*space"
        ],
        keywords=["memory", "heap", "limit", "oom"],
        indicators=["MemoryError", "OutOfMemory"],
        suggested_fixes=[
            "Check for memory leaks",
            "Increase memory allocation",
            "Optimize data structures",
            "Clear unused objects"
        ],
        priority=9
    ),
    
    # Configuration Patterns
    FailurePattern(
        name="Browser Launch Failed",
        category=FailureCategory.CONFIGURATION,
        patterns=[
            r"Failed to launch.*browser",
            r"Browser.*not found",
            r"Chrome.*failed to start"
        ],
        keywords=["browser", "launch", "start", "chrome"],
        indicators=["BrowserLaunchError", "LaunchError"],
        suggested_fixes=[
            "Check browser installation",
            "Verify browser driver version",
            "Check system permissions",
            "Clear browser cache/profile"
        ],
        priority=9
    ),
    
    FailurePattern(
        name="Driver Configuration Error",
        category=FailureCategory.CONFIGURATION,
        patterns=[
            r"WebDriver.*exception",
            r"Driver.*not found",
            r"Session.*not created"
        ],
        keywords=["driver", "webdriver", "session", "configuration"],
        indicators=["WebDriverException", "SessionNotCreated"],
        suggested_fixes=[
            "Update driver to match browser version",
            "Check driver PATH configuration",
            "Verify driver permissions",
            "Check for driver process conflicts"
        ],
        priority=9
    ),
    
    FailurePattern(
        name="Test Data Missing",
        category=FailureCategory.CONFIGURATION,
        patterns=[
            r"Test data.*not found",
            r"File.*does not exist",
            r"Missing.*configuration"
        ],
        keywords=["data", "file", "missing", "not found"],
        indicators=["FileNotFound", "DataError"],
        suggested_fixes=[
            "Verify test data file path",
            "Check file permissions",
            "Ensure data setup completed",
            "Validate configuration files"
        ],
        priority=8,
        root_cause_extractor=r"(?:file|path)[:\s]+[\"']([^\"']+)[\"']"
    )
]


def get_pattern_by_category(category: FailureCategory) -> List[FailurePattern]:
    """Get all patterns for a specific category"""
    return [p for p in COMMON_PATTERNS if p.category == category]


def get_pattern_by_name(name: str) -> Optional[FailurePattern]:
    """Get a specific pattern by name"""
    for pattern in COMMON_PATTERNS:
        if pattern.name == name:
            return pattern
    return None


def add_custom_pattern(pattern: FailurePattern) -> None:
    """Add a custom pattern to the pattern list"""
    COMMON_PATTERNS.append(pattern)


def get_high_priority_patterns() -> List[FailurePattern]:
    """Get patterns with high priority (>= 8)"""
    return [p for p in COMMON_PATTERNS if p.priority >= 8]