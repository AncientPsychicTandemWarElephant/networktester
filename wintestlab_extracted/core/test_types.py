"""
Test Types and Enumerations for WinTestLab
"""

from enum import Enum, auto

class TestType(Enum):
    """Test type enumeration"""
    QUICK_TEST = auto()
    COMPREHENSIVE = auto()
    PERFORMANCE = auto()
    SECURITY = auto()
    ACCESSIBILITY = auto()
    RESPONSIVE = auto()
    LOAD = auto()
    API = auto()
    BROWSER = auto()
    CUSTOM = auto()

class TestPriority(Enum):
    """Test priority enumeration"""
    LOW = auto()
    NORMAL = auto() 
    HIGH = auto()
    CRITICAL = auto()

class TestStatus(Enum):
    """Test status enumeration"""
    PENDING = auto()
    RUNNING = auto()
    COMPLETED = auto()
    FAILED = auto()
    CANCELLED = auto()
    PAUSED = auto()