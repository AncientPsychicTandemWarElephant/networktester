#!/usr/bin/env python3
"""
Quick status check of test results
"""
import json
import os
import time
from pathlib import Path
from datetime import datetime

def quick_status():
    results_path = Path("/srv/sambashare/WinTestLab/Results")
    queue_path = Path("/srv/sambashare/WinTestLab/TestQueue")
    
    print("=== QUICK STATUS CHECK ===")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Check directories
    print(f"Results dir exists: {results_path.exists()}")
    print(f"Queue dir exists: {queue_path.exists()}")
    
    if not results_path.exists():
        print("❌ No results directory found")
        return
    
    # Count files
    result_files = list(results_path.glob("*.json"))
    queue_files = list(queue_path.glob("*.json")) if queue_path.exists() else []
    
    print(f"Result files: {len(result_files)}")
    print(f"Queue files: {len(queue_files)}")
    
    if not result_files:
        print("📝 No test results found")
        return
    
    # Quick analysis
    passed = 0
    failed = 0
    latest_ts = 0
    recent_failures = []
    
    for file_path in result_files:
        try:
            with open(file_path, 'r') as f:
                result = json.load(f)
            
            test_id = result.get('test_config', {}).get('test_id', '')
            if '_' in test_id:
                try:
                    ts = int(test_id.split('_')[-1])
                    latest_ts = max(latest_ts, ts)
                except:
                    pass
            
            if result.get('result', {}).get('passed', False):
                passed += 1
            else:
                failed += 1
                # Track recent failures
                error = result.get('result', {}).get('error', 'Unknown error')
                test_type = result.get('test_config', {}).get('test_type', 'unknown')
                recent_failures.append(f"{test_type}: {error[:50]}")
        except Exception as e:
            print(f"Error reading {file_path.name}: {e}")
            failed += 1
    
    total = passed + failed
    pass_rate = (passed / total * 100) if total > 0 else 0
    
    print(f"\n=== RESULTS SUMMARY ===")
    print(f"Total: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Pass rate: {pass_rate:.1f}%")
    
    if latest_ts > 0:
        latest_time = datetime.fromtimestamp(latest_ts).strftime('%Y-%m-%d %H:%M:%S')
        print(f"Latest batch: {latest_time} (ts: {latest_ts})")
    
    if recent_failures:
        print(f"\n=== RECENT FAILURES (first 5) ===")
        for failure in recent_failures[:5]:
            print(f"❌ {failure}")
    
    # Status assessment
    print(f"\n=== STATUS ASSESSMENT ===")
    if pass_rate >= 80:
        print("🎯 TARGET ACHIEVED: Pass rate >= 80%")
    elif pass_rate >= 60:
        print("📈 GOOD PROGRESS: Getting close to target")
    elif pass_rate >= 40:
        print("⚠️ MODERATE ISSUES: Significant failures remain")
    else:
        print("🔴 MAJOR ISSUES: Most tests failing")
    
    if queue_files:
        print(f"⏳ {len(queue_files)} tests pending in queue")
    else:
        print("📭 No tests in queue")

if __name__ == "__main__":
    quick_status()