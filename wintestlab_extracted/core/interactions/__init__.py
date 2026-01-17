"""
Advanced interaction capabilities for WinTestLab
Includes file operations, gestures, and keyboard shortcuts
"""
from .file_ops import FileOperations
from .gestures import GestureHandler
from .keyboard import KeyboardHandler

__all__ = ['FileOperations', 'GestureHandler', 'KeyboardHandler']