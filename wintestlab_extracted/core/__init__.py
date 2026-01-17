"""
WinTestLab v6.1.0+ Core Package
Advanced browser testing and automation platform
"""

__version__ = "6.1.0"
__author__ = "WinTestLab Development Team"

# Core imports with graceful fallback
try:
    from .config.config_manager import ConfigManager
except ImportError:
    ConfigManager = None

try:
    from .test_types import TestType, TestPriority, TestStatus
except ImportError:
    TestType = None
    TestPriority = None
    TestStatus = None

try:
    from .adapters.base_adapter import BaseTestAdapter
except ImportError:
    BaseTestAdapter = None

# JavaScript Engine imports (v6.0.8+)
try:
    from .javascript.js_executor import CustomJavaScriptExecutor
    from .javascript.js_sandbox import JavaScriptSandbox
    from .javascript.js_serializer import JavaScriptResultSerializer
except ImportError:
    CustomJavaScriptExecutor = None
    JavaScriptSandbox = None
    JavaScriptResultSerializer = None

# Plan DSL Workflow System imports (v6.0.9+)
try:
    from .dsl.plan_parser import PlanDSLParser
    from .dsl.workflow_engine import WorkflowEngine
    from .dsl.step_executor import StepExecutor
    from .dsl.workflow_steps import WorkflowStepLibrary, CommonWorkflowPatterns
except ImportError:
    PlanDSLParser = None
    WorkflowEngine = None
    StepExecutor = None
    WorkflowStepLibrary = None
    CommonWorkflowPatterns = None

# Performance & Network System imports (v6.1.0+)
try:
    from .performance.performance_suite import PerformanceSuite, PerformanceConfig
    from .performance.connection_pool import ConnectionPoolManager
    from .performance.load_balancer import AdvancedLoadBalancer
    from .performance.performance_monitor import PerformanceMonitor
    from .performance.network_optimizer import NetworkOptimizer
    from .performance.resource_manager import ResourceManager
    from .performance.retry_manager import AdvancedRetryManager
except ImportError:
    PerformanceSuite = None
    PerformanceConfig = None
    ConnectionPoolManager = None
    AdvancedLoadBalancer = None
    PerformanceMonitor = None
    NetworkOptimizer = None
    ResourceManager = None
    AdvancedRetryManager = None

__all__ = [
    "ConfigManager", 
    "BaseTestAdapter",
    "TestType",
    "TestPriority", 
    "TestStatus",
    "CustomJavaScriptExecutor",
    "JavaScriptSandbox", 
    "JavaScriptResultSerializer",
    "PlanDSLParser",
    "WorkflowEngine",
    "StepExecutor", 
    "WorkflowStepLibrary",
    "CommonWorkflowPatterns",
    "PerformanceSuite",
    "PerformanceConfig",
    "ConnectionPoolManager",
    "AdvancedLoadBalancer",
    "PerformanceMonitor",
    "NetworkOptimizer",
    "ResourceManager",
    "AdvancedRetryManager"
]