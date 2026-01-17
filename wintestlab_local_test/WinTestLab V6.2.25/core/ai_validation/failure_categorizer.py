"""
Smart Failure Categorization System
Analyzes test failures intelligently and provides actionable insights
"""

import re
import json
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
from collections import defaultdict, Counter
import difflib
from pathlib import Path

from .failure_patterns import (
    COMMON_PATTERNS,
    FailurePattern,
    FailureCategory,
    get_pattern_by_category
)


@dataclass
class FailureAnalysis:
    """Represents a comprehensive failure analysis"""
    category: FailureCategory
    confidence: float
    root_cause: str
    description: str
    suggested_fixes: List[str]
    related_patterns: List[str]
    error_signature: str
    timestamp: datetime
    metadata: Dict[str, Any]


@dataclass
class HistoricalFailure:
    """Represents a historical failure record"""
    error_signature: str
    category: FailureCategory
    occurrence_count: int
    last_seen: datetime
    fixes_applied: List[str]
    resolution_time: Optional[float]
    success_rate: float


class FailureCategorizer:
    """
    Smart failure categorization system that learns from patterns
    and provides actionable insights
    """
    
    def __init__(self, history_file: Optional[str] = None):
        self.history_file = history_file or "failure_history.json"
        self.failure_history: Dict[str, HistoricalFailure] = {}
        self.pattern_cache: Dict[str, FailurePattern] = {}
        self.learning_threshold = 0.8
        self._load_history()
    
    def analyze_failure(
        self,
        error_message: str,
        stack_trace: Optional[str] = None,
        test_name: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> FailureAnalysis:
        """
        Analyze a test failure and provide comprehensive insights
        
        Args:
            error_message: The error message
            stack_trace: Optional stack trace
            test_name: Optional test name
            context: Optional additional context
            
        Returns:
            FailureAnalysis with categorization and recommendations
        """
        # Generate error signature
        error_signature = self._generate_signature(error_message, stack_trace)
        
        # Check historical data first
        if error_signature in self.failure_history:
            historical = self.failure_history[error_signature]
            if historical.success_rate > self.learning_threshold:
                return self._create_analysis_from_history(
                    historical, error_message, stack_trace
                )
        
        # Analyze using patterns
        category, confidence, pattern = self._match_pattern(
            error_message, stack_trace
        )
        
        # Extract root cause
        root_cause = self._extract_root_cause(
            error_message, stack_trace, pattern
        )
        
        # Generate suggestions
        suggestions = self._generate_suggestions(
            category, root_cause, pattern, context
        )
        
        # Find related patterns
        related = self._find_related_patterns(category, error_message)
        
        # Create analysis
        analysis = FailureAnalysis(
            category=category,
            confidence=confidence,
            root_cause=root_cause,
            description=self._generate_description(category, root_cause),
            suggested_fixes=suggestions,
            related_patterns=related,
            error_signature=error_signature,
            timestamp=datetime.now(),
            metadata={
                "test_name": test_name,
                "error_length": len(error_message),
                "has_stack_trace": stack_trace is not None,
                **(context or {})
            }
        )
        
        # Update history
        self._update_history(analysis)
        
        return analysis
    
    def _generate_signature(
        self,
        error_message: str,
        stack_trace: Optional[str] = None
    ) -> str:
        """Generate a unique signature for an error"""
        # Normalize the error message
        normalized = re.sub(r'\b\d+\b', 'N', error_message.lower())
        normalized = re.sub(r'0x[0-9a-fA-F]+', 'HEX', normalized)
        normalized = re.sub(r'[\'"].*?[\'"]', 'STRING', normalized)
        
        # Include key parts of stack trace if available
        if stack_trace:
            key_lines = self._extract_key_stacktrace_lines(stack_trace)
            normalized += '|' + '|'.join(key_lines)
        
        # Generate hash
        return hashlib.md5(normalized.encode()).hexdigest()[:16]
    
    def _extract_key_stacktrace_lines(self, stack_trace: str) -> List[str]:
        """Extract key lines from stack trace"""
        lines = stack_trace.split('\n')
        key_lines = []
        
        for line in lines:
            # Look for file references and function calls
            if re.search(r'(File|at|in)\s+["\']?[\w/\\.-]+["\']?', line):
                # Normalize paths and line numbers
                normalized = re.sub(r'line \d+', 'line N', line)
                normalized = re.sub(r':\d+', ':N', normalized)
                key_lines.append(normalized.strip())
        
        return key_lines[:5]  # Keep top 5 most relevant
    
    def _match_pattern(
        self,
        error_message: str,
        stack_trace: Optional[str] = None
    ) -> Tuple[FailureCategory, float, Optional[FailurePattern]]:
        """Match error against known patterns"""
        best_match = None
        best_confidence = 0.0
        best_category = FailureCategory.UNKNOWN
        
        full_text = error_message
        if stack_trace:
            full_text += '\n' + stack_trace
        
        for pattern in COMMON_PATTERNS:
            confidence = self._calculate_pattern_confidence(
                pattern, full_text
            )
            
            if confidence > best_confidence:
                best_confidence = confidence
                best_match = pattern
                best_category = pattern.category
        
        # If no good match, try to infer category
        if best_confidence < 0.5:
            inferred_category = self._infer_category(error_message)
            if inferred_category != FailureCategory.UNKNOWN:
                best_category = inferred_category
                best_confidence = 0.6
        
        return best_category, best_confidence, best_match
    
    def _calculate_pattern_confidence(
        self,
        pattern: FailurePattern,
        text: str
    ) -> float:
        """Calculate confidence score for a pattern match"""
        confidence = 0.0
        
        # Check regex patterns
        for regex in pattern.patterns:
            if re.search(regex, text, re.IGNORECASE):
                confidence += 0.3
        
        # Check keywords
        text_lower = text.lower()
        keyword_matches = sum(
            1 for keyword in pattern.keywords
            if keyword.lower() in text_lower
        )
        confidence += (keyword_matches / len(pattern.keywords)) * 0.5
        
        # Check indicators
        indicator_matches = sum(
            1 for indicator in pattern.indicators
            if indicator in text
        )
        if pattern.indicators:
            confidence += (indicator_matches / len(pattern.indicators)) * 0.2
        
        return min(confidence, 1.0)
    
    def _infer_category(self, error_message: str) -> FailureCategory:
        """Infer category based on error content"""
        error_lower = error_message.lower()
        
        # Simple heuristics
        if any(word in error_lower for word in ['element', 'selector', 'xpath', 'css']):
            return FailureCategory.ELEMENT_NOT_FOUND
        elif any(word in error_lower for word in ['timeout', 'wait', 'slow']):
            return FailureCategory.TIMEOUT
        elif any(word in error_lower for word in ['assert', 'expect', 'should']):
            return FailureCategory.ASSERTION_FAILED
        elif any(word in error_lower for word in ['network', 'connection', 'request']):
            return FailureCategory.NETWORK_ERROR
        elif any(word in error_lower for word in ['javascript', 'script', 'evaluate']):
            return FailureCategory.JAVASCRIPT_ERROR
        
        return FailureCategory.UNKNOWN
    
    def _extract_root_cause(
        self,
        error_message: str,
        stack_trace: Optional[str],
        pattern: Optional[FailurePattern]
    ) -> str:
        """Extract the root cause of the failure"""
        # If pattern has specific root cause extractor
        if pattern and pattern.root_cause_extractor:
            match = re.search(pattern.root_cause_extractor, error_message)
            if match:
                return match.group(1) if match.groups() else match.group(0)
        
        # Try to extract specific values from error
        specific_extractions = [
            (r"element.*?['\"](.+?)['\"]", "Element: {}"),
            (r"selector.*?['\"](.+?)['\"]", "Selector: {}"),
            (r"timeout.*?(\d+)", "Timeout after {}ms"),
            (r"expected.*?['\"](.+?)['\"]", "Expected: {}"),
            (r"actual.*?['\"](.+?)['\"]", "Actual: {}"),
            (r"url.*?['\"](.+?)['\"]", "URL: {}"),
        ]
        
        for regex, template in specific_extractions:
            match = re.search(regex, error_message, re.IGNORECASE)
            if match:
                return template.format(match.group(1))
        
        # Fallback to first meaningful line
        lines = error_message.split('\n')
        for line in lines:
            if len(line.strip()) > 20 and not line.strip().startswith(('at', 'in')):
                return line.strip()[:200]
        
        return "Unable to determine specific root cause"
    
    def _generate_suggestions(
        self,
        category: FailureCategory,
        root_cause: str,
        pattern: Optional[FailurePattern],
        context: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Generate actionable suggestions for fixing the failure"""
        suggestions = []
        
        # Pattern-specific suggestions
        if pattern:
            suggestions.extend(pattern.suggested_fixes)
        
        # Category-specific suggestions
        category_suggestions = {
            FailureCategory.ELEMENT_NOT_FOUND: [
                "Verify the element selector is correct",
                "Add explicit wait for element to be present",
                "Check if element is within an iframe",
                "Ensure page has fully loaded before interaction",
                "Verify element is not hidden or overlapped"
            ],
            FailureCategory.TIMEOUT: [
                "Increase timeout duration for slow operations",
                "Add retry logic with exponential backoff",
                "Check network conditions and server response times",
                "Verify element visibility conditions",
                "Consider using more specific wait conditions"
            ],
            FailureCategory.ASSERTION_FAILED: [
                "Review expected vs actual values",
                "Add debugging output before assertion",
                "Check for race conditions in data updates",
                "Verify test data setup is correct",
                "Consider using more flexible assertions"
            ],
            FailureCategory.NETWORK_ERROR: [
                "Check network connectivity and firewall rules",
                "Verify API endpoints are accessible",
                "Add retry logic for transient failures",
                "Check for CORS issues in browser tests",
                "Monitor server health and response times"
            ],
            FailureCategory.JAVASCRIPT_ERROR: [
                "Check browser console for detailed errors",
                "Verify JavaScript syntax and compatibility",
                "Ensure required scripts are loaded",
                "Check for timing issues with script execution",
                "Add error handling in JavaScript code"
            ],
            FailureCategory.VISUAL_MISMATCH: [
                "Update baseline images if changes are intentional",
                "Check for dynamic content that should be masked",
                "Verify browser window size and resolution",
                "Consider using image diff threshold",
                "Check for font loading issues"
            ],
            FailureCategory.PERFORMANCE: [
                "Profile page load and identify bottlenecks",
                "Optimize resource loading (images, scripts, CSS)",
                "Check for memory leaks or excessive DOM manipulation",
                "Consider lazy loading for heavy content",
                "Monitor server response times"
            ]
        }
        
        if category in category_suggestions:
            suggestions.extend(category_suggestions[category][:3])
        
        # Context-specific suggestions
        if context:
            if context.get('browser') == 'safari':
                suggestions.append("Consider Safari-specific compatibility issues")
            if context.get('environment') == 'ci':
                suggestions.append("Check for CI-specific environment differences")
        
        # Root cause specific suggestions
        if 'permission' in root_cause.lower():
            suggestions.append("Check file/resource permissions")
        if 'memory' in root_cause.lower():
            suggestions.append("Monitor memory usage and check for leaks")
        
        return list(dict.fromkeys(suggestions))[:5]  # Remove duplicates, limit to 5
    
    def _generate_description(
        self,
        category: FailureCategory,
        root_cause: str
    ) -> str:
        """Generate a human-readable description of the failure"""
        descriptions = {
            FailureCategory.ELEMENT_NOT_FOUND: "Unable to locate element on the page",
            FailureCategory.TIMEOUT: "Operation exceeded the allowed time limit",
            FailureCategory.ASSERTION_FAILED: "Test assertion did not match expected result",
            FailureCategory.NETWORK_ERROR: "Network communication failure occurred",
            FailureCategory.JAVASCRIPT_ERROR: "JavaScript execution error in the browser",
            FailureCategory.VISUAL_MISMATCH: "Visual appearance differs from baseline",
            FailureCategory.PERFORMANCE: "Performance metrics below acceptable threshold",
            FailureCategory.CONFIGURATION: "Test configuration or setup issue",
            FailureCategory.UNKNOWN: "Uncategorized test failure"
        }
        
        base_description = descriptions.get(category, "Test failure occurred")
        return f"{base_description}. {root_cause}"
    
    def _find_related_patterns(
        self,
        category: FailureCategory,
        error_message: str
    ) -> List[str]:
        """Find patterns related to the current failure"""
        related = []
        category_patterns = get_pattern_by_category(category)
        
        for pattern in category_patterns:
            if pattern.name not in related:
                # Check if pattern might be relevant
                if any(keyword in error_message.lower() 
                       for keyword in pattern.keywords):
                    related.append(pattern.name)
        
        return related[:3]  # Limit to 3 most relevant
    
    def _create_analysis_from_history(
        self,
        historical: HistoricalFailure,
        error_message: str,
        stack_trace: Optional[str]
    ) -> FailureAnalysis:
        """Create analysis based on historical data"""
        pattern = self._find_pattern_by_category(historical.category)
        root_cause = self._extract_root_cause(error_message, stack_trace, pattern)
        
        return FailureAnalysis(
            category=historical.category,
            confidence=0.95,  # High confidence due to history
            root_cause=root_cause,
            description=f"Known issue (seen {historical.occurrence_count} times)",
            suggested_fixes=historical.fixes_applied[:3] if historical.fixes_applied else ["Check previous resolutions"],
            related_patterns=[],
            error_signature=historical.error_signature,
            timestamp=datetime.now(),
            metadata={
                "historical": True,
                "occurrence_count": historical.occurrence_count,
                "last_seen": historical.last_seen.isoformat(),
                "success_rate": historical.success_rate
            }
        )
    
    def _find_pattern_by_category(
        self,
        category: FailureCategory
    ) -> Optional[FailurePattern]:
        """Find the first pattern matching a category"""
        patterns = get_pattern_by_category(category)
        return patterns[0] if patterns else None
    
    def _update_history(self, analysis: FailureAnalysis) -> None:
        """Update failure history with new analysis"""
        signature = analysis.error_signature
        
        if signature in self.failure_history:
            historical = self.failure_history[signature]
            historical.occurrence_count += 1
            historical.last_seen = analysis.timestamp
        else:
            self.failure_history[signature] = HistoricalFailure(
                error_signature=signature,
                category=analysis.category,
                occurrence_count=1,
                last_seen=analysis.timestamp,
                fixes_applied=[],
                resolution_time=None,
                success_rate=0.0
            )
        
        self._save_history()
    
    def record_resolution(
        self,
        error_signature: str,
        fix_applied: str,
        resolution_time: float,
        success: bool
    ) -> None:
        """Record a resolution for a failure"""
        if error_signature in self.failure_history:
            historical = self.failure_history[error_signature]
            
            if fix_applied not in historical.fixes_applied:
                historical.fixes_applied.append(fix_applied)
            
            historical.resolution_time = resolution_time
            
            # Update success rate
            if success:
                historical.success_rate = (
                    (historical.success_rate * (historical.occurrence_count - 1) + 1.0)
                    / historical.occurrence_count
                )
            
            self._save_history()
    
    def generate_failure_report(
        self,
        analyses: List[FailureAnalysis],
        format: str = 'detailed'
    ) -> str:
        """Generate a comprehensive failure report"""
        if format == 'summary':
            return self._generate_summary_report(analyses)
        else:
            return self._generate_detailed_report(analyses)
    
    def _generate_summary_report(
        self,
        analyses: List[FailureAnalysis]
    ) -> str:
        """Generate a summary failure report"""
        report = ["# Failure Summary Report", ""]
        report.append(f"Total Failures: {len(analyses)}")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Category breakdown
        category_counts = Counter(a.category.value for a in analyses)
        report.append("## Failure Categories")
        for category, count in category_counts.most_common():
            percentage = (count / len(analyses)) * 100
            report.append(f"- {category}: {count} ({percentage:.1f}%)")
        
        report.append("")
        
        # Top issues
        report.append("## Top Issues")
        for i, analysis in enumerate(analyses[:5], 1):
            report.append(f"{i}. {analysis.description}")
            report.append(f"   Category: {analysis.category.value}")
            report.append(f"   Confidence: {analysis.confidence:.2f}")
            report.append("")
        
        return '\n'.join(report)
    
    def _generate_detailed_report(
        self,
        analyses: List[FailureAnalysis]
    ) -> str:
        """Generate a detailed failure report"""
        report = ["# Detailed Failure Report", ""]
        report.append(f"Total Failures: {len(analyses)}")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Group by category
        by_category = defaultdict(list)
        for analysis in analyses:
            by_category[analysis.category].append(analysis)
        
        for category, category_analyses in by_category.items():
            report.append(f"## {category.value} ({len(category_analyses)} failures)")
            report.append("")
            
            for analysis in category_analyses:
                report.append(f"### Failure {analysis.error_signature}")
                report.append(f"**Description:** {analysis.description}")
                report.append(f"**Root Cause:** {analysis.root_cause}")
                report.append(f"**Confidence:** {analysis.confidence:.2f}")
                report.append(f"**Time:** {analysis.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                
                if analysis.suggested_fixes:
                    report.append("**Suggested Fixes:**")
                    for fix in analysis.suggested_fixes:
                        report.append(f"- {fix}")
                
                if analysis.related_patterns:
                    report.append(f"**Related Patterns:** {', '.join(analysis.related_patterns)}")
                
                report.append("")
        
        # Historical insights
        if self.failure_history:
            report.append("## Historical Insights")
            
            # Most common failures
            common_failures = sorted(
                self.failure_history.values(),
                key=lambda x: x.occurrence_count,
                reverse=True
            )[:5]
            
            report.append("### Most Common Failures")
            for failure in common_failures:
                report.append(
                    f"- {failure.category.value}: {failure.occurrence_count} occurrences"
                )
                if failure.fixes_applied:
                    report.append(f"  Successful fixes: {', '.join(failure.fixes_applied[:2])}")
            
            report.append("")
        
        return '\n'.join(report)
    
    def _load_history(self) -> None:
        """Load failure history from file"""
        try:
            if Path(self.history_file).exists():
                with open(self.history_file, 'r') as f:
                    data = json.load(f)
                    
                self.failure_history = {
                    sig: HistoricalFailure(
                        error_signature=sig,
                        category=FailureCategory(record['category']),
                        occurrence_count=record['occurrence_count'],
                        last_seen=datetime.fromisoformat(record['last_seen']),
                        fixes_applied=record.get('fixes_applied', []),
                        resolution_time=record.get('resolution_time'),
                        success_rate=record.get('success_rate', 0.0)
                    )
                    for sig, record in data.items()
                }
        except Exception as e:
            print(f"Failed to load history: {e}")
            self.failure_history = {}
    
    def _save_history(self) -> None:
        """Save failure history to file"""
        try:
            data = {
                sig: {
                    'category': historical.category.value,
                    'occurrence_count': historical.occurrence_count,
                    'last_seen': historical.last_seen.isoformat(),
                    'fixes_applied': historical.fixes_applied,
                    'resolution_time': historical.resolution_time,
                    'success_rate': historical.success_rate
                }
                for sig, historical in self.failure_history.items()
            }
            
            with open(self.history_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Failed to save history: {e}")
    
    def get_failure_trends(
        self,
        days: int = 7
    ) -> Dict[str, Any]:
        """Get failure trends over specified period"""
        cutoff = datetime.now().timestamp() - (days * 24 * 3600)
        recent_failures = [
            f for f in self.failure_history.values()
            if f.last_seen.timestamp() > cutoff
        ]
        
        # Calculate trends
        category_trends = Counter(f.category.value for f in recent_failures)
        
        # Success rates by category
        success_by_category = defaultdict(list)
        for failure in recent_failures:
            success_by_category[failure.category.value].append(failure.success_rate)
        
        avg_success_rates = {
            cat: sum(rates) / len(rates) if rates else 0.0
            for cat, rates in success_by_category.items()
        }
        
        return {
            'period_days': days,
            'total_failures': len(recent_failures),
            'category_distribution': dict(category_trends),
            'average_success_rates': avg_success_rates,
            'most_common': category_trends.most_common(1)[0] if category_trends else None
        }