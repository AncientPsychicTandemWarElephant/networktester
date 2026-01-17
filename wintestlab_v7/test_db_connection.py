#!/usr/bin/env python3
"""
Test database connection for WinTestLab v7 integration testing
"""

import asyncio
import sqlite3
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

async def test_database_connection():
    """Test database connection and basic functionality"""
    
    print("🔍 Testing WinTestLab v7 Database Connection")
    print("=" * 50)
    
    # Test 1: Check if database file exists
    db_path = Path("database/wintestlab.db")
    print(f"📁 Database path: {db_path.absolute()}")
    print(f"📊 Database exists: {db_path.exists()}")
    
    if not db_path.exists():
        print("❌ Database file not found!")
        return False
        
    # Test 2: Direct SQLite connection
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Check core tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = [row[0] for row in cursor.fetchall()]
        
        print(f"📋 Found {len(tables)} tables")
        
        # Check for Day 4 tables specifically
        day4_tables = ['reports', 'report_metrics']
        day4_found = [table for table in day4_tables if table in tables]
        
        print(f"📊 Day 4 tables found: {day4_found}")
        
        # Check basic data
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"👥 Users in database: {user_count}")
        
        # Check system_config table
        if 'system_config' in tables:
            cursor.execute("SELECT key, value FROM system_config LIMIT 5")
            config_rows = cursor.fetchall()
            print(f"⚙️  System config entries: {len(config_rows)}")
            
        conn.close()
        print("✅ Direct SQLite connection successful")
        return True
        
    except Exception as e:
        print(f"❌ Direct SQLite connection failed: {e}")
        return False

async def test_app_database_integration():
    """Test database integration through application"""
    try:
        from src.database import initialize_database, is_database_initialized, get_database_manager
        
        print("\n🔌 Testing Application Database Integration")
        print("=" * 50)
        
        # Initialize database with the created file
        db_path = str(Path("database/wintestlab.db").absolute())
        print(f"📁 Initializing database: {db_path}")
        
        success = await initialize_database(database_path=db_path)
        print(f"✅ Database initialization: {success}")
        
        if success:
            print(f"🔗 Database initialized: {is_database_initialized()}")
            
            # Get manager and test basic operations
            manager = get_database_manager()
            health = manager.get_health_status()
            print(f"💚 Database health: {health.get('overall_health', 'unknown')}")
            
        return success
        
    except Exception as e:
        print(f"❌ Application database integration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main test execution"""
    print("🚀 WinTestLab v7 Database Connection Test")
    print("=" * 60)
    
    # Test direct connection
    direct_success = await test_database_connection()
    
    # Test app integration  
    app_success = await test_app_database_integration()
    
    print("\n" + "=" * 60)
    print("🎯 Test Results:")
    print(f"📊 Direct SQLite connection: {'✅ PASS' if direct_success else '❌ FAIL'}")
    print(f"🔌 App database integration: {'✅ PASS' if app_success else '❌ FAIL'}")
    
    overall_success = direct_success and app_success
    print(f"🏆 Overall: {'✅ SUCCESS' if overall_success else '❌ FAILED'}")
    
    return 0 if overall_success else 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)