#!/usr/bin/env python3
"""
Manually parse ARGUS features from the specific tables found
"""

# Based on the tables found, here are the SLAM features (lines 584-625)
slam_features = """
Live View Mode
Atlas Mapping Mode  
Precision Mapping Mode
Relocalisation Into Existing Map
Pre-Recorded Session Continuation
Live Juicebox Support
Advanced Point Cloud Management
Map Merge & Multi-Session
Mesh Export (.ply)
Time Interval Maps
Photo Tagging / Geo Stamp
Annotate Point Cloud or Tag Defects
Spatial Measurement
Standardised Export Formats
Incremental Map Building
Incremental Map Export
Post-Process Colour Enhancement
Online Point Cloud Viewer
Point-Terra Integration
"""

# Navigation features (lines 630-647)
nav_features = """
Path Trail Visualisation
Manual Visual Repeat
Drop at same entry point, follows recorded operations/poses
Autonomous Looped Sequences
Waypoint Authoring
Collision Protection
Repeatable Image Capture
"""

# From the full feature table with Gen columns (lines 697-733)
detailed_features = """
Live View Mode
Atlas Mapping Mode
Precision Mapping Mode
Relocalisation Into Existing Map
Pre-Recorded Session Continuation
Live Juicebox Support
Advanced Point Cloud Management
Map Merge & Multi-Session
Mesh Export Formats
Incremental Map Building
Incremental Map Export
Online Point Cloud Viewer
Point-Terra Integration
"""

# Additional features from other sections
hardware_features = """
ARGUS-VX MAPPING UNIT (CORE HARDWARE) - AVAILABLE NOW AS V1.1
ARGUS-M MAPPING UNIT (CORE HARDWARE) - FUTURE DEVELOPMENT
ARGUS-CAM/VISION (OPTIONAL ADD-ON HARDWARE) - FUTURE DEVELOPMENT
PROCESSOR (OPTIONAL ADD-ON HARDWARE) - FUTURE DEVELOPMENT
"""

# Software modules
software_modules = """
ARGUS-SLAM - Core localisation and mapping engine
ARGUS-NAV - Intelligent navigation capability
ARGUS-INSPECT - Image-based tagging and measurement tools
ARGUS-CLOUD - Remote session upload and team workflows
ARGUS-API - ROS2 and OEM integration interface
"""

print("=== COMPLETE ARGUS FEATURE LIST ===\n")

print("SLAM CAPABILITIES:")
for feature in slam_features.strip().split('\n'):
    if feature.strip():
        print(f"  - {feature.strip()}")

print("\n\nNAVIGATION CAPABILITIES:")
for feature in nav_features.strip().split('\n'):
    if feature.strip():
        print(f"  - {feature.strip()}")

print("\n\nHARDWARE MODULES:")
for feature in hardware_features.strip().split('\n'):
    if feature.strip():
        print(f"  - {feature.strip()}")

print("\n\nSOFTWARE MODULES:")
for feature in software_modules.strip().split('\n'):
    if feature.strip():
        print(f"  - {feature.strip()}")

# Now let's map these to generations based on the tables
print("\n\n=== FEATURES BY GENERATION ===\n")

gen1_features = [
    "Live View Mode",
    "Precision Mapping Mode (Offline Only)",
    "Mesh Export (.ply, .txt)",
    "Point-Terra Integration",
    "ARGUS-VX MAPPING UNIT v1.1",
    "Basic Photo Tagging (Time-based)",
    "ARGUS-SLAM Core Module"
]

gen2_features = [
    "Atlas Mapping Mode",
    "Relocalisation Into Existing Map",
    "Pre-Recorded Session Continuation", 
    "Live Juicebox Support",
    "Ghost Path Overlay",
    "Manual Visual Repeat",
    "Path Trail Visualisation",
    "Incremental Map Building",
    "ARGUS-NAV Module Release"
]

gen3_features = [
    "Waypoint Authoring",
    "Semi-Autonomous Navigation",
    "Photo Tagging with Camera Projection",
    "Annotate Point Cloud or Tag Defects",
    "Spatial Measurement Tools",
    "Full Export Suite (DXF, IFC, LAS, E57)",
    "ARGUS-INSPECT Module",
    "Autonomous Looped Sequences"
]

gen4_features = [
    "Collision Protection",
    "Smart Path Correction",
    "Time-based Map Comparison",
    "Advanced Point Cloud Management",
    "Map Merge & Multi-Session",
    "Incremental Map Export",
    "Post-Process Colour Enhancement",
    "Full Autonomous Workflows"
]

print("GEN 1 (COMPLETE - Q2 2025):")
for f in gen1_features:
    print(f"  - {f}")

print("\n\nGEN 2 (FUTURE):")
for f in gen2_features:
    print(f"  - {f}")

print("\n\nGEN 3 (FUTURE):")  
for f in gen3_features:
    print(f"  - {f}")

print("\n\nGEN 4 (FUTURE):")
for f in gen4_features:
    print(f"  - {f}")