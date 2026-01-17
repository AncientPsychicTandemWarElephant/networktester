"""
WinTestLab v7 Test Suite
Comprehensive test coverage for desktop application
"""

import pytest
import asyncio
import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))