"""
JavaScript Execution Module for WinTestLab v6.0.8+
Custom JavaScript execution with security validation and result serialization
"""

from .js_executor import CustomJavaScriptExecutor, JSExecutionResult
from .js_sandbox import JavaScriptSandbox, SecurityViolation, SECURITY_PRESETS
from .js_serializer import JavaScriptResultSerializer, SerializationResult

__all__ = [
    'CustomJavaScriptExecutor',
    'JSExecutionResult', 
    'JavaScriptSandbox',
    'SecurityViolation',
    'SECURITY_PRESETS',
    'JavaScriptResultSerializer',
    'SerializationResult'
]

__version__ = '1.0.0'