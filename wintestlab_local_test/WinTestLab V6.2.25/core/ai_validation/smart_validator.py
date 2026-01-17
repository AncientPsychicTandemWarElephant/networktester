"""
Smart Validator - Unified AI Validation Interface
Integrates all AI validation capabilities for comprehensive test validation
"""

import asyncio
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
import json

from .visual_ai_validator import VisualAIValidator, VisualValidationResult
from .ocr_validator import OCRValidator, OCRResult
from .layout_shift_detector import LayoutShiftDetector, LayoutShiftResult
from .failure_categorizer import FailureCategorizer


@dataclass
class SmartValidationResult:
    """Comprehensive validation result from all AI validators"""
    timestamp: datetime
    test_name: str
    passed: bool
    visual_result: Optional[VisualValidationResult] = None
    ocr_result: Optional[OCRResult] = None
    layout_result: Optional[LayoutShiftResult] = None
    failure_analysis: Optional[Dict] = None
    summary: str = ""
    recommendations: List[str] = None
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        result = {
            'timestamp': self.timestamp.isoformat(),
            'test_name': self.test_name,
            'passed': self.passed,
            'summary': self.summary,
            'recommendations': self.recommendations or []
        }
        
        if self.visual_result:
            result['visual_validation'] = {
                'passed': self.visual_result.passed,
                'confidence': self.visual_result.confidence,
                'message': self.visual_result.message,
                'elements_found': len(self.visual_result.elements_found),
                'layout_issues': len(self.visual_result.layout_issues),
                'visual_bugs': len(self.visual_result.visual_bugs)
            }
        
        if self.ocr_result:
            result['ocr_validation'] = {
                'text_found': bool(self.ocr_result.text),
                'confidence': self.ocr_result.confidence,
                'extracted_text': self.ocr_result.text,
                'engine': self.ocr_result.engine
            }
        
        if self.layout_result:
            result['layout_validation'] = {
                'cls_score': self.layout_result.cls_score,
                'total_shift_area': self.layout_result.total_shift_area,
                'severity': self.layout_result.severity.value if hasattr(self.layout_result.severity, 'value') else str(self.layout_result.severity),
                'shift_regions': len(self.layout_result.shift_regions)
            }
        
        if self.failure_analysis:
            result['failure_analysis'] = self.failure_analysis
        
        if self.metadata:
            result['metadata'] = self.metadata
        
        return result


class SmartValidator:
    """
    Unified interface for all AI validation capabilities
    Provides comprehensive test validation with intelligent analysis
    """
    
    def __init__(
        self,
        enable_visual: bool = True,
        enable_ocr: bool = True,
        enable_layout: bool = True,
        enable_failure_analysis: bool = True,
        visual_threshold: float = 0.95,
        layout_threshold: float = 10.0,
        history_file: Optional[str] = None
    ):
        """
        Initialize Smart Validator with selected capabilities
        
        Args:
            enable_visual: Enable visual validation
            enable_ocr: Enable OCR text validation
            enable_layout: Enable layout shift detection
            enable_failure_analysis: Enable smart failure categorization
            visual_threshold: Similarity threshold for visual validation
            layout_threshold: Pixel threshold for layout shifts
            history_file: Path to failure history file
        """
        self.enable_visual = enable_visual
        self.enable_ocr = enable_ocr
        self.enable_layout = enable_layout
        self.enable_failure_analysis = enable_failure_analysis
        
        # Initialize validators
        if enable_visual:
            self.visual_validator = VisualAIValidator()
        
        if enable_ocr:
            self.ocr_validator = OCRValidator()
        
        if enable_layout:
            self.layout_analyzer = LayoutShiftDetector()
        
        if enable_failure_analysis:
            self.failure_categorizer = FailureCategorizer(history_file=history_file)
        
        self.validation_history: List[SmartValidationResult] = []
    
    async def validate_screenshot(
        self,
        screenshot_path: str,
        test_name: str,
        baseline_path: Optional[str] = None,
        expected_text: Optional[Union[str, List[str]]] = None,
        layout_baseline: Optional[str] = None,
        regions_of_interest: Optional[List[Tuple[int, int, int, int]]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> SmartValidationResult:
        """
        Perform comprehensive validation on a screenshot
        
        Args:
            screenshot_path: Path to screenshot to validate
            test_name: Name of the test
            baseline_path: Path to baseline image for visual comparison
            expected_text: Expected text content to find
            layout_baseline: Path to baseline for layout comparison
            regions_of_interest: Specific regions to analyze [(x, y, width, height)]
            context: Additional context for validation
            
        Returns:
            SmartValidationResult with comprehensive analysis
        """
        validation_tasks = []
        results = {}
        
        # Visual validation
        if self.enable_visual and baseline_path:
            validation_tasks.append(
                self._run_visual_validation(screenshot_path, baseline_path, regions_of_interest)
            )
        
        # OCR validation
        if self.enable_ocr and expected_text:
            validation_tasks.append(
                self._run_ocr_validation(screenshot_path, expected_text, regions_of_interest)
            )
        
        # Layout validation
        if self.enable_layout and layout_baseline:
            validation_tasks.append(
                self._run_layout_validation(screenshot_path, layout_baseline)
            )
        
        # Run all validations concurrently
        if validation_tasks:
            validation_results = await asyncio.gather(*validation_tasks, return_exceptions=True)
            
            # Process results
            for result in validation_results:
                if isinstance(result, Exception):
                    print(f"Validation error: {result}")
                elif isinstance(result, tuple):
                    result_type, result_data = result
                    results[result_type] = result_data
        
        # Determine overall pass/fail
        passed = self._determine_overall_status(results)
        
        # Generate summary
        summary = self._generate_summary(results, passed)
        
        # Get recommendations
        recommendations = self._generate_recommendations(results, context)
        
        # Create result
        result = SmartValidationResult(
            timestamp=datetime.now(),
            test_name=test_name,
            passed=passed,
            visual_result=results.get('visual'),
            ocr_result=results.get('ocr'),
            layout_result=results.get('layout'),
            summary=summary,
            recommendations=recommendations,
            metadata=context
        )
        
        # Store in history
        self.validation_history.append(result)
        
        return result
    
    async def _run_visual_validation(
        self,
        screenshot_path: str,
        baseline_path: str,
        regions: Optional[List[Tuple[int, int, int, int]]] = None
    ) -> Tuple[str, VisualValidationResult]:
        """Run visual validation"""
        if regions:
            # Validate specific regions
            region_results = []
            for region in regions:
                result = await asyncio.to_thread(
                    self.visual_validator.compare_images,
                    baseline_path,
                    screenshot_path,
                    region=region
                )
                region_results.append(result)
            
            # Aggregate results
            avg_similarity = sum(r.similarity for r in region_results) / len(region_results)
            overall_match = all(r.match for r in region_results)
            
            # Create combined result
            result = VisualValidationResult(
                match=overall_match,
                similarity=avg_similarity,
                diff_percentage=100 - (avg_similarity * 100),
                diff_regions=sum([r.diff_regions for r in region_results], []),
                diff_image_path=region_results[0].diff_image_path if region_results else None
            )
        else:
            result = await asyncio.to_thread(
                self.visual_validator.compare_images,
                baseline_path,
                screenshot_path
            )
        
        return ('visual', result)
    
    async def _run_ocr_validation(
        self,
        screenshot_path: str,
        expected_text: Union[str, List[str]],
        regions: Optional[List[Tuple[int, int, int, int]]] = None
    ) -> Tuple[str, OCRResult]:
        """Run OCR validation"""
        result = await asyncio.to_thread(
            self.ocr_validator.validate_text,
            screenshot_path,
            expected_text,
            regions=regions
        )
        return ('ocr', result)
    
    async def _run_layout_validation(
        self,
        screenshot_path: str,
        baseline_path: str
    ) -> Tuple[str, LayoutShiftResult]:
        """Run layout validation"""
        result = await asyncio.to_thread(
            self.layout_analyzer.compare_layouts,
            baseline_path,
            screenshot_path
        )
        return ('layout', result)
    
    def _determine_overall_status(self, results: Dict[str, Any]) -> bool:
        """Determine overall pass/fail status"""
        if not results:
            return True
        
        # Check each validation type
        if 'visual' in results and results['visual']:
            if not results['visual'].match:
                return False
        
        if 'ocr' in results and results['ocr']:
            if not results['ocr'].expected_text_found:
                return False
        
        if 'layout' in results and results['layout']:
            if not results['layout'].is_stable:
                return False
        
        return True
    
    def _generate_summary(self, results: Dict[str, Any], passed: bool) -> str:
        """Generate a summary of the validation results"""
        if passed:
            summary_parts = ["All validations passed"]
        else:
            summary_parts = ["Validation failed"]
        
        # Add specific results
        if 'visual' in results and results['visual']:
            visual = results['visual']
            summary_parts.append(
                f"Visual: {visual.similarity:.1%} similarity"
            )
        
        if 'ocr' in results and results['ocr']:
            ocr = results['ocr']
            if ocr.expected_text_found:
                summary_parts.append("OCR: Expected text found")
            else:
                summary_parts.append("OCR: Expected text not found")
        
        if 'layout' in results and results['layout']:
            layout = results['layout']
            if layout.is_stable:
                summary_parts.append("Layout: Stable")
            else:
                summary_parts.append(
                    f"Layout: {len(layout.shifted_elements)} elements shifted"
                )
        
        return ". ".join(summary_parts)
    
    def _generate_recommendations(
        self,
        results: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """Generate recommendations based on validation results"""
        recommendations = []
        
        # Visual recommendations
        if 'visual' in results and results['visual']:
            visual = results['visual']
            if not visual.match:
                if visual.similarity > 0.9:
                    recommendations.append(
                        "Visual differences are minor. Consider updating baseline or increasing threshold."
                    )
                else:
                    recommendations.append(
                        "Significant visual differences detected. Review UI changes."
                    )
                
                if visual.diff_regions:
                    recommendations.append(
                        f"Focus on {len(visual.diff_regions)} regions with differences."
                    )
        
        # OCR recommendations
        if 'ocr' in results and results['ocr']:
            ocr = results['ocr']
            if not ocr.expected_text_found and ocr.extracted_text:
                recommendations.append(
                    "Text was extracted but doesn't match expected. Check for typos or dynamic content."
                )
            elif not ocr.extracted_text:
                recommendations.append(
                    "No text could be extracted. Check image quality or text visibility."
                )
        
        # Layout recommendations
        if 'layout' in results and results['layout']:
            layout = results['layout']
            if not layout.is_stable:
                if layout.total_shift < 50:
                    recommendations.append(
                        "Minor layout shifts detected. May be due to font rendering or animations."
                    )
                else:
                    recommendations.append(
                        "Significant layout shifts detected. Check responsive design or dynamic content."
                    )
        
        return recommendations
    
    def analyze_failure(
        self,
        error_message: str,
        stack_trace: Optional[str] = None,
        test_name: Optional[str] = None,
        validation_result: Optional[SmartValidationResult] = None
    ) -> Dict:
        """
        Analyze a test failure with smart categorization
        
        Args:
            error_message: The error message
            stack_trace: Optional stack trace
            test_name: Optional test name
            validation_result: Optional validation result for context
            
        Returns:
            FailureAnalysis with categorization and recommendations
        """
        if not self.enable_failure_analysis:
            raise ValueError("Failure analysis is not enabled")
        
        # Build context from validation result
        context = {}
        if validation_result:
            if validation_result.visual_result and not validation_result.visual_result.match:
                context['visual_mismatch'] = True
                context['similarity'] = validation_result.visual_result.similarity
            
            if validation_result.ocr_result and not validation_result.ocr_result.expected_text_found:
                context['text_mismatch'] = True
                context['ocr_confidence'] = validation_result.ocr_result.confidence
            
            if validation_result.layout_result and not validation_result.layout_result.is_stable:
                context['layout_shift'] = True
                context['total_shift'] = validation_result.layout_result.total_shift
        
        # Analyze failure
        analysis = self.failure_categorizer.analyze_failure(
            error_message,
            stack_trace,
            test_name,
            context
        )
        
        return analysis
    
    def generate_validation_report(
        self,
        format: str = 'detailed',
        include_history: bool = True,
        output_file: Optional[str] = None
    ) -> str:
        """
        Generate a comprehensive validation report
        
        Args:
            format: Report format ('summary' or 'detailed')
            include_history: Include historical validation data
            output_file: Optional file to save report to
            
        Returns:
            Report content as string
        """
        report_lines = ["# Smart Validation Report", ""]
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("")
        
        if include_history and self.validation_history:
            # Summary statistics
            total_validations = len(self.validation_history)
            passed_count = sum(1 for v in self.validation_history if v.passed)
            pass_rate = (passed_count / total_validations) * 100 if total_validations > 0 else 0
            
            report_lines.append("## Summary Statistics")
            report_lines.append(f"- Total Validations: {total_validations}")
            report_lines.append(f"- Passed: {passed_count}")
            report_lines.append(f"- Failed: {total_validations - passed_count}")
            report_lines.append(f"- Pass Rate: {pass_rate:.1f}%")
            report_lines.append("")
            
            # Recent validations
            report_lines.append("## Recent Validations")
            recent = self.validation_history[-10:]  # Last 10
            
            for validation in reversed(recent):
                report_lines.append(f"### {validation.test_name}")
                report_lines.append(f"- Time: {validation.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                report_lines.append(f"- Status: {'PASSED' if validation.passed else 'FAILED'}")
                report_lines.append(f"- Summary: {validation.summary}")
                
                if validation.recommendations:
                    report_lines.append("- Recommendations:")
                    for rec in validation.recommendations:
                        report_lines.append(f"  - {rec}")
                
                report_lines.append("")
        
        # Validation capabilities
        report_lines.append("## Enabled Capabilities")
        capabilities = []
        if self.enable_visual:
            capabilities.append("Visual Validation")
        if self.enable_ocr:
            capabilities.append("OCR Text Validation")
        if self.enable_layout:
            capabilities.append("Layout Shift Detection")
        if self.enable_failure_analysis:
            capabilities.append("Smart Failure Analysis")
        
        for cap in capabilities:
            report_lines.append(f"- {cap}")
        
        report_lines.append("")
        
        # Common issues (if failure analysis enabled)
        if self.enable_failure_analysis and hasattr(self.failure_categorizer, 'failure_history'):
            report_lines.append("## Common Issues")
            
            # Get top categories from history
            category_counts = {}
            for failure in self.failure_categorizer.failure_history.values():
                category = failure.category.value
                category_counts[category] = category_counts.get(category, 0) + failure.occurrence_count
            
            if category_counts:
                sorted_categories = sorted(
                    category_counts.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:5]
                
                for category, count in sorted_categories:
                    report_lines.append(f"- {category}: {count} occurrences")
        
        report_content = '\n'.join(report_lines)
        
        # Save to file if requested
        if output_file:
            Path(output_file).write_text(report_content)
        
        return report_content
    
    def export_validation_history(
        self,
        output_file: str,
        format: str = 'json'
    ) -> None:
        """
        Export validation history to file
        
        Args:
            output_file: Path to output file
            format: Export format ('json' or 'csv')
        """
        if format == 'json':
            data = [v.to_dict() for v in self.validation_history]
            with open(output_file, 'w') as f:
                json.dump(data, f, indent=2)
        elif format == 'csv':
            import csv
            
            with open(output_file, 'w', newline='') as f:
                writer = csv.writer(f)
                
                # Header
                writer.writerow([
                    'Timestamp', 'Test Name', 'Passed', 'Summary',
                    'Visual Match', 'OCR Match', 'Layout Stable'
                ])
                
                # Data
                for validation in self.validation_history:
                    writer.writerow([
                        validation.timestamp.isoformat(),
                        validation.test_name,
                        validation.passed,
                        validation.summary,
                        validation.visual_result.match if validation.visual_result else 'N/A',
                        validation.ocr_result.expected_text_found if validation.ocr_result else 'N/A',
                        validation.layout_result.is_stable if validation.layout_result else 'N/A'
                    ])
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def get_validation_metrics(self) -> Dict[str, Any]:
        """Get validation metrics and statistics"""
        if not self.validation_history:
            return {
                'total_validations': 0,
                'pass_rate': 0.0,
                'failure_categories': {},
                'average_visual_similarity': 0.0,
                'average_ocr_confidence': 0.0
            }
        
        total = len(self.validation_history)
        passed = sum(1 for v in self.validation_history if v.passed)
        
        # Visual metrics
        visual_similarities = [
            v.visual_result.similarity
            for v in self.validation_history
            if v.visual_result
        ]
        avg_visual_similarity = (
            sum(visual_similarities) / len(visual_similarities)
            if visual_similarities else 0.0
        )
        
        # OCR metrics
        ocr_confidences = [
            v.ocr_result.confidence
            for v in self.validation_history
            if v.ocr_result
        ]
        avg_ocr_confidence = (
            sum(ocr_confidences) / len(ocr_confidences)
            if ocr_confidences else 0.0
        )
        
        # Failure categories
        failure_categories = {}
        if self.enable_failure_analysis:
            for failure in self.failure_categorizer.failure_history.values():
                category = failure.category.value
                failure_categories[category] = failure_categories.get(category, 0) + failure.occurrence_count
        
        return {
            'total_validations': total,
            'pass_rate': (passed / total) * 100,
            'failure_categories': failure_categories,
            'average_visual_similarity': avg_visual_similarity,
            'average_ocr_confidence': avg_ocr_confidence,
            'visual_validations': len(visual_similarities),
            'ocr_validations': len(ocr_confidences)
        }