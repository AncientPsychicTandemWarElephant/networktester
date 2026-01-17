#!/usr/bin/env python3
import zipfile
import sys

zip_path = "/srv/sambashare/WinTestLab/Installer/WinTestLab_Final_v1.1.5.zip"

with zipfile.ZipFile(zip_path, 'r') as z:
    print(f"Contents of {zip_path}:")
    print("-" * 50)
    for info in z.filelist[:30]:  # Show first 30 files
        print(f"{info.filename:<50} {info.file_size:>10} bytes")