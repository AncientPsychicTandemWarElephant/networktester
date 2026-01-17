"""
WINTESTLAB Test Optimizer with AI
Analyzes test execution and provides AI-powered optimization suggestions
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
import time
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import numpy as np
from collections import defaultdict

@dataclass
class TestExecutionData:
    """Data from a single test execution"""
    test_name: str
    duration: float
    steps: int
    passed: bool
    browser: str
    timestamp: datetime
    failures: List[Dict] = field(default_factory=list)
    performance_score: float = 0.0
    warnings: List[str] = field(default_factory=list)

@dataclass
class OptimizationSuggestion:
    """AI-generated optimization suggestion"""
    type: str
    priority: str  # 'high', 'medium', 'low'
    description: str
    expected_improvement: str
    implementation_steps: List[str]
    affected_tests: List[str]
    confidence: float

@dataclass
class TestOptimizationReport:
    """Complete optimization analysis report"""
    total_tests_analyzed: int
    optimization_suggestions: List[OptimizationSuggestion]
    test_health_score: float
    redundancy_analysis: Dict
    performance_insights: Dict
    maintenance_recommendations: List[str]
    ai_insights: Dict

class TestPatternAnalyzer:
    """
    Analyzes test patterns to identify optimization opportunities
    """
    
    def __init__(self):
        self.patterns = {
            'redundant_steps': self._analyze_redundant_steps,
            'slow_selectors': self._analyze_slow_selectors,
            'flaky_tests': self._analyze_flaky_tests,
            'excessive_waits': self._analyze_excessive_waits,
            'inefficient_assertions': self._analyze_inefficient_assertions
        }
    
    def analyze_test_patterns(self, test_data: List[Dict], execution_history: List[TestExecutionData]) -> Dict:
        """Analyze test patterns across multiple tests"""
        analysis_results = {
            'patterns_found': [],
            'redundancy_score': 0.0,
            'efficiency_score': 0.0,
            'reliability_score': 0.0,
            'detailed_analysis': {}
        }
        
        # Run each pattern analyzer
        for pattern_name, analyzer in self.patterns.items():
            result = analyzer(test_data, execution_history)
            if result['issues_found']:
                analysis_results['patterns_found'].append({
                    'pattern': pattern_name,
                    'severity': result['severity'],
                    'occurrences': result['occurrences'],
                    'impact': result['impact']
                })
                analysis_results['detailed_analysis'][pattern_name] = result
        
        # Calculate scores
        analysis_results['redundancy_score'] = self._calculate_redundancy_score(test_data)
        analysis_results['efficiency_score'] = self._calculate_efficiency_score(test_data, execution_history)
        analysis_results['reliability_score'] = self._calculate_reliability_score(execution_history)
        
        return analysis_results
    
    def _analyze_redundant_steps(self, test_data: List[Dict], execution_history: List[TestExecutionData]) -> Dict:
        """Find redundant or duplicate test steps"""
        step_sequences = defaultdict(list)
        redundancies = []
        
        # Extract step sequences from each test
        for test in test_data:
            steps = test.get('test_steps', [])
            for i in range(len(steps) - 2):  # Look for sequences of 3+ steps
                sequence = self._create_step_signature(steps[i:i+3])
                step_sequences[sequence].append({
                    'test': test.get('metadata', {}).get('name', 'Unknown'),
                    'position': i
                })
        
        # Find redundant sequences
        for sequence, occurrences in step_sequences.items():
            if len(occurrences) > 1:
                redundancies.append({
                    'sequence': sequence,
                    'occurrences': occurrences,
                    'count': len(occurrences)
                })
        
        return {
            'issues_found': len(redundancies) > 0,
            'severity': 'medium' if len(redundancies) > 5 else 'low',
            'occurrences': len(redundancies),
            'impact': f"Found {len(redundancies)} redundant step sequences across tests",
            'details': redundancies[:5]  # Top 5 redundancies
        }
    
    def _analyze_slow_selectors(self, test_data: List[Dict], execution_history: List[TestExecutionData]) -> Dict:
        """Identify potentially slow selectors"""
        slow_selector_patterns = []
        
        for test in test_data:
            for step in test.get('test_steps', []):
                element = step.get('element', {})
                
                # Check for slow selector patterns
                if self._is_slow_selector(element):
                    slow_selector_patterns.append({
                        'test': test.get('metadata', {}).get('name', 'Unknown'),
                        'step': step.get('type'),
                        'selector': element,
                        'reason': self._get_slow_selector_reason(element)
                    })
        
        return {
            'issues_found': len(slow_selector_patterns) > 0,
            'severity': 'high' if len(slow_selector_patterns) > 10 else 'medium',
            'occurrences': len(slow_selector_patterns),
            'impact': f"{len(slow_selector_patterns)} potentially slow selectors found",
            'details': slow_selector_patterns[:10]
        }
    
    def _analyze_flaky_tests(self, test_data: List[Dict], execution_history: List[TestExecutionData]) -> Dict:
        """Identify flaky tests based on execution history"""
        test_reliability = defaultdict(lambda: {'passes': 0, 'failures': 0, 'total': 0})
        
        # Analyze execution history
        for execution in execution_history:
            test_reliability[execution.test_name]['total'] += 1
            if execution.passed:
                test_reliability[execution.test_name]['passes'] += 1
            else:
                test_reliability[execution.test_name]['failures'] += 1
        
        # Find flaky tests (inconsistent pass/fail)
        flaky_tests = []
        for test_name, stats in test_reliability.items():
            if stats['total'] >= 3:  # Need at least 3 runs
                pass_rate = stats['passes'] / stats['total']
                if 0.2 < pass_rate < 0.8:  # Fails 20-80% of the time
                    flaky_tests.append({
                        'test': test_name,
                        'pass_rate': pass_rate,
                        'total_runs': stats['total'],
                        'flakiness_score': 1 - abs(pass_rate - 0.5) * 2  # Higher score = more flaky
                    })
        
        return {
            'issues_found': len(flaky_tests) > 0,
            'severity': 'high' if len(flaky_tests) > 0 else 'none',
            'occurrences': len(flaky_tests),
            'impact': f"{len(flaky_tests)} flaky tests detected",
            'details': sorted(flaky_tests, key=lambda x: x['flakiness_score'], reverse=True)[:5]
        }
    
    def _analyze_excessive_waits(self, test_data: List[Dict], execution_history: List[TestExecutionData]) -> Dict:
        """Find tests with excessive or unnecessary waits"""
        excessive_waits = []
        
        for test in test_data:
            total_wait_time = 0
            wait_steps = []
            
            for step in test.get('test_steps', []):
                if step.get('type') == 'wait' or 'wait' in step.get('type', ''):
                    wait_duration = step.get('duration', 0)
                    total_wait_time += wait_duration
                    wait_steps.append({
                        'duration': wait_duration,
                        'step_number': step.get('step_number', 0)
                    })
            
            if total_wait_time > 5000:  # More than 5 seconds total wait
                excessive_waits.append({
                    'test': test.get('metadata', {}).get('name', 'Unknown'),
                    'total_wait_time': total_wait_time,
                    'wait_count': len(wait_steps),
                    'wait_steps': wait_steps
                })
        
        return {
            'issues_found': len(excessive_waits) > 0,
            'severity': 'medium',
            'occurrences': len(excessive_waits),
            'impact': f"{sum(t['total_wait_time'] for t in excessive_waits) / 1000:.1f}s total wait time across tests",
            'details': sorted(excessive_waits, key=lambda x: x['total_wait_time'], reverse=True)[:5]
        }
    
    def _analyze_inefficient_assertions(self, test_data: List[Dict], execution_history: List[TestExecutionData]) -> Dict:
        """Find inefficient or redundant assertions"""
        assertion_issues = []
        
        for test in test_data:
            assertions = [s for s in test.get('test_steps', []) if s.get('type') == 'assertion']
            
            # Check for multiple assertions on same element
            element_assertions = defaultdict(list)
            for assertion in assertions:
                element_key = json.dumps(assertion.get('element', {}), sort_keys=True)
                element_assertions[element_key].append(assertion)
            
            for element_key, assertions_list in element_assertions.items():
                if len(assertions_list) > 2:
                    assertion_issues.append({
                        'test': test.get('metadata', {}).get('name', 'Unknown'),
                        'issue': 'multiple_assertions_same_element',
                        'count': len(assertions_list),
                        'element': json.loads(element_key)
                    })
        
        return {
            'issues_found': len(assertion_issues) > 0,
            'severity': 'low',
            'occurrences': len(assertion_issues),
            'impact': "Redundant assertions may slow down tests",
            'details': assertion_issues[:5]
        }
    
    def _create_step_signature(self, steps: List[Dict]) -> str:
        """Create a signature for a sequence of steps"""
        signature_parts = []
        for step in steps:
            sig = f"{step.get('type', 'unknown')}"
            if step.get('element'):
                # Use selector type as part of signature
                element = step['element']
                if element.get('primary'):
                    sig += f"_id"
                elif element.get('fallback1'):
                    sig += f"_testid"
                elif element.get('fallback2'):
                    sig += f"_text"
            signature_parts.append(sig)
        return "|".join(signature_parts)
    
    def _is_slow_selector(self, element: Dict) -> bool:
        """Check if selector is potentially slow"""
        if not element:
            return False
        
        # XPath selectors are often slow
        if element.get('xpath') and not element.get('primary'):
            return True
        
        # Complex class selectors
        for key in ['primary', 'fallback1', 'fallback2', 'fallback3']:
            selector = element.get(key, '')
            if selector.count('.') > 3:  # Many class names
                return True
            if ':nth-child' in selector or ':nth-of-type' in selector:
                return True
        
        return False
    
    def _get_slow_selector_reason(self, element: Dict) -> str:
        """Get reason why selector is slow"""
        reasons = []
        
        if element.get('xpath') and not element.get('primary'):
            reasons.append("XPath as primary selector")
        
        for key, selector in element.items():
            if isinstance(selector, str):
                if selector.count('.') > 3:
                    reasons.append(f"Complex class selector in {key}")
                if ':nth-child' in selector:
                    reasons.append(f"nth-child selector in {key}")
        
        return "; ".join(reasons) if reasons else "Complex selector pattern"
    
    def _calculate_redundancy_score(self, test_data: List[Dict]) -> float:
        """Calculate overall redundancy score (0-1, lower is better)"""
        total_steps = sum(len(test.get('test_steps', [])) for test in test_data)
        unique_steps = set()
        
        for test in test_data:
            for step in test.get('test_steps', []):
                step_sig = self._create_step_signature([step])
                unique_steps.add(step_sig)
        
        if total_steps == 0:
            return 0.0
        
        redundancy = 1 - (len(unique_steps) / total_steps)
        return min(1.0, max(0.0, redundancy))
    
    def _calculate_efficiency_score(self, test_data: List[Dict], execution_history: List[TestExecutionData]) -> float:
        """Calculate test efficiency score (0-1, higher is better)"""
        if not execution_history:
            return 0.5
        
        # Average duration per step
        total_duration = sum(e.duration for e in execution_history)
        total_steps = sum(e.steps for e in execution_history)
        
        if total_steps == 0:
            return 0.0
        
        avg_step_duration = total_duration / total_steps
        
        # Ideal step duration is ~100ms
        efficiency = 1.0 / (1 + (avg_step_duration - 0.1) ** 2)
        
        return min(1.0, max(0.0, efficiency))
    
    def _calculate_reliability_score(self, execution_history: List[TestExecutionData]) -> float:
        """Calculate test reliability score (0-1, higher is better)"""
        if not execution_history:
            return 1.0
        
        pass_rate = sum(1 for e in execution_history if e.passed) / len(execution_history)
        
        # Penalize inconsistency
        test_results = defaultdict(list)
        for execution in execution_history:
            test_results[execution.test_name].append(execution.passed)
        
        inconsistency_penalty = 0
        for test_name, results in test_results.items():
            if len(results) > 1 and len(set(results)) > 1:
                inconsistency_penalty += 0.1
        
        reliability = pass_rate - min(inconsistency_penalty, 0.3)
        
        return min(1.0, max(0.0, reliability))


class AITestOptimizer:
    """
    AI-powered test optimization suggestions
    """
    
    def __init__(self, pattern_analyzer: TestPatternAnalyzer = None):
        self.pattern_analyzer = pattern_analyzer or TestPatternAnalyzer()
        self.optimization_strategies = {
            'redundant_steps': self._optimize_redundant_steps,
            'slow_selectors': self._optimize_slow_selectors,
            'flaky_tests': self._optimize_flaky_tests,
            'excessive_waits': self._optimize_excessive_waits,
            'performance': self._optimize_performance
        }
    
    async def analyze_and_optimize(self, test_data: List[Dict], 
                                  execution_history: List[TestExecutionData],
                                  performance_data: Dict = None) -> TestOptimizationReport:
        """
        Perform comprehensive test analysis and generate optimization suggestions
        """
        # Pattern analysis
        pattern_analysis = self.pattern_analyzer.analyze_test_patterns(test_data, execution_history)
        
        # Generate optimization suggestions
        suggestions = []
        
        for pattern in pattern_analysis['patterns_found']:
            strategy = self.optimization_strategies.get(pattern['pattern'])
            if strategy:
                suggestion = strategy(
                    pattern_analysis['detailed_analysis'][pattern['pattern']],
                    test_data,
                    execution_history
                )
                if suggestion:
                    suggestions.append(suggestion)
        
        # Additional AI insights
        ai_insights = await self._generate_ai_insights(
            pattern_analysis, 
            test_data, 
            execution_history,
            performance_data
        )
        
        # Generate maintenance recommendations
        maintenance_recommendations = self._generate_maintenance_recommendations(
            pattern_analysis,
            execution_history
        )
        
        # Calculate overall health score
        health_score = self._calculate_test_health_score(pattern_analysis)
        
        return TestOptimizationReport(
            total_tests_analyzed=len(test_data),
            optimization_suggestions=sorted(suggestions, key=lambda x: self._priority_value(x.priority), reverse=True),
            test_health_score=health_score,
            redundancy_analysis={
                'redundancy_score': pattern_analysis['redundancy_score'],
                'unique_step_ratio': 1 - pattern_analysis['redundancy_score'],
                'optimization_potential': f"{pattern_analysis['redundancy_score'] * 100:.1f}%"
            },
            performance_insights={
                'efficiency_score': pattern_analysis['efficiency_score'],
                'reliability_score': pattern_analysis['reliability_score'],
                'average_test_duration': self._calculate_avg_duration(execution_history),
                'failure_rate': self._calculate_failure_rate(execution_history)
            },
            maintenance_recommendations=maintenance_recommendations,
            ai_insights=ai_insights
        )
    
    def _optimize_redundant_steps(self, analysis: Dict, test_data: List[Dict], 
                                 execution_history: List[TestExecutionData]) -> OptimizationSuggestion:
        """Generate optimization for redundant steps"""
        if not analysis['details']:
            return None
        
        # Find most common redundant sequence
        most_common = max(analysis['details'], key=lambda x: x['count'])
        affected_tests = [occ['test'] for occ in most_common['occurrences']]
        
        return OptimizationSuggestion(
            type='refactor_redundant_steps',
            priority='medium',
            description=f"Extract common step sequence that appears in {most_common['count']} places",
            expected_improvement=f"Reduce test maintenance by {most_common['count']-1}x for this sequence",
            implementation_steps=[
                "Create a reusable function for the common step sequence",
                f"Replace {most_common['count']} occurrences with function calls",
                "Add parameters for any test-specific variations",
                "Update affected tests to use the new function"
            ],
            affected_tests=list(set(affected_tests)),
            confidence=0.85
        )
    
    def _optimize_slow_selectors(self, analysis: Dict, test_data: List[Dict], 
                               execution_history: List[TestExecutionData]) -> OptimizationSuggestion:
        """Generate optimization for slow selectors"""
        if not analysis['details']:
            return None
        
        xpath_count = sum(1 for d in analysis['details'] if 'XPath' in d['reason'])
        
        return OptimizationSuggestion(
            type='optimize_selectors',
            priority='high',
            description=f"Replace {analysis['occurrences']} slow selectors with faster alternatives",
            expected_improvement=f"Potential {analysis['occurrences'] * 50}ms reduction in test execution time",
            implementation_steps=[
                "Add data-testid attributes to frequently tested elements",
                f"Replace {xpath_count} XPath selectors with ID or data-testid selectors",
                "Simplify complex class selectors",
                "Use the self-healing selector system for automatic optimization"
            ],
            affected_tests=list(set(d['test'] for d in analysis['details'][:10])),
            confidence=0.9
        )
    
    def _optimize_flaky_tests(self, analysis: Dict, test_data: List[Dict], 
                            execution_history: List[TestExecutionData]) -> OptimizationSuggestion:
        """Generate optimization for flaky tests"""
        if not analysis['details']:
            return None
        
        worst_flaky = analysis['details'][0] if analysis['details'] else None
        
        return OptimizationSuggestion(
            type='stabilize_flaky_tests',
            priority='high',
            description=f"Stabilize {analysis['occurrences']} flaky tests to improve reliability",
            expected_improvement=f"Increase overall test suite reliability from {self._calculate_reliability(execution_history):.1%} to ~95%",
            implementation_steps=[
                "Add explicit waits for dynamic content instead of fixed delays",
                "Implement retry logic for network-dependent operations",
                "Use more specific assertions that wait for expected state",
                "Add screenshot capture on failure for debugging",
                "Consider using mock data for external dependencies"
            ],
            affected_tests=[d['test'] for d in analysis['details']],
            confidence=0.8
        )
    
    def _optimize_excessive_waits(self, analysis: Dict, test_data: List[Dict], 
                                 execution_history: List[TestExecutionData]) -> OptimizationSuggestion:
        """Generate optimization for excessive waits"""
        if not analysis['details']:
            return None
        
        total_wait_time = sum(d['total_wait_time'] for d in analysis['details'])
        
        return OptimizationSuggestion(
            type='reduce_wait_times',
            priority='medium',
            description=f"Replace fixed waits with smart waiting strategies",
            expected_improvement=f"Save ~{total_wait_time / 1000:.1f}s across test suite",
            implementation_steps=[
                "Replace sleep/wait with waitForSelector or waitForFunction",
                "Use network idle state instead of fixed delays",
                "Implement custom wait conditions for specific scenarios",
                "Set appropriate timeouts based on actual load times"
            ],
            affected_tests=[d['test'] for d in analysis['details']],
            confidence=0.95
        )
    
    def _optimize_performance(self, analysis: Dict, test_data: List[Dict], 
                            execution_history: List[TestExecutionData]) -> OptimizationSuggestion:
        """Generate general performance optimization"""
        avg_duration = self._calculate_avg_duration(execution_history)
        
        if avg_duration < 5.0:  # Already fast
            return None
        
        return OptimizationSuggestion(
            type='improve_test_performance',
            priority='low',
            description="Implement parallel test execution and resource optimization",
            expected_improvement=f"Reduce average test time from {avg_duration:.1f}s to ~{avg_duration*0.6:.1f}s",
            implementation_steps=[
                "Enable parallel test execution for independent tests",
                "Reuse browser contexts where possible",
                "Implement test data factories for faster setup",
                "Use browser page pooling to reduce initialization time",
                "Profile and optimize slowest test segments"
            ],
            affected_tests=['all'],
            confidence=0.7
        )
    
    async def _generate_ai_insights(self, pattern_analysis: Dict, test_data: List[Dict],
                                  execution_history: List[TestExecutionData],
                                  performance_data: Dict) -> Dict:
        """Generate AI-powered insights"""
        insights = {
            'test_coverage_analysis': self._analyze_test_coverage(test_data),
            'failure_patterns': self._analyze_failure_patterns(execution_history),
            'optimization_priority': self._determine_optimization_priority(pattern_analysis),
            'predicted_improvements': self._predict_improvements(pattern_analysis),
            'risk_assessment': self._assess_optimization_risks(pattern_analysis, test_data)
        }
        
        # Add performance insights if available
        if performance_data:
            insights['performance_bottlenecks'] = self._identify_performance_bottlenecks(performance_data)
        
        return insights
    
    def _analyze_test_coverage(self, test_data: List[Dict]) -> Dict:
        """Analyze test coverage patterns"""
        interaction_types = defaultdict(int)
        element_coverage = set()
        
        for test in test_data:
            for step in test.get('test_steps', []):
                interaction_types[step.get('type', 'unknown')] += 1
                if step.get('element'):
                    element_key = json.dumps(step['element'].get('primary', ''))
                    element_coverage.add(element_key)
        
        return {
            'interaction_distribution': dict(interaction_types),
            'unique_elements_tested': len(element_coverage),
            'most_common_interaction': max(interaction_types.items(), key=lambda x: x[1])[0] if interaction_types else 'none',
            'coverage_score': min(len(element_coverage) / 100, 1.0)  # Normalize to 0-1
        }
    
    def _analyze_failure_patterns(self, execution_history: List[TestExecutionData]) -> Dict:
        """Analyze patterns in test failures"""
        failure_times = defaultdict(int)
        failure_browsers = defaultdict(int)
        
        for execution in execution_history:
            if not execution.passed:
                hour = execution.timestamp.hour
                failure_times[hour] += 1
                failure_browsers[execution.browser] += 1
        
        return {
            'failure_by_hour': dict(failure_times),
            'failure_by_browser': dict(failure_browsers),
            'most_problematic_time': max(failure_times.items(), key=lambda x: x[1])[0] if failure_times else None,
            'most_problematic_browser': max(failure_browsers.items(), key=lambda x: x[1])[0] if failure_browsers else None
        }
    
    def _determine_optimization_priority(self, pattern_analysis: Dict) -> List[str]:
        """Determine priority order for optimizations"""
        priorities = []
        
        # Prioritize based on impact and ease of implementation
        if pattern_analysis['reliability_score'] < 0.9:
            priorities.append('stabilize_flaky_tests')
        
        if pattern_analysis['efficiency_score'] < 0.7:
            priorities.append('optimize_performance')
        
        if pattern_analysis['redundancy_score'] > 0.3:
            priorities.append('reduce_redundancy')
        
        return priorities[:3]  # Top 3 priorities
    
    def _predict_improvements(self, pattern_analysis: Dict) -> Dict:
        """Predict potential improvements from optimizations"""
        current_efficiency = pattern_analysis['efficiency_score']
        current_reliability = pattern_analysis['reliability_score']
        current_redundancy = pattern_analysis['redundancy_score']
        
        # Predict improvements (simplified model)
        predicted_efficiency = min(current_efficiency * 1.3, 0.95)
        predicted_reliability = min(current_reliability + 0.1, 0.98)
        predicted_redundancy = max(current_redundancy * 0.7, 0.05)
        
        time_savings = (1 - predicted_efficiency / max(current_efficiency, 0.1)) * 100
        
        return {
            'efficiency_improvement': f"{(predicted_efficiency - current_efficiency) * 100:.1f}%",
            'reliability_improvement': f"{(predicted_reliability - current_reliability) * 100:.1f}%",
            'redundancy_reduction': f"{(current_redundancy - predicted_redundancy) * 100:.1f}%",
            'estimated_time_savings': f"{time_savings:.1f}%",
            'roi_estimate': 'high' if time_savings > 20 else 'medium' if time_savings > 10 else 'low'
        }
    
    def _assess_optimization_risks(self, pattern_analysis: Dict, test_data: List[Dict]) -> Dict:
        """Assess risks of implementing optimizations"""
        risks = []
        risk_level = 'low'
        
        # Check for complex test interdependencies
        if len(test_data) > 50:
            risks.append("Large test suite may have hidden dependencies")
            risk_level = 'medium'
        
        # Check for external dependencies
        external_deps = sum(1 for test in test_data 
                          for step in test.get('test_steps', [])
                          if 'api' in step.get('type', '').lower() or 'fetch' in step.get('type', '').lower())
        
        if external_deps > 10:
            risks.append("Tests depend on external services")
            risk_level = 'medium'
        
        # Check for custom validation logic
        complex_assertions = sum(1 for test in test_data
                               for step in test.get('test_steps', [])
                               if step.get('type') == 'assertion' and step.get('check') == 'custom')
        
        if complex_assertions > 20:
            risks.append("Many custom assertions may need careful refactoring")
            risk_level = 'high' if risk_level == 'medium' else 'medium'
        
        return {
            'risk_level': risk_level,
            'identified_risks': risks,
            'mitigation_strategies': [
                "Create comprehensive test backup before optimization",
                "Implement changes incrementally with validation",
                "Set up monitoring for test reliability metrics",
                "Document all changes and dependencies"
            ] if risks else []
        }
    
    def _identify_performance_bottlenecks(self, performance_data: Dict) -> List[Dict]:
        """Identify specific performance bottlenecks"""
        bottlenecks = []
        
        if 'bottlenecks' in performance_data:
            for bottleneck in performance_data['bottlenecks']:
                bottlenecks.append({
                    'type': bottleneck['type'],
                    'impact': bottleneck.get('impact', 'unknown'),
                    'recommendation': self._get_bottleneck_recommendation(bottleneck['type'])
                })
        
        return bottlenecks
    
    def _get_bottleneck_recommendation(self, bottleneck_type: str) -> str:
        """Get specific recommendation for bottleneck type"""
        recommendations = {
            'rendering_performance': "Optimize animations and reduce DOM manipulations",
            'memory_leak': "Review event listener cleanup and object references",
            'cpu_intensive': "Move heavy computations to background or optimize algorithms",
            'slow_interactions': "Add loading states and optimize response times"
        }
        return recommendations.get(bottleneck_type, "Review and optimize affected code")
    
    def _generate_maintenance_recommendations(self, pattern_analysis: Dict, 
                                           execution_history: List[TestExecutionData]) -> List[str]:
        """Generate test maintenance recommendations"""
        recommendations = []
        
        # Based on redundancy
        if pattern_analysis['redundancy_score'] > 0.3:
            recommendations.append(
                "⚡ Create shared test utilities to reduce code duplication"
            )
        
        # Based on reliability
        if pattern_analysis['reliability_score'] < 0.9:
            recommendations.append(
                "🔧 Implement test retry logic for transient failures"
            )
        
        # Based on efficiency
        if pattern_analysis['efficiency_score'] < 0.7:
            recommendations.append(
                "🚀 Enable parallel test execution to reduce total runtime"
            )
        
        # General best practices
        recommendations.extend([
            "📊 Set up test metrics dashboard to track improvements",
            "📝 Document test patterns and best practices for the team",
            "🔄 Schedule regular test suite health reviews"
        ])
        
        return recommendations
    
    def _calculate_test_health_score(self, pattern_analysis: Dict) -> float:
        """Calculate overall test suite health score (0-100)"""
        weights = {
            'efficiency': 0.3,
            'reliability': 0.4,
            'maintainability': 0.3
        }
        
        efficiency_score = pattern_analysis['efficiency_score']
        reliability_score = pattern_analysis['reliability_score']
        maintainability_score = 1 - pattern_analysis['redundancy_score']
        
        health_score = (
            efficiency_score * weights['efficiency'] +
            reliability_score * weights['reliability'] +
            maintainability_score * weights['maintainability']
        ) * 100
        
        return min(100, max(0, health_score))
    
    def _priority_value(self, priority: str) -> int:
        """Convert priority to numeric value for sorting"""
        return {'high': 3, 'medium': 2, 'low': 1}.get(priority, 0)
    
    def _calculate_avg_duration(self, execution_history: List[TestExecutionData]) -> float:
        """Calculate average test duration"""
        if not execution_history:
            return 0.0
        return sum(e.duration for e in execution_history) / len(execution_history)
    
    def _calculate_failure_rate(self, execution_history: List[TestExecutionData]) -> float:
        """Calculate test failure rate"""
        if not execution_history:
            return 0.0
        failures = sum(1 for e in execution_history if not e.passed)
        return failures / len(execution_history)
    
    def _calculate_reliability(self, execution_history: List[TestExecutionData]) -> float:
        """Calculate overall reliability"""
        return 1.0 - self._calculate_failure_rate(execution_history)


# Report generator
class OptimizationReportGenerator:
    """Generate human-readable optimization reports"""
    
    @staticmethod
    def generate_markdown_report(report: TestOptimizationReport) -> str:
        """Generate Markdown optimization report"""
        md = f"""# Test Optimization Report

## Executive Summary

**Test Health Score**: {report.test_health_score:.1f}/100

**Tests Analyzed**: {report.total_tests_analyzed}

## Key Metrics

- **Redundancy Score**: {report.redundancy_analysis['redundancy_score']:.2%} (Lower is better)
- **Efficiency Score**: {report.performance_insights['efficiency_score']:.2%}
- **Reliability Score**: {report.performance_insights['reliability_score']:.2%}
- **Average Test Duration**: {report.performance_insights['average_test_duration']:.2f}s
- **Failure Rate**: {report.performance_insights['failure_rate']:.2%}

## Optimization Suggestions

"""
        
        for i, suggestion in enumerate(report.optimization_suggestions, 1):
            md += f"""### {i}. {suggestion.description}

**Priority**: {suggestion.priority.upper()}  
**Expected Improvement**: {suggestion.expected_improvement}  
**Confidence**: {suggestion.confidence:.0%}

**Implementation Steps**:
"""
            for step in suggestion.implementation_steps:
                md += f"- {step}\n"
            
            md += f"\n**Affected Tests**: {', '.join(suggestion.affected_tests[:5])}"
            if len(suggestion.affected_tests) > 5:
                md += f" and {len(suggestion.affected_tests) - 5} more"
            md += "\n\n"
        
        md += """## AI Insights

### Optimization Priority
"""
        for priority in report.ai_insights.get('optimization_priority', []):
            md += f"1. {priority.replace('_', ' ').title()}\n"
        
        md += f"""
### Predicted Improvements
- Efficiency: {report.ai_insights['predicted_improvements']['efficiency_improvement']}
- Reliability: {report.ai_insights['predicted_improvements']['reliability_improvement']}
- Time Savings: {report.ai_insights['predicted_improvements']['estimated_time_savings']}

## Maintenance Recommendations

"""
        for rec in report.maintenance_recommendations:
            md += f"- {rec}\n"
        
        return md


# Example usage
if __name__ == "__main__":
    # Create sample data
    sample_test_data = [
        {
            'metadata': {'name': 'test_login_flow'},
            'test_steps': [
                {'type': 'click', 'element': {'primary': '#login-btn'}},
                {'type': 'fill_input', 'element': {'primary': '#username'}},
                {'type': 'fill_input', 'element': {'primary': '#password'}},
                {'type': 'click', 'element': {'primary': '#submit'}},
                {'type': 'wait', 'duration': 3000},
                {'type': 'assertion', 'element': {'primary': '.dashboard'}}
            ]
        }
    ]
    
    sample_history = [
        TestExecutionData(
            test_name='test_login_flow',
            duration=5.2,
            steps=6,
            passed=True,
            browser='chromium',
            timestamp=datetime.now()
        )
    ]
    
    # Run analysis
    import asyncio
    
    async def run_demo():
        optimizer = AITestOptimizer()
        report = await optimizer.analyze_and_optimize(
            sample_test_data,
            sample_history
        )
        
        # Generate report
        markdown_report = OptimizationReportGenerator.generate_markdown_report(report)
        print(markdown_report)
    
    asyncio.run(run_demo())