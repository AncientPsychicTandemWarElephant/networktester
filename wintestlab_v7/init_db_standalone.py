#!/usr/bin/env python3
"""
WinTestLab v7.0 - Standalone Database Initialization
Creates SQLite database with complete schema without module dependencies
"""

import os
import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def create_wintestlab_database(database_path: str = None) -> bool:
    """Create WinTestLab SQLite database with complete schema"""
    
    try:
        # Set default database path in Windows AppData
        if database_path is None:
            if os.name == 'nt':  # Windows
                app_data = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab")
            else:  # Linux/Mac for development
                app_data = os.path.join(os.path.expanduser("~"), ".wintestlab")
            
            os.makedirs(app_data, exist_ok=True)
            database_path = os.path.join(app_data, "wintestlab.db")
        
        logger.info(f"Creating WinTestLab database at: {database_path}")
        
        # Ensure database directory exists
        os.makedirs(os.path.dirname(database_path), exist_ok=True)
        
        # Read and execute the schema SQL file
        schema_sql_path = Path(__file__).parent / "database" / "scripts" / "schema.sql"
        
        if schema_sql_path.exists():
            logger.info("Loading schema from schema.sql file")
            with open(schema_sql_path, 'r') as f:
                schema_sql = f.read()
        else:
            logger.info("Using embedded schema")
            schema_sql = get_embedded_schema()
        
        # Create database with schema
        with sqlite3.connect(database_path) as conn:
            # Execute schema
            conn.executescript(schema_sql)
            
            # Verify tables were created
            cursor = conn.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            
            tables = [row[0] for row in cursor.fetchall()]
            logger.info(f"Created {len(tables)} tables: {', '.join(tables)}")
            
            # Create sample data
            create_sample_data(conn)
            
        # Verify database
        verify_database(database_path)
        
        logger.info(f"✓ Database created successfully: {database_path}")
        return True
        
    except Exception as e:
        logger.error(f"✗ Database creation failed: {e}")
        return False

def get_embedded_schema() -> str:
    """Get the embedded database schema"""
    return """
-- WinTestLab v7.0 SQLite Schema (Embedded)
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;

-- User Management
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE,
    full_name TEXT,
    password_hash TEXT,
    role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    is_active INTEGER DEFAULT 1,
    last_login DATETIME,
    preferences TEXT DEFAULT '{}',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Test Plans (Projects)
CREATE TABLE test_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    test_type TEXT NOT NULL CHECK (test_type IN ('UNIT', 'INTEGRATION', 'E2E', 'PERFORMANCE')),
    status TEXT DEFAULT 'draft' CHECK (status IN ('draft', 'active', 'archived')),
    config TEXT DEFAULT '{}',
    tags TEXT,
    created_by INTEGER,
    updated_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    FOREIGN KEY (created_by) REFERENCES users(id),
    FOREIGN KEY (updated_by) REFERENCES users(id)
);

-- Test Cases
CREATE TABLE test_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_plan_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    priority INTEGER DEFAULT 5 CHECK (priority BETWEEN 1 AND 10),
    estimated_duration INTEGER,
    preconditions TEXT DEFAULT '{}',
    steps TEXT NOT NULL,
    expected_results TEXT NOT NULL,
    tags TEXT,
    is_automated INTEGER DEFAULT 0,
    created_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- Test Executions
CREATE TABLE test_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_plan_id INTEGER NOT NULL,
    environment_id INTEGER,
    status TEXT NOT NULL CHECK (status IN ('pending', 'running', 'completed', 'failed', 'cancelled')),
    trigger_type TEXT CHECK (trigger_type IN ('manual', 'scheduled', 'api')),
    started_at DATETIME,
    completed_at DATETIME,
    duration_ms INTEGER,
    config TEXT DEFAULT '{}',
    executed_by INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (test_plan_id) REFERENCES test_plans(id),
    FOREIGN KEY (executed_by) REFERENCES users(id)
);

-- Test Results
CREATE TABLE test_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER NOT NULL,
    test_case_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('passed', 'failed', 'skipped', 'error')),
    duration_ms INTEGER,
    attempts INTEGER DEFAULT 1,
    error_message TEXT,
    error_stack_trace TEXT,
    actual_results TEXT DEFAULT '{}',
    metadata TEXT DEFAULT '{}',
    started_at DATETIME,
    completed_at DATETIME,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
);

-- Environments
CREATE TABLE environments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('development', 'staging', 'production')),
    base_url TEXT,
    config TEXT DEFAULT '{}',
    is_active INTEGER DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- System Configuration
CREATE TABLE system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    description TEXT,
    updated_by INTEGER,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (updated_by) REFERENCES users(id)
);

-- Test Artifacts
CREATE TABLE test_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id INTEGER,
    test_result_id INTEGER,
    artifact_type TEXT NOT NULL CHECK (artifact_type IN ('screenshot', 'video', 'log', 'har', 'report')),
    name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_size INTEGER,
    mime_type TEXT,
    metadata TEXT DEFAULT '{}',
    retention_days INTEGER DEFAULT 30,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
    FOREIGN KEY (test_result_id) REFERENCES test_results(id)
);

-- Create indexes
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_test_plans_status ON test_plans(status) WHERE deleted_at IS NULL;
CREATE INDEX idx_test_cases_plan ON test_cases(test_plan_id);
CREATE INDEX idx_executions_status ON test_executions(status);
CREATE INDEX idx_executions_date ON test_executions(created_at DESC);
CREATE INDEX idx_results_execution ON test_results(execution_id);
CREATE INDEX idx_results_status ON test_results(status);

-- Create view for execution summary
CREATE VIEW execution_summary AS
SELECT 
    e.id,
    e.test_plan_id,
    tp.name as test_plan_name,
    e.status,
    COUNT(r.id) as total_tests,
    COUNT(CASE WHEN r.status = 'passed' THEN 1 END) as passed_tests,
    COUNT(CASE WHEN r.status = 'failed' THEN 1 END) as failed_tests,
    COUNT(CASE WHEN r.status = 'skipped' THEN 1 END) as skipped_tests,
    ROUND(AVG(r.duration_ms), 2) as avg_duration_ms,
    e.created_at,
    e.started_at,
    e.completed_at,
    e.duration_ms as total_duration_ms
FROM test_executions e
LEFT JOIN test_results r ON e.id = r.execution_id
LEFT JOIN test_plans tp ON e.test_plan_id = tp.id
GROUP BY e.id;

-- Auto-update triggers
CREATE TRIGGER users_updated_at 
AFTER UPDATE ON users
FOR EACH ROW
BEGIN
    UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER test_plans_updated_at 
AFTER UPDATE ON test_plans
FOR EACH ROW
BEGIN
    UPDATE test_plans SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;
"""

def create_sample_data(conn: sqlite3.Connection):
    """Create sample data for testing"""
    try:
        logger.info("Creating sample data...")
        
        # Create admin user
        conn.execute("""
            INSERT OR IGNORE INTO users (username, email, full_name, role) 
            VALUES ('admin', 'admin@wintestlab.local', 'Administrator', 'admin')
        """)
        
        # Create test user
        conn.execute("""
            INSERT OR IGNORE INTO users (username, email, full_name, role) 
            VALUES ('tester', 'tester@wintestlab.local', 'Test Engineer', 'user')
        """)
        
        # Create default environment
        conn.execute("""
            INSERT OR IGNORE INTO environments (name, type, base_url) 
            VALUES ('Local', 'development', 'http://localhost')
        """)
        
        # Create system configuration
        config_items = [
            ('app_version', '"1.0.0"', 'Application version'),
            ('default_browser', '"chromium"', 'Default browser for testing'),
            ('max_parallel_tests', '4', 'Maximum parallel test execution'),
            ('screenshot_on_failure', 'true', 'Take screenshot on test failure'),
            ('artifact_retention_days', '30', 'Default artifact retention period'),
            ('log_level', '"INFO"', 'Application log level'),
            ('schema_version', '"1.0.0"', 'Database schema version')
        ]
        
        for key, value, description in config_items:
            conn.execute("""
                INSERT OR IGNORE INTO system_config (key, value, description) 
                VALUES (?, ?, ?)
            """, (key, value, description))
        
        # Create sample project
        conn.execute("""
            INSERT OR IGNORE INTO test_plans (name, description, test_type, status, tags, created_by) 
            VALUES (
                'Sample E2E Test Suite', 
                'Demonstration end-to-end test suite for WinTestLab',
                'E2E',
                'active',
                'demo,e2e,sample',
                1
            )
        """)
        
        # Get the project ID
        cursor = conn.execute("SELECT id FROM test_plans WHERE name = 'Sample E2E Test Suite'")
        project_row = cursor.fetchone()
        
        if project_row:
            project_id = project_row[0]
            
            # Create sample test cases
            test_cases = [
                ('Login Functionality Test', 'Test user login with valid credentials', 8, 120, 
                 '{"user_exists": true, "browser_open": true}',
                 '[{"step": 1, "action": "navigate", "target": "/login", "expected": "Login page loads"}]',
                 '{"redirect_to": "/dashboard", "user_logged_in": true}',
                 'login,authentication,critical', 1),
                
                ('Navigation Menu Test', 'Test main navigation menu functionality', 6, 90,
                 '{"user_logged_in": true}',
                 '[{"step": 1, "action": "click", "target": "#nav-projects", "expected": "Projects menu clicked"}]',
                 '{"navigation_working": true}',
                 'navigation,ui,medium', 1)
            ]
            
            for name, desc, priority, duration, preconditions, steps, expected, tags, user_id in test_cases:
                conn.execute("""
                    INSERT OR IGNORE INTO test_cases (
                        test_plan_id, name, description, priority, estimated_duration,
                        preconditions, steps, expected_results, tags, is_automated, created_by
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """, (project_id, name, desc, priority, duration, preconditions, steps, expected, tags, user_id))
        
        conn.commit()
        logger.info("Sample data created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create sample data: {e}")

def verify_database(database_path: str):
    """Verify database was created correctly"""
    try:
        with sqlite3.connect(database_path) as conn:
            # Check basic functionality
            cursor = conn.execute("SELECT 1")
            if cursor.fetchone()[0] != 1:
                raise Exception("Basic query test failed")
            
            # Check tables exist
            cursor = conn.execute("""
                SELECT COUNT(*) FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
            """)
            table_count = cursor.fetchone()[0]
            
            if table_count < 5:  # Should have at least core tables
                raise Exception(f"Insufficient tables created: {table_count}")
            
            # Check users table
            cursor = conn.execute("SELECT COUNT(*) FROM users")
            user_count = cursor.fetchone()[0]
            
            if user_count < 1:
                raise Exception("No users found")
            
            # Check admin user exists
            cursor = conn.execute("SELECT username FROM users WHERE role = 'admin' LIMIT 1")
            admin_user = cursor.fetchone()
            
            if not admin_user:
                raise Exception("Admin user not found")
            
            logger.info(f"✓ Database verification passed - {table_count} tables, {user_count} users")
            
    except Exception as e:
        raise Exception(f"Database verification failed: {e}")

def get_database_info(database_path: str):
    """Get database information"""
    try:
        with sqlite3.connect(database_path) as conn:
            # Get file size
            size_mb = round(os.path.getsize(database_path) / (1024 * 1024), 2)
            
            # Get table counts
            cursor = conn.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            
            tables = cursor.fetchall()
            
            print(f"\nDatabase Information:")
            print(f"Path: {database_path}")
            print(f"Size: {size_mb} MB")
            print(f"Tables ({len(tables)}):")
            
            for table in tables:
                table_name = table[0]
                cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                print(f"  {table_name}: {count} rows")
            
            # Get configuration
            cursor = conn.execute("SELECT key, value, description FROM system_config ORDER BY key")
            configs = cursor.fetchall()
            
            print(f"\nSystem Configuration ({len(configs)} items):")
            for key, value, desc in configs:
                print(f"  {key}: {value} ({desc})")
                
    except Exception as e:
        logger.error(f"Failed to get database info: {e}")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Initialize WinTestLab SQLite Database (Standalone)')
    parser.add_argument('--database-path', '-d', help='Path to database file')
    parser.add_argument('--info', '-i', action='store_true', help='Show database information')
    parser.add_argument('--force', '-f', action='store_true', help='Force recreate database')
    
    args = parser.parse_args()
    
    database_path = args.database_path
    
    if args.info:
        if not database_path:
            if os.name == 'nt':
                app_data = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab")
            else:
                app_data = os.path.join(os.path.expanduser("~"), ".wintestlab")
            database_path = os.path.join(app_data, "wintestlab.db")
        
        if os.path.exists(database_path):
            get_database_info(database_path)
        else:
            print(f"Database not found: {database_path}")
        return
    
    # Remove existing database if force recreate
    if args.force and database_path and os.path.exists(database_path):
        logger.info("Force recreate enabled - removing existing database")
        os.remove(database_path)
    
    # Create database
    success = create_wintestlab_database(database_path)
    
    if success:
        print("\n✓ WinTestLab database created successfully!")
        
        # Show information
        final_path = database_path or (
            os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab", "wintestlab.db") if os.name == 'nt' 
            else os.path.join(os.path.expanduser("~"), ".wintestlab", "wintestlab.db")
        )
        
        if os.path.exists(final_path):
            get_database_info(final_path)
        
        print(f"\nYou can now start the WinTestLab application.")
        print(f"Database location: {final_path}")
    else:
        print("\n✗ Database creation failed!")
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())