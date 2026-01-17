#!/usr/bin/env python3
import zipfile
import os

# Create ZIP for v2.0
zip_filename = "WinTestLab_Final_v2.0.zip"
source_dir = "/home/nicktrevean/WinTestLab_v2.0_Package"

print(f"Creating {zip_filename}...")

with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(source_dir):
        for file in files:
            file_path = os.path.join(root, file)
            arcname = os.path.relpath(file_path, source_dir)
            print(f"  Adding: {arcname}")
            zipf.write(file_path, arcname)

print(f"\n✅ Created {zip_filename}")
print(f"📦 Size: {os.path.getsize(zip_filename) / 1024:.1f} KB")