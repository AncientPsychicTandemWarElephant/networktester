"""
WINTESTLAB Cross-Browser Comparison System
Runs tests across multiple browsers and compares results for consistency
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
import time
from datetime import datetime
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import imagehash

@dataclass
class BrowserResult:
    """Result from a single browser test execution"""
    browser: str
    success: bool
    duration: float
    screenshots: List[str]
    console_logs: List[Dict]
    network_logs: List[Dict]
    performance_metrics: Dict
    error_message: Optional[str] = None
    warnings: List[str] = None

@dataclass
class ComparisonResult:
    """Cross-browser comparison results"""
    test_name: str
    browsers_tested: List[str]
    overall_consistency: float  # 0.0 to 1.0
    visual_consistency: float
    functional_consistency: float
    performance_consistency: float
    issues_found: List[Dict]
    recommendations: List[str]
    detailed_analysis: Dict

class VisualComparator:
    """
    Compares screenshots across browsers for visual consistency
    """
    
    def __init__(self, threshold: float = 0.95):
        self.threshold = threshold
        self.comparison_methods = [
            self._pixel_comparison,
            self._perceptual_hash_comparison,
            self._structural_similarity_comparison
        ]
    
    def compare_screenshots(self, screenshot_sets: Dict[str, List[str]]) -> Dict:
        """
        Compare screenshots from different browsers
        screenshot_sets: {browser_name: [screenshot_paths]}
        """
        results = {
            'overall_similarity': 0.0,
            'step_comparisons': [],
            'visual_issues': [],
            'browser_pairs': {}
        }
        
        browsers = list(screenshot_sets.keys())
        if len(browsers) < 2:
            results['overall_similarity'] = 1.0
            return results
        
        # Compare each step across browsers
        max_steps = max(len(screenshots) for screenshots in screenshot_sets.values())
        step_similarities = []
        
        for step_idx in range(max_steps):
            step_comparison = self._compare_step_screenshots(screenshot_sets, step_idx)
            results['step_comparisons'].append(step_comparison)
            step_similarities.append(step_comparison['average_similarity'])
            
            # Identify visual issues
            if step_comparison['average_similarity'] < self.threshold:
                results['visual_issues'].append({
                    'step': step_idx + 1,
                    'similarity': step_comparison['average_similarity'],
                    'worst_pair': step_comparison['worst_pair'],
                    'issue_type': self._categorize_visual_issue(step_comparison)
                })
        
        # Calculate overall similarity
        results['overall_similarity'] = np.mean(step_similarities) if step_similarities else 0.0
        
        # Detailed browser pair comparisons
        for i, browser1 in enumerate(browsers):
            for browser2 in browsers[i+1:]:
                pair_key = f"{browser1}_vs_{browser2}"
                results['browser_pairs'][pair_key] = self._compare_browser_pair(
                    screenshot_sets[browser1],
                    screenshot_sets[browser2]
                )
        
        return results
    
    def _compare_step_screenshots(self, screenshot_sets: Dict[str, List[str]], step_idx: int) -> Dict:
        """Compare screenshots for a specific step across all browsers"""
        step_screenshots = {}
        
        # Collect screenshots for this step from each browser
        for browser, screenshots in screenshot_sets.items():
            if step_idx < len(screenshots):
                step_screenshots[browser] = screenshots[step_idx]
        
        if len(step_screenshots) < 2:
            return {
                'step': step_idx + 1,
                'average_similarity': 1.0,
                'similarities': {},
                'worst_pair': None
            }
        
        # Compare all pairs
        similarities = {}
        worst_similarity = 1.0
        worst_pair = None
        
        browsers = list(step_screenshots.keys())
        for i, browser1 in enumerate(browsers):
            for browser2 in browsers[i+1:]:
                similarity = self._compare_images(
                    step_screenshots[browser1],
                    step_screenshots[browser2]
                )
                pair_key = f"{browser1}_vs_{browser2}"
                similarities[pair_key] = similarity
                
                if similarity < worst_similarity:
                    worst_similarity = similarity
                    worst_pair = (browser1, browser2)
        
        avg_similarity = np.mean(list(similarities.values())) if similarities else 1.0
        
        return {
            'step': step_idx + 1,
            'average_similarity': avg_similarity,
            'similarities': similarities,
            'worst_pair': worst_pair,
            'worst_similarity': worst_similarity
        }
    
    def _compare_images(self, image_path1: str, image_path2: str) -> float:
        """Compare two images using multiple methods"""
        try:
            img1 = Image.open(image_path1)
            img2 = Image.open(image_path2)
            
            # Resize to same dimensions if needed
            if img1.size != img2.size:
                target_size = (
                    min(img1.width, img2.width),
                    min(img1.height, img2.height)
                )
                img1 = img1.resize(target_size, Image.Resampling.LANCZOS)
                img2 = img2.resize(target_size, Image.Resampling.LANCZOS)
            
            # Apply multiple comparison methods
            similarities = []
            for method in self.comparison_methods:
                similarity = method(img1, img2)
                similarities.append(similarity)
            
            # Return weighted average
            return np.average(similarities, weights=[0.4, 0.3, 0.3])
            
        except Exception as e:
            logging.error(f"Image comparison failed: {e}")
            return 0.0
    
    def _pixel_comparison(self, img1: Image.Image, img2: Image.Image) -> float:
        """Direct pixel-by-pixel comparison"""
        try:
            # Convert to numpy arrays
            arr1 = np.array(img1)
            arr2 = np.array(img2)
            
            # Calculate pixel differences
            diff = np.abs(arr1.astype(float) - arr2.astype(float))
            
            # Normalize and calculate similarity
            max_diff = 255.0 * arr1.shape[2] if len(arr1.shape) > 2 else 255.0
            normalized_diff = np.mean(diff) / max_diff
            
            return 1.0 - normalized_diff
            
        except:
            return 0.0
    
    def _perceptual_hash_comparison(self, img1: Image.Image, img2: Image.Image) -> float:
        """Perceptual hash comparison (resistant to minor changes)"""
        try:
            # Calculate perceptual hashes
            hash1 = imagehash.average_hash(img1)
            hash2 = imagehash.average_hash(img2)
            
            # Calculate similarity
            distance = hash1 - hash2
            max_distance = 64  # Maximum possible distance for 8x8 hash
            
            return 1.0 - (distance / max_distance)
            
        except:
            return 0.0
    
    def _structural_similarity_comparison(self, img1: Image.Image, img2: Image.Image) -> float:
        """Structural similarity comparison"""
        try:
            # Convert to grayscale for structural comparison
            gray1 = img1.convert('L')
            gray2 = img2.convert('L')
            
            # Simple structural similarity using edges
            arr1 = np.array(gray1)
            arr2 = np.array(gray2)
            
            # Calculate gradients (simple edge detection)
            grad1_x = np.diff(arr1, axis=1)
            grad1_y = np.diff(arr1, axis=0)
            grad2_x = np.diff(arr2, axis=1)
            grad2_y = np.diff(arr2, axis=0)
            
            # Compare edge structures
            struct_sim_x = 1.0 - np.mean(np.abs(grad1_x[:, :min(grad1_x.shape[1], grad2_x.shape[1])] - 
                                                grad2_x[:, :min(grad1_x.shape[1], grad2_x.shape[1])])) / 255.0
            struct_sim_y = 1.0 - np.mean(np.abs(grad1_y[:min(grad1_y.shape[0], grad2_y.shape[0]), :] - 
                                                grad2_y[:min(grad1_y.shape[0], grad2_y.shape[0]), :])) / 255.0
            
            return (struct_sim_x + struct_sim_y) / 2.0
            
        except:
            return 0.0
    
    def _compare_browser_pair(self, screenshots1: List[str], screenshots2: List[str]) -> Dict:
        """Detailed comparison between two browsers"""
        similarities = []
        
        for i in range(min(len(screenshots1), len(screenshots2))):
            similarity = self._compare_images(screenshots1[i], screenshots2[i])
            similarities.append(similarity)
        
        return {
            'average_similarity': np.mean(similarities) if similarities else 0.0,
            'min_similarity': min(similarities) if similarities else 0.0,
            'max_similarity': max(similarities) if similarities else 0.0,
            'std_deviation': np.std(similarities) if similarities else 0.0
        }
    
    def _categorize_visual_issue(self, step_comparison: Dict) -> str:
        """Categorize the type of visual inconsistency"""
        similarity = step_comparison['average_similarity']
        
        if similarity >= 0.95:
            return 'minor_rendering_difference'
        elif similarity >= 0.85:
            return 'layout_inconsistency'
        elif similarity >= 0.70:
            return 'significant_visual_difference'
        else:
            return 'major_rendering_issue'


class PerformanceComparator:
    """
    Compares performance metrics across browsers
    """
    
    def __init__(self):
        self.key_metrics = [
            'page_load_time',
            'first_contentful_paint',
            'time_to_interactive',
            'total_blocking_time',
            'cumulative_layout_shift',
            'memory_usage',
            'cpu_usage'
        ]
    
    def compare_performance(self, browser_results: Dict[str, BrowserResult]) -> Dict:
        """Compare performance across browsers"""
        results = {
            'overall_consistency': 0.0,
            'metric_comparisons': {},
            'performance_issues': [],
            'fastest_browser': None,
            'slowest_browser': None
        }
        
        if len(browser_results) < 2:
            results['overall_consistency'] = 1.0
            return results
        
        # Extract metrics for each browser
        browser_metrics = {}
        for browser, result in browser_results.items():
            if result.performance_metrics:
                browser_metrics[browser] = result.performance_metrics
        
        if not browser_metrics:
            return results
        
        # Compare each metric
        consistency_scores = []
        for metric in self.key_metrics:
            metric_values = {}
            for browser, metrics in browser_metrics.items():
                if metric in metrics:
                    metric_values[browser] = metrics[metric]
            
            if len(metric_values) >= 2:
                comparison = self._compare_metric(metric, metric_values)
                results['metric_comparisons'][metric] = comparison
                consistency_scores.append(comparison['consistency'])
                
                # Identify performance issues
                if comparison['consistency'] < 0.8:
                    results['performance_issues'].append({
                        'metric': metric,
                        'consistency': comparison['consistency'],
                        'worst_browser': comparison['worst_performer'],
                        'best_browser': comparison['best_performer'],
                        'variance': comparison['variance']
                    })
        
        # Calculate overall consistency
        results['overall_consistency'] = np.mean(consistency_scores) if consistency_scores else 0.0
        
        # Identify fastest and slowest browsers
        results['fastest_browser'] = self._identify_fastest_browser(browser_metrics)
        results['slowest_browser'] = self._identify_slowest_browser(browser_metrics)
        
        return results
    
    def _compare_metric(self, metric_name: str, values: Dict[str, float]) -> Dict:
        """Compare a single metric across browsers"""
        browser_list = list(values.keys())
        value_list = list(values.values())
        
        if not value_list:
            return {'consistency': 1.0}
        
        mean_value = np.mean(value_list)
        std_value = np.std(value_list)
        
        # Calculate consistency (inverse of coefficient of variation)
        consistency = 1.0 - (std_value / mean_value) if mean_value > 0 else 0.0
        consistency = max(0.0, min(1.0, consistency))
        
        # Find best and worst performers
        best_idx = np.argmin(value_list) if self._is_lower_better(metric_name) else np.argmax(value_list)
        worst_idx = np.argmax(value_list) if self._is_lower_better(metric_name) else np.argmin(value_list)
        
        return {
            'consistency': consistency,
            'mean': mean_value,
            'std': std_value,
            'variance': std_value / mean_value if mean_value > 0 else 0,
            'best_performer': browser_list[best_idx],
            'best_value': value_list[best_idx],
            'worst_performer': browser_list[worst_idx],
            'worst_value': value_list[worst_idx],
            'all_values': values
        }
    
    def _is_lower_better(self, metric_name: str) -> bool:
        """Determine if lower values are better for a metric"""
        lower_better_metrics = [
            'page_load_time',
            'first_contentful_paint',
            'time_to_interactive',
            'total_blocking_time',
            'cumulative_layout_shift',
            'memory_usage',
            'cpu_usage'
        ]
        return metric_name in lower_better_metrics
    
    def _identify_fastest_browser(self, browser_metrics: Dict[str, Dict]) -> Optional[str]:
        """Identify the overall fastest browser"""
        scores = {}
        
        for browser, metrics in browser_metrics.items():
            score = 0
            count = 0
            
            for metric in ['page_load_time', 'first_contentful_paint', 'time_to_interactive']:
                if metric in metrics:
                    # Lower is better, so invert
                    score += 1.0 / (metrics[metric] + 1)
                    count += 1
            
            scores[browser] = score / count if count > 0 else 0
        
        return max(scores.items(), key=lambda x: x[1])[0] if scores else None
    
    def _identify_slowest_browser(self, browser_metrics: Dict[str, Dict]) -> Optional[str]:
        """Identify the overall slowest browser"""
        scores = {}
        
        for browser, metrics in browser_metrics.items():
            score = 0
            count = 0
            
            for metric in ['page_load_time', 'first_contentful_paint', 'time_to_interactive']:
                if metric in metrics:
                    score += metrics[metric]
                    count += 1
            
            scores[browser] = score / count if count > 0 else 0
        
        return max(scores.items(), key=lambda x: x[1])[0] if scores else None


class CrossBrowserTestRunner:
    """
    Main cross-browser testing orchestrator
    """
    
    def __init__(self, test_runner, visual_comparator=None, performance_comparator=None):
        self.test_runner = test_runner
        self.visual_comparator = visual_comparator or VisualComparator()
        self.performance_comparator = performance_comparator or PerformanceComparator()
        
        self.supported_browsers = ['chromium', 'firefox', 'webkit']
        self.default_browsers = ['chromium', 'firefox']  # Default to these if not specified
    
    async def run_cross_browser_test(self, test_name: str, browsers: List[str] = None, 
                                   parallel: bool = True, **options) -> ComparisonResult:
        """
        Run a test across multiple browsers and compare results
        """
        if not browsers:
            browsers = self.default_browsers
        
        # Filter to supported browsers
        browsers = [b for b in browsers if b in self.supported_browsers]
        
        if len(browsers) < 2:
            raise ValueError("At least 2 browsers required for cross-browser comparison")
        
        logging.info(f"Starting cross-browser test '{test_name}' on: {browsers}")
        
        # Run tests on each browser
        if parallel:
            browser_results = await self._run_parallel_tests(test_name, browsers, options)
        else:
            browser_results = await self._run_sequential_tests(test_name, browsers, options)
        
        # Analyze results
        comparison_result = await self._analyze_results(test_name, browser_results)
        
        return comparison_result
    
    async def _run_parallel_tests(self, test_name: str, browsers: List[str], 
                                options: Dict) -> Dict[str, BrowserResult]:
        """Run tests in parallel across browsers"""
        tasks = []
        
        for browser in browsers:
            task = self._run_single_browser_test(test_name, browser, options)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        browser_results = {}
        for browser, result in zip(browsers, results):
            if isinstance(result, Exception):
                browser_results[browser] = BrowserResult(
                    browser=browser,
                    success=False,
                    duration=0,
                    screenshots=[],
                    console_logs=[],
                    network_logs=[],
                    performance_metrics={},
                    error_message=str(result)
                )
            else:
                browser_results[browser] = result
        
        return browser_results
    
    async def _run_sequential_tests(self, test_name: str, browsers: List[str], 
                                  options: Dict) -> Dict[str, BrowserResult]:
        """Run tests sequentially across browsers"""
        browser_results = {}
        
        for browser in browsers:
            try:
                result = await self._run_single_browser_test(test_name, browser, options)
                browser_results[browser] = result
            except Exception as e:
                browser_results[browser] = BrowserResult(
                    browser=browser,
                    success=False,
                    duration=0,
                    screenshots=[],
                    console_logs=[],
                    network_logs=[],
                    performance_metrics={},
                    error_message=str(e)
                )
        
        return browser_results
    
    async def _run_single_browser_test(self, test_name: str, browser: str, 
                                     options: Dict) -> BrowserResult:
        """Run test on a single browser"""
        start_time = time.time()
        
        # Set browser-specific options
        test_options = options.copy()
        test_options['browser'] = browser
        
        try:
            # Run the test
            result = await self.test_runner.run_recorded_test(test_name, **test_options)
            
            # Extract relevant data
            test_results = result.get('results', {})
            
            browser_result = BrowserResult(
                browser=browser,
                success=result.get('success', False),
                duration=time.time() - start_time,
                screenshots=test_results.get('screenshots', []),
                console_logs=self._extract_console_logs(test_results),
                network_logs=self._extract_network_logs(test_results),
                performance_metrics=self._extract_performance_metrics(test_results),
                error_message=result.get('error'),
                warnings=self._extract_warnings(test_results)
            )
            
            return browser_result
            
        except Exception as e:
            logging.error(f"Browser test failed for {browser}: {e}")
            raise
    
    async def _analyze_results(self, test_name: str, browser_results: Dict[str, BrowserResult]) -> ComparisonResult:
        """Analyze and compare results across browsers"""
        # Functional consistency (all pass or all fail)
        success_results = [r.success for r in browser_results.values()]
        functional_consistency = 1.0 if len(set(success_results)) == 1 else 0.0
        
        # Visual consistency
        screenshot_sets = {
            browser: result.screenshots 
            for browser, result in browser_results.items() 
            if result.screenshots
        }
        visual_analysis = self.visual_comparator.compare_screenshots(screenshot_sets)
        
        # Performance consistency
        performance_analysis = self.performance_comparator.compare_performance(browser_results)
        
        # Overall consistency
        overall_consistency = np.mean([
            functional_consistency,
            visual_analysis.get('overall_similarity', 0),
            performance_analysis.get('overall_consistency', 0)
        ])
        
        # Identify issues
        issues = self._identify_issues(browser_results, visual_analysis, performance_analysis)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(issues, browser_results)
        
        return ComparisonResult(
            test_name=test_name,
            browsers_tested=list(browser_results.keys()),
            overall_consistency=overall_consistency,
            visual_consistency=visual_analysis.get('overall_similarity', 0),
            functional_consistency=functional_consistency,
            performance_consistency=performance_analysis.get('overall_consistency', 0),
            issues_found=issues,
            recommendations=recommendations,
            detailed_analysis={
                'browser_results': {k: self._serialize_browser_result(v) for k, v in browser_results.items()},
                'visual_analysis': visual_analysis,
                'performance_analysis': performance_analysis
            }
        )
    
    def _identify_issues(self, browser_results: Dict[str, BrowserResult], 
                        visual_analysis: Dict, performance_analysis: Dict) -> List[Dict]:
        """Identify cross-browser issues"""
        issues = []
        
        # Functional issues
        success_browsers = [b for b, r in browser_results.items() if r.success]
        failed_browsers = [b for b, r in browser_results.items() if not r.success]
        
        if success_browsers and failed_browsers:
            issues.append({
                'type': 'functional_inconsistency',
                'severity': 'high',
                'description': f"Test passed in {success_browsers} but failed in {failed_browsers}",
                'affected_browsers': failed_browsers
            })
        
        # Visual issues
        for visual_issue in visual_analysis.get('visual_issues', []):
            issues.append({
                'type': 'visual_inconsistency',
                'severity': 'medium' if visual_issue['similarity'] > 0.8 else 'high',
                'description': f"Visual differences detected at step {visual_issue['step']}",
                'similarity': visual_issue['similarity'],
                'affected_browsers': visual_issue.get('worst_pair', [])
            })
        
        # Performance issues
        for perf_issue in performance_analysis.get('performance_issues', []):
            issues.append({
                'type': 'performance_inconsistency',
                'severity': 'medium',
                'description': f"Performance variance in {perf_issue['metric']}",
                'metric': perf_issue['metric'],
                'worst_browser': perf_issue['worst_browser'],
                'best_browser': perf_issue['best_browser']
            })
        
        return issues
    
    def _generate_recommendations(self, issues: List[Dict], 
                                browser_results: Dict[str, BrowserResult]) -> List[str]:
        """Generate actionable recommendations based on issues"""
        recommendations = []
        
        # Check for browser-specific failures
        failed_browsers = [b for b, r in browser_results.items() if not r.success]
        if failed_browsers:
            recommendations.append(
                f"Investigate browser-specific issues in: {', '.join(failed_browsers)}. "
                "Check console logs and error messages for clues."
            )
        
        # Visual consistency recommendations
        visual_issues = [i for i in issues if i['type'] == 'visual_inconsistency']
        if visual_issues:
            high_severity_visual = [i for i in visual_issues if i['severity'] == 'high']
            if high_severity_visual:
                recommendations.append(
                    "Significant visual inconsistencies detected. Consider:\n"
                    "- Using CSS reset/normalize styles\n"
                    "- Testing with vendor-specific CSS prefixes\n"
                    "- Checking for browser-specific rendering quirks"
                )
        
        # Performance recommendations
        perf_issues = [i for i in issues if i['type'] == 'performance_inconsistency']
        if perf_issues:
            worst_performers = set(i['worst_browser'] for i in perf_issues if 'worst_browser' in i)
            if worst_performers:
                recommendations.append(
                    f"Performance issues detected in {', '.join(worst_performers)}. "
                    "Consider browser-specific optimizations or polyfills."
                )
        
        # General recommendations
        if not recommendations:
            recommendations.append("Good cross-browser consistency! Continue monitoring for regressions.")
        
        return recommendations
    
    def _extract_console_logs(self, test_results: Dict) -> List[Dict]:
        """Extract console logs from test results"""
        # This would be populated by the actual test runner
        return test_results.get('console_logs', [])
    
    def _extract_network_logs(self, test_results: Dict) -> List[Dict]:
        """Extract network logs from test results"""
        # This would be populated by the actual test runner
        return test_results.get('network_logs', [])
    
    def _extract_performance_metrics(self, test_results: Dict) -> Dict:
        """Extract performance metrics from test results"""
        # Mock performance metrics for demonstration
        return {
            'page_load_time': test_results.get('duration', 0) * 1000,  # Convert to ms
            'first_contentful_paint': 1500 + (hash(test_results.get('test_name', '')) % 500),
            'time_to_interactive': 2000 + (hash(test_results.get('test_name', '')) % 1000),
            'total_blocking_time': 200 + (hash(test_results.get('test_name', '')) % 300),
            'cumulative_layout_shift': 0.1 + (hash(test_results.get('test_name', '')) % 10) / 100
        }
    
    def _extract_warnings(self, test_results: Dict) -> List[str]:
        """Extract warnings from test results"""
        return test_results.get('warnings', [])
    
    def _serialize_browser_result(self, result: BrowserResult) -> Dict:
        """Serialize BrowserResult for JSON output"""
        return {
            'browser': result.browser,
            'success': result.success,
            'duration': result.duration,
            'screenshot_count': len(result.screenshots),
            'error_message': result.error_message,
            'warning_count': len(result.warnings) if result.warnings else 0,
            'performance_summary': {
                k: v for k, v in result.performance_metrics.items() 
                if k in ['page_load_time', 'first_contentful_paint']
            }
        }


# Example usage
if __name__ == "__main__":
    # Test visual comparison
    comparator = VisualComparator()
    
    # Mock screenshot sets
    screenshot_sets = {
        'chromium': ['chrome_step1.png', 'chrome_step2.png'],
        'firefox': ['firefox_step1.png', 'firefox_step2.png'],
        'webkit': ['webkit_step1.png', 'webkit_step2.png']
    }
    
    # This would work with actual screenshots
    # visual_results = comparator.compare_screenshots(screenshot_sets)
    # print("Visual comparison results:", json.dumps(visual_results, indent=2))
    
    # Test performance comparison
    perf_comparator = PerformanceComparator()
    
    # Mock browser results
    mock_results = {
        'chromium': BrowserResult(
            browser='chromium',
            success=True,
            duration=5.2,
            screenshots=[],
            console_logs=[],
            network_logs=[],
            performance_metrics={
                'page_load_time': 1200,
                'first_contentful_paint': 1500,
                'time_to_interactive': 2200
            }
        ),
        'firefox': BrowserResult(
            browser='firefox',
            success=True,
            duration=5.8,
            screenshots=[],
            console_logs=[],
            network_logs=[],
            performance_metrics={
                'page_load_time': 1400,
                'first_contentful_paint': 1600,
                'time_to_interactive': 2400
            }
        )
    }
    
    perf_results = perf_comparator.compare_performance(mock_results)
    print("Performance comparison:", json.dumps(perf_results, indent=2, default=str))