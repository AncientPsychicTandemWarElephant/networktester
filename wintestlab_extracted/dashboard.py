#!/usr/bin/env python3
"""
WinTestLab Dashboard - Shows current testing status
"""
import json
import os
from pathlib import Path
from datetime import datetime, timedelta
from collections import Counter, defaultdict

def get_dashboard_status():
    base_path = Path("/srv/sambashare/WinTestLab")
    
    # Count files in different states
    queue_count = len(list((base_path / "TestQueue").glob("*.json")))
    inprog_count = len(list((base_path / "InProgress").glob("*.json")))  
    completed_count = len(list((base_path / "Completed").glob("*.json")))
    
    # Analyze recent results
    results_path = base_path / "Results"
    recent_results = []
    test_type_stats = Counter()
    browser_stats = Counter()
    pass_fail_stats = Counter()
    
    if results_path.exists():
        # Get results from last 24 hours
        cutoff = datetime.now() - timedelta(hours=24)
        
        for result_file in results_path.glob("*.json"):
            try:
                if result_file.stat().st_mtime < cutoff.timestamp():
                    continue
                    
                with open(result_file, 'r') as f:
                    result = json.load(f)
                    
                test_config = result.get('test_config', {})
                test_result = result.get('result', {})
                
                test_type = test_config.get('test_type', 'unknown')
                case = test_config.get('case', '')
                if case:
                    test_type = f"{test_type}_{case}"
                
                browser = result.get('browser', 'unknown')
                passed = test_result.get('passed', False)
                
                test_type_stats[test_type] += 1
                browser_stats[browser] += 1
                pass_fail_stats['passed' if passed else 'failed'] += 1
                
                recent_results.append({
                    'timestamp': result.get('timestamp', ''),
                    'test_type': test_type,
                    'browser': browser,
                    'passed': passed,
                    'file': result_file.name
                })
                
            except Exception as e:
                continue
    
    # Sort recent results by timestamp
    recent_results.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
    
    print("="*80)
    print(f"WINTESTLAB CONTINUOUS E2E TESTING DASHBOARD")
    print(f"Generated: {datetime.now().isoformat()}")
    print("="*80)
    
    print("\nSYSTEM STATUS:")
    print(f"  Queue: {queue_count} tests waiting")
    print(f"  In Progress: {inprog_count} tests running") 
    print(f"  Completed: {completed_count} tests finished")
    
    print(f"\nLAST 24 HOURS RESULTS:")
    total_recent = sum(pass_fail_stats.values())
    if total_recent > 0:
        passed = pass_fail_stats.get('passed', 0)
        failed = pass_fail_stats.get('failed', 0)
        pass_rate = (passed / total_recent) * 100 if total_recent > 0 else 0
        
        print(f"  Total Tests: {total_recent}")
        print(f"  Passed: {passed} ({pass_rate:.1f}%)")
        print(f"  Failed: {failed} ({100-pass_rate:.1f}%)")
        
        print(f"\nTEST TYPES:")
        for test_type, count in test_type_stats.most_common():
            print(f"  {test_type}: {count}")
            
        print(f"\nBROWSERS:")
        for browser, count in browser_stats.most_common():
            print(f"  {browser}: {count}")
        
        print(f"\nRECENT TEST RESULTS (last 10):")
        for result in recent_results[:10]:
            status = "PASS" if result['passed'] else "FAIL"
            timestamp = result['timestamp'][:19] if result['timestamp'] else 'unknown'
            print(f"  {timestamp} | {result['test_type']:20} | {result['browser']:10} | {status}")
    else:
        print("  No results in last 24 hours")
    
    print("="*80)

if __name__ == "__main__":
    get_dashboard_status()
