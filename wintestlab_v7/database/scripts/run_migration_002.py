#!/usr/bin/env python3
"""
Migration runner for WinTestLab v7 - 002_add_defects_table.sql
Applies the defects table migration to the existing database
"""

import os
import sys
import asyncio
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.database import initialize_database, shutdown_database, apply_migration, check_migration_status, get_database_statistics

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def main():
    """Run the migration and test the new functionality"""
    
    # Database path
    database_path = os.path.expanduser("~/.wintestlab/wintestlab.db")
    migration_file = Path(__file__).parent.parent / "migrations" / "002_add_defects_table.sql"
    
    logger.info("=== WinTestLab v7 Migration 002 Runner ===")
    logger.info(f"Database: {database_path}")
    logger.info(f"Migration: {migration_file}")
    
    try:
        # Initialize database
        logger.info("Initializing database...")
        success = await initialize_database(database_path=database_path, enable_reliability=True)
        if not success:
            logger.error("Failed to initialize database")
            return False
        
        # Check if migration is already applied
        logger.info("Checking migration status...")
        already_applied = await check_migration_status("migration_002_applied")
        if already_applied:
            logger.info("Migration 002 already applied, skipping...")
        else:
            # Apply migration
            logger.info("Applying migration 002...")
            success = await apply_migration(str(migration_file))
            if success:
                logger.info("Migration 002 applied successfully!")
            else:
                logger.error("Failed to apply migration 002")
                return False
        
        # Test the new functionality
        logger.info("Testing new functionality...")
        await test_new_models()
        
        # Get database statistics
        logger.info("Getting database statistics...")
        stats = await get_database_statistics()
        logger.info(f"Database Statistics: {stats}")
        
        logger.info("=== Migration 002 completed successfully! ===")
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        return False
    finally:
        await shutdown_database()

async def test_new_models():
    """Test the new defect and test step functionality"""
    from src.database import (
        create_defect, get_defect, list_defects, 
        create_test_step, get_test_steps,
        create_test_suite, list_test_suites,
        Defect, DefectSeverity, DefectStatus,
        TestStep, TestStatus,
        TestSuite
    )
    
    logger.info("Testing Defect model...")
    
    # Create a test defect
    test_defect = Defect(
        title="Test Migration Defect",
        description="This is a test defect created during migration testing",
        severity=DefectSeverity.MEDIUM,
        status=DefectStatus.OPEN,
        steps_to_reproduce=["Step 1", "Step 2", "Step 3"],
        expected_behavior="System should work correctly",
        actual_behavior="System shows error",
        environment_info={"os": "Windows 11", "browser": "Chrome"},
        tags=["migration", "test"]
    )
    
    created_defect = await create_defect(test_defect)
    if created_defect:
        logger.info(f"Created test defect with ID: {created_defect.id}")
        
        # Test getting the defect
        retrieved_defect = await get_defect(created_defect.id)
        if retrieved_defect:
            logger.info(f"Successfully retrieved defect: {retrieved_defect.title}")
        
        # Test listing defects
        defects = await list_defects(limit=10)
        logger.info(f"Found {len(defects)} defects in database")
    
    logger.info("Testing TestStep model...")
    
    # Create a test step (would normally be associated with a real test result)
    test_step = TestStep(
        test_result_id=1,  # This may not exist, but testing the model
        step_index=1,
        step_name="Test migration step",
        status=TestStatus.PASSED,
        duration_ms=1500,
        error_details={}
    )
    
    try:
        created_step = await create_test_step(test_step)
        if created_step:
            logger.info(f"Created test step with ID: {created_step.id}")
        
            # Test getting test steps
            steps = await get_test_steps(created_step.test_result_id)
            logger.info(f"Found {len(steps)} test steps for test result {created_step.test_result_id}")
    except Exception as e:
        # Expected if test_result_id doesn't exist
        logger.info(f"Test step creation failed as expected (no valid test_result_id): {e}")
    
    logger.info("Testing TestSuite model...")
    
    # Create a test suite
    test_suite = TestSuite(
        name="Migration Test Suite",
        suite_type="development",
        base_url="http://localhost:3000",
        config={"timeout": 30000, "headless": True},
        is_active=True
    )
    
    created_suite = await create_test_suite(test_suite)
    if created_suite:
        logger.info(f"Created test suite with ID: {created_suite.id}")
        
        # Test listing test suites
        suites = await list_test_suites(active_only=True)
        logger.info(f"Found {len(suites)} active test suites")
    
    logger.info("All model tests completed!")

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)