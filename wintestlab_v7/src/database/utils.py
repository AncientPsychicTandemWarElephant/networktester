"""
WinTestLab v7.0 - Database Utilities
Helper functions and utilities for database operations
"""

import os
import sqlite3
import logging
import json
import shutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Tuple
from pathlib import Path
import hashlib
import tempfile

logger = logging.getLogger(__name__)

class DatabaseUtils:
    """Utility functions for database operations and maintenance"""
    
    def __init__(self, database_path: str):
        self.database_path = database_path
        self.backup_dir = os.path.join(os.path.dirname(database_path), "backups")
        
        # Ensure backup directory exists
        os.makedirs(self.backup_dir, exist_ok=True)
    
    def get_database_size(self) -> Dict[str, float]:
        """Get database file size information"""
        try:
            if not os.path.exists(self.database_path):
                return {'size_bytes': 0, 'size_mb': 0.0, 'size_gb': 0.0}
            
            size_bytes = os.path.getsize(self.database_path)
            size_mb = size_bytes / (1024 * 1024)
            size_gb = size_mb / 1024
            
            return {
                'size_bytes': size_bytes,
                'size_mb': round(size_mb, 2),
                'size_gb': round(size_gb, 4)
            }
        except Exception as e:
            logger.error(f"Failed to get database size: {e}")
            return {'size_bytes': 0, 'size_mb': 0.0, 'size_gb': 0.0}
    
    def analyze_database(self) -> Dict[str, Any]:
        """Analyze database for optimization opportunities"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                analysis = {
                    'tables': {},
                    'indexes': [],
                    'fragmentation': 0,
                    'recommendations': []
                }
                
                # Analyze each table
                cursor = conn.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name NOT LIKE 'sqlite_%'
                """)
                
                for (table_name,) in cursor.fetchall():
                    table_info = self._analyze_table(conn, table_name)
                    analysis['tables'][table_name] = table_info
                
                # Get index information
                cursor = conn.execute("""
                    SELECT name, tbl_name, sql FROM sqlite_master 
                    WHERE type='index' AND name NOT LIKE 'sqlite_%'
                """)
                
                for row in cursor.fetchall():
                    analysis['indexes'].append({
                        'name': row[0],
                        'table': row[1],
                        'sql': row[2]
                    })
                
                # Check for fragmentation
                analysis['fragmentation'] = self._check_fragmentation(conn)
                
                # Generate recommendations
                analysis['recommendations'] = self._generate_recommendations(analysis)
                
                return analysis
                
        except Exception as e:
            logger.error(f"Database analysis failed: {e}")
            return {'error': str(e)}
    
    def _analyze_table(self, conn: sqlite3.Connection, table_name: str) -> Dict[str, Any]:
        """Analyze individual table statistics"""
        try:
            # Get row count
            cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            
            # Get table schema
            cursor = conn.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            # Estimate table size (rough approximation)
            cursor = conn.execute(f"SELECT * FROM {table_name} LIMIT 1")
            sample_row = cursor.fetchone()
            
            estimated_row_size = 0
            if sample_row:
                for value in sample_row:
                    if value is not None:
                        estimated_row_size += len(str(value))
            
            estimated_size_bytes = row_count * estimated_row_size
            
            return {
                'row_count': row_count,
                'column_count': len(columns),
                'estimated_size_bytes': estimated_size_bytes,
                'estimated_size_mb': round(estimated_size_bytes / (1024 * 1024), 4),
                'columns': [{'name': col[1], 'type': col[2], 'not_null': col[3]} for col in columns]
            }
            
        except Exception as e:
            logger.error(f"Failed to analyze table {table_name}: {e}")
            return {'error': str(e)}
    
    def _check_fragmentation(self, conn: sqlite3.Connection) -> float:
        """Check database fragmentation level"""
        try:
            # Get page count and freelist count
            cursor = conn.execute("PRAGMA page_count")
            page_count = cursor.fetchone()[0]
            
            cursor = conn.execute("PRAGMA freelist_count")
            freelist_count = cursor.fetchone()[0]
            
            if page_count > 0:
                fragmentation = (freelist_count / page_count) * 100
                return round(fragmentation, 2)
            
            return 0.0
            
        except Exception as e:
            logger.error(f"Failed to check fragmentation: {e}")
            return 0.0
    
    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate optimization recommendations based on analysis"""
        recommendations = []
        
        # Check fragmentation
        if analysis.get('fragmentation', 0) > 10:
            recommendations.append("Consider running VACUUM to reduce fragmentation")
        
        # Check for large tables without proper indexing
        for table_name, table_info in analysis.get('tables', {}).items():
            if table_info.get('row_count', 0) > 10000:
                # Check if table has indexes
                table_indexes = [idx for idx in analysis.get('indexes', []) 
                               if idx['table'] == table_name]
                if len(table_indexes) < 2:  # Assuming we need at least 2 indexes for large tables
                    recommendations.append(f"Table '{table_name}' has {table_info['row_count']} rows but only {len(table_indexes)} indexes")
        
        # Check database size
        db_size = self.get_database_size()
        if db_size['size_mb'] > 100:  # 100MB threshold
            recommendations.append("Database is large (>100MB), consider implementing data archival")
        
        if not recommendations:
            recommendations.append("Database appears to be well optimized")
        
        return recommendations
    
    def optimize_database(self) -> Dict[str, Any]:
        """Optimize database performance"""
        try:
            results = {
                'operations_performed': [],
                'before_size': self.get_database_size(),
                'after_size': {},
                'success': True
            }
            
            with sqlite3.connect(self.database_path) as conn:
                # Update table statistics
                conn.execute("ANALYZE")
                results['operations_performed'].append("Updated table statistics")
                
                # Rebuild database (VACUUM)
                conn.execute("VACUUM")
                results['operations_performed'].append("Rebuilt database structure")
                
                # Recompute index statistics
                conn.execute("REINDEX")
                results['operations_performed'].append("Rebuilt indexes")
            
            results['after_size'] = self.get_database_size()
            
            size_reduction = results['before_size']['size_mb'] - results['after_size']['size_mb']
            results['size_reduction_mb'] = round(size_reduction, 2)
            
            logger.info(f"Database optimization completed. Size reduction: {size_reduction:.2f} MB")
            return results
            
        except Exception as e:
            logger.error(f"Database optimization failed: {e}")
            return {'success': False, 'error': str(e)}
    
    def create_backup(self, backup_name: str = None) -> str:
        """Create a backup of the database with compression"""
        try:
            if not backup_name:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_name = f"wintestlab_backup_{timestamp}.db"
            
            backup_path = os.path.join(self.backup_dir, backup_name)
            
            # Create hot backup using SQLite backup API
            with sqlite3.connect(self.database_path) as source:
                with sqlite3.connect(backup_path) as backup:
                    source.backup(backup)
            
            # Get backup file size
            backup_size = os.path.getsize(backup_path)
            
            # Create backup metadata
            metadata = {
                'original_path': self.database_path,
                'backup_path': backup_path,
                'created_at': datetime.now().isoformat(),
                'size_bytes': backup_size,
                'size_mb': round(backup_size / (1024 * 1024), 2),
                'checksum': self._calculate_file_checksum(backup_path)
            }
            
            # Save metadata
            metadata_path = backup_path.replace('.db', '_metadata.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Database backup created: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Backup creation failed: {e}")
            raise
    
    def restore_backup(self, backup_path: str, verify_checksum: bool = True) -> bool:
        """Restore database from backup"""
        try:
            if not os.path.exists(backup_path):
                raise FileNotFoundError(f"Backup file not found: {backup_path}")
            
            # Verify checksum if requested
            if verify_checksum:
                metadata_path = backup_path.replace('.db', '_metadata.json')
                if os.path.exists(metadata_path):
                    with open(metadata_path, 'r') as f:
                        metadata = json.load(f)
                    
                    current_checksum = self._calculate_file_checksum(backup_path)
                    if current_checksum != metadata.get('checksum'):
                        raise Exception("Backup file checksum mismatch - file may be corrupted")
            
            # Create backup of current database
            if os.path.exists(self.database_path):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                current_backup = f"{self.database_path}.backup_{timestamp}"
                shutil.copy2(self.database_path, current_backup)
                logger.info(f"Current database backed up to: {current_backup}")
            
            # Restore from backup
            shutil.copy2(backup_path, self.database_path)
            
            # Verify restored database
            with sqlite3.connect(self.database_path) as conn:
                conn.execute("SELECT 1").fetchone()  # Basic connectivity test
            
            logger.info(f"Database restored from backup: {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Backup restoration failed: {e}")
            return False
    
    def list_backups(self) -> List[Dict[str, Any]]:
        """List available database backups"""
        try:
            backups = []
            
            if not os.path.exists(self.backup_dir):
                return backups
            
            for filename in os.listdir(self.backup_dir):
                if filename.endswith('.db'):
                    backup_path = os.path.join(self.backup_dir, filename)
                    metadata_path = backup_path.replace('.db', '_metadata.json')
                    
                    backup_info = {
                        'filename': filename,
                        'path': backup_path,
                        'size_bytes': os.path.getsize(backup_path),
                        'created_at': datetime.fromtimestamp(os.path.getctime(backup_path)).isoformat()
                    }
                    
                    # Load metadata if available
                    if os.path.exists(metadata_path):
                        try:
                            with open(metadata_path, 'r') as f:
                                metadata = json.load(f)
                            backup_info.update(metadata)
                        except Exception as e:
                            logger.warning(f"Failed to load backup metadata for {filename}: {e}")
                    
                    backups.append(backup_info)
            
            # Sort by creation date (newest first)
            backups.sort(key=lambda x: x.get('created_at', ''), reverse=True)
            return backups
            
        except Exception as e:
            logger.error(f"Failed to list backups: {e}")
            return []
    
    def cleanup_old_backups(self, keep_count: int = 10, keep_days: int = 30) -> Dict[str, Any]:
        """Clean up old backup files"""
        try:
            backups = self.list_backups()
            
            if not backups:
                return {'removed_count': 0, 'kept_count': 0}
            
            cutoff_date = datetime.now() - timedelta(days=keep_days)
            backups_to_remove = []
            
            # Keep most recent backups and those within keep_days
            for i, backup in enumerate(backups):
                backup_date = datetime.fromisoformat(backup['created_at'])
                
                # Remove if beyond keep_count and older than keep_days
                if i >= keep_count and backup_date < cutoff_date:
                    backups_to_remove.append(backup)
            
            removed_count = 0
            for backup in backups_to_remove:
                try:
                    os.remove(backup['path'])
                    
                    # Remove metadata file if it exists
                    metadata_path = backup['path'].replace('.db', '_metadata.json')
                    if os.path.exists(metadata_path):
                        os.remove(metadata_path)
                    
                    removed_count += 1
                    logger.debug(f"Removed old backup: {backup['filename']}")
                    
                except Exception as e:
                    logger.warning(f"Failed to remove backup {backup['filename']}: {e}")
            
            kept_count = len(backups) - removed_count
            
            logger.info(f"Backup cleanup completed: {removed_count} removed, {kept_count} kept")
            return {'removed_count': removed_count, 'kept_count': kept_count}
            
        except Exception as e:
            logger.error(f"Backup cleanup failed: {e}")
            return {'error': str(e)}
    
    def verify_database_integrity(self) -> Dict[str, Any]:
        """Verify database integrity and consistency"""
        try:
            results = {
                'integrity_check': False,
                'foreign_key_check': False,
                'quick_check': False,
                'issues_found': [],
                'tables_checked': 0
            }
            
            with sqlite3.connect(self.database_path) as conn:
                # Enable foreign key constraints for checking
                conn.execute("PRAGMA foreign_keys = ON")
                
                # Full integrity check
                cursor = conn.execute("PRAGMA integrity_check")
                integrity_results = cursor.fetchall()
                
                if len(integrity_results) == 1 and integrity_results[0][0] == 'ok':
                    results['integrity_check'] = True
                else:
                    results['issues_found'].extend([row[0] for row in integrity_results])
                
                # Foreign key check
                cursor = conn.execute("PRAGMA foreign_key_check")
                fk_results = cursor.fetchall()
                
                if not fk_results:
                    results['foreign_key_check'] = True
                else:
                    results['issues_found'].extend([f"Foreign key violation: {row}" for row in fk_results])
                
                # Quick check
                cursor = conn.execute("PRAGMA quick_check")
                quick_results = cursor.fetchall()
                
                if len(quick_results) == 1 and quick_results[0][0] == 'ok':
                    results['quick_check'] = True
                else:
                    results['issues_found'].extend([row[0] for row in quick_results])
                
                # Count tables checked
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM sqlite_master 
                    WHERE type='table' AND name NOT LIKE 'sqlite_%'
                """)
                results['tables_checked'] = cursor.fetchone()[0]
            
            results['overall_status'] = (
                results['integrity_check'] and 
                results['foreign_key_check'] and 
                results['quick_check']
            )
            
            if results['overall_status']:
                logger.info("Database integrity verification passed")
            else:
                logger.warning(f"Database integrity issues found: {len(results['issues_found'])}")
            
            return results
            
        except Exception as e:
            logger.error(f"Database integrity check failed: {e}")
            return {'error': str(e), 'overall_status': False}
    
    def export_table_data(self, table_name: str, output_path: str, 
                         format: str = 'json') -> bool:
        """Export table data to various formats"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute(f"SELECT * FROM {table_name}")
                rows = cursor.fetchall()
                
                if format.lower() == 'json':
                    data = [dict(row) for row in rows]
                    with open(output_path, 'w') as f:
                        json.dump(data, f, indent=2, default=str)
                
                elif format.lower() == 'csv':
                    import csv
                    with open(output_path, 'w', newline='') as f:
                        if rows:
                            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                            writer.writeheader()
                            for row in rows:
                                writer.writerow(dict(row))
                
                else:
                    raise ValueError(f"Unsupported export format: {format}")
                
                logger.info(f"Exported {len(rows)} rows from {table_name} to {output_path}")
                return True
                
        except Exception as e:
            logger.error(f"Table export failed: {e}")
            return False
    
    def _calculate_file_checksum(self, file_path: str) -> str:
        """Calculate MD5 checksum of a file"""
        hash_md5 = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def get_connection_info(self) -> Dict[str, Any]:
        """Get database connection and configuration information"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                info = {
                    'database_path': self.database_path,
                    'sqlite_version': sqlite3.sqlite_version,
                    'python_sqlite_version': sqlite3.version
                }
                
                # Get PRAGMA settings
                pragmas = [
                    'journal_mode', 'synchronous', 'cache_size', 'temp_store',
                    'foreign_keys', 'page_size', 'auto_vacuum'
                ]
                
                for pragma in pragmas:
                    try:
                        cursor = conn.execute(f"PRAGMA {pragma}")
                        value = cursor.fetchone()
                        info[pragma] = value[0] if value else None
                    except Exception:
                        info[pragma] = 'unknown'
                
                return info
                
        except Exception as e:
            logger.error(f"Failed to get connection info: {e}")
            return {'error': str(e)}
    
    def migrate_data(self, source_db_path: str, table_mapping: Dict[str, str] = None) -> Dict[str, Any]:
        """Migrate data from another SQLite database"""
        try:
            if not os.path.exists(source_db_path):
                raise FileNotFoundError(f"Source database not found: {source_db_path}")
            
            results = {
                'tables_migrated': 0,
                'rows_migrated': 0,
                'errors': []
            }
            
            with sqlite3.connect(source_db_path) as source:
                with sqlite3.connect(self.database_path) as target:
                    # Get list of tables to migrate
                    cursor = source.execute("""
                        SELECT name FROM sqlite_master 
                        WHERE type='table' AND name NOT LIKE 'sqlite_%'
                    """)
                    
                    source_tables = [row[0] for row in cursor.fetchall()]
                    
                    for source_table in source_tables:
                        target_table = table_mapping.get(source_table, source_table) if table_mapping else source_table
                        
                        try:
                            # Check if target table exists
                            cursor = target.execute("""
                                SELECT name FROM sqlite_master 
                                WHERE type='table' AND name=?
                            """, (target_table,))
                            
                            if not cursor.fetchone():
                                logger.warning(f"Target table {target_table} does not exist, skipping {source_table}")
                                continue
                            
                            # Get data from source table
                            source_cursor = source.execute(f"SELECT * FROM {source_table}")
                            rows = source_cursor.fetchall()
                            
                            if rows:
                                # Get column names
                                columns = [description[0] for description in source_cursor.description]
                                placeholders = ','.join(['?' for _ in columns])
                                
                                # Insert into target table
                                target.executemany(
                                    f"INSERT OR REPLACE INTO {target_table} ({','.join(columns)}) VALUES ({placeholders})",
                                    rows
                                )
                                
                                results['rows_migrated'] += len(rows)
                                results['tables_migrated'] += 1
                                
                                logger.info(f"Migrated {len(rows)} rows from {source_table} to {target_table}")
                        
                        except Exception as e:
                            error_msg = f"Failed to migrate table {source_table}: {e}"
                            logger.error(error_msg)
                            results['errors'].append(error_msg)
            
            return results
            
        except Exception as e:
            logger.error(f"Data migration failed: {e}")
            return {'error': str(e)}