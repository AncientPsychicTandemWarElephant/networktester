#!/usr/bin/env python3
"""
Check latest test results and create new test batch
"""
import os
import json
import time
from pathlib import Path
from datetime import datetime

def check_latest_results():
    results_path = Path("/srv/sambashare/WinTestLab/Results")
    
    if not results_path.exists():
        print(f"Results directory does not exist: {results_path}")
        return None, None, None
    
    # Get all result files
    result_files = list(results_path.glob("*.json"))
    
    if not result_files:
        print("No test result files found")
        return 0, 0, 0
    
    print(f"Found {len(result_files)} result files")
    
    passed_count = 0
    failed_count = 0
    latest_timestamp = 0
    
    # Analyze results
    for file_path in result_files:
        try:
            with open(file_path, 'r') as f:
                result = json.load(f)
                
            test_config = result.get('test_config', {})
            test_id = test_config.get('test_id', '')
            browser = result.get('browser', 'unknown')
            passed = result.get('result', {}).get('passed', False)
            
            # Extract timestamp from test_id (format: testname_timestamp)
            if '_' in test_id:
                try:
                    timestamp = int(test_id.split('_')[-1])
                    latest_timestamp = max(latest_timestamp, timestamp)
                except ValueError:
                    pass
            
            if passed:
                passed_count += 1
            else:
                failed_count += 1
                # Show failure details
                error_msg = result.get('result', {}).get('error', 'Unknown error')
                print(f"FAILED: {test_id} [{browser}] - {error_msg}")
        
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            failed_count += 1
    
    total = passed_count + failed_count
    pass_rate = (passed_count / total * 100) if total > 0 else 0
    
    print(f"\n=== LATEST TEST RESULTS ===")
    print(f"Total tests: {total}")
    print(f"Passed: {passed_count}")
    print(f"Failed: {failed_count}")
    print(f"Pass rate: {pass_rate:.1f}%")
    print(f"Latest timestamp: {latest_timestamp} ({datetime.fromtimestamp(latest_timestamp) if latest_timestamp > 0 else 'Unknown'})")
    
    return passed_count, failed_count, latest_timestamp

def create_new_test_batch():
    """Create a new test batch with current timestamp"""
    current_time = int(time.time())
    print(f"\n=== CREATING NEW TEST BATCH ===")
    print(f"New timestamp: {current_time} ({datetime.fromtimestamp(current_time)})")
    
    # Import and use the seed function
    import sys
    sys.path.append('/home/nicktrevean/PROJECTS/WINTESTLAB')
    
    try:
        from seed_queue_loop import seed_once
        queue_dir = Path("/srv/sambashare/WinTestLab/TestQueue")
        url = "http://10.0.0.26:4004/tech-tree-from-working-latest.html"
        browsers = ["chromium"]
        
        seed_once(queue_dir, url, browsers)
        print(f"Created new test batch in {queue_dir}")
        return current_time
    except Exception as e:
        print(f"Error creating test batch: {e}")
        return None

if __name__ == "__main__":
    # Check current results
    passed, failed, latest_ts = check_latest_results()
    
    # Create new test batch
    new_ts = create_new_test_batch()
    
    # Wait a moment and check for test queue
    time.sleep(2)
    queue_path = Path("/srv/sambashare/WinTestLab/TestQueue")
    if queue_path.exists():
        queue_files = list(queue_path.glob("*.json"))
        print(f"Test queue has {len(queue_files)} pending tests")