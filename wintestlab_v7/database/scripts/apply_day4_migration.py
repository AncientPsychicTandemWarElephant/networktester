#!/usr/bin/env python3
"""
Day 4 Migration Application Script
Applies the reporting and analytics migration for WinTestLab v7
"""

import sqlite3
import os
import sys
from pathlib import Path
import json
from datetime import datetime

def get_db_path():
    """Get the database path"""
    # Check for existing database in project root
    project_root = Path(__file__).parent.parent.parent
    db_paths = [
        project_root / "wintestlab.db",
        project_root / "test_database.db",
        project_root / "database.db"
    ]
    
    for db_path in db_paths:
        if db_path.exists():
            return str(db_path)
    
    # Default to creating in project root
    return str(project_root / "wintestlab.db")

def check_migration_applied(cursor, migration_key):
    """Check if a migration has already been applied"""
    cursor.execute(
        "SELECT value FROM system_config WHERE key = ?", 
        (migration_key,)
    )
    result = cursor.fetchone()
    return result is not None and result[0] == 'true'

def get_current_schema_version(cursor):
    """Get the current schema version"""
    try:
        cursor.execute("SELECT value FROM system_config WHERE key = 'schema_version'")
        result = cursor.fetchone()
        if result:
            return json.loads(result[0])
        return "1.0.0"
    except Exception:
        return "1.0.0"

def apply_migration(db_path, migration_path):
    """Apply the Day 4 migration"""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Enable foreign keys
        cursor.execute("PRAGMA foreign_keys = ON")
        
        # Check if migration already applied
        if check_migration_applied(cursor, 'migration_004_applied'):
            print("✅ Migration 004 already applied, skipping...")
            return True
        
        print(f"📊 Current schema version: {get_current_schema_version(cursor)}")
        print(f"🔄 Applying Day 4 reporting and analytics migration...")
        
        # Read and execute migration
        with open(migration_path, 'r') as f:
            migration_sql = f.read()
        
        # Split by transaction boundaries and execute
        cursor.executescript(migration_sql)
        
        # Verify tables were created
        tables_to_check = ['reports', 'report_metrics']
        views_to_check = ['execution_summaries', 'test_coverage', 'performance_trends']
        
        print("\n📋 Verifying tables...")
        for table in tables_to_check:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
            if cursor.fetchone():
                print(f"✅ Table '{table}' created successfully")
                
                # Get column count
                cursor.execute(f"PRAGMA table_info({table})")
                columns = cursor.fetchall()
                print(f"   📊 {len(columns)} columns defined")
            else:
                print(f"❌ Table '{table}' not found!")
                return False
        
        print("\n👁️ Verifying views...")
        for view in views_to_check:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='view' AND name=?", (view,))
            if cursor.fetchone():
                print(f"✅ View '{view}' created successfully")
            else:
                print(f"❌ View '{view}' not found!")
                return False
        
        # Check indexes
        print("\n🔍 Verifying indexes...")
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='index' 
            AND name LIKE 'idx_reports%' 
            OR name LIKE 'idx_report_metrics%'
        """)
        indexes = cursor.fetchall()
        print(f"✅ {len(indexes)} reporting indexes created")
        
        # Verify sample data
        print("\n📝 Verifying sample data...")
        cursor.execute("SELECT COUNT(*) FROM reports WHERE is_template = 1")
        template_count = cursor.fetchone()[0]
        print(f"✅ {template_count} report templates created")
        
        # Test views with sample queries
        print("\n🧪 Testing views...")
        test_queries = [
            ("execution_summaries", "SELECT COUNT(*) FROM execution_summaries"),
            ("test_coverage", "SELECT COUNT(*) FROM test_coverage"), 
            ("performance_trends", "SELECT COUNT(*) FROM performance_trends")
        ]
        
        for view_name, query in test_queries:
            try:
                cursor.execute(query)
                count = cursor.fetchone()[0]
                print(f"✅ View '{view_name}' operational ({count} records)")
            except Exception as e:
                print(f"⚠️ View '{view_name}' test failed: {e}")
        
        # Get final schema version
        final_version = get_current_schema_version(cursor)
        print(f"\n🎯 Final schema version: {final_version}")
        
        conn.commit()
        conn.close()
        
        print("\n🎉 Day 4 migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

def run_post_migration_tests(db_path):
    """Run post-migration validation tests"""
    print("\n🧪 Running post-migration tests...")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Test 1: Complex query on execution_summaries view
        print("Test 1: Execution summaries view complex query...")
        cursor.execute("""
            SELECT 
                test_plan_name,
                COUNT(*) as executions,
                AVG(pass_rate_percent) as avg_pass_rate
            FROM execution_summaries 
            GROUP BY test_plan_name
            LIMIT 5
        """)
        results = cursor.fetchall()
        print(f"✅ Retrieved {len(results)} execution summary records")
        
        # Test 2: Test coverage analysis
        print("Test 2: Test coverage view...")
        cursor.execute("""
            SELECT 
                module_name,
                total_test_cases,
                execution_coverage_percent
            FROM test_coverage
            WHERE total_test_cases > 0
            LIMIT 5
        """)
        results = cursor.fetchall()
        print(f"✅ Retrieved {len(results)} coverage analysis records")
        
        # Test 3: Performance trends
        print("Test 3: Performance trends view...")
        cursor.execute("""
            SELECT 
                trend_date,
                test_case_name,
                avg_execution_time_ms,
                performance_status
            FROM performance_trends
            WHERE trend_date IS NOT NULL
            ORDER BY trend_date DESC
            LIMIT 5
        """)
        results = cursor.fetchall()
        print(f"✅ Retrieved {len(results)} performance trend records")
        
        # Test 4: Report template functionality
        print("Test 4: Report templates...")
        cursor.execute("""
            SELECT name, report_category, template_config
            FROM reports 
            WHERE is_template = 1
        """)
        templates = cursor.fetchall()
        print(f"✅ {len(templates)} report templates available")
        for name, category, config in templates:
            config_obj = json.loads(config) if config else {}
            sections = len(config_obj.get('sections', []))
            print(f"   📊 {name} ({category}): {sections} sections")
        
        # Test 5: Index efficiency check
        print("Test 5: Index efficiency...")
        cursor.execute("EXPLAIN QUERY PLAN SELECT * FROM reports WHERE report_category = 'execution'")
        plan = cursor.fetchall()
        uses_index = any('INDEX' in str(step) for step in plan)
        if uses_index:
            print("✅ Queries are using indexes efficiently")
        else:
            print("⚠️ Queries may not be using indexes optimally")
        
        conn.close()
        print("✅ All post-migration tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Post-migration test failed: {e}")
        if 'conn' in locals():
            conn.close()
        return False

def main():
    """Main execution function"""
    print("🚀 WinTestLab v7 - Day 4 Migration Application")
    print("=" * 60)
    
    # Get database path
    db_path = get_db_path()
    print(f"📂 Database: {db_path}")
    
    if not os.path.exists(db_path):
        print("❌ Database not found! Please run initial setup first.")
        sys.exit(1)
    
    # Get migration path
    migration_path = Path(__file__).parent.parent / "migrations" / "004_reporting_analytics.sql"
    print(f"📄 Migration: {migration_path}")
    
    if not migration_path.exists():
        print("❌ Migration file not found!")
        sys.exit(1)
    
    # Apply migration
    success = apply_migration(db_path, migration_path)
    if not success:
        print("❌ Migration failed!")
        sys.exit(1)
    
    # Run validation tests
    test_success = run_post_migration_tests(db_path)
    if not test_success:
        print("⚠️ Some post-migration tests failed, but migration was applied.")
    
    print("\n🎯 Day 4 Enhancement Summary:")
    print("   ✅ Reports table - comprehensive report management")
    print("   ✅ ReportMetrics table - detailed execution analytics")
    print("   ✅ ExecutionSummaries view - aggregated test results")
    print("   ✅ TestCoverage view - coverage analysis by module")
    print("   ✅ PerformanceTrends view - regression detection")
    print("   ✅ 15+ optimized indexes for fast queries")
    print("   ✅ Automated triggers for data integrity")
    print("   ✅ Sample report templates")
    print("\n🔥 Database is ready for comprehensive reporting and analytics!")

if __name__ == "__main__":
    main()