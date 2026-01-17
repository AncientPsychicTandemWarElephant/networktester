"""
WINTESTLAB Performance Profiler
Advanced performance analysis and profiling for browser tests
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import json
import time
from datetime import datetime
from dataclasses import dataclass, field
import numpy as np
from collections import defaultdict

@dataclass
class PerformanceMetric:
    """Individual performance metric"""
    name: str
    value: float
    unit: str
    timestamp: float
    context: Dict = field(default_factory=dict)

@dataclass
class PerformanceSnapshot:
    """Performance state at a point in time"""
    timestamp: float
    cpu_usage: float
    memory_usage: float
    fps: float
    network_activity: int
    dom_nodes: int
    event_listeners: int
    layout_shifts: float

@dataclass
class PerformanceProfile:
    """Complete performance profile for a test run"""
    test_name: str
    browser: str
    duration: float
    snapshots: List[PerformanceSnapshot]
    metrics: Dict[str, List[PerformanceMetric]]
    bottlenecks: List[Dict]
    recommendations: List[str]
    summary: Dict

class PerformanceProfiler:
    """
    Core performance profiling engine
    """
    
    def __init__(self):
        self.profiling_interval = 100  # ms
        self.is_profiling = False
        self.current_profile = None
        
        # Performance thresholds
        self.thresholds = {
            'fps': {'good': 60, 'acceptable': 30, 'poor': 15},
            'cpu_usage': {'good': 30, 'acceptable': 60, 'poor': 80},
            'memory_growth': {'good': 10, 'acceptable': 50, 'poor': 100},  # MB
            'layout_shift': {'good': 0.1, 'acceptable': 0.25, 'poor': 0.5},
            'dom_nodes': {'good': 1500, 'acceptable': 3000, 'poor': 5000},
            'event_listeners': {'good': 500, 'acceptable': 1000, 'poor': 2000}
        }
    
    async def start_profiling(self, page, test_name: str, browser: str):
        """Start profiling a page"""
        self.is_profiling = True
        self.current_profile = {
            'test_name': test_name,
            'browser': browser,
            'start_time': time.time(),
            'snapshots': [],
            'metrics': defaultdict(list),
            'events': []
        }
        
        # Enable Chrome DevTools Protocol features
        await self._enable_performance_monitoring(page)
        
        # Start profiling loop
        asyncio.create_task(self._profiling_loop(page))
        
        logging.info(f"Started performance profiling for {test_name} on {browser}")
    
    async def stop_profiling(self, page) -> PerformanceProfile:
        """Stop profiling and return results"""
        self.is_profiling = False
        
        if not self.current_profile:
            raise ValueError("No active profiling session")
        
        # Collect final metrics
        await self._collect_final_metrics(page)
        
        # Analyze profile
        profile = self._analyze_profile()
        
        logging.info(f"Completed performance profiling for {profile.test_name}")
        
        return profile
    
    async def profile_interaction(self, page, interaction_name: str, 
                                interaction_func, *args, **kwargs) -> Dict:
        """Profile a specific interaction"""
        start_time = time.time()
        start_metrics = await self._collect_instant_metrics(page)
        
        # Execute interaction
        result = await interaction_func(*args, **kwargs)
        
        # Wait for stability
        await self._wait_for_idle(page)
        
        end_time = time.time()
        end_metrics = await self._collect_instant_metrics(page)
        
        # Calculate deltas
        interaction_profile = {
            'name': interaction_name,
            'duration': (end_time - start_time) * 1000,  # ms
            'metrics': self._calculate_metric_deltas(start_metrics, end_metrics),
            'timeline': await self._get_interaction_timeline(page, start_time, end_time)
        }
        
        # Add to current profile if active
        if self.current_profile:
            self.current_profile['events'].append(interaction_profile)
        
        return interaction_profile
    
    async def _enable_performance_monitoring(self, page):
        """Enable performance monitoring features"""
        client = await page.context.new_cdp_session(page)
        
        # Enable necessary domains
        await client.send('Performance.enable')
        await client.send('Memory.enable')
        await client.send('Runtime.enable')
        
        # Set up performance observer in the page
        await page.evaluate("""
            () => {
                window.__performanceProfiler = {
                    marks: [],
                    measures: [],
                    observer: null
                };
                
                // Create PerformanceObserver
                window.__performanceProfiler.observer = new PerformanceObserver((list) => {
                    for (const entry of list.getEntries()) {
                        if (entry.entryType === 'mark') {
                            window.__performanceProfiler.marks.push({
                                name: entry.name,
                                startTime: entry.startTime
                            });
                        } else if (entry.entryType === 'measure') {
                            window.__performanceProfiler.measures.push({
                                name: entry.name,
                                duration: entry.duration,
                                startTime: entry.startTime
                            });
                        }
                    }
                });
                
                // Observe performance entries
                window.__performanceProfiler.observer.observe({
                    entryTypes: ['mark', 'measure', 'navigation', 'resource']
                });
            }
        """)
    
    async def _profiling_loop(self, page):
        """Main profiling loop"""
        while self.is_profiling:
            try:
                snapshot = await self._collect_performance_snapshot(page)
                self.current_profile['snapshots'].append(snapshot)
                
                # Check for performance issues
                issues = self._check_performance_issues(snapshot)
                if issues:
                    for issue in issues:
                        self.current_profile['events'].append({
                            'type': 'performance_issue',
                            'timestamp': snapshot.timestamp,
                            'issue': issue
                        })
                
                await asyncio.sleep(self.profiling_interval / 1000)
                
            except Exception as e:
                logging.error(f"Error in profiling loop: {e}")
                await asyncio.sleep(1)
    
    async def _collect_performance_snapshot(self, page) -> PerformanceSnapshot:
        """Collect a performance snapshot"""
        timestamp = time.time()
        
        # Run performance collection script
        metrics = await page.evaluate("""
            () => {
                const performance = window.performance;
                const memory = performance.memory || {};
                
                // Calculate FPS from frame timing
                const frameTimings = performance.getEntriesByType('frame') || [];
                const recentFrames = frameTimings.slice(-60);
                const fps = recentFrames.length > 0 
                    ? Math.round(1000 / (recentFrames.reduce((sum, f) => sum + f.duration, 0) / recentFrames.length))
                    : 60;
                
                // Get DOM metrics
                const domNodes = document.getElementsByTagName('*').length;
                const eventListeners = (() => {
                    let count = 0;
                    const allElements = document.getElementsByTagName('*');
                    // This is an approximation
                    for (let el of allElements) {
                        const listeners = getEventListeners ? getEventListeners(el) : {};
                        count += Object.keys(listeners).reduce((sum, key) => sum + listeners[key].length, 0);
                    }
                    return count;
                })();
                
                // Get layout shift
                const layoutShift = (() => {
                    const shifts = performance.getEntriesByType('layout-shift') || [];
                    return shifts.reduce((sum, entry) => sum + entry.value, 0);
                })();
                
                // Network activity (active fetch/XHR requests)
                const networkActivity = performance.getEntriesByType('resource').filter(
                    entry => entry.duration === 0 || entry.responseEnd === 0
                ).length;
                
                return {
                    memory: {
                        usedJSHeapSize: memory.usedJSHeapSize || 0,
                        totalJSHeapSize: memory.totalJSHeapSize || 0,
                        jsHeapSizeLimit: memory.jsHeapSizeLimit || 0
                    },
                    fps: fps,
                    domNodes: domNodes,
                    eventListeners: eventListeners,
                    layoutShift: layoutShift,
                    networkActivity: networkActivity,
                    navigation: performance.getEntriesByType('navigation')[0] || {}
                };
            }
        """)
        
        # Get CPU usage (approximation based on script execution time)
        cpu_usage = await self._estimate_cpu_usage(page)
        
        return PerformanceSnapshot(
            timestamp=timestamp,
            cpu_usage=cpu_usage,
            memory_usage=metrics['memory']['usedJSHeapSize'] / (1024 * 1024),  # Convert to MB
            fps=metrics['fps'],
            network_activity=metrics['networkActivity'],
            dom_nodes=metrics['domNodes'],
            event_listeners=metrics['eventListeners'],
            layout_shifts=metrics['layoutShift']
        )
    
    async def _estimate_cpu_usage(self, page) -> float:
        """Estimate CPU usage"""
        # Run a calibrated script to measure execution time
        start_time = time.time()
        
        await page.evaluate("""
            () => {
                // Perform some calibrated operations
                let result = 0;
                for (let i = 0; i < 100000; i++) {
                    result += Math.sqrt(i);
                }
                return result;
            }
        """)
        
        execution_time = (time.time() - start_time) * 1000  # ms
        
        # Normalize to percentage (calibrated for typical hardware)
        baseline_time = 10  # ms for baseline hardware
        cpu_usage = min((execution_time / baseline_time) * 50, 100)
        
        return cpu_usage
    
    async def _collect_instant_metrics(self, page) -> Dict:
        """Collect instant performance metrics"""
        return await page.evaluate("""
            () => {
                const entries = performance.getEntries();
                const memory = performance.memory || {};
                
                return {
                    timestamp: performance.now(),
                    memory: memory.usedJSHeapSize || 0,
                    domNodes: document.getElementsByTagName('*').length,
                    resources: entries.filter(e => e.entryType === 'resource').length,
                    marks: window.__performanceProfiler ? window.__performanceProfiler.marks.length : 0
                };
            }
        """)
    
    def _calculate_metric_deltas(self, start_metrics: Dict, end_metrics: Dict) -> Dict:
        """Calculate changes in metrics"""
        return {
            'memory_change': (end_metrics['memory'] - start_metrics['memory']) / (1024 * 1024),  # MB
            'dom_nodes_change': end_metrics['domNodes'] - start_metrics['domNodes'],
            'resources_loaded': end_metrics['resources'] - start_metrics['resources'],
            'execution_time': end_metrics['timestamp'] - start_metrics['timestamp']
        }
    
    async def _wait_for_idle(self, page, timeout: int = 2000):
        """Wait for page to become idle"""
        await page.wait_for_load_state('networkidle', timeout=timeout)
        
        # Also wait for no layout shifts
        await page.evaluate("""
            () => new Promise(resolve => {
                let lastShift = performance.now();
                const checkShifts = () => {
                    const shifts = performance.getEntriesByType('layout-shift');
                    const latestShift = shifts.length > 0 ? shifts[shifts.length - 1].startTime : 0;
                    
                    if (latestShift > lastShift) {
                        lastShift = latestShift;
                        setTimeout(checkShifts, 100);
                    } else if (performance.now() - lastShift > 500) {
                        resolve();
                    } else {
                        setTimeout(checkShifts, 100);
                    }
                };
                checkShifts();
            })
        """)
    
    async def _get_interaction_timeline(self, page, start_time: float, end_time: float) -> List[Dict]:
        """Get detailed timeline for an interaction"""
        timeline_data = await page.evaluate("""
            (startTime, endTime) => {
                const entries = performance.getEntries();
                const timeline = [];
                
                // Filter entries within time range
                const relevantEntries = entries.filter(entry => {
                    const entryTime = entry.startTime + performance.timeOrigin;
                    return entryTime >= startTime * 1000 && entryTime <= endTime * 1000;
                });
                
                // Process entries
                relevantEntries.forEach(entry => {
                    timeline.push({
                        type: entry.entryType,
                        name: entry.name,
                        startTime: entry.startTime,
                        duration: entry.duration,
                        details: entry.toJSON ? entry.toJSON() : {}
                    });
                });
                
                return timeline.sort((a, b) => a.startTime - b.startTime);
            }
        """, start_time, end_time)
        
        return timeline_data
    
    def _check_performance_issues(self, snapshot: PerformanceSnapshot) -> List[Dict]:
        """Check for performance issues in snapshot"""
        issues = []
        
        # Check FPS
        if snapshot.fps < self.thresholds['fps']['poor']:
            issues.append({
                'type': 'low_fps',
                'severity': 'high',
                'value': snapshot.fps,
                'threshold': self.thresholds['fps']['poor'],
                'message': f'FPS dropped to {snapshot.fps}'
            })
        elif snapshot.fps < self.thresholds['fps']['acceptable']:
            issues.append({
                'type': 'low_fps',
                'severity': 'medium',
                'value': snapshot.fps,
                'threshold': self.thresholds['fps']['acceptable'],
                'message': f'FPS at {snapshot.fps}, below optimal'
            })
        
        # Check CPU
        if snapshot.cpu_usage > self.thresholds['cpu_usage']['poor']:
            issues.append({
                'type': 'high_cpu',
                'severity': 'high',
                'value': snapshot.cpu_usage,
                'threshold': self.thresholds['cpu_usage']['poor'],
                'message': f'High CPU usage: {snapshot.cpu_usage:.1f}%'
            })
        
        # Check DOM nodes
        if snapshot.dom_nodes > self.thresholds['dom_nodes']['poor']:
            issues.append({
                'type': 'excessive_dom_nodes',
                'severity': 'high',
                'value': snapshot.dom_nodes,
                'threshold': self.thresholds['dom_nodes']['poor'],
                'message': f'Excessive DOM nodes: {snapshot.dom_nodes}'
            })
        
        # Check layout shifts
        if snapshot.layout_shifts > self.thresholds['layout_shift']['poor']:
            issues.append({
                'type': 'layout_instability',
                'severity': 'high',
                'value': snapshot.layout_shifts,
                'threshold': self.thresholds['layout_shift']['poor'],
                'message': f'High cumulative layout shift: {snapshot.layout_shifts:.2f}'
            })
        
        return issues
    
    async def _collect_final_metrics(self, page):
        """Collect final performance metrics"""
        final_metrics = await page.evaluate("""
            () => {
                const navigation = performance.getEntriesByType('navigation')[0];
                const resources = performance.getEntriesByType('resource');
                const paints = performance.getEntriesByType('paint');
                
                // Core Web Vitals
                const fcp = paints.find(p => p.name === 'first-contentful-paint');
                const lcp = performance.getEntriesByType('largest-contentful-paint')[0];
                
                // Resource timing
                const resourceStats = resources.reduce((stats, resource) => {
                    const type = resource.initiatorType || 'other';
                    stats[type] = (stats[type] || 0) + 1;
                    stats.totalDuration += resource.duration;
                    stats.totalSize += resource.transferSize || 0;
                    return stats;
                }, { totalDuration: 0, totalSize: 0 });
                
                // Long tasks
                const longTasks = performance.getEntriesByType('longtask') || [];
                const totalBlockingTime = longTasks.reduce((sum, task) => sum + Math.max(0, task.duration - 50), 0);
                
                return {
                    navigation: {
                        domContentLoaded: navigation.domContentLoadedEventEnd - navigation.domContentLoadedEventStart,
                        loadComplete: navigation.loadEventEnd - navigation.loadEventStart,
                        totalTime: navigation.loadEventEnd - navigation.fetchStart
                    },
                    webVitals: {
                        fcp: fcp ? fcp.startTime : null,
                        lcp: lcp ? lcp.startTime : null,
                        tbt: totalBlockingTime,
                        cls: performance.getEntriesByType('layout-shift').reduce((sum, entry) => sum + entry.value, 0)
                    },
                    resources: resourceStats,
                    longTasks: {
                        count: longTasks.length,
                        totalDuration: longTasks.reduce((sum, task) => sum + task.duration, 0)
                    }
                };
            }
        """)
        
        # Store in profile
        for category, metrics in final_metrics.items():
            if isinstance(metrics, dict):
                for name, value in metrics.items():
                    if isinstance(value, (int, float)):
                        self.current_profile['metrics'][f"{category}.{name}"].append(
                            PerformanceMetric(
                                name=f"{category}.{name}",
                                value=value,
                                unit=self._get_metric_unit(name),
                                timestamp=time.time(),
                                context={'final': True}
                            )
                        )
    
    def _get_metric_unit(self, metric_name: str) -> str:
        """Get appropriate unit for metric"""
        if any(time_word in metric_name.lower() for time_word in ['time', 'duration', 'fcp', 'lcp', 'tbt']):
            return 'ms'
        elif 'size' in metric_name.lower():
            return 'bytes'
        elif 'count' in metric_name.lower():
            return 'count'
        elif 'shift' in metric_name.lower() or 'cls' in metric_name.lower():
            return 'score'
        else:
            return 'value'
    
    def _analyze_profile(self) -> PerformanceProfile:
        """Analyze collected profile data"""
        profile = self.current_profile
        duration = time.time() - profile['start_time']
        
        # Identify bottlenecks
        bottlenecks = self._identify_bottlenecks(profile['snapshots'], profile['events'])
        
        # Generate recommendations
        recommendations = self._generate_recommendations(bottlenecks, profile['metrics'])
        
        # Create summary
        summary = self._create_performance_summary(profile['snapshots'], profile['metrics'])
        
        return PerformanceProfile(
            test_name=profile['test_name'],
            browser=profile['browser'],
            duration=duration,
            snapshots=profile['snapshots'],
            metrics=dict(profile['metrics']),
            bottlenecks=bottlenecks,
            recommendations=recommendations,
            summary=summary
        )
    
    def _identify_bottlenecks(self, snapshots: List[PerformanceSnapshot], 
                            events: List[Dict]) -> List[Dict]:
        """Identify performance bottlenecks"""
        bottlenecks = []
        
        if not snapshots:
            return bottlenecks
        
        # Analyze snapshot trends
        fps_values = [s.fps for s in snapshots]
        cpu_values = [s.cpu_usage for s in snapshots]
        memory_values = [s.memory_usage for s in snapshots]
        
        # FPS bottlenecks
        avg_fps = np.mean(fps_values)
        if avg_fps < self.thresholds['fps']['acceptable']:
            bottlenecks.append({
                'type': 'rendering_performance',
                'severity': 'high' if avg_fps < self.thresholds['fps']['poor'] else 'medium',
                'description': f'Average FPS {avg_fps:.1f} is below acceptable threshold',
                'impact': 'User experience degradation, janky animations',
                'metrics': {
                    'average_fps': avg_fps,
                    'min_fps': min(fps_values),
                    'fps_drops': sum(1 for fps in fps_values if fps < 30)
                }
            })
        
        # Memory leaks
        memory_growth = memory_values[-1] - memory_values[0] if len(memory_values) > 1 else 0
        if memory_growth > self.thresholds['memory_growth']['poor']:
            bottlenecks.append({
                'type': 'memory_leak',
                'severity': 'high',
                'description': f'Memory usage grew by {memory_growth:.1f}MB',
                'impact': 'Potential browser crash, system slowdown',
                'metrics': {
                    'memory_growth': memory_growth,
                    'start_memory': memory_values[0],
                    'end_memory': memory_values[-1]
                }
            })
        
        # CPU bottlenecks
        high_cpu_periods = sum(1 for cpu in cpu_values if cpu > self.thresholds['cpu_usage']['acceptable'])
        if high_cpu_periods > len(cpu_values) * 0.3:  # More than 30% of time
            bottlenecks.append({
                'type': 'cpu_intensive',
                'severity': 'medium',
                'description': f'High CPU usage detected in {high_cpu_periods}/{len(cpu_values)} samples',
                'impact': 'Battery drain, system responsiveness issues',
                'metrics': {
                    'average_cpu': np.mean(cpu_values),
                    'max_cpu': max(cpu_values),
                    'high_cpu_periods': high_cpu_periods
                }
            })
        
        # Interaction bottlenecks
        slow_interactions = [e for e in events if e.get('type') == 'interaction' and e.get('duration', 0) > 1000]
        if slow_interactions:
            bottlenecks.append({
                'type': 'slow_interactions',
                'severity': 'medium',
                'description': f'{len(slow_interactions)} interactions took over 1 second',
                'impact': 'Poor responsiveness to user input',
                'metrics': {
                    'slow_interaction_count': len(slow_interactions),
                    'slowest_interaction': max(slow_interactions, key=lambda x: x.get('duration', 0))
                }
            })
        
        return bottlenecks
    
    def _generate_recommendations(self, bottlenecks: List[Dict], metrics: Dict) -> List[str]:
        """Generate performance improvement recommendations"""
        recommendations = []
        
        for bottleneck in bottlenecks:
            if bottleneck['type'] == 'rendering_performance':
                recommendations.extend([
                    "Optimize animations using CSS transforms instead of position properties",
                    "Reduce the number of DOM manipulations in animation loops",
                    "Consider using requestAnimationFrame for smooth animations",
                    "Enable hardware acceleration with will-change CSS property"
                ])
            
            elif bottleneck['type'] == 'memory_leak':
                recommendations.extend([
                    "Review event listener cleanup - ensure all listeners are removed",
                    "Check for circular references in JavaScript objects",
                    "Clear intervals and timeouts when components unmount",
                    "Use weak references (WeakMap/WeakSet) for cache implementations"
                ])
            
            elif bottleneck['type'] == 'cpu_intensive':
                recommendations.extend([
                    "Debounce or throttle expensive operations (scroll, resize handlers)",
                    "Move heavy computations to Web Workers",
                    "Implement virtual scrolling for large lists",
                    "Optimize JavaScript bundle size and execution"
                ])
            
            elif bottleneck['type'] == 'slow_interactions':
                recommendations.extend([
                    "Add loading indicators for operations over 100ms",
                    "Implement optimistic UI updates",
                    "Defer non-critical operations until after user interaction",
                    "Use CSS containment to limit layout recalculations"
                ])
        
        # Web Vitals recommendations
        if 'webVitals.lcp' in metrics and metrics['webVitals.lcp']:
            lcp_value = metrics['webVitals.lcp'][-1].value if metrics['webVitals.lcp'] else 0
            if lcp_value > 2500:
                recommendations.extend([
                    "Optimize Largest Contentful Paint (LCP):",
                    "- Preload critical resources",
                    "- Optimize server response times",
                    "- Use CDN for static assets",
                    "- Implement resource hints (preconnect, prefetch)"
                ])
        
        # Remove duplicates and return
        return list(dict.fromkeys(recommendations))
    
    def _create_performance_summary(self, snapshots: List[PerformanceSnapshot], 
                                  metrics: Dict) -> Dict:
        """Create performance summary"""
        if not snapshots:
            return {}
        
        # Calculate aggregates
        fps_values = [s.fps for s in snapshots]
        cpu_values = [s.cpu_usage for s in snapshots]
        memory_values = [s.memory_usage for s in snapshots]
        
        summary = {
            'rendering': {
                'average_fps': np.mean(fps_values),
                'min_fps': min(fps_values),
                'max_fps': max(fps_values),
                'fps_stability': 1.0 - (np.std(fps_values) / np.mean(fps_values)) if np.mean(fps_values) > 0 else 0
            },
            'cpu': {
                'average_usage': np.mean(cpu_values),
                'peak_usage': max(cpu_values),
                'idle_percentage': sum(1 for cpu in cpu_values if cpu < 20) / len(cpu_values) * 100
            },
            'memory': {
                'initial': memory_values[0],
                'final': memory_values[-1],
                'peak': max(memory_values),
                'growth': memory_values[-1] - memory_values[0],
                'growth_rate': (memory_values[-1] - memory_values[0]) / len(memory_values)
            },
            'web_vitals': {}
        }
        
        # Add Web Vitals if available
        vital_metrics = ['webVitals.fcp', 'webVitals.lcp', 'webVitals.tbt', 'webVitals.cls']
        for vital in vital_metrics:
            if vital in metrics and metrics[vital]:
                summary['web_vitals'][vital.split('.')[-1]] = metrics[vital][-1].value
        
        # Performance score (0-100)
        score_components = []
        
        # FPS score (60+ = 100, 30 = 50, 15- = 0)
        fps_score = min(100, max(0, (summary['rendering']['average_fps'] - 15) / 45 * 100))
        score_components.append(fps_score)
        
        # CPU score (inverse, 0% = 100, 100% = 0)
        cpu_score = max(0, 100 - summary['cpu']['average_usage'])
        score_components.append(cpu_score)
        
        # Memory score (no growth = 100, 100MB growth = 0)
        memory_score = max(0, 100 - summary['memory']['growth'])
        score_components.append(memory_score)
        
        summary['overall_score'] = np.mean(score_components)
        summary['grade'] = self._calculate_grade(summary['overall_score'])
        
        return summary
    
    def _calculate_grade(self, score: float) -> str:
        """Calculate letter grade from score"""
        if score >= 90:
            return 'A'
        elif score >= 80:
            return 'B'
        elif score >= 70:
            return 'C'
        elif score >= 60:
            return 'D'
        else:
            return 'F'


# Export format helper
class PerformanceReportGenerator:
    """Generate human-readable performance reports"""
    
    @staticmethod
    def generate_html_report(profile: PerformanceProfile) -> str:
        """Generate HTML performance report"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Performance Report - {profile.test_name}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background: #f0f0f0; padding: 20px; border-radius: 5px; }}
                .metric {{ margin: 10px 0; padding: 10px; background: #f9f9f9; }}
                .bottleneck {{ border-left: 4px solid #ff6b6b; padding-left: 10px; margin: 10px 0; }}
                .recommendation {{ background: #e8f5e9; padding: 10px; margin: 5px 0; }}
                .score {{ font-size: 48px; font-weight: bold; }}
                .grade-A {{ color: #4caf50; }}
                .grade-B {{ color: #8bc34a; }}
                .grade-C {{ color: #ffeb3b; }}
                .grade-D {{ color: #ff9800; }}
                .grade-F {{ color: #f44336; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Performance Report: {profile.test_name}</h1>
                <p>Browser: {profile.browser} | Duration: {profile.duration:.2f}s</p>
                <div class="score grade-{profile.summary.get('grade', 'C')}">
                    Score: {profile.summary.get('overall_score', 0):.0f}/100 
                    (Grade: {profile.summary.get('grade', 'C')})
                </div>
            </div>
            
            <h2>Performance Summary</h2>
            <div class="metric">
                <h3>Rendering Performance</h3>
                <p>Average FPS: {profile.summary['rendering']['average_fps']:.1f}</p>
                <p>FPS Stability: {profile.summary['rendering']['fps_stability']:.2%}</p>
            </div>
            
            <div class="metric">
                <h3>Resource Usage</h3>
                <p>Average CPU: {profile.summary['cpu']['average_usage']:.1f}%</p>
                <p>Memory Growth: {profile.summary['memory']['growth']:.1f}MB</p>
            </div>
            
            <h2>Bottlenecks Identified</h2>
            {"".join(f'<div class="bottleneck"><h4>{b["type"]}</h4><p>{b["description"]}</p></div>' 
                     for b in profile.bottlenecks)}
            
            <h2>Recommendations</h2>
            {"".join(f'<div class="recommendation">{r}</div>' for r in profile.recommendations)}
        </body>
        </html>
        """
        return html


# Example usage
if __name__ == "__main__":
    # Demonstrate profiler capabilities
    profiler = PerformanceProfiler()
    
    # Mock performance snapshots
    mock_snapshots = [
        PerformanceSnapshot(
            timestamp=i,
            cpu_usage=30 + i * 2,
            memory_usage=100 + i * 5,
            fps=60 - i,
            network_activity=2,
            dom_nodes=1000 + i * 50,
            event_listeners=200 + i * 10,
            layout_shifts=0.1 + i * 0.01
        )
        for i in range(10)
    ]
    
    # Create mock profile
    mock_profile = PerformanceProfile(
        test_name="Example Test",
        browser="chromium",
        duration=10.5,
        snapshots=mock_snapshots,
        metrics={},
        bottlenecks=[],
        recommendations=[],
        summary={}
    )
    
    # Analyze
    bottlenecks = profiler._identify_bottlenecks(mock_snapshots, [])
    recommendations = profiler._generate_recommendations(bottlenecks, {})
    summary = profiler._create_performance_summary(mock_snapshots, {})
    
    print("Performance Analysis:")
    print(f"Overall Score: {summary['overall_score']:.1f}/100 (Grade: {summary['grade']})")
    print(f"\nBottlenecks Found: {len(bottlenecks)}")
    for bottleneck in bottlenecks:
        print(f"  - {bottleneck['type']}: {bottleneck['description']}")
    print(f"\nRecommendations: {len(recommendations)}")
    for i, rec in enumerate(recommendations[:5]):
        print(f"  {i+1}. {rec}")