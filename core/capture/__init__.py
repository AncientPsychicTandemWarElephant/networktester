"""
Browser test data capture modules for comprehensive debugging.

This package provides modules to capture all browser test data including:
- Console logs and errors
- Network activity (HAR files)
- DOM snapshots
- Performance metrics
- Screenshots with visual regression
"""

from .console_capture import ConsoleCapture
from .network_capture import NetworkCapture
from .dom_capture import DOMCapture
from .performance_capture import PerformanceCapture
from .data_manager import TestDataManager

__all__ = [
    'ConsoleCapture',
    'NetworkCapture', 
    'DOMCapture',
    'PerformanceCapture',
    'TestDataManager'
]