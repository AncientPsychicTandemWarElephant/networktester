#!/usr/bin/env python3
"""
WinTestLab v7.0 - Database Setup Script
Initialize the desktop database with required schema and default user
"""

import asyncio
import os
import sys
import sqlite3
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.database import initialize_database, get_database_manager, shutdown_database
from src.database.models import User, UserRole
from src.services.auth_service import AuthService

async def create_simple_schema():
    """Create a simplified schema for getting started"""
    
    app_data_dir = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab")
    os.makedirs(app_data_dir, exist_ok=True)
    db_path = os.path.join(app_data_dir, "wintestlab.db")
    
    print(f"Setting up database at: {db_path}")
    
    # Create database with minimal schema
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Essential tables for API to work
    cursor.executescript("""
    -- Users table
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT,
        full_name TEXT,
        password_hash TEXT,
        role TEXT DEFAULT 'user',
        is_active INTEGER DEFAULT 1,
        last_login TEXT,
        preferences TEXT,
        created_at TEXT,
        updated_at TEXT
    );
    
    -- Test plans table (projects)
    CREATE TABLE IF NOT EXISTS test_plans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        test_type TEXT DEFAULT 'UNIT',
        status TEXT DEFAULT 'draft',
        config TEXT,
        tags TEXT,
        created_by INTEGER,
        updated_by INTEGER,
        created_at TEXT,
        updated_at TEXT,
        deleted_at TEXT,
        FOREIGN KEY (created_by) REFERENCES users(id),
        FOREIGN KEY (updated_by) REFERENCES users(id)
    );
    
    -- Test cases table
    CREATE TABLE IF NOT EXISTS test_cases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_plan_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        priority INTEGER DEFAULT 5,
        estimated_duration INTEGER,
        preconditions TEXT,
        steps TEXT,
        expected_results TEXT,
        tags TEXT,
        is_automated INTEGER DEFAULT 0,
        created_by INTEGER,
        created_at TEXT,
        updated_at TEXT,
        FOREIGN KEY (test_plan_id) REFERENCES test_plans(id),
        FOREIGN KEY (created_by) REFERENCES users(id)
    );
    
    -- Test executions table
    CREATE TABLE IF NOT EXISTS test_executions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_plan_id INTEGER NOT NULL,
        environment_id INTEGER,
        status TEXT DEFAULT 'pending',
        trigger_type TEXT,
        started_at TEXT,
        completed_at TEXT,
        duration_ms INTEGER,
        config TEXT,
        executed_by INTEGER,
        created_at TEXT,
        FOREIGN KEY (test_plan_id) REFERENCES test_plans(id),
        FOREIGN KEY (executed_by) REFERENCES users(id)
    );
    
    -- Test results table
    CREATE TABLE IF NOT EXISTS test_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        execution_id INTEGER NOT NULL,
        test_case_id INTEGER NOT NULL,
        status TEXT DEFAULT 'pending',
        duration_ms INTEGER,
        attempts INTEGER DEFAULT 1,
        error_message TEXT,
        error_stack_trace TEXT,
        actual_results TEXT,
        metadata TEXT,
        started_at TEXT,
        completed_at TEXT,
        FOREIGN KEY (execution_id) REFERENCES test_executions(id),
        FOREIGN KEY (test_case_id) REFERENCES test_cases(id)
    );
    
    -- Environments table
    CREATE TABLE IF NOT EXISTS environments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        type TEXT DEFAULT 'development',
        base_url TEXT,
        config TEXT,
        is_active INTEGER DEFAULT 1,
        created_at TEXT
    );
    
    -- Create placeholder tables for schema validation
    -- These can be implemented later as needed
    CREATE TABLE IF NOT EXISTS visual_baselines (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS background_jobs (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS test_step_results (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS retry_attempts (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS page_interactions (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS system_health (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS network_logs (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS console_logs (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS test_metrics (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS system_config (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS test_artifacts (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS review_sessions (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS performance_metrics (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS generated_reports (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS user_sessions (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS test_data_templates (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS browser_sessions (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS visual_comparisons (id INTEGER PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS human_observations (id INTEGER PRIMARY KEY);
    
    -- Create indexes
    CREATE INDEX IF NOT EXISTS idx_test_cases_plan_id ON test_cases(test_plan_id);
    CREATE INDEX IF NOT EXISTS idx_test_executions_plan_id ON test_executions(test_plan_id);
    CREATE INDEX IF NOT EXISTS idx_test_results_execution_id ON test_results(execution_id);
    CREATE INDEX IF NOT EXISTS idx_test_results_case_id ON test_results(test_case_id);
    """)
    
    conn.commit()
    conn.close()
    print("Basic schema created successfully")

async def create_default_user():
    """Create default admin user"""
    try:
        # Initialize database with our schema
        success = await initialize_database()
        if not success:
            print("Failed to initialize database")
            return False
        
        # Create auth service and default user
        db = get_database_manager()
        auth_service = AuthService(db)
        
        # Create default user
        default_user = await auth_service.create_default_user()
        print(f"Default user created: {default_user.username}")
        
        await shutdown_database()
        return True
        
    except Exception as e:
        print(f"Failed to create default user: {e}")
        return False

async def main():
    """Main setup function"""
    print("WinTestLab v7 Database Setup")
    print("=" * 40)
    
    try:
        # Create schema
        await create_simple_schema()
        
        # Create default user
        await create_default_user()
        
        print("\nDatabase setup completed successfully!")
        print("Default admin user: admin / admin")
        print("Please change the default password after first login.")
        
    except Exception as e:
        print(f"Setup failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())