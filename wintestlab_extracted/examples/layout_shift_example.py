"""
Example usage of the Layout Shift Detection System
Demonstrates various features and use cases.
"""

import cv2
import numpy as np
from pathlib import Path
import sys
import json
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.ai_validation.layout_shift_detector import LayoutShiftDetector, ShiftSeverity
from core.ai_validation.visual_comparison import VisualComparison, ComparisonMethod


def create_sample_ui_screenshots():
    """Create sample UI screenshots for demonstration"""
    # Create a base UI layout
    base_ui = np.ones((800, 1200, 3), dtype=np.uint8) * 240  # Light gray background
    
    # Header
    cv2.rectangle(base_ui, (0, 0), (1200, 80), (50, 50, 50), -1)
    cv2.putText(base_ui, "Application Header", (20, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2)
    
    # Sidebar
    cv2.rectangle(base_ui, (0, 80), (250, 800), (200, 200, 200), -1)
    
    # Main content area
    cv2.rectangle(base_ui, (270, 100), (1180, 780), (255, 255, 255), -1)
    
    # Content blocks
    cv2.rectangle(base_ui, (300, 130), (1150, 250), (100, 150, 255), -1)
    cv2.putText(base_ui, "Content Block 1", (320, 200), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    cv2.rectangle(base_ui, (300, 280), (1150, 400), (150, 255, 100), -1)
    cv2.putText(base_ui, "Content Block 2", (320, 350), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    cv2.rectangle(base_ui, (300, 430), (1150, 550), (255, 150, 100), -1)
    cv2.putText(base_ui, "Content Block 3", (320, 500), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    # Buttons
    cv2.rectangle(base_ui, (300, 600), (450, 650), (0, 120, 255), -1)
    cv2.putText(base_ui, "Submit", (330, 635), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    cv2.rectangle(base_ui, (480, 600), (630, 650), (120, 120, 120), -1)
    cv2.putText(base_ui, "Cancel", (510, 635), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    # Timestamp (dynamic content)
    timestamp = datetime.now().strftime("%H:%M:%S")
    cv2.putText(base_ui, timestamp, (1050, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 1)
    
    # Create shifted version
    shifted_ui = base_ui.copy()
    
    # Simulate layout shift - move content blocks down
    content_area = shifted_ui[130:550, 300:1150].copy()
    shifted_ui[130:550, 300:1150] = 255  # Clear original area
    shifted_ui[160:580, 300:1150] = content_area  # Paste shifted down by 30px
    
    # Move buttons to the right
    button_area = shifted_ui[600:650, 300:630].copy()
    shifted_ui[600:650, 300:630] = 255  # Clear
    shifted_ui[600:650, 350:680] = button_area  # Shift right by 50px
    
    return base_ui, shifted_ui


def example_basic_detection():
    """Basic layout shift detection example"""
    print("=== Basic Layout Shift Detection Example ===\n")
    
    # Create sample screenshots
    reference_img, test_img = create_sample_ui_screenshots()
    
    # Initialize detector
    detector = LayoutShiftDetector(
        pixel_tolerance=5,
        shift_threshold=0.05,
        min_region_size=100
    )
    
    # Detect shifts
    result = detector.detect_shifts(reference_img, test_img)
    
    # Print results
    print(f"CLS Score: {result.cls_score:.4f}")
    print(f"Severity: {result.severity.value}")
    print(f"Number of shift regions: {len(result.shift_regions)}")
    print(f"Total shifted area: {result.total_shift_area} pixels")
    print(f"SSIM Score: {result.ssim_score:.4f}")
    print(f"Pixel difference: {result.pixel_diff_percentage:.2f}%")
    
    # Print details of each shift region
    print("\nDetected Shift Regions:")
    for i, region in enumerate(result.shift_regions):
        print(f"\nRegion {i + 1}:")
        print(f"  Location: ({region.x}, {region.y})")
        print(f"  Size: {region.width}x{region.height}")
        print(f"  Shift distance: {region.shift_distance:.2f} pixels")
        print(f"  Shift direction: ({region.shift_direction[0]:.2f}, {region.shift_direction[1]:.2f})")
        print(f"  Confidence: {region.confidence:.2f}")
    
    # Save visual diff
    if result.visual_diff is not None:
        output_path = "layout_shift_visual_diff.png"
        detector.save_visual_diff(result.visual_diff, output_path)
        print(f"\nVisual diff saved to: {output_path}")
    
    # Generate report
    report_path = "layout_shift_report.json"
    detector.generate_report(result, report_path)
    print(f"Detailed report saved to: {report_path}")
    
    return result


def example_with_dynamic_regions():
    """Example with dynamic content regions that should be ignored"""
    print("\n=== Layout Shift Detection with Dynamic Regions ===\n")
    
    reference_img, test_img = create_sample_ui_screenshots()
    
    # Update timestamp in test image to simulate dynamic content
    cv2.rectangle(test_img, (1040, 30), (1180, 60), (50, 50, 50), -1)
    cv2.putText(test_img, "12:34:56", (1050, 50), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 1)
    
    detector = LayoutShiftDetector()
    
    # Define dynamic regions (timestamp area)
    dynamic_regions = [(1040, 30, 140, 30)]  # x, y, width, height
    
    # Detect shifts while ignoring dynamic regions
    result = detector.detect_shifts(
        reference_img, 
        test_img,
        dynamic_regions=dynamic_regions
    )
    
    print(f"CLS Score (ignoring dynamic regions): {result.cls_score:.4f}")
    print(f"Severity: {result.severity.value}")
    print(f"Number of shift regions: {len(result.shift_regions)}")
    
    # Verify timestamp area was ignored
    timestamp_ignored = True
    for region in result.shift_regions:
        if (region.x >= 1040 and region.x <= 1180 and 
            region.y >= 30 and region.y <= 60):
            timestamp_ignored = False
            break
    
    print(f"Timestamp region ignored: {timestamp_ignored}")


def example_visual_comparison():
    """Example using various visual comparison methods"""
    print("\n=== Visual Comparison Methods Example ===\n")
    
    reference_img, test_img = create_sample_ui_screenshots()
    comparator = VisualComparison()
    
    # Compare using multiple methods
    methods = [
        ComparisonMethod.PIXEL_DIFF,
        ComparisonMethod.SSIM,
        ComparisonMethod.MSE,
        ComparisonMethod.HISTOGRAM,
        ComparisonMethod.PERCEPTUAL_HASH,
        ComparisonMethod.EDGE_DIFF
    ]
    
    results = comparator.multi_method_compare(reference_img, test_img, methods)
    
    print("Comparison Results:")
    for method_name, result in results.items():
        if 'error' in result:
            print(f"\n{method_name}: Error - {result['error']}")
            continue
            
        print(f"\n{method_name.upper()}:")
        
        if method_name == 'pixel_diff':
            print(f"  Difference percentage: {result['difference_percentage']:.2f}%")
            print(f"  Different pixels: {result['different_pixels']:,}")
            print(f"  Number of different regions: {result['num_diff_regions']}")
            
        elif method_name == 'ssim':
            print(f"  SSIM Score: {result['score']:.4f}")
            print(f"  Interpretation: {result['interpretation']}")
            
        elif method_name == 'mse':
            print(f"  MSE: {result['mse']:.2f}")
            print(f"  Normalized MSE: {result['normalized_mse']:.4f}")
            print(f"  Interpretation: {result['interpretation']}")
            
        elif method_name == 'histogram':
            print(f"  Correlation: {result['scores']['correlation']:.4f}")
            print(f"  Chi-Square: {result['scores']['chi_square']:.4f}")
            
        elif method_name == 'perceptual_hash':
            print(f"  Similarity: {result['similarity']:.2f}")
            print(f"  Hamming distance: {result['hamming_distance']}")
            print(f"  Identical: {result['identical']}")
            
        elif method_name == 'edge_diff':
            print(f"  Edge similarity: {result['edge_similarity']:.4f}")
            print(f"  Edge difference percentage: {result['edge_difference_percentage']:.2f}%")


def example_performance_impact_assessment():
    """Example of assessing performance impact of layout shifts"""
    print("\n=== Performance Impact Assessment Example ===\n")
    
    reference_img, test_img = create_sample_ui_screenshots()
    detector = LayoutShiftDetector()
    
    # Detect shifts
    result = detector.detect_shifts(reference_img, test_img)
    
    # Assess performance impact
    viewport_area = reference_img.shape[0] * reference_img.shape[1]
    
    print("Performance Impact Analysis:")
    print(f"Viewport size: {reference_img.shape[1]}x{reference_img.shape[0]} = {viewport_area:,} pixels")
    print(f"Total shifted area: {result.total_shift_area:,} pixels")
    print(f"Percentage of viewport affected: {(result.total_shift_area / viewport_area) * 100:.2f}%")
    
    # Categorize impact
    if result.cls_score < 0.1:
        impact = "Minimal impact - Good user experience"
    elif result.cls_score < 0.25:
        impact = "Moderate impact - Noticeable but acceptable"
    else:
        impact = "High impact - Poor user experience"
    
    print(f"\nPerformance impact: {impact}")
    print(f"CLS Score: {result.cls_score:.4f}")
    
    # Recommend actions based on severity
    print("\nRecommendations:")
    if result.severity == ShiftSeverity.NONE:
        print("- No action needed")
    elif result.severity == ShiftSeverity.MINOR:
        print("- Monitor for regression")
        print("- Consider minor optimizations")
    elif result.severity == ShiftSeverity.MODERATE:
        print("- Investigate root cause of shifts")
        print("- Optimize layout stability")
        print("- Consider using placeholders for dynamic content")
    elif result.severity in [ShiftSeverity.SEVERE, ShiftSeverity.CRITICAL]:
        print("- URGENT: Fix layout stability issues")
        print("- Review component loading order")
        print("- Implement proper size allocation for dynamic elements")
        print("- Consider progressive enhancement approach")


def example_continuous_monitoring():
    """Example of using layout shift detection for continuous monitoring"""
    print("\n=== Continuous Monitoring Example ===\n")
    
    # Simulate multiple test runs
    detector = LayoutShiftDetector()
    results_history = []
    
    print("Simulating 5 test runs with varying layout stability...\n")
    
    for i in range(5):
        # Create screenshots with varying amounts of shift
        reference_img, test_img = create_sample_ui_screenshots()
        
        # Add random shifts to simulate different scenarios
        if i > 0:
            shift_amount = i * 10
            region = test_img[200:400, 400:800].copy()
            test_img[200:400, 400:800] = 255
            test_img[200+shift_amount:400+shift_amount, 400:800] = region
        
        result = detector.detect_shifts(reference_img, test_img)
        results_history.append({
            'run': i + 1,
            'cls_score': result.cls_score,
            'severity': result.severity.value,
            'regions': len(result.shift_regions)
        })
        
        print(f"Run {i + 1}: CLS={result.cls_score:.4f}, Severity={result.severity.value}")
    
    # Analyze trends
    print("\nTrend Analysis:")
    cls_scores = [r['cls_score'] for r in results_history]
    
    if len(set(cls_scores)) == 1:
        print("- Layout stability is consistent")
    elif cls_scores == sorted(cls_scores):
        print("- WARNING: Layout stability is degrading over time")
    elif cls_scores == sorted(cls_scores, reverse=True):
        print("- Good: Layout stability is improving")
    else:
        print("- Layout stability is fluctuating")
    
    avg_cls = sum(cls_scores) / len(cls_scores)
    print(f"- Average CLS score: {avg_cls:.4f}")
    
    # Save monitoring data
    monitoring_file = "layout_shift_monitoring.json"
    with open(monitoring_file, 'w') as f:
        json.dump({
            'monitoring_results': results_history,
            'summary': {
                'average_cls': avg_cls,
                'max_cls': max(cls_scores),
                'min_cls': min(cls_scores),
                'total_runs': len(results_history)
            }
        }, f, indent=2)
    
    print(f"\nMonitoring data saved to: {monitoring_file}")


def main():
    """Run all examples"""
    print("WINTESTLAB Layout Shift Detection System - Examples")
    print("=" * 50)
    
    # Run examples
    example_basic_detection()
    example_with_dynamic_regions()
    example_visual_comparison()
    example_performance_impact_assessment()
    example_continuous_monitoring()
    
    print("\n" + "=" * 50)
    print("All examples completed!")
    print("\nGenerated files:")
    print("- layout_shift_visual_diff.png")
    print("- layout_shift_report.json")
    print("- layout_shift_monitoring.json")


if __name__ == "__main__":
    main()