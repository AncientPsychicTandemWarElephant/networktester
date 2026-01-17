"""
Example usage of Visual AI Validator
Demonstrates various ways to use the visual validation system
"""

import asyncio
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.ai_validation import VisualAIValidator, AIValidationConfig


async def basic_validation_example():
    """Basic example of validating a screenshot"""
    print("=== Basic Visual Validation Example ===")
    
    # Create configuration (will use environment variables if set)
    config = AIValidationConfig.from_env()
    
    # Create validator
    async with VisualAIValidator(config) as validator:
        # Define test context
        test_context = {
            'expected_state': 'Login page should be displayed with all elements visible',
            'expected_elements': [
                'Username input field',
                'Password input field', 
                'Login button',
                'Remember me checkbox',
                'Forgot password link'
            ],
            'visual_tolerance': 0.95,  # 95% similarity required
            'look_for': [
                'missing UI elements',
                'layout misalignment',
                'incorrect colors or styling',
                'overlapping elements'
            ]
        }
        
        # Validate screenshot (replace with actual screenshot path)
        screenshot_path = "path/to/screenshot.png"
        
        try:
            result = await validator.validate_visual_state(screenshot_path, test_context)
            
            print(f"\nValidation Result:")
            print(f"  Final Verdict: {'PASSED' if result.final_verdict else 'FAILED'}")
            print(f"  Combined Confidence: {result.combined_confidence:.2%}")
            
            if result.claude:
                print(f"\n  Claude Analysis:")
                print(f"    Passed: {result.claude.passed}")
                print(f"    Confidence: {result.claude.confidence:.2%}")
                print(f"    Message: {result.claude.message}")
                print(f"    Processing Time: {result.claude.processing_time:.2f}s")
                print(f"    Elements Found: {len(result.claude.elements_found)}")
                for elem in result.claude.elements_found[:3]:  # Show first 3
                    print(f"      - {elem.name} ({elem.type}) at {elem.bounds}")
                if result.claude.layout_issues:
                    print(f"    Layout Issues: {', '.join(result.claude.layout_issues)}")
                if result.claude.visual_bugs:
                    print(f"    Visual Bugs: {', '.join(result.claude.visual_bugs)}")
            
            if result.cv:
                print(f"\n  OpenCV Analysis:")
                print(f"    Passed: {result.cv.passed}")
                print(f"    Confidence: {result.cv.confidence:.2%}")
                print(f"    Message: {result.cv.message}")
                print(f"    Processing Time: {result.cv.processing_time:.2f}s")
                
        except FileNotFoundError:
            print(f"Screenshot not found: {screenshot_path}")
            print("Please provide a valid screenshot path")


async def batch_validation_example():
    """Example of validating multiple screenshots in parallel"""
    print("\n=== Batch Validation Example ===")
    
    config = AIValidationConfig(
        claude_api_key=os.getenv('CLAUDE_API_KEY'),
        enable_cv_fallback=True,
        enable_cache=True  # Cache results to avoid duplicate API calls
    )
    
    async with VisualAIValidator(config) as validator:
        # Multiple test scenarios
        test_scenarios = [
            {
                'screenshot': 'screenshots/home_page.png',
                'context': {
                    'expected_state': 'Home page with navigation and hero section',
                    'expected_elements': ['navigation bar', 'hero image', 'call-to-action button'],
                    'visual_tolerance': 0.9
                }
            },
            {
                'screenshot': 'screenshots/search_results.png', 
                'context': {
                    'expected_state': 'Search results page with product listings',
                    'expected_elements': ['search bar', 'product cards', 'pagination'],
                    'visual_tolerance': 0.85
                }
            },
            {
                'screenshot': 'screenshots/checkout_form.png',
                'context': {
                    'expected_state': 'Checkout form with payment options',
                    'expected_elements': ['billing form', 'payment methods', 'order summary'],
                    'visual_tolerance': 0.95  # Stricter for checkout
                }
            }
        ]
        
        # Extract screenshots and contexts
        screenshots = [s['screenshot'] for s in test_scenarios]
        contexts = [s['context'] for s in test_scenarios]
        
        try:
            # Validate all screenshots in parallel
            results = await validator.batch_validate(screenshots, contexts)
            
            print(f"\nBatch Validation Results:")
            for i, (scenario, result) in enumerate(zip(test_scenarios, results)):
                print(f"\n  Test {i+1}: {scenario['screenshot']}")
                print(f"    Status: {'PASSED' if result.final_verdict else 'FAILED'}")
                print(f"    Confidence: {result.combined_confidence:.2%}")
                
        except Exception as e:
            print(f"Batch validation failed: {e}")


async def custom_config_example():
    """Example with custom configuration"""
    print("\n=== Custom Configuration Example ===")
    
    # Create custom configuration
    config = AIValidationConfig(
        # API settings
        claude_api_key=os.getenv('CLAUDE_API_KEY'),
        claude_model='claude-3-sonnet-20240229',
        claude_max_tokens=2048,
        
        # Rate limiting - more conservative
        rate_limit_requests_per_minute=30,
        rate_limit_burst_size=5,
        
        # Caching - longer TTL
        enable_cache=True,
        cache_ttl_seconds=7200,  # 2 hours
        
        # Fallback settings
        enable_cv_fallback=True,
        cv_confidence_threshold=0.7,
        
        # Request settings
        request_timeout_seconds=45.0,
        max_retries=5,
        
        # Validation settings
        default_visual_tolerance=0.85,
        element_detection_confidence=0.8,
        layout_deviation_threshold=15  # pixels
    )
    
    print("Custom configuration created:")
    for key, value in config.to_dict().items():
        print(f"  {key}: {value}")
    
    async with VisualAIValidator(config) as validator:
        # Use validator with custom config
        test_context = {
            'expected_state': 'Dashboard with data visualizations',
            'expected_elements': ['charts', 'metrics', 'filters'],
            'visual_tolerance': 0.8,  # Override default
            'check_alignment': True,
            'check_colors': True
        }
        
        # Simulate validation
        print("\nValidator ready with custom configuration")


async def error_handling_example():
    """Example of handling various error scenarios"""
    print("\n=== Error Handling Example ===")
    
    # Configuration without API key to force CV fallback
    config = AIValidationConfig(
        claude_api_key=None,  # No API key
        enable_cv_fallback=True
    )
    
    async with VisualAIValidator(config) as validator:
        test_context = {
            'expected_state': 'Error page',
            'expected_elements': ['error message', 'back button'],
            'visual_tolerance': 0.9
        }
        
        # Test various error scenarios
        
        # 1. Invalid screenshot path
        print("\n1. Testing invalid screenshot path:")
        try:
            result = await validator.validate_visual_state(
                "non_existent_file.png", 
                test_context
            )
        except Exception as e:
            print(f"   Error handled: {type(e).__name__}: {e}")
        
        # 2. Invalid image data
        print("\n2. Testing invalid image data:")
        try:
            result = await validator.validate_visual_state(
                b"invalid image data", 
                test_context
            )
        except Exception as e:
            print(f"   Error handled: {type(e).__name__}: {e}")
        
        # 3. Empty context
        print("\n3. Testing empty context:")
        try:
            import numpy as np
            dummy_image = np.zeros((100, 100, 3), dtype=np.uint8)
            result = await validator.validate_visual_state(dummy_image, {})
            print(f"   Result: {result.final_verdict} (confidence: {result.combined_confidence:.2%})")
        except Exception as e:
            print(f"   Error handled: {type(e).__name__}: {e}")


async def caching_demonstration():
    """Demonstrate caching behavior"""
    print("\n=== Caching Demonstration ===")
    
    config = AIValidationConfig(
        claude_api_key=os.getenv('CLAUDE_API_KEY'),
        enable_cache=True,
        cache_ttl_seconds=60  # 1 minute cache
    )
    
    async with VisualAIValidator(config) as validator:
        # Create a test image
        import numpy as np
        import cv2
        
        # Generate test image
        test_image = np.ones((200, 200, 3), dtype=np.uint8) * 255
        cv2.putText(test_image, "TEST", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 
                   2, (0, 0, 0), 3)
        
        test_context = {
            'expected_state': 'Test image with text',
            'expected_elements': ['TEST text'],
            'visual_tolerance': 0.9
        }
        
        # First call - will hit API/CV
        print("\nFirst validation (not cached):")
        start_time = asyncio.get_event_loop().time()
        result1 = await validator.validate_visual_state(test_image, test_context)
        time1 = asyncio.get_event_loop().time() - start_time
        print(f"  Time: {time1:.2f}s")
        print(f"  Cached: {result1.claude.cached if result1.claude else 'N/A'}")
        
        # Second call - should use cache
        print("\nSecond validation (should be cached):")
        start_time = asyncio.get_event_loop().time()
        result2 = await validator.validate_visual_state(test_image, test_context)
        time2 = asyncio.get_event_loop().time() - start_time
        print(f"  Time: {time2:.2f}s")
        print(f"  Cached: {result2.claude.cached if result2.claude else 'N/A'}")
        print(f"  Speedup: {time1/time2:.1f}x faster")


async def main():
    """Run all examples"""
    print("Visual AI Validator Examples")
    print("=" * 50)
    
    # Check for API key
    if not os.getenv('CLAUDE_API_KEY'):
        print("\nWARNING: CLAUDE_API_KEY not set in environment")
        print("The validator will use OpenCV fallback only")
        print("To use Claude API, set: export CLAUDE_API_KEY='your-api-key'")
    
    # Run examples
    await basic_validation_example()
    await batch_validation_example()
    await custom_config_example()
    await error_handling_example()
    await caching_demonstration()
    
    print("\n" + "=" * 50)
    print("Examples completed!")


if __name__ == "__main__":
    # Run the examples
    asyncio.run(main())