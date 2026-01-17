"""
Performance metrics capture for browser testing.
Captures Core Web Vitals, resource timing, and performance data.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional


class PerformanceCapture:
    """Captures browser performance metrics."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """Initialize performance capture."""
        self.logger = logger or logging.getLogger(__name__)
        self.metrics: List[Dict[str, Any]] = []
        
    async def capture_metrics(self, page, action_name: str = "performance") -> Dict[str, Any]:
        """
        Capture comprehensive performance metrics.
        
        Args:
            page: Playwright page object
            action_name: Name of the action for context
            
        Returns:
            Dictionary containing performance data
        """
        self.logger.info(f"Capturing performance metrics for action: {action_name}")
        
        try:
            # Inject Web Vitals library if needed
            await self._inject_web_vitals(page)
            
            # Capture all metrics
            metrics = {
                'action': action_name,
                'timestamp': datetime.now().isoformat(),
                'url': page.url,
                
                # Core Web Vitals
                'web_vitals': await self._capture_web_vitals(page),
                
                # Navigation timing
                'navigation_timing': await self._capture_navigation_timing(page),
                
                # Resource timing
                'resource_timing': await self._capture_resource_timing(page),
                
                # Paint timing
                'paint_timing': await self._capture_paint_timing(page),
                
                # Memory usage
                'memory': await self._capture_memory_usage(page),
                
                # Long tasks
                'long_tasks': await self._capture_long_tasks(page),
                
                # JavaScript heap
                'js_heap': await self._capture_js_heap(page),
                
                # Frame rate
                'frame_rate': await self._estimate_frame_rate(page)
            }
            
            self.metrics.append(metrics)
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error capturing performance metrics: {e}")
            return {'error': str(e), 'action': action_name}
            
    async def _inject_web_vitals(self, page) -> None:
        """Inject Web Vitals measurement script."""
        web_vitals_script = '''
        window._webVitals = {
            LCP: null,
            FID: null,
            CLS: null,
            FCP: null,
            TTFB: null,
            INP: null
        };
        
        // Simple Web Vitals collection
        new PerformanceObserver((list) => {
            for (const entry of list.getEntries()) {
                if (entry.entryType === 'largest-contentful-paint') {
                    window._webVitals.LCP = entry.startTime;
                } else if (entry.entryType === 'first-input') {
                    window._webVitals.FID = entry.processingStart - entry.startTime;
                } else if (entry.entryType === 'layout-shift' && !entry.hadRecentInput) {
                    window._webVitals.CLS = (window._webVitals.CLS || 0) + entry.value;
                }
            }
        }).observe({
            entryTypes: ['largest-contentful-paint', 'first-input', 'layout-shift']
        });
        '''
        
        await page.evaluate(web_vitals_script)
        
    async def _capture_web_vitals(self, page) -> Dict[str, Any]:
        """Capture Core Web Vitals."""
        return await page.evaluate('''() => {
            const navTiming = performance.getEntriesByType('navigation')[0];
            const paintTiming = performance.getEntriesByType('paint');
            
            // Get FCP from paint timing
            const fcp = paintTiming.find(entry => entry.name === 'first-contentful-paint');
            
            return {
                // Core Web Vitals
                LCP: window._webVitals?.LCP || null,
                FID: window._webVitals?.FID || null,
                CLS: window._webVitals?.CLS || null,
                
                // Additional metrics
                FCP: fcp?.startTime || null,
                TTFB: navTiming?.responseStart - navTiming?.requestStart || null,
                
                // Interaction to Next Paint (newer metric)
                INP: window._webVitals?.INP || null,
                
                // Thresholds for reference
                thresholds: {
                    LCP: { good: 2500, needsImprovement: 4000 },
                    FID: { good: 100, needsImprovement: 300 },
                    CLS: { good: 0.1, needsImprovement: 0.25 },
                    FCP: { good: 1800, needsImprovement: 3000 },
                    TTFB: { good: 800, needsImprovement: 1800 }
                }
            };
        }''')
        
    async def _capture_navigation_timing(self, page) -> Dict[str, Any]:
        """Capture navigation timing data."""
        return await page.evaluate('''() => {
            const timing = performance.getEntriesByType('navigation')[0];
            if (!timing) return null;
            
            return {
                // DNS
                dnsDuration: timing.domainLookupEnd - timing.domainLookupStart,
                
                // TCP Connection
                connectDuration: timing.connectEnd - timing.connectStart,
                
                // SSL
                sslDuration: timing.connectEnd > timing.secureConnectionStart ? 
                            timing.connectEnd - timing.secureConnectionStart : 0,
                
                // Request/Response
                requestDuration: timing.responseStart - timing.requestStart,
                responseDuration: timing.responseEnd - timing.responseStart,
                
                // DOM Processing
                domInteractive: timing.domInteractive - timing.responseEnd,
                domContentLoaded: timing.domContentLoadedEventEnd - timing.domContentLoadedEventStart,
                domComplete: timing.domComplete - timing.domInteractive,
                
                // Load Event
                loadEventDuration: timing.loadEventEnd - timing.loadEventStart,
                
                // Total time
                totalTime: timing.loadEventEnd - timing.fetchStart,
                
                // Raw timings
                raw: {
                    fetchStart: timing.fetchStart,
                    responseEnd: timing.responseEnd,
                    domInteractive: timing.domInteractive,
                    domContentLoadedEventEnd: timing.domContentLoadedEventEnd,
                    loadEventEnd: timing.loadEventEnd
                }
            };
        }''')
        
    async def _capture_resource_timing(self, page) -> List[Dict[str, Any]]:
        """Capture resource loading timing."""
        return await page.evaluate('''() => {
            const resources = performance.getEntriesByType('resource');
            
            // Group by type and get summary
            const byType = {};
            const detailed = [];
            
            resources.forEach(resource => {
                const type = resource.initiatorType;
                if (!byType[type]) {
                    byType[type] = {
                        count: 0,
                        totalDuration: 0,
                        totalSize: 0,
                        cached: 0
                    };
                }
                
                byType[type].count++;
                byType[type].totalDuration += resource.duration;
                byType[type].totalSize += resource.transferSize || 0;
                if (resource.transferSize === 0 && resource.duration > 0) {
                    byType[type].cached++;
                }
                
                // Keep detailed info for slow resources
                if (resource.duration > 100) {
                    detailed.push({
                        name: resource.name,
                        type: type,
                        duration: Math.round(resource.duration),
                        size: resource.transferSize,
                        cached: resource.transferSize === 0,
                        timing: {
                            dns: resource.domainLookupEnd - resource.domainLookupStart,
                            connect: resource.connectEnd - resource.connectStart,
                            ssl: resource.secureConnectionStart > 0 ? 
                                resource.connectEnd - resource.secureConnectionStart : 0,
                            request: resource.responseStart - resource.requestStart,
                            response: resource.responseEnd - resource.responseStart
                        }
                    });
                }
            });
            
            return {
                summary: byType,
                totalResources: resources.length,
                slowResources: detailed.sort((a, b) => b.duration - a.duration).slice(0, 10)
            };
        }''')
        
    async def _capture_paint_timing(self, page) -> Dict[str, Any]:
        """Capture paint timing metrics."""
        return await page.evaluate('''() => {
            const paintEntries = performance.getEntriesByType('paint');
            const paintTiming = {};
            
            paintEntries.forEach(entry => {
                paintTiming[entry.name] = entry.startTime;
            });
            
            return paintTiming;
        }''')
        
    async def _capture_memory_usage(self, page) -> Dict[str, Any]:
        """Capture memory usage if available."""
        return await page.evaluate('''() => {
            if (!performance.memory) return null;
            
            return {
                usedJSHeapSize: Math.round(performance.memory.usedJSHeapSize / 1048576), // MB
                totalJSHeapSize: Math.round(performance.memory.totalJSHeapSize / 1048576), // MB
                jsHeapSizeLimit: Math.round(performance.memory.jsHeapSizeLimit / 1048576), // MB
                heapUsagePercent: (performance.memory.usedJSHeapSize / performance.memory.jsHeapSizeLimit * 100).toFixed(2)
            };
        }''')
        
    async def _capture_long_tasks(self, page) -> List[Dict[str, Any]]:
        """Capture long tasks that block the main thread."""
        return await page.evaluate('''() => {
            // Check if we've been observing long tasks
            if (!window._longTasks) {
                window._longTasks = [];
                
                // Start observing
                new PerformanceObserver((list) => {
                    for (const entry of list.getEntries()) {
                        window._longTasks.push({
                            startTime: entry.startTime,
                            duration: entry.duration,
                            name: entry.name
                        });
                    }
                }).observe({ entryTypes: ['longtask'] });
            }
            
            return window._longTasks;
        }''')
        
    async def _capture_js_heap(self, page) -> Dict[str, Any]:
        """Capture JavaScript heap snapshot summary."""
        # Note: Full heap snapshot would be too large
        # This captures summary information
        return await page.evaluate('''() => {
            if (!performance.measureUserAgentSpecificMemory) return null;
            
            try {
                // This is an experimental API
                return performance.measureUserAgentSpecificMemory();
            } catch (e) {
                return null;
            }
        }''')
        
    async def _estimate_frame_rate(self, page) -> Dict[str, Any]:
        """Estimate current frame rate."""
        return await page.evaluate('''() => {
            let frameCount = 0;
            let lastTime = performance.now();
            const samples = [];
            
            function measureFrame() {
                const currentTime = performance.now();
                const delta = currentTime - lastTime;
                
                if (delta > 0) {
                    const fps = 1000 / delta;
                    samples.push(fps);
                }
                
                lastTime = currentTime;
                frameCount++;
                
                if (frameCount < 60) {
                    requestAnimationFrame(measureFrame);
                }
            }
            
            // Start measurement
            requestAnimationFrame(measureFrame);
            
            // Wait for completion
            return new Promise(resolve => {
                setTimeout(() => {
                    const avgFps = samples.reduce((a, b) => a + b, 0) / samples.length;
                    const minFps = Math.min(...samples);
                    const maxFps = Math.max(...samples);
                    
                    resolve({
                        average: Math.round(avgFps),
                        min: Math.round(minFps),
                        max: Math.round(maxFps),
                        samples: samples.length
                    });
                }, 1000);
            });
        }''')
        
    def analyze_performance(self) -> Dict[str, Any]:
        """Analyze captured performance metrics."""
        if not self.metrics:
            return {}
            
        latest = self.metrics[-1]
        web_vitals = latest.get('web_vitals', {})
        
        # Performance score calculation (simplified)
        score = 100
        issues = []
        
        # Check Core Web Vitals
        if web_vitals.get('LCP') and web_vitals['LCP'] > 2500:
            score -= 20
            issues.append(f"LCP is {web_vitals['LCP']:.0f}ms (target: <2500ms)")
            
        if web_vitals.get('FID') and web_vitals['FID'] > 100:
            score -= 15
            issues.append(f"FID is {web_vitals['FID']:.0f}ms (target: <100ms)")
            
        if web_vitals.get('CLS') and web_vitals['CLS'] > 0.1:
            score -= 15
            issues.append(f"CLS is {web_vitals['CLS']:.3f} (target: <0.1)")
            
        return {
            'score': max(0, score),
            'grade': 'Good' if score >= 90 else 'Needs Improvement' if score >= 50 else 'Poor',
            'issues': issues,
            'web_vitals': web_vitals,
            'recommendations': self._generate_recommendations(latest)
        }
        
    def _generate_recommendations(self, metrics: Dict[str, Any]) -> List[str]:
        """Generate performance recommendations."""
        recommendations = []
        
        # Check resource loading
        resources = metrics.get('resource_timing', {})
        if resources.get('slowResources'):
            recommendations.append("Optimize slow-loading resources")
            
        # Check memory usage
        memory = metrics.get('memory', {})
        if memory and float(memory.get('heapUsagePercent', 0)) > 80:
            recommendations.append("High memory usage detected - check for memory leaks")
            
        return recommendations
        
    def save_to_samba(self, test_id: str, samba_base: Path, local_fallback: Path) -> Dict[str, str]:
        """
        Save performance data to Samba share with local fallback.
        
        Args:
            test_id: Unique test identifier
            samba_base: Base path for Samba share  
            local_fallback: Local path if Samba unavailable
            
        Returns:
            Dictionary with paths to saved files
        """
        saved_files = {}
        
        # Create test-specific directory
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        test_dir = f"{test_id}_{timestamp}"
        
        # Try Samba first
        try:
            perf_dir = samba_base / test_dir / "performance"
            perf_dir.mkdir(parents=True, exist_ok=True)
            base_path = perf_dir
            using_samba = True
        except Exception as e:
            self.logger.warning(f"Samba unavailable: {e}, using local storage")
            perf_dir = local_fallback / test_dir / "performance"
            perf_dir.mkdir(parents=True, exist_ok=True)
            base_path = perf_dir
            using_samba = False
            
        # Save all metrics
        metrics_file = base_path / "metrics.json"
        with open(metrics_file, 'w') as f:
            json.dump(self.metrics, f, indent=2)
        saved_files['metrics'] = str(metrics_file)
        
        # Save analysis
        analysis = self.analyze_performance()
        analysis_file = base_path / "analysis.json"
        with open(analysis_file, 'w') as f:
            json.dump(analysis, f, indent=2)
        saved_files['analysis'] = str(analysis_file)
        
        # Create performance report
        report_file = base_path / "performance_report.txt"
        with open(report_file, 'w') as f:
            f.write(f"Performance Report for Test: {test_id}\n")
            f.write(f"{'=' * 60}\n\n")
            
            if analysis:
                f.write(f"Performance Score: {analysis['score']}/100 ({analysis['grade']})\n\n")
                
                if analysis.get('issues'):
                    f.write("Issues Found:\n")
                    for issue in analysis['issues']:
                        f.write(f"  - {issue}\n")
                    f.write("\n")
                    
                web_vitals = analysis.get('web_vitals', {})
                if web_vitals:
                    f.write("Core Web Vitals:\n")
                    f.write(f"  LCP: {web_vitals.get('LCP', 'N/A')}ms\n")
                    f.write(f"  FID: {web_vitals.get('FID', 'N/A')}ms\n") 
                    f.write(f"  CLS: {web_vitals.get('CLS', 'N/A')}\n")
                    f.write(f"  FCP: {web_vitals.get('FCP', 'N/A')}ms\n")
                    f.write(f"  TTFB: {web_vitals.get('TTFB', 'N/A')}ms\n")
                    
            f.write(f"\nStorage: {'Samba Share' if using_samba else 'Local Fallback'}\n")
            
        saved_files['report'] = str(report_file)
        
        self.logger.info(f"Performance data saved to: {base_path}")
        return saved_files
        
    def clear(self) -> None:
        """Clear all captured performance data."""
        self.metrics = []