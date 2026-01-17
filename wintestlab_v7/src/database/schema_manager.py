"""
WinTestLab v7.0 - Schema Manager
Manages SQLite database schema creation, updates, and migrations
"""

import os
import sqlite3
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import json

logger = logging.getLogger(__name__)

class SchemaManager:
    """Manages SQLite database schema for WinTestLab v7"""
    
    def __init__(self, database_path: str):
        self.database_path = database_path
        self.schema_version = "1.0.0"
        self.migrations_dir = Path(__file__).parent.parent.parent / "database" / "migrations"
        
        # Ensure database directory exists
        os.makedirs(os.path.dirname(database_path) or ".", exist_ok=True)
    
    def initialize_schema(self) -> bool:
        """Initialize complete database schema"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                # Enable foreign key constraints and optimize SQLite
                self._optimize_sqlite(conn)
                
                # Create core tables
                self._create_user_tables(conn)
                self._create_test_management_tables(conn)
                self._create_test_execution_tables(conn)
                self._create_browser_automation_tables(conn)
                self._create_artifact_tables(conn)
                self._create_reporting_tables(conn)
                self._create_collaboration_tables(conn)
                self._create_system_tables(conn)
                
                # Create indexes
                self._create_indexes(conn)
                
                # Create views
                self._create_views(conn)
                
                # Create triggers
                self._create_triggers(conn)
                
                # Insert initial data
                self._insert_initial_data(conn)
                
                # Set schema version
                self._set_schema_version(conn)
                
                conn.commit()
                logger.info(f"Database schema initialized successfully at {self.database_path}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to initialize database schema: {e}")
            return False
    
    def _optimize_sqlite(self, conn: sqlite3.Connection):
        """Apply SQLite performance optimizations"""
        optimizations = [
            "PRAGMA journal_mode = WAL",
            "PRAGMA synchronous = NORMAL", 
            "PRAGMA cache_size = 10000",
            "PRAGMA temp_store = MEMORY",
            "PRAGMA mmap_size = 268435456",
            "PRAGMA foreign_keys = ON"
        ]
        
        for pragma in optimizations:
            conn.execute(pragma)
            logger.debug(f"Applied optimization: {pragma}")
    
    def _create_user_tables(self, conn: sqlite3.Connection):
        """Create user management tables"""
        
        # Users table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE,
                full_name TEXT,
                password_hash TEXT,
                role TEXT NOT NULL DEFAULT 'user',
                is_active INTEGER DEFAULT 1,
                last_login DATETIME,
                preferences TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT chk_role CHECK (role IN ('user', 'admin'))
            )
        """)
        
        # User sessions
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token TEXT UNIQUE NOT NULL,
                expires_at DATETIME NOT NULL,
                user_agent TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)
        
        # Audit logs
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                entity_type TEXT,
                entity_id INTEGER,
                details TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        logger.debug("Created user management tables")
    
    def _create_test_management_tables(self, conn: sqlite3.Connection):
        """Create test management tables"""
        
        # Test plans (Projects)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS test_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                test_type TEXT NOT NULL,
                status TEXT DEFAULT 'draft',
                config TEXT DEFAULT '{}',
                tags TEXT,
                created_by INTEGER,
                updated_by INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                deleted_at DATETIME,
                FOREIGN KEY (created_by) REFERENCES users(id),
                FOREIGN KEY (updated_by) REFERENCES users(id),
                CONSTRAINT chk_test_type CHECK (test_type IN ('UNIT', 'INTEGRATION', 'E2E', 'PERFORMANCE')),
                CONSTRAINT chk_status CHECK (status IN ('draft', 'active', 'archived'))
            )
        """)
        
        # Test cases
        conn.execute("""
            CREATE TABLE IF NOT EXISTS test_cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_plan_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                priority INTEGER DEFAULT 5,
                estimated_duration INTEGER,
                preconditions TEXT,
                steps TEXT NOT NULL,
                expected_results TEXT NOT NULL,
                tags TEXT,
                is_automated INTEGER DEFAULT 0,
                created_by INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (test_plan_id) REFERENCES test_plans(id) ON DELETE CASCADE,
                FOREIGN KEY (created_by) REFERENCES users(id),
                CONSTRAINT chk_priority CHECK (priority BETWEEN 1 AND 10)
            )
        """)
        
        # Test data templates
        conn.execute("""
            CREATE TABLE IF NOT EXISTS test_data_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                data_type TEXT NOT NULL,
                template TEXT NOT NULL,
                generation_rules TEXT,
                is_active INTEGER DEFAULT 1,
                created_by INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (created_by) REFERENCES users(id),
                CONSTRAINT chk_data_type CHECK (data_type IN ('USER', 'PRODUCT', 'ORDER', 'CUSTOM'))
            )
        """)
        
        # Environments (Test Suites)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS environments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                base_url TEXT,
                config TEXT DEFAULT '{}',
                is_active INTEGER DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT chk_env_type CHECK (type IN ('development', 'staging', 'production'))
            )
        """)
        
        logger.debug("Created test management tables")
    
    def _create_test_execution_tables(self, conn: sqlite3.Connection):
        """Create test execution tables"""
        
        # Test executions
        conn.execute("""
            CREATE TABLE IF NOT EXISTS test_executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_plan_id INTEGER NOT NULL,
                environment_id INTEGER,
                status TEXT NOT NULL,
                trigger_type TEXT,
                started_at DATETIME,
                completed_at DATETIME,
                duration_ms INTEGER,
                config TEXT,
                executed_by INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (test_plan_id) REFERENCES test_plans(id),
                FOREIGN KEY (environment_id) REFERENCES environments(id),
                FOREIGN KEY (executed_by) REFERENCES users(id),
                CONSTRAINT chk_exec_status CHECK (status IN ('pending', 'running', 'completed', 'failed', 'cancelled')),
                CONSTRAINT chk_trigger_type CHECK (trigger_type IN ('manual', 'scheduled', 'api'))
            )
        """)
        
        # Test results
        conn.execute("""
            CREATE TABLE IF NOT EXISTS test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id INTEGER NOT NULL,
                test_case_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                duration_ms INTEGER,
                attempts INTEGER DEFAULT 1,
                error_message TEXT,
                error_stack_trace TEXT,
                actual_results TEXT,
                metadata TEXT,
                started_at DATETIME,
                completed_at DATETIME,
                FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
                FOREIGN KEY (test_case_id) REFERENCES test_cases(id),
                CONSTRAINT chk_result_status CHECK (status IN ('passed', 'failed', 'skipped', 'error'))
            )
        """)
        
        # Test step results
        conn.execute("""
            CREATE TABLE IF NOT EXISTS test_step_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_result_id INTEGER NOT NULL,
                step_index INTEGER NOT NULL,
                step_name TEXT,
                status TEXT NOT NULL,
                duration_ms INTEGER,
                screenshot_path TEXT,
                error_details TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (test_result_id) REFERENCES test_results(id) ON DELETE CASCADE,
                CONSTRAINT chk_step_status CHECK (status IN ('passed', 'failed', 'skipped', 'error'))
            )
        """)
        
        # Retry attempts
        conn.execute("""
            CREATE TABLE IF NOT EXISTS retry_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_result_id INTEGER NOT NULL,
                attempt_number INTEGER NOT NULL,
                status TEXT NOT NULL,
                error_message TEXT,
                retry_reason TEXT,
                started_at DATETIME,
                completed_at DATETIME,
                FOREIGN KEY (test_result_id) REFERENCES test_results(id) ON DELETE CASCADE,
                CONSTRAINT chk_retry_status CHECK (status IN ('passed', 'failed', 'skipped', 'error'))
            )
        """)
        
        logger.debug("Created test execution tables")
    
    def _create_browser_automation_tables(self, conn: sqlite3.Connection):
        """Create browser automation tables"""
        
        # Browser sessions
        conn.execute("""
            CREATE TABLE IF NOT EXISTS browser_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id INTEGER,
                browser_type TEXT NOT NULL,
                version TEXT,
                headless INTEGER DEFAULT 1,
                viewport_width INTEGER,
                viewport_height INTEGER,
                user_agent TEXT,
                session_data TEXT,
                status TEXT,
                started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                closed_at DATETIME,
                FOREIGN KEY (execution_id) REFERENCES test_executions(id),
                CONSTRAINT chk_browser_type CHECK (browser_type IN ('chromium', 'firefox', 'webkit')),
                CONSTRAINT chk_browser_status CHECK (status IN ('active', 'idle', 'closed', 'crashed'))
            )
        """)
        
        # Page interactions
        conn.execute("""
            CREATE TABLE IF NOT EXISTS page_interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                test_result_id INTEGER,
                interaction_type TEXT,
                selector TEXT,
                value TEXT,
                success INTEGER,
                duration_ms INTEGER,
                error_message TEXT,
                screenshot_before_path TEXT,
                screenshot_after_path TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES browser_sessions(id) ON DELETE CASCADE,
                FOREIGN KEY (test_result_id) REFERENCES test_results(id),
                CONSTRAINT chk_interaction_type CHECK (interaction_type IN ('click', 'type', 'select', 'navigate', 'wait'))
            )
        """)
        
        # Network logs
        conn.execute("""
            CREATE TABLE IF NOT EXISTS network_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                request_id TEXT,
                method TEXT,
                url TEXT,
                status_code INTEGER,
                request_headers TEXT,
                response_headers TEXT,
                request_body TEXT,
                response_body TEXT,
                duration_ms INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES browser_sessions(id) ON DELETE CASCADE
            )
        """)
        
        # Console logs
        conn.execute("""
            CREATE TABLE IF NOT EXISTS console_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                level TEXT,
                message TEXT,
                source TEXT,
                line_number INTEGER,
                timestamp DATETIME,
                FOREIGN KEY (session_id) REFERENCES browser_sessions(id) ON DELETE CASCADE,
                CONSTRAINT chk_log_level CHECK (level IN ('log', 'info', 'warn', 'error'))
            )
        """)
        
        logger.debug("Created browser automation tables")
    
    def _create_artifact_tables(self, conn: sqlite3.Connection):
        """Create artifact and evidence tables"""
        
        # Test artifacts
        conn.execute("""
            CREATE TABLE IF NOT EXISTS test_artifacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id INTEGER,
                test_result_id INTEGER,
                artifact_type TEXT NOT NULL,
                name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_size INTEGER,
                mime_type TEXT,
                metadata TEXT,
                retention_days INTEGER DEFAULT 30,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (execution_id) REFERENCES test_executions(id) ON DELETE CASCADE,
                FOREIGN KEY (test_result_id) REFERENCES test_results(id),
                CONSTRAINT chk_artifact_type CHECK (artifact_type IN ('screenshot', 'video', 'log', 'har', 'report'))
            )
        """)
        
        # Visual baselines
        conn.execute("""
            CREATE TABLE IF NOT EXISTS visual_baselines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_case_id INTEGER NOT NULL,
                environment_id INTEGER,
                name TEXT NOT NULL,
                image_path TEXT NOT NULL,
                viewport_width INTEGER,
                viewport_height INTEGER,
                browser_type TEXT,
                is_active INTEGER DEFAULT 1,
                approved_by INTEGER,
                approved_at DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (test_case_id) REFERENCES test_cases(id),
                FOREIGN KEY (environment_id) REFERENCES environments(id),
                FOREIGN KEY (approved_by) REFERENCES users(id)
            )
        """)
        
        # Visual comparisons
        conn.execute("""
            CREATE TABLE IF NOT EXISTS visual_comparisons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_result_id INTEGER NOT NULL,
                baseline_id INTEGER NOT NULL,
                similarity_score REAL,
                diff_image_path TEXT,
                regions_compared TEXT,
                passed INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (test_result_id) REFERENCES test_results(id),
                FOREIGN KEY (baseline_id) REFERENCES visual_baselines(id),
                CONSTRAINT chk_similarity CHECK (similarity_score BETWEEN 0.0 AND 1.0)
            )
        """)
        
        logger.debug("Created artifact tables")
    
    def _create_reporting_tables(self, conn: sqlite3.Connection):
        """Create reporting and analytics tables"""
        
        # Generated reports
        conn.execute("""
            CREATE TABLE IF NOT EXISTS generated_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                report_type TEXT NOT NULL,
                format TEXT NOT NULL,
                file_path TEXT,
                parameters TEXT,
                generated_by INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (generated_by) REFERENCES users(id),
                CONSTRAINT chk_report_type CHECK (report_type IN ('execution', 'trend', 'summary', 'custom')),
                CONSTRAINT chk_report_format CHECK (format IN ('html', 'pdf', 'json', 'csv'))
            )
        """)
        
        # Test metrics
        conn.execute("""
            CREATE TABLE IF NOT EXISTS test_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_name TEXT NOT NULL,
                metric_value REAL,
                tags TEXT,
                execution_id INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (execution_id) REFERENCES test_executions(id)
            )
        """)
        
        # Performance metrics
        conn.execute("""
            CREATE TABLE IF NOT EXISTS performance_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_result_id INTEGER NOT NULL,
                page_load_time_ms INTEGER,
                first_contentful_paint_ms INTEGER,
                time_to_interactive_ms INTEGER,
                largest_contentful_paint_ms INTEGER,
                cumulative_layout_shift REAL,
                first_input_delay_ms INTEGER,
                total_blocking_time_ms INTEGER,
                memory_usage_mb INTEGER,
                cpu_usage_percent REAL,
                network_requests_count INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (test_result_id) REFERENCES test_results(id)
            )
        """)
        
        logger.debug("Created reporting tables")
    
    def _create_collaboration_tables(self, conn: sqlite3.Connection):
        """Create human collaboration tables"""
        
        # Review sessions
        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id INTEGER,
                test_result_id INTEGER,
                status TEXT NOT NULL,
                reviewer_id INTEGER,
                comments TEXT,
                review_data TEXT,
                started_at DATETIME,
                completed_at DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (execution_id) REFERENCES test_executions(id),
                FOREIGN KEY (test_result_id) REFERENCES test_results(id),
                FOREIGN KEY (reviewer_id) REFERENCES users(id),
                CONSTRAINT chk_review_status CHECK (status IN ('pending', 'in_progress', 'approved', 'rejected'))
            )
        """)
        
        # Human observations
        conn.execute("""
            CREATE TABLE IF NOT EXISTS human_observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id INTEGER,
                test_result_id INTEGER,
                observer_id INTEGER NOT NULL,
                observation_type TEXT,
                severity TEXT,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                screenshots TEXT,
                metadata TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (execution_id) REFERENCES test_executions(id),
                FOREIGN KEY (test_result_id) REFERENCES test_results(id),
                FOREIGN KEY (observer_id) REFERENCES users(id),
                CONSTRAINT chk_observation_type CHECK (observation_type IN ('bug', 'suggestion', 'note', 'issue')),
                CONSTRAINT chk_severity CHECK (severity IN ('critical', 'high', 'medium', 'low'))
            )
        """)
        
        logger.debug("Created collaboration tables")
    
    def _create_system_tables(self, conn: sqlite3.Connection):
        """Create system management tables"""
        
        # System health
        conn.execute("""
            CREATE TABLE IF NOT EXISTS system_health (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                component TEXT NOT NULL,
                status TEXT NOT NULL,
                response_time_ms INTEGER,
                error_rate REAL,
                metrics TEXT,
                checked_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT chk_component CHECK (component IN ('application', 'database', 'browser', 'filesystem')),
                CONSTRAINT chk_health_status CHECK (status IN ('healthy', 'degraded', 'down'))
            )
        """)
        
        # Background jobs
        conn.execute("""
            CREATE TABLE IF NOT EXISTS background_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_type TEXT NOT NULL,
                status TEXT NOT NULL,
                payload TEXT,
                result TEXT,
                error_message TEXT,
                attempts INTEGER DEFAULT 0,
                scheduled_at DATETIME,
                started_at DATETIME,
                completed_at DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT chk_job_status CHECK (status IN ('pending', 'running', 'completed', 'failed'))
            )
        """)
        
        # System configuration
        conn.execute("""
            CREATE TABLE IF NOT EXISTS system_config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                description TEXT,
                updated_by INTEGER,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (updated_by) REFERENCES users(id)
            )
        """)
        
        logger.debug("Created system tables")
    
    def _create_indexes(self, conn: sqlite3.Connection):
        """Create database indexes for performance"""
        indexes = [
            # User indexes
            "CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)",
            "CREATE INDEX IF NOT EXISTS idx_users_email ON users(email) WHERE email IS NOT NULL",
            "CREATE INDEX IF NOT EXISTS idx_sessions_token ON user_sessions(token)",
            "CREATE INDEX IF NOT EXISTS idx_sessions_expires ON user_sessions(expires_at)",
            "CREATE INDEX IF NOT EXISTS idx_audit_user_date ON audit_logs(user_id, created_at DESC)",
            
            # Test management indexes
            "CREATE INDEX IF NOT EXISTS idx_test_plans_status ON test_plans(status) WHERE deleted_at IS NULL",
            "CREATE INDEX IF NOT EXISTS idx_test_plans_type ON test_plans(test_type)",
            "CREATE INDEX IF NOT EXISTS idx_test_cases_plan ON test_cases(test_plan_id)",
            "CREATE INDEX IF NOT EXISTS idx_test_cases_priority ON test_cases(priority DESC)",
            "CREATE INDEX IF NOT EXISTS idx_environments_active ON environments(is_active)",
            
            # Execution indexes
            "CREATE INDEX IF NOT EXISTS idx_executions_status ON test_executions(status)",
            "CREATE INDEX IF NOT EXISTS idx_executions_date ON test_executions(created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_executions_plan ON test_executions(test_plan_id)",
            "CREATE INDEX IF NOT EXISTS idx_results_execution ON test_results(execution_id)",
            "CREATE INDEX IF NOT EXISTS idx_results_status ON test_results(status)",
            "CREATE INDEX IF NOT EXISTS idx_results_case ON test_results(test_case_id)",
            "CREATE INDEX IF NOT EXISTS idx_step_results_result ON test_step_results(test_result_id)",
            
            # Browser automation indexes
            "CREATE INDEX IF NOT EXISTS idx_browser_sessions_execution ON browser_sessions(execution_id)",
            "CREATE INDEX IF NOT EXISTS idx_browser_sessions_status ON browser_sessions(status)",
            "CREATE INDEX IF NOT EXISTS idx_page_interactions_session ON page_interactions(session_id)",
            "CREATE INDEX IF NOT EXISTS idx_network_logs_session ON network_logs(session_id)",
            "CREATE INDEX IF NOT EXISTS idx_console_logs_session ON console_logs(session_id)",
            
            # Artifact indexes
            "CREATE INDEX IF NOT EXISTS idx_artifacts_execution ON test_artifacts(execution_id)",
            "CREATE INDEX IF NOT EXISTS idx_artifacts_result ON test_artifacts(test_result_id)",
            "CREATE INDEX IF NOT EXISTS idx_artifacts_type ON test_artifacts(artifact_type)",
            "CREATE INDEX IF NOT EXISTS idx_artifacts_retention ON test_artifacts(created_at, retention_days)",
            "CREATE INDEX IF NOT EXISTS idx_visual_baselines_case ON visual_baselines(test_case_id)",
            "CREATE INDEX IF NOT EXISTS idx_visual_comparisons_result ON visual_comparisons(test_result_id)",
            
            # Reporting indexes
            "CREATE INDEX IF NOT EXISTS idx_reports_type ON generated_reports(report_type)",
            "CREATE INDEX IF NOT EXISTS idx_reports_created ON generated_reports(created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_metrics_name_time ON test_metrics(metric_name, timestamp DESC)",
            "CREATE INDEX IF NOT EXISTS idx_metrics_execution ON test_metrics(execution_id)",
            "CREATE INDEX IF NOT EXISTS idx_performance_result ON performance_metrics(test_result_id)",
            
            # Collaboration indexes
            "CREATE INDEX IF NOT EXISTS idx_review_sessions_execution ON review_sessions(execution_id)",
            "CREATE INDEX IF NOT EXISTS idx_review_sessions_status ON review_sessions(status)",
            "CREATE INDEX IF NOT EXISTS idx_observations_execution ON human_observations(execution_id)",
            "CREATE INDEX IF NOT EXISTS idx_observations_type ON human_observations(observation_type)",
            
            # System indexes
            "CREATE INDEX IF NOT EXISTS idx_health_component_time ON system_health(component, checked_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_jobs_type_status ON background_jobs(job_type, status)",
            "CREATE INDEX IF NOT EXISTS idx_jobs_scheduled ON background_jobs(scheduled_at) WHERE status = 'pending'"
        ]
        
        for index_sql in indexes:
            conn.execute(index_sql)
        
        logger.debug(f"Created {len(indexes)} database indexes")
    
    def _create_views(self, conn: sqlite3.Connection):
        """Create database views for common queries"""
        views = [
            # Execution summary view
            """CREATE VIEW IF NOT EXISTS execution_summary AS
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
            GROUP BY e.id""",
            
            # Active test plans view
            """CREATE VIEW IF NOT EXISTS active_test_plans AS
            SELECT *
            FROM test_plans
            WHERE deleted_at IS NULL AND status = 'active'""",
            
            # Recent test results view
            """CREATE VIEW IF NOT EXISTS recent_test_results AS
            SELECT 
                r.*,
                tc.name as test_case_name,
                e.test_plan_id,
                tp.name as test_plan_name
            FROM test_results r
            JOIN test_cases tc ON r.test_case_id = tc.id
            JOIN test_executions e ON r.execution_id = e.id
            JOIN test_plans tp ON e.test_plan_id = tp.id
            ORDER BY r.completed_at DESC"""
        ]
        
        for view_sql in views:
            conn.execute(view_sql)
        
        logger.debug(f"Created {len(views)} database views")
    
    def _create_triggers(self, conn: sqlite3.Connection):
        """Create database triggers for automated actions"""
        triggers = [
            # Auto-update timestamp triggers
            """CREATE TRIGGER IF NOT EXISTS users_updated_at 
            AFTER UPDATE ON users
            FOR EACH ROW
            BEGIN
                UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END""",
            
            """CREATE TRIGGER IF NOT EXISTS test_plans_updated_at 
            AFTER UPDATE ON test_plans
            FOR EACH ROW
            BEGIN
                UPDATE test_plans SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END""",
            
            """CREATE TRIGGER IF NOT EXISTS test_cases_updated_at 
            AFTER UPDATE ON test_cases
            FOR EACH ROW
            BEGIN
                UPDATE test_cases SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
            END"""
        ]
        
        for trigger_sql in triggers:
            conn.execute(trigger_sql)
        
        logger.debug(f"Created {len(triggers)} database triggers")
    
    def _insert_initial_data(self, conn: sqlite3.Connection):
        """Insert initial data required for application"""
        
        # Default admin user
        conn.execute("""
            INSERT OR IGNORE INTO users (username, email, full_name, role) 
            VALUES ('admin', 'admin@wintestlab.local', 'Administrator', 'admin')
        """)
        
        # Default environment
        conn.execute("""
            INSERT OR IGNORE INTO environments (name, type, base_url) 
            VALUES ('Local', 'development', 'http://localhost')
        """)
        
        # Default system configuration
        config_items = [
            ('app_version', '"1.0.0"', 'Application version'),
            ('default_browser', '"chromium"', 'Default browser for testing'),
            ('max_parallel_tests', '4', 'Maximum parallel test execution'),
            ('screenshot_on_failure', 'true', 'Take screenshot on test failure'),
            ('artifact_retention_days', '30', 'Default artifact retention period'),
            ('log_level', '"INFO"', 'Application log level')
        ]
        
        for key, value, description in config_items:
            conn.execute("""
                INSERT OR IGNORE INTO system_config (key, value, description) 
                VALUES (?, ?, ?)
            """, (key, value, description))
        
        logger.debug("Inserted initial application data")
    
    def _set_schema_version(self, conn: sqlite3.Connection):
        """Set the current schema version"""
        conn.execute("""
            INSERT OR REPLACE INTO system_config (key, value, description, updated_at)
            VALUES ('schema_version', ?, 'Database schema version', ?)
        """, (f'"{self.schema_version}"', datetime.now().isoformat()))
        
        logger.info(f"Set database schema version to {self.schema_version}")
    
    def get_schema_version(self) -> Optional[str]:
        """Get the current schema version from database"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                cursor = conn.execute("""
                    SELECT value FROM system_config WHERE key = 'schema_version'
                """)
                result = cursor.fetchone()
                if result:
                    return json.loads(result[0])
                return None
        except Exception as e:
            logger.warning(f"Could not get schema version: {e}")
            return None
    
    def validate_schema(self) -> bool:
        """Validate that the database schema is complete and correct"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                # Check that all required tables exist
                cursor = conn.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name NOT LIKE 'sqlite_%'
                """)
                tables = [row[0] for row in cursor.fetchall()]
                
                required_tables = {
                    'users', 'user_sessions', 'audit_logs',
                    'test_plans', 'test_cases', 'test_data_templates', 'environments',
                    'test_executions', 'test_results', 'test_step_results', 'retry_attempts',
                    'browser_sessions', 'page_interactions', 'network_logs', 'console_logs',
                    'test_artifacts', 'visual_baselines', 'visual_comparisons',
                    'generated_reports', 'test_metrics', 'performance_metrics',
                    'review_sessions', 'human_observations',
                    'system_health', 'background_jobs', 'system_config'
                }
                
                missing_tables = required_tables - set(tables)
                if missing_tables:
                    logger.error(f"Missing required tables: {missing_tables}")
                    return False
                
                # Check schema version
                current_version = self.get_schema_version()
                if current_version != self.schema_version:
                    logger.warning(f"Schema version mismatch: expected {self.schema_version}, found {current_version}")
                
                logger.info("Database schema validation completed successfully")
                return True
                
        except Exception as e:
            logger.error(f"Schema validation failed: {e}")
            return False
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get comprehensive database statistics"""
        try:
            with sqlite3.connect(self.database_path) as conn:
                stats = {
                    'schema_version': self.get_schema_version(),
                    'database_path': self.database_path,
                    'database_size_mb': round(os.path.getsize(self.database_path) / (1024 * 1024), 2),
                    'tables': {},
                    'indexes': 0,
                    'views': 0,
                    'triggers': 0
                }
                
                # Count records in each table
                cursor = conn.execute("""
                    SELECT name FROM sqlite_master 
                    WHERE type='table' AND name NOT LIKE 'sqlite_%'
                    ORDER BY name
                """)
                
                for (table_name,) in cursor.fetchall():
                    try:
                        count_cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
                        count = count_cursor.fetchone()[0]
                        stats['tables'][table_name] = count
                    except Exception as e:
                        logger.warning(f"Could not count records in {table_name}: {e}")
                        stats['tables'][table_name] = -1
                
                # Count indexes, views, triggers
                for obj_type in ['index', 'view', 'trigger']:
                    cursor = conn.execute("""
                        SELECT COUNT(*) FROM sqlite_master 
                        WHERE type=? AND name NOT LIKE 'sqlite_%'
                    """, (obj_type,))
                    stats[f"{obj_type}s"] = cursor.fetchone()[0]
                
                return stats
                
        except Exception as e:
            logger.error(f"Failed to get database stats: {e}")
            return {'error': str(e)}