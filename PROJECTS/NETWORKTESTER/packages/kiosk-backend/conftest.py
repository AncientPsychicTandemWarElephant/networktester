"""Pytest configuration and fixtures."""

import sys
from pathlib import Path

# Add src and mock_agent to path
src_path = Path(__file__).parent / "src"
mock_path = Path(__file__).parent / "mock_agent"
tests_path = Path(__file__).parent / "tests"

sys.path.insert(0, str(src_path))
sys.path.insert(0, str(mock_path.parent))
sys.path.insert(0, str(tests_path.parent))
