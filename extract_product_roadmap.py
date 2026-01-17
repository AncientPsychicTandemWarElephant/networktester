#!/usr/bin/env python3
"""
Extract text content from the Product Road Map Word document
"""

import os
import sys
from pathlib import Path

try:
    from docx import Document
except ImportError:
    print("python-docx library not installed. Installing...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-docx"])
    from docx import Document

def extract_docx_content(file_path):
    """Extract all text content from a Word document"""
    try:
        # Load the document
        doc = Document(file_path)
        
        # Extract all paragraphs
        content = []
        
        # Get document title/headers
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:
                content.append(text)
        
        # Also extract content from tables if any
        for table in doc.tables:
            content.append("\n--- TABLE ---")
            for row in table.rows:
                row_data = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    row_data.append(cell_text)
                content.append(" | ".join(row_data))
            content.append("--- END TABLE ---\n")
        
        return "\n".join(content)
    
    except Exception as e:
        return f"Error reading document: {str(e)}"

def main():
    # Path to the Word document
    docx_path = "/srv/sambashare/CLAUDETECHMAP/Feed data/10 008 001 Product Road Map.docx"
    
    if not os.path.exists(docx_path):
        print(f"Error: File not found at {docx_path}")
        return
    
    print(f"Extracting content from: {docx_path}")
    print("=" * 80)
    
    # Extract content
    content = extract_docx_content(docx_path)
    
    # Print the content
    print(content)
    
    # Optionally save to a text file
    output_path = "/home/nicktrevean/product_roadmap_extracted.txt"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("\n" + "=" * 80)
    print(f"Content also saved to: {output_path}")

if __name__ == "__main__":
    main()