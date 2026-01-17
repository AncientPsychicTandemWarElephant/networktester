#!/usr/bin/env python3
"""
Simple database test for WinTestLab v7.0
Tests basic SQLite functionality without full module dependencies
"""

import os
import sys
import sqlite3
import tempfile
import logging
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_sqlite_basics():
    """Test basic SQLite functionality"""
    logger.info("Testing basic SQLite functionality...")
    
    try:
        # Create temporary database
        temp_dir = tempfile.mkdtemp(prefix="wintestlab_test_")
        db_path = os.path.join(temp_dir, "test.db")
        
        logger.info(f"Test database: {db_path}")
        
        # Connect and create test table
        with sqlite3.connect(db_path) as conn:
            # Enable optimizations
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Create test table
            conn.execute("""
                CREATE TABLE test_users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Insert test data
            conn.execute("""
                INSERT INTO test_users (username, email)
                VALUES ('admin', 'admin@test.com')
            """)
            
            conn.execute("""
                INSERT INTO test_users (username, email)
                VALUES ('user1', 'user1@test.com')
            """)
            
            # Query data
            cursor = conn.execute("SELECT * FROM test_users ORDER BY id")
            rows = cursor.fetchall()
            
            logger.info(f"Retrieved {len(rows)} rows from test table")
            for row in rows:
                logger.info(f"  Row: {row}")
            
            # Test index creation
            conn.execute("CREATE INDEX idx_test_users_username ON test_users(username)")
            
            # Test with row factory
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT username, email FROM test_users WHERE id = 1")
            row = cursor.fetchone()
            
            if row:
                logger.info(f"Row factory test: {dict(row)}")
            
        # Cleanup
        os.remove(db_path)
        os.rmdir(temp_dir)
        
        logger.info("✓ Basic SQLite functionality test passed")
        return True
        
    except Exception as e:
        logger.error(f"✗ Basic SQLite test failed: {e}")
        return False

def test_schema_manager():
    """Test the schema manager component"""
    logger.info("Testing schema manager...")
    
    try:
        from database.schema_manager import SchemaManager
        
        # Create temporary database
        temp_dir = tempfile.mkdtemp(prefix="wintestlab_schema_")
        db_path = os.path.join(temp_dir, "schema_test.db")
        
        # Initialize schema manager
        schema_manager = SchemaManager(db_path)
        
        # Test schema initialization
        success = schema_manager.initialize_schema()
        
        if success:
            logger.info("✓ Schema initialization successful")
            
            # Test schema validation
            validation_result = schema_manager.validate_schema()
            if validation_result:
                logger.info("✓ Schema validation passed")
            else:
                logger.error("✗ Schema validation failed")
                return False
            
            # Test database stats
            stats = schema_manager.get_database_stats()
            if 'tables' in stats:
                logger.info(f"✓ Database stats retrieved: {len(stats['tables'])} tables")
            else:
                logger.error("✗ Failed to get database stats")
                return False
                
        else:
            logger.error("✗ Schema initialization failed")
            return False
        
        # Cleanup
        if os.path.exists(db_path):
            os.remove(db_path)
        os.rmdir(temp_dir)
        
        logger.info("✓ Schema manager test passed")
        return True
        
    except Exception as e:
        logger.error(f"✗ Schema manager test failed: {e}")
        return False

def test_query_builder():
    """Test the query builder component"""
    logger.info("Testing query builder...")
    
    try:
        from database.query_builder import QueryBuilder
        
        qb = QueryBuilder()
        
        # Test SELECT query
        select_query = qb.build_select(
            "users",
            columns=["id", "username", "email"],
            where={"is_active": 1},
            order_by=["username ASC"],
            limit=10
        )
        
        expected_sql = "SELECT id, username, email FROM users WHERE is_active = ? ORDER BY username ASC LIMIT 10"
        if expected_sql == select_query['sql']:
            logger.info("✓ SELECT query builder test passed")
        else:
            logger.error(f"✗ SELECT query mismatch: {select_query['sql']}")
            return False
        
        # Test INSERT query
        insert_query = qb.build_insert("users", {
            "username": "test_user",
            "email": "test@example.com",
            "is_active": 1
        })
        
        if "INSERT INTO users" in insert_query['sql'] and len(insert_query['params']) == 3:
            logger.info("✓ INSERT query builder test passed")
        else:
            logger.error("✗ INSERT query builder test failed")
            return False
        
        # Test complex WHERE conditions
        complex_query = qb.build_select("test_results", where={
            "status": {"in": ["passed", "failed"]},
            "duration_ms": {"gt": 1000}
        })
        
        if "IN" in complex_query['sql'] and ">" in complex_query['sql']:
            logger.info("✓ Complex WHERE query builder test passed")
        else:
            logger.error("✗ Complex WHERE query builder test failed")
            return False
        
        logger.info("✓ Query builder test passed")
        return True
        
    except Exception as e:
        logger.error(f"✗ Query builder test failed: {e}")
        return False

def test_models():
    """Test the data models"""
    logger.info("Testing data models...")
    
    try:
        from database.models import User, Project, TestCase, UserRole, TestType, TestStatus
        from datetime import datetime
        
        # Test User model
        user = User(
            username="test_user",
            email="test@example.com",
            full_name="Test User",
            role=UserRole.USER,
            is_active=True
        )
        
        user_dict = user.to_dict()
        if user_dict['username'] == "test_user" and user_dict['role'] == 'user':
            logger.info("✓ User model serialization test passed")
        else:
            logger.error("✗ User model serialization test failed")
            return False
        
        # Test Project model
        project = Project(
            name="Test Project",
            description="A test project",
            test_type=TestType.E2E,
            status=TestStatus.ACTIVE,
            tags=["test", "automation"]
        )
        
        project_dict = project.to_dict()
        if project_dict['name'] == "Test Project" and project_dict['test_type'] == 'E2E':
            logger.info("✓ Project model serialization test passed")
        else:
            logger.error("✗ Project model serialization test failed")
            return False
        
        logger.info("✓ Data models test passed")
        return True
        
    except Exception as e:
        logger.error(f"✗ Data models test failed: {e}")
        return False

def main():
    """Run all simple tests"""
    logger.info("Starting WinTestLab v7.0 Database Simple Tests")
    logger.info("=" * 50)
    
    tests = [
        ("SQLite Basics", test_sqlite_basics),
        ("Schema Manager", test_schema_manager),
        ("Query Builder", test_query_builder),
        ("Data Models", test_models)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\nRunning: {test_name}")
        logger.info("-" * 30)
        
        try:
            if test_func():
                passed += 1
            else:
                logger.error(f"Test {test_name} failed")
        except Exception as e:
            logger.error(f"Test {test_name} crashed: {e}")
    
    logger.info("\n" + "=" * 50)
    logger.info("TEST RESULTS")
    logger.info("=" * 50)
    logger.info(f"Total Tests: {total}")
    logger.info(f"Passed: {passed}")
    logger.info(f"Failed: {total - passed}")
    logger.info(f"Success Rate: {(passed/total*100):.1f}%")
    
    if passed == total:
        logger.info("\n✓ All tests passed! Database components are working correctly.")
        return True
    else:
        logger.error(f"\n✗ {total - passed} test(s) failed! Please check the implementation.")
        return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)