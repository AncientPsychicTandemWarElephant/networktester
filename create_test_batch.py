#!/usr/bin/env python3
"""
Create a new test batch with current timestamp
"""
import sys
import os
import time
from pathlib import Path
from datetime import datetime

# Add the WINTESTLAB directory to path
sys.path.append('/home/nicktrevean/PROJECTS/WINTESTLAB')

try:
    from seed_queue_loop import seed_once, TEST_MATRIX
    
    def create_test_batch():
        current_timestamp = int(time.time())
        queue_dir = Path("/srv/sambashare/WinTestLab/TestQueue")
        
        print(f"=== CREATING NEW TEST BATCH ===")
        print(f"Timestamp: {current_timestamp}")
        print(f"Time: {datetime.fromtimestamp(current_timestamp)}")
        
        try:
            queue_dir.mkdir(parents=True, exist_ok=True)
            
            url = "http://10.0.0.26:4004/tech-tree-from-working-latest.html"
            browsers = ["chromium"]
            
            seed_once(queue_dir, url, browsers)
            
            # Count created files
            queue_files = list(queue_dir.glob("*.json"))
            print(f"✅ Created {len(queue_files)} test files")
            print(f"📁 Queue: {queue_dir}")
            
            print(f"\nTest types created:")
            for name, cfg in TEST_MATRIX:
                print(f"  - {name}: {cfg}")
            
            return current_timestamp
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    if __name__ == "__main__":
        result = create_test_batch()
        if result:
            print(f"✅ Success: Created batch with timestamp {result}")
        else:
            print("❌ Failed to create test batch")

except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Cannot import seed_queue_loop module")