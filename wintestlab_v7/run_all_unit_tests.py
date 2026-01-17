#!/usr/bin/env python3
"""
Comprehensive Unit Test Runner for WinTestLab v7
Runs all unit tests for Days 6-9 and generates coverage report
"""

import unittest
import sys
import os
import json
from datetime import datetime
import importlib.util
from io import StringIO

# Add backend to path
sys.path.insert(0, '/home/nicktrevean/wintestlab_v7/backend')

# Test configuration
TEST_MODULES = [
    'backend.tests.test_day6_evidence_management',
    'backend.tests.test_day7_ml_analytics', 
    'backend.tests.test_day8_realtime_collaboration',
    'backend.tests.test_day9_cicd_integration'
]

class TestResults:
    """Track test results across all modules"""
    
    def __init__(self):
        self.total_tests = 0
        self.passed_tests = 0
        self.failed_tests = 0
        self.errors = 0
        self.skipped = 0
        self.module_results = {}
        self.failures = []
        self.start_time = None
        self.end_time = None
    
    def add_module_result(self, module_name, result):
        """Add results from a test module"""
        self.module_results[module_name] = {
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'skipped': len(result.skipped) if hasattr(result, 'skipped') else 0,
            'success': result.wasSuccessful()
        }
        
        self.total_tests += result.testsRun
        self.failed_tests += len(result.failures)
        self.errors += len(result.errors)
        self.skipped += len(result.skipped) if hasattr(result, 'skipped') else 0
        
        # Store failure details
        for test, traceback in result.failures:
            self.failures.append({
                'module': module_name,
                'test': str(test),
                'traceback': traceback
            })
        
        for test, traceback in result.errors:
            self.failures.append({
                'module': module_name,
                'test': str(test),
                'error': traceback
            })
    
    def get_pass_rate(self):
        """Calculate overall pass rate"""
        if self.total_tests == 0:
            return 0
        return ((self.total_tests - self.failed_tests - self.errors) / self.total_tests) * 100
    
    def generate_report(self):
        """Generate comprehensive test report"""
        duration = (self.end_time - self.start_time).total_seconds() if self.end_time else 0
        
        report = {
            'summary': {
                'total_tests': self.total_tests,
                'passed': self.total_tests - self.failed_tests - self.errors - self.skipped,
                'failed': self.failed_tests,
                'errors': self.errors,
                'skipped': self.skipped,
                'pass_rate': self.get_pass_rate(),
                'duration_seconds': duration,
                'start_time': self.start_time.isoformat() if self.start_time else None,
                'end_time': self.end_time.isoformat() if self.end_time else None
            },
            'modules': self.module_results,
            'failures': self.failures
        }
        
        return report


def print_header(text):
    """Print formatted header"""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70)


def print_module_header(module_name):
    """Print module test header"""
    print(f"\n{'─'*70}")
    print(f"  Testing: {module_name}")
    print(f"{'─'*70}")


def run_module_tests(module_path):
    """Run tests for a specific module"""
    module_name = module_path.split('.')[-1]
    print_module_header(module_name)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    try:
        # Import the test module
        module = importlib.import_module(module_path)
        
        # Load all tests from module
        suite.addTests(loader.loadTestsFromModule(module))
        
        # Run tests
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        # Print module summary
        print(f"\n  Module Summary:")
        print(f"    Tests Run: {result.testsRun}")
        print(f"    Failures: {len(result.failures)}")
        print(f"    Errors: {len(result.errors)}")
        print(f"    Success: {'✅' if result.wasSuccessful() else '❌'}")
        
        return result
        
    except ImportError as e:
        print(f"  ⚠️  Could not import module: {e}")
        return None
    except Exception as e:
        print(f"  ❌ Error running tests: {e}")
        return None


def generate_coverage_summary(test_results):
    """Generate test coverage summary"""
    print_header("Test Coverage Summary")
    
    # Calculate coverage by day
    coverage_by_day = {
        'Day 6 - Evidence Management': {
            'module': 'test_day6_evidence_management',
            'components': [
                'Evidence Service',
                'Remote Access Service', 
                'Evidence Validation',
                'Evidence API'
            ]
        },
        'Day 7 - ML Analytics': {
            'module': 'test_day7_ml_analytics',
            'components': [
                'ML Analytics Service',
                'Predictive Analytics',
                'ML Models',
                'Analytics API'
            ]
        },
        'Day 8 - Real-time Collaboration': {
            'module': 'test_day8_realtime_collaboration',
            'components': [
                'WebSocket Manager',
                'Collaboration Service',
                'Chat Service',
                'Notification Service',
                'Presence Tracking'
            ]
        },
        'Day 9 - CI/CD Integration': {
            'module': 'test_day9_cicd_integration',
            'components': [
                'CI/CD Integration Service',
                'Pipeline Service',
                'Job Queue Service',
                'Webhook Handlers',
                'Artifact Service'
            ]
        }
    }
    
    print("\n📊 Coverage by Sprint Day:\n")
    
    for day, info in coverage_by_day.items():
        module_result = test_results.module_results.get(info['module'], {})
        
        if module_result:
            tests_run = module_result.get('tests_run', 0)
            success = module_result.get('success', False)
            status = "✅ PASS" if success else "❌ FAIL"
            
            print(f"  {day}:")
            print(f"    Status: {status}")
            print(f"    Tests: {tests_run}")
            print(f"    Components Tested: {len(info['components'])}")
            for component in info['components']:
                print(f"      • {component}")
        else:
            print(f"  {day}: ⚠️  Not tested")
    
    print("\n" + "─"*70)


def main():
    """Main test runner"""
    print_header("WinTestLab v7 - Comprehensive Unit Test Suite")
    print("Testing all implemented features from Days 6-9")
    
    # Initialize results tracker
    results = TestResults()
    results.start_time = datetime.now()
    
    # Run tests for each module
    for module_path in TEST_MODULES:
        result = run_module_tests(module_path)
        if result:
            module_name = module_path.split('.')[-1]
            results.add_module_result(module_name, result)
    
    results.end_time = datetime.now()
    
    # Generate coverage summary
    generate_coverage_summary(results)
    
    # Print overall summary
    print_header("Overall Test Results")
    
    print(f"\n  📈 Test Statistics:")
    print(f"    Total Tests:    {results.total_tests}")
    print(f"    Passed:         {results.total_tests - results.failed_tests - results.errors - results.skipped}")
    print(f"    Failed:         {results.failed_tests}")
    print(f"    Errors:         {results.errors}")
    print(f"    Skipped:        {results.skipped}")
    print(f"    Pass Rate:      {results.get_pass_rate():.1f}%")
    print(f"    Duration:       {(results.end_time - results.start_time).total_seconds():.2f} seconds")
    
    # Module breakdown
    print(f"\n  📦 Module Breakdown:")
    for module, result in results.module_results.items():
        status = "✅" if result['success'] else "❌"
        print(f"    {status} {module}: {result['tests_run']} tests")
    
    # Show failures if any
    if results.failures:
        print(f"\n  ⚠️  Failed Tests:")
        for failure in results.failures[:5]:  # Show first 5 failures
            print(f"    • {failure['module']}: {failure['test']}")
        if len(results.failures) > 5:
            print(f"    ... and {len(results.failures) - 5} more")
    
    # Generate JSON report
    report = results.generate_report()
    report_path = '/home/nicktrevean/wintestlab_v7/unit_test_report.json'
    
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\n  📄 Detailed report saved to: {report_path}")
    
    # Final status
    print("\n" + "="*70)
    if results.get_pass_rate() == 100:
        print("  ✅ ALL TESTS PASSED! Excellent work!")
    elif results.get_pass_rate() >= 80:
        print(f"  ✅ Good coverage: {results.get_pass_rate():.1f}% tests passed")
    elif results.get_pass_rate() >= 60:
        print(f"  ⚠️  Moderate coverage: {results.get_pass_rate():.1f}% tests passed")
    else:
        print(f"  ❌ Low coverage: {results.get_pass_rate():.1f}% tests passed")
    print("="*70 + "\n")
    
    # Return exit code
    return 0 if results.failed_tests == 0 and results.errors == 0 else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)