#!/usr/bin/env python3
"""
WinTestLab v7.0 - Database Initialization Script
Initialize SQLite database with complete schema for Windows desktop application
"""

import sys
import os
import asyncio
import logging
from pathlib import Path

# Add src to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root / "src"))

from database.database_manager import DatabaseManager
from database.schema_manager import SchemaManager
from database.utils import DatabaseUtils
from core.reliability import DesktopErrorHandler, ErrorSeverity

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('database_init.log')
    ]
)

logger = logging.getLogger(__name__)

async def initialize_database(database_path: str = None, force_recreate: bool = False):
    """Initialize WinTestLab database with complete schema"""
    
    try:
        # Set default database path
        if not database_path:
            app_data = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab")
            os.makedirs(app_data, exist_ok=True)
            database_path = os.path.join(app_data, "wintestlab.db")
        
        logger.info(f"Initializing WinTestLab database at: {database_path}")
        
        # Remove existing database if force recreate
        if force_recreate and os.path.exists(database_path):
            logger.info("Force recreate enabled - removing existing database")
            os.remove(database_path)
        
        # Initialize database manager
        db_manager = DatabaseManager(database_path=database_path)
        
        logger.info("Starting database initialization...")
        success = await db_manager.initialize()
        
        if not success:
            logger.error("Database initialization failed")
            return False
        
        logger.info("Database initialized successfully")
        
        # Verify database health
        logger.info("Verifying database health...")
        health_status = db_manager.get_health_status()
        
        if health_status.get('overall_health') == 'healthy':
            logger.info("Database health check passed")
        else:
            logger.warning(f"Database health status: {health_status.get('overall_health')}")
        
        # Run database analysis
        logger.info("Running database analysis...")
        db_utils = DatabaseUtils(database_path)
        analysis = db_utils.analyze_database()
        
        if 'error' not in analysis:
            logger.info("Database analysis completed:")
            logger.info(f"  Tables: {len(analysis.get('tables', {}))}")
            logger.info(f"  Indexes: {len(analysis.get('indexes', []))}")
            logger.info(f"  Fragmentation: {analysis.get('fragmentation', 0)}%")
            
            recommendations = analysis.get('recommendations', [])
            if recommendations:
                logger.info("Recommendations:")
                for rec in recommendations:
                    logger.info(f"  - {rec}")
        
        # Create initial test data if requested
        await create_sample_data(db_manager)
        
        # Shutdown database manager
        await db_manager.shutdown()
        
        logger.info("Database initialization completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False

async def create_sample_data(db_manager: DatabaseManager):
    """Create sample data for testing and demonstration"""
    try:
        logger.info("Creating sample data...")
        
        # Import models
        from database.models import User, Project, TestCase, TestSuite, UserRole, TestType, TestStatus
        
        # Create sample admin user
        admin_user = User(
            username="admin",
            email="admin@wintestlab.local", 
            full_name="System Administrator",
            role=UserRole.ADMIN,
            is_active=True
        )
        
        created_admin = await db_manager.create_user(admin_user)
        if created_admin:
            logger.info(f"Created admin user: {created_admin.username} (ID: {created_admin.id})")
        
        # Create sample regular user
        test_user = User(
            username="tester",
            email="tester@wintestlab.local",
            full_name="Test Engineer",
            role=UserRole.USER,
            is_active=True
        )
        
        created_user = await db_manager.create_user(test_user)
        if created_user:
            logger.info(f"Created test user: {created_user.username} (ID: {created_user.id})")
        
        # Create sample project
        sample_project = Project(
            name="Sample E2E Test Suite",
            description="Demonstration end-to-end test suite for WinTestLab",
            test_type=TestType.E2E,
            status=TestStatus.ACTIVE,
            config={
                "browser": "chromium",
                "timeout": 30000,
                "screenshot_on_failure": True
            },
            tags=["demo", "e2e", "sample"],
            created_by=created_admin.id if created_admin else 1
        )
        
        created_project = await db_manager.create_project(sample_project)
        if created_project:
            logger.info(f"Created project: {created_project.name} (ID: {created_project.id})")
            
            # Create sample test cases for the project
            sample_test_cases = [
                TestCase(
                    test_plan_id=created_project.id,
                    name="Login Functionality Test",
                    description="Test user login with valid credentials",
                    priority=8,
                    estimated_duration=120,
                    preconditions={"user_exists": True, "browser_open": True},
                    steps=[
                        {"step": 1, "action": "navigate", "target": "/login", "expected": "Login page loads"},
                        {"step": 2, "action": "type", "target": "#username", "value": "testuser", "expected": "Username entered"},
                        {"step": 3, "action": "type", "target": "#password", "value": "password123", "expected": "Password entered"},
                        {"step": 4, "action": "click", "target": "#login-button", "expected": "Login button clicked"},
                        {"step": 5, "action": "wait", "target": ".dashboard", "expected": "Dashboard page loads"}
                    ],
                    expected_results={"redirect_to": "/dashboard", "user_logged_in": True},
                    tags=["login", "authentication", "critical"],
                    is_automated=True,
                    created_by=created_admin.id if created_admin else 1
                ),
                TestCase(
                    test_plan_id=created_project.id,
                    name="Navigation Menu Test",
                    description="Test main navigation menu functionality",
                    priority=6,
                    estimated_duration=90,
                    preconditions={"user_logged_in": True},
                    steps=[
                        {"step": 1, "action": "click", "target": "#nav-projects", "expected": "Projects menu clicked"},
                        {"step": 2, "action": "wait", "target": ".projects-page", "expected": "Projects page loads"},
                        {"step": 3, "action": "click", "target": "#nav-tests", "expected": "Tests menu clicked"},
                        {"step": 4, "action": "wait", "target": ".tests-page", "expected": "Tests page loads"}
                    ],
                    expected_results={"navigation_working": True},
                    tags=["navigation", "ui", "medium"],
                    is_automated=True,
                    created_by=created_user.id if created_user else 2
                ),
                TestCase(
                    test_plan_id=created_project.id,
                    name="Form Validation Test",
                    description="Test form validation on create project page",
                    priority=7,
                    estimated_duration=150,
                    preconditions={"user_logged_in": True, "on_create_project_page": True},
                    steps=[
                        {"step": 1, "action": "click", "target": "#submit-button", "expected": "Submit with empty form"},
                        {"step": 2, "action": "assert", "target": ".error-message", "expected": "Validation errors shown"},
                        {"step": 3, "action": "type", "target": "#project-name", "value": "Test Project", "expected": "Name entered"},
                        {"step": 4, "action": "click", "target": "#submit-button", "expected": "Submit with partial form"},
                        {"step": 5, "action": "assert", "target": ".error-message", "expected": "Remaining validation errors shown"}
                    ],
                    expected_results={"validation_working": True},
                    tags=["validation", "forms", "ui"],
                    is_automated=True,
                    created_by=created_user.id if created_user else 2
                )
            ]
            
            for test_case in sample_test_cases:
                created_case = await db_manager.create_test_case(test_case)
                if created_case:
                    logger.info(f"Created test case: {created_case.name} (ID: {created_case.id})")
        
        logger.info("Sample data creation completed")
        
    except Exception as e:
        logger.error(f"Failed to create sample data: {e}")

async def verify_installation(database_path: str):
    """Verify database installation is correct and complete"""
    try:
        logger.info("Verifying database installation...")
        
        db_utils = DatabaseUtils(database_path)
        
        # Verify database integrity
        integrity_results = db_utils.verify_database_integrity()
        
        if integrity_results.get('overall_status'):
            logger.info("✓ Database integrity check passed")
        else:
            logger.error("✗ Database integrity check failed")
            for issue in integrity_results.get('issues_found', []):
                logger.error(f"  Issue: {issue}")
            return False
        
        # Test basic operations
        db_manager = DatabaseManager(database_path=database_path)
        await db_manager.initialize()
        
        # Test user creation and retrieval
        from database.models import User, UserRole
        
        test_user = User(
            username="test_verification",
            email="verify@test.local",
            role=UserRole.USER
        )
        
        created_user = await db_manager.create_user(test_user)
        if not created_user:
            logger.error("✗ User creation test failed")
            return False
        
        retrieved_user = await db_manager.get_user(created_user.id)
        if not retrieved_user or retrieved_user.username != test_user.username:
            logger.error("✗ User retrieval test failed")
            return False
        
        logger.info("✓ Basic CRUD operations working")
        
        # Clean up test user
        await db_manager.execute_query("DELETE FROM users WHERE username = ?", ("test_verification",))
        
        await db_manager.shutdown()
        
        logger.info("✓ Database installation verification completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"✗ Database verification failed: {e}")
        return False

def main():
    """Main entry point for database initialization"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Initialize WinTestLab SQLite Database')
    parser.add_argument('--database-path', '-d', help='Path to database file')
    parser.add_argument('--force-recreate', '-f', action='store_true', 
                       help='Force recreate database (removes existing)')
    parser.add_argument('--no-sample-data', action='store_true',
                       help='Skip creating sample data')
    parser.add_argument('--verify-only', '-v', action='store_true',
                       help='Only verify existing database')
    
    args = parser.parse_args()
    
    database_path = args.database_path
    
    async def run():
        try:
            if args.verify_only:
                if not database_path:
                    app_data = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "WinTestLab")
                    database_path = os.path.join(app_data, "wintestlab.db")
                
                if not os.path.exists(database_path):
                    logger.error(f"Database file not found: {database_path}")
                    return False
                
                return await verify_installation(database_path)
            else:
                success = await initialize_database(
                    database_path=database_path,
                    force_recreate=args.force_recreate
                )
                
                if success and database_path:
                    # Verify the installation
                    return await verify_installation(database_path)
                
                return success
                
        except KeyboardInterrupt:
            logger.info("Database initialization cancelled by user")
            return False
        except Exception as e:
            logger.error(f"Database initialization failed with error: {e}")
            return False
    
    # Run the async initialization
    success = asyncio.run(run())
    
    if success:
        print("\n✓ Database initialization completed successfully!")
        print(f"Database location: {database_path or 'default location'}")
        print("You can now start the WinTestLab application.")
    else:
        print("\n✗ Database initialization failed!")
        print("Check the logs above for detailed error information.")
        sys.exit(1)

if __name__ == '__main__':
    main()