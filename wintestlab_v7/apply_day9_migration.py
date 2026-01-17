#!/usr/bin/env python3
"""Apply Day 9 CI/CD migration to WinTestLab database"""

import sqlite3

def apply_migration():
    # Read migration file
    with open('database/migrations/009_cicd_integration.sql', 'r') as f:
        migration_sql = f.read()
    
    # Connect to database
    conn = sqlite3.connect('wintestlab.db')
    cursor = conn.cursor()
    
    # Apply migration
    try:
        cursor.executescript(migration_sql)
        conn.commit()
        print("✅ Day 9 CI/CD migration applied successfully!")
        
        # Verify tables were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'cicd_%' OR name LIKE 'pipeline_%' OR name LIKE 'job_%' OR name LIKE 'webhook_%' OR name LIKE 'build_%'")
        tables = cursor.fetchall()
        print(f"\nCreated {len(tables)} tables:")
        for table in tables:
            print(f"  - {table[0]}")
        
    except Exception as e:
        print(f"❌ Error applying migration: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    apply_migration()