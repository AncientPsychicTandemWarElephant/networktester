"""
Smart Validation Example
Demonstrates comprehensive test validation using all AI capabilities
"""

import asyncio
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from core.ai_validation.smart_validator import SmartValidator
from core.ai_validation.failure_categorizer import FailureCategory


async def main():
    """Run smart validation examples"""
    print("=== WINTESTLAB Smart Validation Example ===\n")
    
    # Initialize Smart Validator with all features
    validator = SmartValidator(
        enable_visual=True,
        enable_ocr=True,
        enable_layout=True,
        enable_failure_analysis=True,
        visual_threshold=0.95,
        layout_threshold=10.0,
        history_file="validation_history.json"
    )
    
    # Example 1: Comprehensive Screenshot Validation
    print("1. Comprehensive Screenshot Validation")
    print("-" * 40)
    
    # In a real scenario, you would have actual screenshot files
    # For this example, we'll simulate the validation
    try:
        result = await validator.validate_screenshot(
            screenshot_path="screenshots/current_login_page.png",
            test_name="test_login_page_validation",
            baseline_path="baselines/login_page_baseline.png",
            expected_text=["Username", "Password", "Login"],
            layout_baseline="baselines/login_page_baseline.png",
            regions_of_interest=[
                (100, 100, 300, 50),  # Username field region
                (100, 200, 300, 50),  # Password field region
                (200, 300, 100, 40)   # Login button region
            ],
            context={
                "browser": "chrome",
                "resolution": "1920x1080",
                "environment": "staging"
            }
        )
        
        print(f"Test: {result.test_name}")
        print(f"Status: {'PASSED' if result.passed else 'FAILED'}")
        print(f"Summary: {result.summary}")
        
        if result.recommendations:
            print("\nRecommendations:")
            for rec in result.recommendations:
                print(f"  - {rec}")
        
        # Show detailed results
        if result.visual_result:
            print(f"\nVisual Validation:")
            print(f"  - Match: {result.visual_result.match}")
            print(f"  - Similarity: {result.visual_result.similarity:.2%}")
            
        if result.ocr_result:
            print(f"\nOCR Validation:")
            print(f"  - Text Found: {result.ocr_result.expected_text_found}")
            print(f"  - Confidence: {result.ocr_result.confidence:.2%}")
            
        if result.layout_result:
            print(f"\nLayout Validation:")
            print(f"  - Stable: {result.layout_result.is_stable}")
            print(f"  - Total Shift: {result.layout_result.total_shift}px")
    
    except FileNotFoundError:
        print("Note: This example requires actual screenshot files.")
        print("Creating simulated results for demonstration...\n")
        
        # Simulate validation results for demonstration
        from core.ai_validation.visual_validator import VisualValidationResult
        from core.ai_validation.ocr_validator import OCRValidationResult
        from core.ai_validation.layout_analyzer import LayoutValidationResult
        from datetime import datetime
        
        result = validator.SmartValidationResult(
            timestamp=datetime.now(),
            test_name="test_login_page_validation",
            passed=False,
            visual_result=VisualValidationResult(
                match=False,
                similarity=0.92,
                diff_percentage=8.0,
                diff_regions=[(150, 250, 100, 30)],
                diff_image_path="diffs/login_diff.png"
            ),
            ocr_result=OCRValidationResult(
                extracted_text="Username Password Sign In",
                confidence=0.95,
                expected_text_found=False,
                missing_text=["Login"],
                extra_text=["Sign In"]
            ),
            layout_result=LayoutValidationResult(
                is_stable=False,
                total_shift=15.0,
                shifted_elements=[
                    {"selector": "#login-button", "shift": 15.0}
                ],
                missing_elements=[],
                new_elements=[],
                analysis_image_path="analysis/layout.png"
            ),
            summary="Validation failed. Visual: 92.0% similarity. OCR: Expected text not found. Layout: 1 elements shifted",
            recommendations=[
                "Visual differences are minor. Consider updating baseline or increasing threshold.",
                "Text was extracted but doesn't match expected. Check for typos or dynamic content.",
                "Minor layout shifts detected. May be due to font rendering or animations."
            ]
        )
        
        print(f"Test: {result.test_name}")
        print(f"Status: {'PASSED' if result.passed else 'FAILED'}")
        print(f"Summary: {result.summary}")
        
        if result.recommendations:
            print("\nRecommendations:")
            for rec in result.recommendations:
                print(f"  - {rec}")
    
    print("\n" + "=" * 60 + "\n")
    
    # Example 2: Smart Failure Analysis
    print("2. Smart Failure Analysis")
    print("-" * 40)
    
    # Analyze a Selenium error
    selenium_error = """
    NoSuchElementException: Unable to locate element: {"method":"css selector","selector":"#submit-button"}
    Command duration or timeout: 30.05 seconds
    """
    
    selenium_stack = """
    at sun.reflect.NativeConstructorAccessorImpl.newInstance0(Native Method)
    at org.openqa.selenium.remote.ErrorHandler.createThrowable(ErrorHandler.java:214)
    at org.openqa.selenium.remote.RemoteWebDriver.execute(RemoteWebDriver.java:678)
    at org.openqa.selenium.remote.RemoteWebDriver.findElement(RemoteWebDriver.java:363)
    at LoginTest.testSubmitForm(LoginTest.java:45)
    """
    
    analysis = validator.analyze_failure(
        error_message=selenium_error,
        stack_trace=selenium_stack,
        test_name="testSubmitForm",
        validation_result=result  # Use previous validation result for context
    )
    
    print(f"Error Category: {analysis.category.value}")
    print(f"Confidence: {analysis.confidence:.2%}")
    print(f"Root Cause: {analysis.root_cause}")
    print(f"\nDescription: {analysis.description}")
    
    print("\nSuggested Fixes:")
    for i, fix in enumerate(analysis.suggested_fixes, 1):
        print(f"  {i}. {fix}")
    
    if analysis.related_patterns:
        print(f"\nRelated Patterns: {', '.join(analysis.related_patterns)}")
    
    print("\n" + "=" * 60 + "\n")
    
    # Example 3: Batch Validation
    print("3. Batch Validation Example")
    print("-" * 40)
    
    # Simulate validating multiple test screenshots
    test_cases = [
        {
            "name": "test_homepage_header",
            "screenshot": "screenshots/homepage_header.png",
            "baseline": "baselines/homepage_header.png",
            "expected_text": ["Welcome", "Products", "About", "Contact"]
        },
        {
            "name": "test_product_grid",
            "screenshot": "screenshots/product_grid.png",
            "baseline": "baselines/product_grid.png",
            "expected_text": ["Featured Products", "Add to Cart"]
        },
        {
            "name": "test_footer_links",
            "screenshot": "screenshots/footer.png",
            "baseline": "baselines/footer.png",
            "expected_text": ["Privacy Policy", "Terms of Service", "© 2024"]
        }
    ]
    
    print("Running batch validation...\n")
    
    # Simulate batch results
    batch_results = []
    for i, test in enumerate(test_cases):
        # Simulate varying results
        passed = i != 1  # Make the second test fail
        
        from core.ai_validation.smart_validator import SmartValidationResult
        
        batch_result = SmartValidationResult(
            timestamp=datetime.now(),
            test_name=test["name"],
            passed=passed,
            summary=f"{'Passed' if passed else 'Failed'}: {test['name']}",
            recommendations=["Check product grid alignment"] if not passed else []
        )
        batch_results.append(batch_result)
        validator.validation_history.append(batch_result)
        
        print(f"  [{i+1}/3] {test['name']}: {'✓ PASSED' if passed else '✗ FAILED'}")
    
    print("\n" + "=" * 60 + "\n")
    
    # Example 4: Validation Report
    print("4. Generate Validation Report")
    print("-" * 40)
    
    # Generate a summary report
    report = validator.generate_validation_report(
        format='summary',
        include_history=True
    )
    
    print(report)
    
    print("\n" + "=" * 60 + "\n")
    
    # Example 5: Validation Metrics
    print("5. Validation Metrics")
    print("-" * 40)
    
    metrics = validator.get_validation_metrics()
    
    print(f"Total Validations: {metrics['total_validations']}")
    print(f"Pass Rate: {metrics['pass_rate']:.1f}%")
    print(f"Visual Validations: {metrics['visual_validations']}")
    print(f"OCR Validations: {metrics['ocr_validations']}")
    
    if metrics['failure_categories']:
        print("\nFailure Categories:")
        for category, count in metrics['failure_categories'].items():
            print(f"  - {category}: {count}")
    
    print("\n" + "=" * 60 + "\n")
    
    # Example 6: Historical Failure Patterns
    print("6. Historical Failure Patterns")
    print("-" * 40)
    
    # Record some resolutions for demonstration
    if validator.enable_failure_analysis:
        # Simulate recording a resolution
        validator.failure_categorizer.record_resolution(
            error_signature=analysis.error_signature,
            fix_applied="Added explicit wait for element visibility",
            resolution_time=45.5,
            success=True
        )
        
        # Get failure trends
        trends = validator.failure_categorizer.get_failure_trends(days=7)
        
        print(f"Failures in last 7 days: {trends['total_failures']}")
        if trends['category_distribution']:
            print("\nCategory Distribution:")
            for category, count in trends['category_distribution'].items():
                print(f"  - {category}: {count}")
        
        if trends['average_success_rates']:
            print("\nAverage Success Rates by Category:")
            for category, rate in trends['average_success_rates'].items():
                print(f"  - {category}: {rate:.1%}")
    
    print("\n" + "=" * 60 + "\n")
    
    # Example 7: Export Results
    print("7. Export Validation Results")
    print("-" * 40)
    
    # Export to JSON
    json_file = "validation_results.json"
    validator.export_validation_history(json_file, format='json')
    print(f"✓ Exported validation history to {json_file}")
    
    # Export to CSV
    csv_file = "validation_results.csv"
    validator.export_validation_history(csv_file, format='csv')
    print(f"✓ Exported validation history to {csv_file}")
    
    # Save detailed report
    report_file = "validation_report.md"
    detailed_report = validator.generate_validation_report(
        format='detailed',
        output_file=report_file
    )
    print(f"✓ Saved detailed report to {report_file}")
    
    print("\n" + "=" * 60 + "\n")
    
    # Example 8: Custom Validation Configuration
    print("8. Custom Validation Configuration")
    print("-" * 40)
    
    # Create a validator with specific features
    custom_validator = SmartValidator(
        enable_visual=True,
        enable_ocr=True,
        enable_layout=False,  # Disable layout validation
        enable_failure_analysis=True,
        visual_threshold=0.98,  # Stricter visual comparison
        history_file="custom_history.json"
    )
    
    print("Custom validator configuration:")
    print(f"  - Visual validation: Enabled (threshold: 98%)")
    print(f"  - OCR validation: Enabled")
    print(f"  - Layout validation: Disabled")
    print(f"  - Failure analysis: Enabled")
    
    print("\n" + "=" * 60 + "\n")
    
    print("Smart Validation Example Complete!")
    print("\nKey Features Demonstrated:")
    print("  1. Comprehensive screenshot validation with all AI validators")
    print("  2. Smart failure categorization and root cause analysis")
    print("  3. Batch validation processing")
    print("  4. Report generation and metrics")
    print("  5. Historical pattern analysis")
    print("  6. Export capabilities")
    print("  7. Customizable validation configuration")
    
    print("\nThe Smart Validator provides a unified interface for:")
    print("  - Visual comparison and diff detection")
    print("  - OCR text extraction and validation")
    print("  - Layout shift detection")
    print("  - Intelligent failure categorization")
    print("  - Actionable recommendations")
    print("  - Historical learning and pattern recognition")


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())