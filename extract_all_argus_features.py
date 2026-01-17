#!/usr/bin/env python3
"""
Extract ALL ARGUS features from the product roadmap with better parsing
"""

def extract_all_features():
    with open('/home/nicktrevean/product_roadmap_extracted.txt', 'r') as f:
        lines = f.readlines()
    
    print("=== SEARCHING FOR ALL ARGUS FEATURES ===\n")
    
    # Find tables with feature rows
    in_table = False
    table_content = []
    
    for i, line in enumerate(lines):
        if '--- TABLE ---' in line:
            if in_table and table_content:
                # Process the previous table
                process_table(table_content)
                table_content = []
            in_table = not in_table
        elif in_table:
            table_content.append(line)
    
def process_table(content):
    """Process a table to extract ARGUS-related features"""
    full_content = ''.join(content)
    
    # Check if this is an ARGUS-related table
    if 'ARGUS' not in full_content and 'Feature / Workflow' not in full_content:
        return
        
    # Look for specific ARGUS feature patterns
    if any(keyword in full_content for keyword in ['Live View Mode', 'Atlas Mapping', 'Precision Mapping', 
                                                   'Ghost path', 'Relocalisation', 'Robot pose',
                                                   'Point cloud', 'Export formats', 'Camera sync']):
        print("\n=== ARGUS FEATURE TABLE FOUND ===")
        
        # Try to extract feature names from the beginning of lines
        for line in content:
            line = line.strip()
            if line and '|' in line:
                # Try to extract the feature name (usually first part before |)
                parts = line.split('|')
                if len(parts) > 1:
                    feature = parts[0].strip()
                    # Skip header rows and empty features
                    if feature and feature not in ['Feature / Workflow', 'Module', 'Design Criteria', 'Feature', 'Mode']:
                        # Clean up the feature name
                        if not any(x in feature for x in ['✅', '❌', '🔸', 'END TABLE', '---']):
                            print(f"- {feature}")
                            # Also print the rest of the line for context
                            rest = ' | '.join(parts[1:]).strip()
                            if rest and not all(c in '| ' for c in rest):
                                print(f"  Details: {rest}")

# Also search for specific ARGUS-related text blocks
def find_argus_sections():
    with open('/home/nicktrevean/product_roadmap_extracted.txt', 'r') as f:
        content = f.read()
    
    print("\n\n=== ARGUS MODES AND WORKFLOWS ===")
    
    # Find the modes section
    if 'ARGUS MAPPING Workflows & Modes' in content:
        modes_start = content.find('ARGUS MAPPING Workflows & Modes')
        modes_section = content[modes_start:modes_start+2000]
        
        # Extract Live View Mode, Atlas Mapping, Precision Mapping descriptions
        for mode in ['Live View Mode', 'Atlas Mapping', 'Precision Mapping']:
            if mode in modes_section:
                print(f"\n{mode}:")
                # Try to extract the description

if __name__ == "__main__":
    extract_all_features()
    find_argus_sections()