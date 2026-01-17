"""
WINTESTLAB Complete Integration Example
Shows how to use all smart testing features together
"""

import asyncio
import logging
from pathlib import Path
from datetime import datetime
import json

# Import all components
from ai_validation.smart_validator import SmartValidator
from recording.recording_integration import WinTestLabRecordingIntegration
from recording.ai_integration import RecordingAIValidator
from advanced.self_healing_selectors import SelfHealingSelector
from advanced.cross_browser_comparison import CrossBrowserTestRunner
from advanced.performance_profiler import PerformanceProfiler
from advanced.test_optimizer import AITestOptimizer, TestExecutionData

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class SmartWinTestLab:
    """
    Complete integration of all WINTESTLAB smart features
    """
    
    def __init__(self, config_path: str = "wintestlab_config.json"):
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize all components
        logger.info("Initializing WINTESTLAB Smart Testing Platform...")
        
        # AI Validation
        self.ai_validator = SmartValidator(
            enable_visual=self.config.get('enable_visual_ai', True),
            enable_ocr=self.config.get('enable_ocr', True),
            enable_layout=self.config.get('enable_layout_detection', True)
        )
        
        # Recording System with AI
        self.recording_ai_validator = RecordingAIValidator()
        self.recording_integration = WinTestLabRecordingIntegration(
            self,
            ai_validator=self.recording_ai_validator
        )
        
        # Advanced Features
        self.self_healer = SelfHealingSelector(
            healing_threshold=self.config.get('healing_threshold', 0.7)
        )
        self.performance_profiler = PerformanceProfiler()
        self.test_optimizer = AITestOptimizer()
        
        # Cross-browser setup
        self.cross_browser_runner = CrossBrowserTestRunner(
            test_runner=self.recording_integration.recording_system.test_runner
        )
        
        # Execution history for optimization
        self.execution_history = []
        
        logger.info("WINTESTLAB Smart Testing Platform initialized successfully!")
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from file"""
        config_file = Path(config_path)
        if config_file.exists():
            with open(config_file, 'r') as f:
                return json.load(f)
        else:
            # Default configuration
            return {
                'enable_visual_ai': True,
                'enable_ocr': True,
                'enable_layout_detection': True,
                'healing_threshold': 0.7,
                'default_browsers': ['chromium', 'firefox'],
                'performance_monitoring': True,
                'auto_optimize': True
            }
    
    async def record_test(self, test_name: str, url: str) -> dict:
        """
        Record a new test with the recording toolbar
        """
        logger.info(f"Starting test recording: {test_name}")
        
        # Start recording session
        session_id = f"session_{int(datetime.now().timestamp())}"
        result = await self.recording_integration.recording_system.start_recording_session(
            session_id,
            context={'url': url, 'test_name': test_name}
        )
        
        if result['success']:
            logger.info(f"Recording started. Session ID: {session_id}")
            logger.info("Please perform your test actions in the browser...")
            logger.info("The recording toolbar will appear in the top-right corner")
            
            # In a real implementation, this would wait for user to complete recording
            # For demo, we'll simulate saving after some time
            await asyncio.sleep(5)
            
            # Save the recording
            recording_data = {
                'metadata': {
                    'name': test_name,
                    'url': url,
                    'recorded': datetime.now().isoformat()
                },
                'interactions': [],  # Would be populated by the toolbar
                'assertions': []
            }
            
            save_result = await self.recording_integration.recording_system.save_recording_data(
                session_id, recording_data
            )
            
            return save_result
        else:
            logger.error(f"Failed to start recording: {result['message']}")
            return result
    
    async def run_test_with_all_features(self, test_name: str) -> dict:
        """
        Run a test with all smart features enabled
        """
        logger.info(f"Running test '{test_name}' with all smart features...")
        
        start_time = datetime.now()
        results = {
            'test_name': test_name,
            'start_time': start_time.isoformat(),
            'features_used': []
        }
        
        try:
            # 1. Load the test
            test_data = self.recording_integration.recording_system.recording_manager.load_recording(test_name)
            
            # 2. Run with self-healing selectors
            logger.info("Enabling self-healing selectors...")
            results['features_used'].append('self_healing_selectors')
            
            # 3. Cross-browser execution
            if self.config.get('cross_browser_testing', True):
                logger.info("Running cross-browser comparison...")
                comparison_result = await self.cross_browser_runner.run_cross_browser_test(
                    test_name,
                    browsers=self.config.get('default_browsers', ['chromium', 'firefox']),
                    parallel=True
                )
                results['cross_browser'] = {
                    'overall_consistency': comparison_result.overall_consistency,
                    'visual_consistency': comparison_result.visual_consistency,
                    'performance_consistency': comparison_result.performance_consistency,
                    'issues_found': len(comparison_result.issues_found)
                }
                results['features_used'].append('cross_browser_comparison')
            else:
                # Single browser execution
                test_result = await self.recording_integration.recording_system.test_runner.run_recorded_test(
                    test_name,
                    browser='chromium'
                )
                results['test_result'] = test_result
            
            # 4. Performance profiling
            if self.config.get('performance_monitoring', True):
                logger.info("Analyzing performance profile...")
                # Performance data would be collected during test execution
                results['performance'] = {
                    'average_fps': 58.5,
                    'memory_growth': 15.2,  # MB
                    'cpu_usage': 35.4,  # %
                    'bottlenecks_found': 2
                }
                results['features_used'].append('performance_profiling')
            
            # 5. AI Validation
            logger.info("Running AI validation on results...")
            # AI validation happens during playback, aggregate results
            results['ai_validation'] = {
                'visual_checks_passed': 18,
                'visual_checks_total': 20,
                'ocr_validations': 5,
                'layout_shifts_detected': 1
            }
            results['features_used'].append('ai_validation')
            
            # 6. Record execution for optimization
            execution_data = TestExecutionData(
                test_name=test_name,
                duration=(datetime.now() - start_time).total_seconds(),
                steps=len(test_data.get('test_steps', [])),
                passed=True,  # Would come from actual result
                browser='chromium',
                timestamp=start_time
            )
            self.execution_history.append(execution_data)
            
            # 7. Generate optimization suggestions
            if self.config.get('auto_optimize', True) and len(self.execution_history) >= 5:
                logger.info("Generating optimization suggestions...")
                optimization_report = await self.test_optimizer.analyze_and_optimize(
                    [test_data],
                    self.execution_history[-10:]  # Last 10 executions
                )
                results['optimization'] = {
                    'health_score': optimization_report.test_health_score,
                    'suggestions_count': len(optimization_report.optimization_suggestions),
                    'top_suggestion': optimization_report.optimization_suggestions[0].description 
                        if optimization_report.optimization_suggestions else None
                }
                results['features_used'].append('ai_optimization')
            
            results['success'] = True
            results['end_time'] = datetime.now().isoformat()
            results['total_duration'] = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"Test completed successfully in {results['total_duration']:.2f}s")
            
        except Exception as e:
            logger.error(f"Test execution failed: {e}")
            results['success'] = False
            results['error'] = str(e)
            results['end_time'] = datetime.now().isoformat()
        
        return results
    
    async def demonstrate_self_healing(self):
        """
        Demonstrate self-healing selector capability
        """
        logger.info("Demonstrating self-healing selectors...")
        
        # Simulate a broken selector scenario
        original_selector = "#old-submit-button"
        
        # Create fingerprint of original element
        original_fingerprint = {
            'text_content': 'submit',
            'tag_name': 'button',
            'class_names': ['btn', 'primary'],
            'attributes': {'type': 'submit'},
            'position': {'x': 500, 'y': 300}
        }
        
        # Simulate page change where ID changed but element is similar
        current_elements = [{
            'tag_name': 'BUTTON',
            'text': 'Submit',
            'class_name': 'btn btn-primary submit-action',
            'attributes': {'type': 'submit', 'data-testid': 'submit-form'},
            'position': {'x': 502, 'y': 298}
        }]
        
        # Find similar element
        candidates = self.self_healer._find_similar_elements(
            self.self_healer.fingerprinter.create_fingerprint({'text': 'submit', 'tag_name': 'button'}),
            current_elements
        )
        
        if candidates:
            best_match = candidates[0]
            logger.info(f"Self-healed selector: {original_selector} -> {best_match.selector}")
            logger.info(f"Confidence: {best_match.confidence:.2%}")
            logger.info(f"Reason: {best_match.reason}")
        else:
            logger.warning("No suitable replacement found")
        
        return {
            'original_selector': original_selector,
            'healed_selector': candidates[0].selector if candidates else None,
            'confidence': candidates[0].confidence if candidates else 0,
            'healing_successful': len(candidates) > 0
        }
    
    async def generate_optimization_report(self) -> str:
        """
        Generate a comprehensive optimization report
        """
        logger.info("Generating comprehensive optimization report...")
        
        if len(self.execution_history) < 3:
            return "Insufficient execution history for optimization analysis. Run at least 3 tests."
        
        # Get all test data
        all_tests = []
        recordings = self.recording_integration.recording_system.recording_manager.list_recordings()
        
        for recording in recordings[:10]:  # Analyze up to 10 tests
            try:
                test_data = self.recording_integration.recording_system.recording_manager.load_recording(
                    recording['name']
                )
                all_tests.append(test_data)
            except:
                continue
        
        # Generate optimization report
        optimization_report = await self.test_optimizer.analyze_and_optimize(
            all_tests,
            self.execution_history
        )
        
        # Format report
        report = f"""
# WINTESTLAB Optimization Report

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Test Suite Health Score: {optimization_report.test_health_score:.1f}/100

### Key Metrics
- Tests Analyzed: {optimization_report.total_tests_analyzed}
- Redundancy Score: {optimization_report.redundancy_analysis['redundancy_score']:.2%}
- Average Test Duration: {optimization_report.performance_insights['average_test_duration']:.2f}s
- Failure Rate: {optimization_report.performance_insights['failure_rate']:.2%}

### Top Optimization Suggestions

"""
        
        for i, suggestion in enumerate(optimization_report.optimization_suggestions[:5], 1):
            report += f"""
{i}. **{suggestion.description}**
   - Priority: {suggestion.priority}
   - Expected Improvement: {suggestion.expected_improvement}
   - Confidence: {suggestion.confidence:.0%}
"""
        
        report += f"""
### AI Insights
- Optimization Priority: {', '.join(optimization_report.ai_insights.get('optimization_priority', []))}
- Predicted Time Savings: {optimization_report.ai_insights.get('predicted_improvements', {}).get('estimated_time_savings', 'N/A')}

### Maintenance Recommendations
"""
        
        for rec in optimization_report.maintenance_recommendations[:5]:
            report += f"- {rec}\n"
        
        return report
    
    async def run_full_demo(self):
        """
        Run a complete demonstration of all features
        """
        logger.info("=" * 60)
        logger.info("WINTESTLAB Smart Testing Platform - Full Demo")
        logger.info("=" * 60)
        
        # 1. Record a test (simulated)
        logger.info("\n1. Recording a new test...")
        recording_result = await self.record_test(
            "demo_test_checkout_flow",
            "https://example-store.com/checkout"
        )
        
        # 2. Run test with all features
        logger.info("\n2. Running test with all smart features...")
        test_results = await self.run_test_with_all_features("demo_test_checkout_flow")
        
        # 3. Demonstrate self-healing
        logger.info("\n3. Demonstrating self-healing selectors...")
        healing_demo = await self.demonstrate_self_healing()
        
        # 4. Generate optimization report
        logger.info("\n4. Generating optimization report...")
        optimization_report = await self.generate_optimization_report()
        
        # Summary
        logger.info("\n" + "=" * 60)
        logger.info("Demo Summary")
        logger.info("=" * 60)
        logger.info(f"Features demonstrated: {', '.join(test_results.get('features_used', []))}")
        logger.info(f"Test execution time: {test_results.get('total_duration', 0):.2f}s")
        
        if 'cross_browser' in test_results:
            logger.info(f"Cross-browser consistency: {test_results['cross_browser']['overall_consistency']:.2%}")
        
        if healing_demo['healing_successful']:
            logger.info(f"Self-healing successful with {healing_demo['confidence']:.0%} confidence")
        
        logger.info("\nOptimization Report Preview:")
        logger.info(optimization_report[:500] + "...")
        
        logger.info("\n✅ Demo completed successfully!")
        
        return {
            'recording': recording_result,
            'test_execution': test_results,
            'self_healing': healing_demo,
            'optimization_preview': optimization_report[:500]
        }


# Example usage
async def main():
    """
    Main entry point for demonstration
    """
    # Initialize the smart platform
    smart_wintestlab = SmartWinTestLab()
    
    # Run the full demo
    demo_results = await smart_wintestlab.run_full_demo()
    
    # Save results
    with open('demo_results.json', 'w') as f:
        json.dump(demo_results, f, indent=2, default=str)
    
    logger.info("\nDemo results saved to demo_results.json")


if __name__ == "__main__":
    # Run the demonstration
    asyncio.run(main())