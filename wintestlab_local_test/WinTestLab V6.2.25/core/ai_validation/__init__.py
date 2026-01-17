"""
WINTESTLAB AI Validation Module
OCR-based text validation for automated UI testing
"""

# Import components that don't require heavy dependencies first
try:
    from .failure_categorizer import FailureCategorizer
    from .failure_patterns import FAILURE_PATTERNS, FailureCategory
    BASIC_IMPORTS_AVAILABLE = True
except ImportError:
    BASIC_IMPORTS_AVAILABLE = False

# Try to import OCR and visual components with fallback
try:
    from .ocr_validator import (
        OCRValidator,
        OCREngine,
        TextPosition,
        OCRResult,
        TextMatch,
        create_validator
    )

    from .text_matchers import (
        TextMatcher,
        SmartTextMatcher,
        MatchStrategy,
        MatchResult,
        create_matcher
    )
    
    from .visual_ai_validator import VisualAIValidator
    from .layout_shift_detector import LayoutShiftDetector
    from .smart_validator import SmartValidator
    from .config import AIValidationConfig
    
    AI_COMPONENTS_AVAILABLE = True
    
except ImportError as e:
    # Create mock classes for testing environments
    class MockValidator:
        def __init__(self, *args, **kwargs):
            pass
    
    OCRValidator = MockValidator
    VisualAIValidator = MockValidator
    LayoutShiftDetector = MockValidator
    SmartValidator = MockValidator
    TextMatcher = MockValidator
    SmartTextMatcher = MockValidator
    
    # Mock enums and classes
    class MockEnum:
        pass
    
    OCREngine = MockEnum
    TextPosition = MockEnum
    MatchStrategy = MockEnum
    FailureCategory = MockEnum
    
    # Mock result classes
    class MockResult:
        def __init__(self, *args, **kwargs):
            pass
    
    OCRResult = MockResult
    TextMatch = MockResult
    MatchResult = MockResult
    AIValidationConfig = MockResult
    
    def create_validator(*args, **kwargs):
        return MockValidator()
    
    def create_matcher(*args, **kwargs):
        return MockValidator()
    
    AI_COMPONENTS_AVAILABLE = False
    FAILURE_PATTERNS = []

__all__ = [
    # Basic components (always available)
    'FailureCategorizer',
    'FAILURE_PATTERNS',
    'FailureCategory',
    
    # AI components (with fallbacks)
    'OCRValidator',
    'VisualAIValidator',
    'LayoutShiftDetector',
    'SmartValidator',
    'TextMatcher',
    'SmartTextMatcher',
    
    # Enums and types
    'OCREngine',
    'TextPosition',
    'MatchStrategy',
    
    # Result classes
    'OCRResult',
    'TextMatch',
    'MatchResult',
    'AIValidationConfig',
    
    # Factory functions
    'create_validator',
    'create_matcher',
    
    # Status flags
    'AI_COMPONENTS_AVAILABLE',
    'BASIC_IMPORTS_AVAILABLE'
]

__version__ = '1.0.0'