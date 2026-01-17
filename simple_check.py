#!/usr/bin/env python3
import os
from pathlib import Path

# Check if directories exist
results_path = Path("/srv/sambashare/WinTestLab/Results")
queue_path = Path("/srv/sambashare/WinTestLab/TestQueue")

print("=== DIRECTORY STATUS ===")
print(f"Results dir exists: {results_path.exists()}")
if results_path.exists():
    result_files = list(results_path.glob("*.json"))
    print(f"Result files: {len(result_files)}")
    for f in result_files[:5]:  # Show first 5
        print(f"  - {f.name}")

print(f"Queue dir exists: {queue_path.exists()}")
if queue_path.exists():
    queue_files = list(queue_path.glob("*.json"))
    print(f"Queue files: {len(queue_files)}")
    for f in queue_files[:5]:  # Show first 5
        print(f"  - {f.name}")

print("\n=== PERMISSIONS ===")
print(f"Results dir readable: {os.access(results_path, os.R_OK) if results_path.exists() else 'N/A'}")
print(f"Queue dir writable: {os.access(queue_path, os.W_OK) if queue_path.exists() else 'N/A'}")