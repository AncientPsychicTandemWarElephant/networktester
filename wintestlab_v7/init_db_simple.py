#!/usr/bin/env python3
"""
Simple database initialization script for WinTestLab v7
Initializes SQLite database with all migrations applied
"""

import sqlite3
import os
from pathlib import Path


def init_database():
    """Initialize the SQLite database with all migrations"""
    
    # Create database directory if it doesn't exist
    db_dir = Path("database")
    db_dir.mkdir(exist_ok=True)
    
    # Database path
    db_path = db_dir / "wintestlab.db"
    
    # Remove existing database if it exists
    if db_path.exists():
        print(f"Removing existing database: {db_path}")
        db_path.unlink()
    
    print(f"Creating new database: {db_path}")
    
    # Connect to SQLite database (creates file if it doesn't exist)
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Enable WAL mode first (before any transactions)
    cursor.execute("PRAGMA journal_mode=WAL")
    
    try:
        # Use the complete schema file
        schema_path = Path("database/scripts/schema.sql")
        if schema_path.exists():
            print(f"Applying complete schema: {schema_path}")
            with open(schema_path, 'r') as f:
                schema_sql = f.read()
            
            # Split by semicolon and execute each statement
            statements = schema_sql.split(';')
            for statement in statements:
                statement = statement.strip()
                if statement and not statement.startswith('PRAGMA journal_mode'):
                    try:
                        cursor.execute(statement)
                    except sqlite3.OperationalError as e:
                        if "wal mode" in str(e).lower() or "already exists" in str(e).lower():
                            continue  # Skip WAL mode commands and existing objects
                        else:
                            print(f"Warning: {e}")
                            continue
        else:
            print("Error: Schema file not found")
            return False
            
        # Apply Day 4 reporting extensions
        day4_migration = Path("database/migrations/004_reporting_analytics.sql")
        if day4_migration.exists():
            print(f"Applying Day 4 migration: {day4_migration}")
            with open(day4_migration, 'r') as f:
                migration_sql = f.read()
            
            statements = migration_sql.split(';')
            for statement in statements:
                statement = statement.strip()
                if statement and not statement.startswith('PRAGMA'):
                    try:
                        cursor.execute(statement)
                    except sqlite3.OperationalError as e:
                        if "already exists" in str(e).lower():
                            continue
                        else:
                            print(f"Warning: {e}")
                            continue
        
        # Add some initial test data
        print("Adding initial test data...")
        
        # Test plan data (using correct schema table names)
        cursor.execute("""
            INSERT OR REPLACE INTO test_plans (id, name, description, test_type, status, created_by) 
            VALUES (1, 'Day 4 Integration Tests', 'Comprehensive integration testing suite', 'INTEGRATION', 'active', 1)
        """)
        
        # Test case data
        cursor.execute("""
            INSERT OR REPLACE INTO test_cases (id, test_plan_id, name, description, steps, expected_results, created_by)
            VALUES (1, 1, 'API Health Check', 'Verify all Day 4 APIs are responding', 
                   '["Check reports API", "Check analytics API", "Check dashboard API"]',
                   '["All APIs return 200 status", "Response data is valid"]', 1)
        """)
        
        # Test execution data
        cursor.execute("""
            INSERT OR REPLACE INTO test_executions (id, test_plan_id, status, trigger_type, 
                                                   started_at, completed_at, duration_ms, executed_by)
            VALUES (1, 1, 'completed', 'manual', 
                   datetime('now', '-1 day'), datetime('now', '-1 day', '+1 hour'), 
                   3600000, 1)
        """)
        
        # Test result data  
        cursor.execute("""
            INSERT OR REPLACE INTO test_results (id, execution_id, test_case_id, status, 
                                               duration_ms, started_at, completed_at)
            VALUES (1, 1, 1, 'passed', 5000, 
                   datetime('now', '-1 day'), datetime('now', '-1 day', '+5 seconds'))
        """)
        
        # Commit all changes
        conn.commit()
        print("✅ Database initialized successfully!")
        
        # Verify tables were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = cursor.fetchall()
        
        print(f"📊 Created {len(tables)} tables:")
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
            count = cursor.fetchone()[0]
            print(f"  - {table[0]}: {count} rows")
            
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()
    
    return True


if __name__ == "__main__":
    success = init_database()
    exit(0 if success else 1)