"""
OCR Validation Example Usage
Demonstrates various OCR text validation scenarios for UI testing
"""

import os
import sys
import cv2
import numpy as np
from typing import List, Tuple

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_validation.ocr_validator import (
    OCRValidator, OCREngine, TextPosition, create_validator
)
from core.ai_validation.text_matchers import (
    TextMatcher, MatchStrategy, create_matcher
)


def create_demo_screenshot() -> np.ndarray:
    """Create a demo screenshot with various UI elements"""
    # Create a blank white image (simulating application window)
    img = np.ones((600, 800, 3), dtype=np.uint8) * 240
    
    # Add title bar
    cv2.rectangle(img, (0, 0), (800, 40), (50, 50, 50), -1)
    cv2.putText(img, "WINTESTLAB - Demo Application", (10, 25), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    # Add menu bar
    cv2.rectangle(img, (0, 40), (800, 70), (200, 200, 200), -1)
    cv2.putText(img, "File", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "Edit", (80, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "View", (140, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "Help", (200, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    # Add main content area with form
    cv2.putText(img, "User Registration Form", (50, 120), 
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2)
    
    # Form fields
    cv2.putText(img, "Username:", (50, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    cv2.rectangle(img, (180, 160), (400, 190), (255, 255, 255), -1)
    cv2.rectangle(img, (180, 160), (400, 190), (150, 150, 150), 2)
    cv2.putText(img, "john_doe123", (190, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    cv2.putText(img, "Email:", (50, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)
    cv2.rectangle(img, (180, 210), (400, 240), (255, 255, 255), -1)
    cv2.rectangle(img, (180, 210), (400, 240), (150, 150, 150), 2)
    cv2.putText(img, "john@example.com", (190, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    
    # Buttons
    cv2.rectangle(img, (50, 300), (150, 340), (100, 150, 255), -1)
    cv2.putText(img, "Submit", (75, 325), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    cv2.rectangle(img, (170, 300), (270, 340), (200, 200, 200), -1)
    cv2.putText(img, "Cancel", (195, 325), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Status message
    cv2.putText(img, "Please fill in all required fields", (50, 400), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 100, 0), 1)
    
    # Footer
    cv2.rectangle(img, (0, 550), (800, 600), (50, 50, 50), -1)
    cv2.putText(img, "Ready", (20, 580), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    cv2.putText(img, "Version 1.0.0", (700, 580), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    return img


def example_basic_text_extraction():
    """Example 1: Basic text extraction from screenshot"""
    print("\n=== Example 1: Basic Text Extraction ===")
    
    # Create OCR validator
    validator = create_validator(engine="auto")
    
    # Create demo screenshot
    screenshot = create_demo_screenshot()
    
    # Extract all text from screenshot
    result = validator.extract_text(screenshot)
    
    print(f"Extracted text: {result.text}")
    print(f"Confidence: {result.confidence:.2f}")
    print(f"OCR Engine used: {result.engine}")
    print(f"Processing time: {result.processing_time:.3f}s")
    
    # Save screenshot for reference
    cv2.imwrite("demo_screenshot.png", screenshot)
    print("\nDemo screenshot saved as 'demo_screenshot.png'")
    
    return validator, screenshot


def example_text_presence_validation(validator: OCRValidator, screenshot: np.ndarray):
    """Example 2: Validate text presence"""
    print("\n=== Example 2: Text Presence Validation ===")
    
    # Test various text validations
    test_cases = [
        ("User Registration Form", True, "Page title"),
        ("Submit", True, "Submit button"),
        ("Cancel", True, "Cancel button"),
        ("john@example.com", True, "Email field"),
        ("Password", False, "Non-existent field"),
        ("Version 1.0.0", True, "Version info"),
    ]
    
    for text, expected, description in test_cases:
        result = validator.validate_text_presence(screenshot, text)
        status = "✓" if result.found == expected else "✗"
        print(f"{status} {description}: '{text}' - Found: {result.found}, Confidence: {result.confidence:.2f}")


def example_region_based_validation(validator: OCRValidator, screenshot: np.ndarray):
    """Example 3: Region-based text validation"""
    print("\n=== Example 3: Region-Based Text Validation ===")
    
    # Define regions for different UI elements
    regions = {
        "title_bar": (0, 0, 800, 40),
        "menu_bar": (0, 40, 800, 30),
        "form_area": (50, 100, 400, 250),
        "button_area": (50, 300, 250, 40),
        "status_bar": (0, 550, 800, 50)
    }
    
    # Validate text in specific regions
    validations = [
        ("title_bar", "WINTESTLAB", "Application name in title bar"),
        ("menu_bar", "File", "File menu"),
        ("form_area", "Username:", "Username label"),
        ("button_area", "Submit", "Submit button"),
        ("status_bar", "Ready", "Status message")
    ]
    
    for region_name, text, description in validations:
        region = regions[region_name]
        result = validator.validate_text_in_region(screenshot, text, region)
        print(f"{'✓' if result.found else '✗'} {description} in {region_name}: {result.found}")


def example_text_position_validation(validator: OCRValidator, screenshot: np.ndarray):
    """Example 4: Text position validation"""
    print("\n=== Example 4: Text Position Validation ===")
    
    # Validate text positions
    position_tests = [
        ("WINTESTLAB", TextPosition.TOP_LEFT, "App title position"),
        ("Submit", TextPosition.CENTER_LEFT, "Submit button position"),
        ("Version 1.0.0", TextPosition.BOTTOM_RIGHT, "Version info position"),
        ("User Registration Form", TextPosition.TOP_CENTER, "Form title position")
    ]
    
    for text, expected_pos, description in position_tests:
        result = validator.validate_text_position(screenshot, text, expected_pos)
        print(f"{'✓' if result['valid'] else '✗'} {description}: {result['valid']}")
        if 'actual_position' in result:
            print(f"  Actual position: {result['actual_position']}")


def example_fuzzy_text_matching():
    """Example 5: Fuzzy text matching for OCR errors"""
    print("\n=== Example 5: Fuzzy Text Matching ===")
    
    # Create text matcher with OCR corrections
    matcher = create_matcher(strategy="fuzzy", use_ocr_corrections=True)
    
    # Simulate OCR errors
    ocr_errors = [
        ("He11o W0r1d", "Hello World", "Common OCR: 1/l/0/O confusion"),
        ("Subrnit", "Submit", "Common OCR: rn/m confusion"),
        ("john@examp1e.com", "john@example.com", "Number/letter confusion"),
        ("WINTESTLAB", "WlNTESTLAB", "Similar looking characters"),
        ("Ready", "Readv", "y/v confusion")
    ]
    
    for ocr_text, expected_text, description in ocr_errors:
        result = matcher.match_with_ocr_correction(ocr_text, expected_text)
        print(f"{'✓' if result.matched else '✗'} {description}")
        print(f"  OCR: '{ocr_text}' vs Expected: '{expected_text}'")
        print(f"  Score: {result.score:.2f}, Matched: {result.matched}")


def example_multi_element_extraction(validator: OCRValidator, screenshot: np.ndarray):
    """Example 6: Extract text from multiple UI elements"""
    print("\n=== Example 6: Multi-Element Text Extraction ===")
    
    # Define UI elements
    elements = [
        ("Username field", (180, 160, 220, 30)),
        ("Email field", (180, 210, 220, 30)),
        ("Submit button", (50, 300, 100, 40)),
        ("Cancel button", (170, 300, 100, 40)),
        ("Status message", (50, 380, 400, 40))
    ]
    
    # Extract text from each element
    element_regions = [region for _, region in elements]
    results = validator.extract_text_from_elements(screenshot, element_regions, parallel=True)
    
    print("Text extracted from UI elements:")
    for (name, _), result in zip(elements, results):
        print(f"  {name}: '{result.text.strip()}' (confidence: {result.confidence:.2f})")


def example_text_matching_strategies():
    """Example 7: Different text matching strategies"""
    print("\n=== Example 7: Text Matching Strategies ===")
    
    matcher = create_matcher()
    
    test_text = "The quick brown fox jumps over the lazy dog"
    
    # Test different strategies
    strategies = [
        (MatchStrategy.EXACT, "The quick brown fox jumps over the lazy dog", "Exact match"),
        (MatchStrategy.CONTAINS, "brown fox", "Contains match"),
        (MatchStrategy.FUZZY, "The quik brown fox", "Fuzzy match (typo)"),
        (MatchStrategy.REGEX, r"quick.*fox", "Regex match"),
        (MatchStrategy.SIMILARITY, "A quick brown fox jumped", "Similarity match")
    ]
    
    for strategy, pattern, description in strategies:
        result = matcher.match(test_text, pattern, strategy)
        print(f"{'✓' if result.matched else '✗'} {description}:")
        print(f"  Pattern: '{pattern}'")
        print(f"  Score: {result.score:.2f}, Strategy: {result.strategy}")
        if result.position:
            print(f"  Position: {result.position}")


def example_performance_optimization():
    """Example 8: Performance optimization techniques"""
    print("\n=== Example 8: Performance Optimization ===")
    
    import time
    
    # Create validators with different settings
    validators = {
        "default": OCRValidator(),
        "no_preprocessing": OCRValidator(enable_preprocessing=False),
        "tesseract_only": OCRValidator(default_engine=OCREngine.TESSERACT),
    }
    
    screenshot = create_demo_screenshot()
    
    print("Performance comparison:")
    for name, validator in validators.items():
        start = time.time()
        result = validator.extract_text(screenshot)
        elapsed = time.time() - start
        
        print(f"  {name}: {elapsed:.3f}s (confidence: {result.confidence:.2f})")
    
    # Cleanup
    for validator in validators.values():
        validator.cleanup()


def example_real_world_scenario():
    """Example 9: Real-world UI testing scenario"""
    print("\n=== Example 9: Real-World UI Testing Scenario ===")
    
    validator = create_validator()
    matcher = create_matcher(use_ocr_corrections=True)
    screenshot = create_demo_screenshot()
    
    print("Automated UI Test: User Registration Form")
    
    # Test scenario: Validate registration form
    test_steps = [
        ("1. Check page title", 
         lambda: validator.validate_text_presence(screenshot, "User Registration Form")),
        
        ("2. Verify form fields are present",
         lambda: all([
             validator.validate_text_presence(screenshot, field).found 
             for field in ["Username:", "Email:"]
         ])),
        
        ("3. Check button availability",
         lambda: all([
             validator.validate_text_presence(screenshot, btn).found 
             for btn in ["Submit", "Cancel"]
         ])),
        
        ("4. Validate status message",
         lambda: validator.validate_text_presence(screenshot, "Please fill in all required fields")),
        
        ("5. Check version info in footer",
         lambda: validator.validate_text_position(screenshot, "Version 1.0.0", TextPosition.BOTTOM_RIGHT)['valid'])
    ]
    
    # Run test steps
    all_passed = True
    for step_name, test_func in test_steps:
        try:
            result = test_func()
            passed = result.found if hasattr(result, 'found') else result
            status = "PASS" if passed else "FAIL"
            print(f"  {status} - {step_name}")
            all_passed &= passed
        except Exception as e:
            print(f"  ERROR - {step_name}: {e}")
            all_passed = False
    
    print(f"\nTest Result: {'ALL TESTS PASSED' if all_passed else 'SOME TESTS FAILED'}")
    
    validator.cleanup()


def main():
    """Run all examples"""
    print("WINTESTLAB OCR Validation Examples")
    print("==================================")
    
    # Run examples
    validator, screenshot = example_basic_text_extraction()
    example_text_presence_validation(validator, screenshot)
    example_region_based_validation(validator, screenshot)
    example_text_position_validation(validator, screenshot)
    example_fuzzy_text_matching()
    example_multi_element_extraction(validator, screenshot)
    example_text_matching_strategies()
    example_performance_optimization()
    example_real_world_scenario()
    
    # Cleanup
    validator.cleanup()
    
    print("\n✓ All examples completed!")
    print("\nNote: Install optional dependencies for enhanced features:")
    print("  pip install easyocr  # For additional OCR engine")
    print("  pip install fuzzywuzzy python-Levenshtein  # For better fuzzy matching")


if __name__ == "__main__":
    main()