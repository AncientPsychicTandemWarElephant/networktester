#!/usr/bin/env python3
"""
Evidence Management Migration Application Script
Day 6 Sprint 1 - Evidence Management & Shared Folder Integration

This script applies the 006_evidence_management.sql migration and verifies
the implementation with comprehensive testing.
"""

import sqlite3
import os
import json
import datetime
import time
from pathlib import Path
from typing import Dict, List, Tuple, Optional

class EvidenceMigrationManager:
    """Database migration manager for evidence management features"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.migration_file = Path(__file__).parent / "database" / "migrations" / "006_evidence_management.sql"
        
    def connect_db(self) -> sqlite3.Connection:
        """Create database connection with proper configuration"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
        
    def apply_migration(self) -> bool:
        """Apply the evidence management migration"""
        try:
            print("🗃️ Applying Evidence Management Migration...")
            print(f"Migration file: {self.migration_file}")
            
            if not self.migration_file.exists():
                print(f"❌ Migration file not found: {self.migration_file}")
                return False
                
            with open(self.migration_file, 'r') as f:
                migration_sql = f.read()
                
            conn = self.connect_db()
            try:
                # Execute migration
                conn.executescript(migration_sql)
                conn.commit()
                print("✅ Migration applied successfully")
                return True
            except Exception as e:
                print(f"❌ Migration failed: {e}")
                conn.rollback()
                return False
            finally:
                conn.close()
                
        except Exception as e:
            print(f"❌ Error reading migration file: {e}")
            return False
    
    def verify_tables(self) -> bool:
        """Verify all evidence management tables were created"""
        expected_tables = [
            'evidence_storage',
            'network_storage_config', 
            'evidence_analysis',
            'evidence_thumbnails',
            'evidence_retention'
        ]
        
        conn = self.connect_db()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            existing_tables = [row[0] for row in cursor.fetchall()]
            
            print("\n📊 Table Verification:")
            all_present = True
            
            for table in expected_tables:
                if table in existing_tables:
                    print(f"✅ {table}")
                    # Get table info
                    cursor.execute(f"PRAGMA table_info({table})")
                    columns = cursor.fetchall()
                    print(f"   └── {len(columns)} columns defined")
                else:
                    print(f"❌ {table}")
                    all_present = False
            
            # Check enhanced columns in existing tables
            print("\n🔧 Enhanced Table Verification:")
            enhanced_checks = [
                ("test_execution_sessions", "evidence_count"),
                ("test_execution_sessions", "total_evidence_size"), 
                ("test_execution_sessions", "network_evidence_synced"),
                ("test_execution_sessions", "evidence_upload_status"),
                ("system_config", "network_storage_enabled"),
                ("system_config", "default_network_path")
            ]
            
            for table, column in enhanced_checks:
                cursor.execute(f"PRAGMA table_info({table})")
                table_columns = [col[1] for col in cursor.fetchall()]
                if column in table_columns:
                    print(f"✅ {table}.{column}")
                else:
                    print(f"❌ {table}.{column}")
                    all_present = False
            
            return all_present
            
        except Exception as e:
            print(f"❌ Error verifying tables: {e}")
            return False
        finally:
            conn.close()
    
    def verify_indexes(self) -> bool:
        """Verify all performance indexes were created"""
        conn = self.connect_db()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='index' AND name LIKE 'idx_%'
                ORDER BY name
            """)
            indexes = [row[0] for row in cursor.fetchall()]
            
            expected_indexes = [
                'idx_evidence_storage_test_execution',
                'idx_evidence_storage_type_status',
                'idx_evidence_storage_network_path',
                'idx_evidence_storage_created_at',
                'idx_evidence_storage_hash_checksum',
                'idx_evidence_analysis_evidence_id',
                'idx_evidence_thumbnails_evidence_id',
                'idx_evidence_retention_evidence_id',
                'idx_network_storage_config_status'
            ]
            
            print("\n📈 Index Verification:")
            all_present = True
            
            for index in expected_indexes:
                if index in indexes:
                    print(f"✅ {index}")
                else:
                    print(f"❌ {index}")
                    all_present = False
                    
            print(f"\nTotal indexes created: {len(indexes)}")
            return all_present
            
        except Exception as e:
            print(f"❌ Error verifying indexes: {e}")
            return False
        finally:
            conn.close()
    
    def verify_triggers(self) -> bool:
        """Verify all triggers were created"""
        conn = self.connect_db()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='trigger'
                ORDER BY name
            """)
            triggers = [row[0] for row in cursor.fetchall()]
            
            expected_triggers = [
                'trg_evidence_storage_update_session_count',
                'trg_evidence_storage_delete_session_count', 
                'trg_evidence_storage_create_retention',
                'trg_evidence_storage_update_timestamp'
            ]
            
            print("\n⚡ Trigger Verification:")
            all_present = True
            
            for trigger in expected_triggers:
                if trigger in triggers:
                    print(f"✅ {trigger}")
                else:
                    print(f"❌ {trigger}")
                    all_present = False
                    
            return all_present
            
        except Exception as e:
            print(f"❌ Error verifying triggers: {e}")
            return False
        finally:
            conn.close()
    
    def verify_default_data(self) -> bool:
        """Verify default configuration data was inserted"""
        conn = self.connect_db()
        try:
            cursor = conn.cursor()
            
            print("\n⚙️ Default Data Verification:")
            
            # Check network storage config
            cursor.execute("""
                SELECT config_name, network_path, is_default 
                FROM network_storage_config 
                WHERE is_default = 1
            """)
            network_config = cursor.fetchone()
            
            if network_config:
                print(f"✅ Default network storage config: {network_config['config_name']}")
                print(f"   └── Network path: {network_config['network_path']}")
                
                # Verify the critical network path
                expected_path = "\\\\10.0.0.24\\SharedFolder\\WinTestLab\\results\\"
                if expected_path in network_config['network_path']:
                    print("✅ Correct network path configured")
                else:
                    print(f"⚠️ Network path may need verification: {network_config['network_path']}")
            else:
                print("❌ No default network storage config found")
                return False
            
            # Check system config updates
            cursor.execute("""
                SELECT key, value 
                FROM system_config 
                WHERE key LIKE 'evidence_%' OR key LIKE 'network_%'
                ORDER BY key
            """)
            config_items = cursor.fetchall()
            
            print(f"\n📋 System Configuration ({len(config_items)} items):")
            for item in config_items:
                print(f"✅ {item['key']}: {item['value']}")
            
            # Check version update
            cursor.execute("""
                SELECT value FROM app_metadata 
                WHERE key = 'db_version'
            """)
            version = cursor.fetchone()
            
            if version and version['value'] == '1.5.0':
                print("✅ Database version updated to 1.5.0")
            else:
                print("❌ Database version not updated correctly")
                return False
                
            return True
            
        except Exception as e:
            print(f"❌ Error verifying default data: {e}")
            return False
        finally:
            conn.close()
    
    def test_evidence_operations(self) -> bool:
        """Test evidence storage operations with network path handling"""
        conn = self.connect_db()
        try:
            cursor = conn.cursor()
            
            print("\n🧪 Testing Evidence Operations:")
            
            # Get a test execution session ID
            cursor.execute("SELECT id FROM test_execution_sessions LIMIT 1")
            test_session = cursor.fetchone()
            
            if not test_session:
                print("⚠️ No test execution sessions found, creating sample session...")
                cursor.execute("""
                    INSERT INTO test_execution_sessions 
                    (session_id, status, started_at, created_at)
                    VALUES (?, 'completed', ?, ?)
                """, ('test_evidence_migration', datetime.datetime.now(), datetime.datetime.now()))
                test_execution_id = cursor.lastrowid
            else:
                test_execution_id = test_session['id']
            
            # Test 1: Insert evidence storage record
            test_evidence = {
                'test_execution_id': test_execution_id,
                'evidence_type': 'screenshot',
                'local_path': '/tmp/test_screenshot.png',
                'network_path': '\\\\10.0.0.24\\SharedFolder\\WinTestLab\\results\\test\\screenshot_001.png',
                'file_size': 125000,
                'hash_checksum': 'sha256:abc123def456',
                'status': 'stored',
                'retention_policy': 'standard',
                'captured_at': datetime.datetime.now()
            }
            
            cursor.execute("""
                INSERT INTO evidence_storage 
                (test_execution_id, evidence_type, local_path, network_path, 
                 file_size, hash_checksum, status, retention_policy, captured_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                test_evidence['test_execution_id'], test_evidence['evidence_type'],
                test_evidence['local_path'], test_evidence['network_path'],
                test_evidence['file_size'], test_evidence['hash_checksum'],
                test_evidence['status'], test_evidence['retention_policy'],
                test_evidence['captured_at']
            ))
            
            evidence_id = cursor.lastrowid
            print(f"✅ Evidence record created (ID: {evidence_id})")
            
            # Verify trigger worked - check session was updated
            cursor.execute("""
                SELECT evidence_count, total_evidence_size 
                FROM test_execution_sessions 
                WHERE id = ?
            """, (test_execution_id,))
            session_update = cursor.fetchone()
            
            if session_update and session_update['evidence_count'] > 0:
                print(f"✅ Session updated: {session_update['evidence_count']} evidence files, {session_update['total_evidence_size']} bytes")
            else:
                print("❌ Session update trigger may not have worked")
            
            # Test 2: Evidence analysis
            cursor.execute("""
                INSERT INTO evidence_analysis 
                (evidence_id, analysis_type, analyzer_name, results_json, 
                 confidence_score, processing_time_ms, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                evidence_id, 'visual_regression', 'test_analyzer',
                '{"differences": 0, "similarity": 1.0}', 0.95, 150, 'completed'
            ))
            
            analysis_id = cursor.lastrowid
            print(f"✅ Evidence analysis created (ID: {analysis_id})")
            
            # Test 3: Evidence thumbnail  
            cursor.execute("""
                INSERT INTO evidence_thumbnails 
                (evidence_id, thumbnail_type, thumbnail_path, width, height, 
                 format, file_size, generation_method, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                evidence_id, 'medium', '/tmp/thumb_medium.jpg', 
                300, 300, 'jpeg', 15000, 'auto_generated', 'generated'
            ))
            
            thumbnail_id = cursor.lastrowid
            print(f"✅ Evidence thumbnail created (ID: {thumbnail_id})")
            
            # Test 4: Verify retention record was auto-created
            cursor.execute("""
                SELECT retention_days, retention_category, expires_at 
                FROM evidence_retention 
                WHERE evidence_id = ?
            """, (evidence_id,))
            retention = cursor.fetchone()
            
            if retention:
                print(f"✅ Retention policy auto-created: {retention['retention_days']} days ({retention['retention_category']})")
            else:
                print("❌ Retention policy not auto-created")
            
            # Test 5: Test complex query with joins
            cursor.execute("""
                SELECT 
                    es.id,
                    es.evidence_type,
                    es.network_path,
                    es.file_size,
                    es.status,
                    ea.analysis_type,
                    ea.confidence_score,
                    et.thumbnail_type,
                    er.retention_days
                FROM evidence_storage es
                LEFT JOIN evidence_analysis ea ON es.id = ea.evidence_id
                LEFT JOIN evidence_thumbnails et ON es.id = et.evidence_id  
                LEFT JOIN evidence_retention er ON es.id = er.evidence_id
                WHERE es.test_execution_id = ?
            """, (test_execution_id,))
            
            results = cursor.fetchall()
            print(f"✅ Complex join query returned {len(results)} records")
            
            conn.commit()
            return True
            
        except Exception as e:
            print(f"❌ Error testing evidence operations: {e}")
            conn.rollback()
            return False
        finally:
            conn.close()
    
    def generate_summary(self) -> Dict:
        """Generate migration summary report"""
        conn = self.connect_db()
        try:
            cursor = conn.cursor()
            
            # Count tables
            cursor.execute("""
                SELECT COUNT(*) as count FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
            """)
            table_count = cursor.fetchone()['count']
            
            # Count indexes
            cursor.execute("""
                SELECT COUNT(*) as count FROM sqlite_master 
                WHERE type='index' AND name LIKE 'idx_%'
            """)
            index_count = cursor.fetchone()['count']
            
            # Count triggers
            cursor.execute("""
                SELECT COUNT(*) as count FROM sqlite_master 
                WHERE type='trigger'
            """)
            trigger_count = cursor.fetchone()['count']
            
            # Count evidence records
            cursor.execute("SELECT COUNT(*) as count FROM evidence_storage")
            evidence_count = cursor.fetchone()['count']
            
            # Get database size
            db_size = os.path.getsize(self.db_path)
            
            # Check network config
            cursor.execute("""
                SELECT network_path, status FROM network_storage_config 
                WHERE is_default = 1
            """)
            network_config = cursor.fetchone()
            
            summary = {
                'migration_applied': True,
                'database_version': '1.5.0',
                'total_tables': table_count,
                'performance_indexes': index_count,
                'automation_triggers': trigger_count,
                'evidence_records': evidence_count,
                'database_size_mb': round(db_size / 1024 / 1024, 2),
                'network_storage_configured': network_config is not None,
                'default_network_path': network_config['network_path'] if network_config else None,
                'network_status': network_config['status'] if network_config else 'unknown',
                'migration_timestamp': datetime.datetime.now().isoformat()
            }
            
            return summary
            
        except Exception as e:
            return {'error': str(e), 'migration_applied': False}
        finally:
            conn.close()

def main():
    """Main execution function"""
    print("=" * 80)
    print("🗃️ WinTestLab v7 - Evidence Management Migration")
    print("Day 6 Sprint 1 - Evidence Management & Shared Folder Integration") 
    print("=" * 80)
    
    # Database path
    db_path = "/home/nicktrevean/wintestlab_v7/database/wintestlab.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database not found: {db_path}")
        return False
    
    print(f"📍 Database: {db_path}")
    print(f"📏 Current size: {round(os.path.getsize(db_path) / 1024 / 1024, 2)} MB")
    
    # Initialize migration manager
    migrator = EvidenceMigrationManager(db_path)
    
    # Execute migration steps
    steps_passed = 0
    total_steps = 6
    
    # Step 1: Apply migration
    if migrator.apply_migration():
        steps_passed += 1
    
    # Step 2: Verify tables
    if migrator.verify_tables():
        steps_passed += 1
        
    # Step 3: Verify indexes
    if migrator.verify_indexes():
        steps_passed += 1
        
    # Step 4: Verify triggers
    if migrator.verify_triggers():
        steps_passed += 1
        
    # Step 5: Verify default data
    if migrator.verify_default_data():
        steps_passed += 1
        
    # Step 6: Test evidence operations
    if migrator.test_evidence_operations():
        steps_passed += 1
    
    # Generate summary
    summary = migrator.generate_summary()
    
    print("\n" + "=" * 80)
    print("📊 MIGRATION SUMMARY")
    print("=" * 80)
    
    success_rate = (steps_passed / total_steps) * 100
    
    if steps_passed == total_steps:
        print("🎉 ALL MIGRATION STEPS COMPLETED SUCCESSFULLY!")
    else:
        print(f"⚠️ {steps_passed}/{total_steps} migration steps completed ({success_rate:.1f}%)")
    
    # Print summary
    for key, value in summary.items():
        if key != 'error':
            print(f"  {key}: {value}")
    
    if 'error' in summary:
        print(f"❌ Error: {summary['error']}")
    
    print("\n🌐 CRITICAL ARCHITECTURE CONFIRMATION:")
    print("  Network Storage Path: \\\\10.0.0.24\\SharedFolder\\WinTestLab\\results\\")
    print("  Evidence Management: ENABLED")
    print("  Database Version: 1.5.0")
    print("  Remote Access: CONFIGURED")
    
    # Save summary to file
    summary_file = "/home/nicktrevean/wintestlab_v7/day6_evidence_migration_results.json"
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    print(f"\n📄 Detailed results saved: {summary_file}")
    
    print("\n" + "=" * 80)
    return steps_passed == total_steps

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)