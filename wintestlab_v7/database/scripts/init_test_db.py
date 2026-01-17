#!/usr/bin/env python3
"""
Simple test database initialization for Day 4 migration testing
"""

import sqlite3
import os
from pathlib import Path

def create_test_database():
    """Create a minimal test database for migration testing"""
    
    # Create database in project root
    db_path = Path(__file__).parent.parent.parent / "wintestlab.db"
    
    print(f"Creating test database at: {db_path}")
    
    # Remove existing database if it exists
    if db_path.exists():
        os.remove(db_path)
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Enable foreign keys and optimizations
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute("PRAGMA journal_mode = WAL")
    
    # Create minimal required tables for migration testing
    
    # System config table (required for migrations)
    cursor.execute("""
        CREATE TABLE system_config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            description TEXT,
            updated_by INTEGER,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Users table (referenced by reports)
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE,
            full_name TEXT,
            role TEXT NOT NULL DEFAULT 'user',
            is_active INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Test plans (needed for views)
    cursor.execute("""
        CREATE TABLE test_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            test_type TEXT NOT NULL,
            status TEXT DEFAULT 'draft',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Test cases (needed for views)
    cursor.execute("""
        CREATE TABLE test_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_plan_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            priority INTEGER DEFAULT 5,
            steps TEXT NOT NULL,
            expected_results TEXT NOT NULL,
            is_automated INTEGER DEFAULT 0,
            tags TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (test_plan_id) REFERENCES test_plans(id)
        )
    """)
    
    # Environments (needed for views)
    cursor.execute("""
        CREATE TABLE environments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            type TEXT NOT NULL,
            base_url TEXT,
            is_active INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Test executions (needed for views)
    cursor.execute("""
        CREATE TABLE test_executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_plan_id INTEGER NOT NULL,
            environment_id INTEGER,
            status TEXT NOT NULL,
            started_at DATETIME,
            completed_at DATETIME,
            duration_ms INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (test_plan_id) REFERENCES test_plans(id),
            FOREIGN KEY (environment_id) REFERENCES environments(id)
        )
    """)
    
    # Test results (needed for views)
    cursor.execute("""
        CREATE TABLE test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            execution_id INTEGER NOT NULL,
            test_case_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            duration_ms INTEGER,
            attempts INTEGER DEFAULT 1,
            error_message TEXT,
            started_at DATETIME,
            completed_at DATETIME,
            metadata TEXT,
            FOREIGN KEY (execution_id) REFERENCES test_executions(id),
            FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
        )
    """)
    
    # Browser sessions (needed for views)
    cursor.execute("""
        CREATE TABLE browser_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            execution_id INTEGER,
            browser_type TEXT NOT NULL,
            status TEXT,
            started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            closed_at DATETIME,
            FOREIGN KEY (execution_id) REFERENCES test_executions(id)
        )
    """)
    
    # Test artifacts (needed for views)
    cursor.execute("""
        CREATE TABLE test_artifacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            execution_id INTEGER,
            test_result_id INTEGER,
            artifact_type TEXT NOT NULL,
            name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_size INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (execution_id) REFERENCES test_executions(id),
            FOREIGN KEY (test_result_id) REFERENCES test_results(id)
        )
    """)
    
    # Performance metrics (needed for views)
    cursor.execute("""
        CREATE TABLE performance_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_result_id INTEGER NOT NULL,
            page_load_time_ms INTEGER,
            first_contentful_paint_ms INTEGER,
            time_to_interactive_ms INTEGER,
            largest_contentful_paint_ms INTEGER,
            cumulative_layout_shift REAL,
            first_input_delay_ms INTEGER,
            memory_usage_mb INTEGER,
            cpu_usage_percent REAL,
            network_requests_count INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (test_result_id) REFERENCES test_results(id)
        )
    """)
    
    # Defects table (if exists from Day 3)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS defects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'medium',
            status TEXT NOT NULL DEFAULT 'open',
            test_result_id INTEGER,
            test_case_id INTEGER,
            execution_id INTEGER,
            reported_by INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (test_result_id) REFERENCES test_results(id),
            FOREIGN KEY (test_case_id) REFERENCES test_cases(id),
            FOREIGN KEY (execution_id) REFERENCES test_executions(id),
            FOREIGN KEY (reported_by) REFERENCES users(id)
        )
    """)
    
    # Insert sample data for testing
    cursor.execute("INSERT INTO users (username, email, full_name, role) VALUES ('admin', 'admin@test.com', 'Admin User', 'admin')")
    cursor.execute("INSERT INTO environments (name, type, base_url) VALUES ('Test', 'development', 'http://localhost:3000')")
    cursor.execute("INSERT INTO test_plans (name, description, test_type) VALUES ('Sample Plan', 'Test plan for migration', 'E2E')")
    cursor.execute("INSERT INTO test_cases (test_plan_id, name, description, steps, expected_results, tags) VALUES (1, 'Sample Test', 'Sample test case', '[]', '[]', 'sample,test')")
    cursor.execute("INSERT INTO test_executions (test_plan_id, environment_id, status, started_at, completed_at, duration_ms) VALUES (1, 1, 'completed', datetime('now', '-1 hour'), datetime('now', '-30 minutes'), 1800000)")
    cursor.execute("INSERT INTO test_results (execution_id, test_case_id, status, duration_ms, attempts, completed_at) VALUES (1, 1, 'passed', 5000, 1, datetime('now', '-30 minutes'))")
    
    # Set initial configuration
    cursor.execute("INSERT INTO system_config (key, value, description) VALUES ('schema_version', '\"1.2.0\"', 'Current database schema version')")
    cursor.execute("INSERT INTO system_config (key, value, description) VALUES ('migration_001_applied', 'true', 'Initial schema migration')")
    cursor.execute("INSERT INTO system_config (key, value, description) VALUES ('migration_002_applied', 'true', 'Defects table migration')")
    cursor.execute("INSERT INTO system_config (key, value, description) VALUES ('migration_003_applied', 'true', 'Day 3 enhancements migration')")
    
    conn.commit()
    conn.close()
    
    print("✅ Test database created successfully!")
    print(f"Database location: {db_path}")
    print("Ready for Day 4 migration testing")

if __name__ == "__main__":
    create_test_database()