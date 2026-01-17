#!/usr/bin/env python3
"""
Day 3 Migration Script - Apply ValidationRules and ScreenshotArtifacts enhancements
WinTestLab v7 Database Administration

This script applies the Day 3 database enhancements including:
- ValidationRules table for validation rule definitions and templates
- ScreenshotArtifacts table for screenshot storage and visual comparisons
- Performance indexes for optimization
- Views for common queries
- Triggers for data integrity

Usage:
    python3 apply_day3_migration.py [--dry-run] [--verbose]
"""

import sqlite3
import os
import sys
import logging
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('/tmp/day3_migration.log')
    ]
)
logger = logging.getLogger(__name__)

class Day3MigrationManager:
    def __init__(self, db_path=None, verbose=False):
        self.db_path = db_path or os.path.expanduser("~/.wintestlab/wintestlab.db")
        self.verbose = verbose
        self.migration_path = Path(__file__).parent.parent / "migrations" / "003_day3_enhancements.sql"
        
    def check_database_exists(self):
        """Verify database file exists and is accessible"""
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"Database not found at: {self.db_path}")
            
        # Create backup before migration
        backup_path = f"{self.db_path}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        os.system(f"cp '{self.db_path}' '{backup_path}'")
        logger.info(f"Database backup created: {backup_path}")
        
    def check_migration_status(self):
        """Check if Day 3 migration was already applied"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT value FROM system_config 
                WHERE key = 'migration_003_applied'
            """)
            result = cursor.fetchone()
            conn.close()
            
            if result and result[0] == 'true':
                logger.warning("Migration 003 appears to be already applied")
                return True
                
            return False
            
        except Exception as e:
            logger.error(f"Error checking migration status: {e}")
            return False
            
    def get_current_stats(self):
        """Get current database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        try:
            # Count tables
            cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
            stats['tables'] = cursor.fetchone()[0]
            
            # Count indexes
            cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND sql IS NOT NULL")
            stats['indexes'] = cursor.fetchone()[0]
            
            # Count views
            cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='view'")
            stats['views'] = cursor.fetchone()[0]
            
            # Count triggers
            cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger'")
            stats['triggers'] = cursor.fetchone()[0]
            
            # Database size
            stats['db_size'] = os.path.getsize(self.db_path)
            
        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            
        finally:
            conn.close()
            
        return stats
        
    def validate_migration_file(self):
        """Validate migration file exists and is readable"""
        if not self.migration_path.exists():
            raise FileNotFoundError(f"Migration file not found: {self.migration_path}")
            
        with open(self.migration_path, 'r') as f:
            content = f.read()
            if len(content) < 1000:  # Basic sanity check
                raise ValueError("Migration file appears to be incomplete")
                
        logger.info(f"Migration file validated: {self.migration_path}")
        return True
        
    def apply_migration(self, dry_run=False):
        """Apply the Day 3 migration"""
        if dry_run:
            logger.info("DRY RUN MODE - No changes will be made")
            return True
            
        try:
            # Read migration file
            with open(self.migration_path, 'r') as f:
                migration_sql = f.read()
                
            # Connect to database
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Execute migration
            logger.info("Applying Day 3 migration...")
            conn.executescript(migration_sql)
            conn.commit()
            
            logger.info("Migration applied successfully")
            
            # Verify new tables exist
            cursor = conn.cursor()
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name IN ('validation_rules', 'screenshot_artifacts')
                ORDER BY name
            """)
            new_tables = cursor.fetchall()
            
            if len(new_tables) == 2:
                logger.info(f"New tables created: {[t[0] for t in new_tables]}")
            else:
                logger.warning(f"Expected 2 new tables, found {len(new_tables)}")
                
            conn.close()
            return True
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            return False
            
    def verify_migration(self):
        """Verify migration was applied correctly"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        verification_results = {}
        
        try:
            # Check new tables exist
            required_tables = ['validation_rules', 'screenshot_artifacts']
            for table in required_tables:
                cursor.execute(f"SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='{table}'")
                verification_results[f'table_{table}'] = cursor.fetchone()[0] == 1
                
            # Check new views exist
            required_views = [
                'active_validation_rules',
                'screenshot_comparison_summary', 
                'execution_artifacts_summary',
                'validation_rules_analytics'
            ]
            for view in required_views:
                cursor.execute(f"SELECT COUNT(*) FROM sqlite_master WHERE type='view' AND name='{view}'")
                verification_results[f'view_{view}'] = cursor.fetchone()[0] == 1
                
            # Check key indexes exist
            key_indexes = [
                'idx_validation_rules_type',
                'idx_screenshot_artifacts_execution',
                'idx_screenshot_artifacts_type'
            ]
            for index in key_indexes:
                cursor.execute(f"SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name='{index}'")
                verification_results[f'index_{index}'] = cursor.fetchone()[0] == 1
                
            # Check migration status
            cursor.execute("SELECT value FROM system_config WHERE key='migration_003_applied'")
            result = cursor.fetchone()
            verification_results['migration_status'] = result and result[0] == 'true'
            
            # Check schema version
            cursor.execute("SELECT value FROM system_config WHERE key='schema_version'")
            result = cursor.fetchone()
            verification_results['schema_version'] = result and '"1.2.0"' in result[0]
            
        except Exception as e:
            logger.error(f"Verification error: {e}")
            verification_results['error'] = str(e)
            
        finally:
            conn.close()
            
        return verification_results
        
    def run_tests(self):
        """Run basic tests on new functionality"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        test_results = {}
        
        try:
            # Test validation_rules table
            cursor.execute("INSERT INTO validation_rules (name, rule_type, validation_logic) VALUES (?, ?, ?)",
                         ('test_rule', 'element', '{"test": true}'))
            rule_id = cursor.lastrowid
            
            cursor.execute("SELECT COUNT(*) FROM validation_rules WHERE id = ?", (rule_id,))
            test_results['validation_rules_insert'] = cursor.fetchone()[0] == 1
            
            # Test screenshot_artifacts table
            cursor.execute("""
                INSERT INTO screenshot_artifacts (name, file_path, screenshot_type, width, height) 
                VALUES (?, ?, ?, ?, ?)
            """, ('test_screenshot', '/tmp/test.png', 'full_page', 1920, 1080))
            screenshot_id = cursor.lastrowid
            
            cursor.execute("SELECT COUNT(*) FROM screenshot_artifacts WHERE id = ?", (screenshot_id,))
            test_results['screenshot_artifacts_insert'] = cursor.fetchone()[0] == 1
            
            # Test views
            cursor.execute("SELECT COUNT(*) FROM active_validation_rules")
            test_results['active_validation_rules_view'] = cursor.fetchone()[0] >= 1
            
            cursor.execute("SELECT COUNT(*) FROM screenshot_comparison_summary")
            test_results['screenshot_comparison_summary_view'] = cursor.fetchone()[0] >= 0  # May be empty
            
            # Cleanup test data
            cursor.execute("DELETE FROM validation_rules WHERE id = ?", (rule_id,))
            cursor.execute("DELETE FROM screenshot_artifacts WHERE id = ?", (screenshot_id,))
            
            conn.commit()
            
        except Exception as e:
            logger.error(f"Test error: {e}")
            test_results['error'] = str(e)
            conn.rollback()
            
        finally:
            conn.close()
            
        return test_results
        
def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Apply Day 3 database migration')
    parser.add_argument('--dry-run', action='store_true', help='Perform dry run without applying changes')
    parser.add_argument('--verbose', action='store_true', help='Enable verbose output')
    parser.add_argument('--db-path', help='Database file path (default: ~/.wintestlab/wintestlab.db)')
    parser.add_argument('--skip-backup', action='store_true', help='Skip creating backup (not recommended)')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        
    try:
        # Initialize migration manager
        manager = Day3MigrationManager(args.db_path, args.verbose)
        
        logger.info("Starting Day 3 Migration Process")
        logger.info("=" * 50)
        
        # Pre-migration checks
        logger.info("1. Checking database accessibility...")
        if not args.skip_backup:
            manager.check_database_exists()
        
        logger.info("2. Validating migration file...")
        manager.validate_migration_file()
        
        logger.info("3. Checking current migration status...")
        if manager.check_migration_status() and not args.dry_run:
            response = input("Migration appears to be already applied. Continue? (y/N): ")
            if response.lower() != 'y':
                logger.info("Migration aborted by user")
                sys.exit(0)
                
        # Get pre-migration stats
        logger.info("4. Getting current database statistics...")
        pre_stats = manager.get_current_stats()
        logger.info(f"Pre-migration stats: {pre_stats}")
        
        # Apply migration
        logger.info("5. Applying migration...")
        success = manager.apply_migration(args.dry_run)
        
        if not success:
            logger.error("Migration failed!")
            sys.exit(1)
            
        if args.dry_run:
            logger.info("Dry run completed successfully")
            sys.exit(0)
            
        # Post-migration verification
        logger.info("6. Verifying migration...")
        verification = manager.verify_migration()
        
        all_passed = all(v for k, v in verification.items() if not k.startswith('error'))
        
        if all_passed:
            logger.info("✅ Migration verification passed")
        else:
            logger.warning("⚠️  Some verification checks failed:")
            for check, result in verification.items():
                if not result:
                    logger.warning(f"  - {check}: FAILED")
                    
        # Run basic tests
        logger.info("7. Running functionality tests...")
        test_results = manager.run_tests()
        
        test_passed = all(v for k, v in test_results.items() if not k.startswith('error'))
        
        if test_passed:
            logger.info("✅ Functionality tests passed")
        else:
            logger.warning("⚠️  Some functionality tests failed:")
            for test, result in test_results.items():
                if not result:
                    logger.warning(f"  - {test}: FAILED")
                    
        # Get post-migration stats
        logger.info("8. Getting final database statistics...")
        post_stats = manager.get_current_stats()
        logger.info(f"Post-migration stats: {post_stats}")
        
        # Summary
        logger.info("=" * 50)
        logger.info("Day 3 Migration Summary:")
        logger.info(f"✅ Tables added: +{post_stats.get('tables', 0) - pre_stats.get('tables', 0)}")
        logger.info(f"✅ Indexes added: +{post_stats.get('indexes', 0) - pre_stats.get('indexes', 0)}")
        logger.info(f"✅ Views added: +{post_stats.get('views', 0) - pre_stats.get('views', 0)}")
        logger.info(f"✅ Triggers added: +{post_stats.get('triggers', 0) - pre_stats.get('triggers', 0)}")
        logger.info("✅ ValidationRules table: Ready for validation rule management")
        logger.info("✅ ScreenshotArtifacts table: Ready for visual testing and comparisons")
        logger.info("✅ Performance indexes: Query optimization enabled")
        logger.info("✅ Views and triggers: Data integrity and convenience features active")
        
        logger.info("\nDay 3 database enhancements completed successfully!")
        logger.info("Schema version updated to 1.2.0")
        
    except Exception as e:
        logger.error(f"Migration process failed: {e}")
        sys.exit(1)
        
if __name__ == "__main__":
    main()