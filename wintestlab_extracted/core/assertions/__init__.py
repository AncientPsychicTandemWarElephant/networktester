"""
Advanced assertion capabilities for WinTestLab
Includes visual assertions and API validation
"""
from .visual import VisualAssertion
from .api import APIValidator

__all__ = ['VisualAssertion', 'APIValidator']