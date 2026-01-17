#!/usr/bin/env python3
"""
Extract ARGUS feature tables from the product roadmap
"""

def extract_argus_features():
    with open('/home/nicktrevean/product_roadmap_extracted.txt', 'r') as f:
        content = f.read()
    
    # Find all table sections
    tables = content.split('--- TABLE ---')
    
    # Look for ARGUS-related tables
    argus_tables = []
    
    for i, table in enumerate(tables):
        if 'ARGUS' in table and ('Gen 1' in table or 'Feature / Workflow' in table):
            argus_tables.append(table)
    
    # Print the ARGUS feature tables
    print("=== ARGUS GENERATION SUMMARY ===\n")
    
    # First, find the generation summary table
    for table in argus_tables:
        if 'Description: ARGUS Gen 1' in table:
            print("ARGUS GENERATIONS:")
            print(table)
            print("\n" + "="*80 + "\n")
            break
    
    # Then find the feature workflow tables
    print("=== ARGUS SLAM CAPABILITIES BY GENERATION ===\n")
    
    # Look for SLAM features table
    slam_found = False
    for i, table in enumerate(tables):
        if 'Feature / Workflow' in table and not slam_found:
            # Check if this is followed by ARGUS-related content
            if i + 1 < len(tables) and ('ARGUS-SLAM' in tables[i] or 'Live View Mode' in table):
                print("SLAM FEATURES:")
                print(table)
                slam_found = True
                print("\n" + "="*80 + "\n")
    
    # Look for Navigation features table  
    print("=== ARGUS NAVIGATION CAPABILITIES BY GENERATION ===\n")
    
    nav_found = False
    for i, table in enumerate(tables):
        if 'Feature / Workflow' in table and 'Ghost path' in table and not nav_found:
            print("NAVIGATION FEATURES:")
            print(table)
            nav_found = True
            print("\n" + "="*80 + "\n")

if __name__ == "__main__":
    extract_argus_features()