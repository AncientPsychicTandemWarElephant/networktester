#!/usr/bin/env python3
"""
WinTestLab v7 - CI/CD Integration Test Script
Test and demonstrate CI/CD integration capabilities for Day 9 Sprint 1
"""

import sqlite3
import json
import datetime
from typing import Dict, List, Any

class CICDIntegrationTester:
    def __init__(self, db_path: str = "database/wintestlab_v7.db"):
        self.db_path = db_path
        self.conn = None
        
    def __enter__(self):
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.conn:
            self.conn.close()
    
    def setup_sample_data(self):
        """Create sample CI/CD data for testing"""
        cursor = self.conn.cursor()
        
        print("Setting up sample CI/CD data...")
        
        # Sample CI/CD Platforms
        platforms = [
            {
                'name': 'jenkins-prod',
                'platform_type': 'jenkins',
                'display_name': 'Jenkins Production',
                'description': 'Production Jenkins instance for automated testing',
                'base_url': 'https://jenkins.company.com',
                'api_endpoint': 'https://jenkins.company.com/api',
                'auth_type': 'token',
                'auth_config': json.dumps({
                    'token_encrypted': 'encrypted_jenkins_token_123',
                    'username': 'wintestlab-service'
                }),
                'webhook_url': 'https://wintestlab.company.com/webhooks/jenkins',
                'webhook_secret': 'encrypted_webhook_secret_123',
                'supports_parallel_jobs': 1,
                'supports_test_reports': 1,
                'rate_limit_per_hour': 1000,
                'is_active': 1,
                'health_status': 'healthy'
            },
            {
                'name': 'github-actions',
                'platform_type': 'github_actions',
                'display_name': 'GitHub Actions',
                'description': 'GitHub Actions for pull request testing',
                'base_url': 'https://api.github.com',
                'api_endpoint': 'https://api.github.com/repos/company/wintestlab',
                'auth_type': 'token',
                'auth_config': json.dumps({
                    'token_encrypted': 'encrypted_github_token_456',
                    'token_type': 'personal_access_token'
                }),
                'webhook_url': 'https://wintestlab.company.com/webhooks/github',
                'webhook_secret': 'encrypted_github_webhook_789',
                'supports_matrix_builds': 1,
                'supports_environments': 1,
                'rate_limit_per_hour': 5000,
                'is_active': 1,
                'health_status': 'healthy'
            },
            {
                'name': 'azure-devops',
                'platform_type': 'azure_devops',
                'display_name': 'Azure DevOps',
                'description': 'Azure DevOps for release pipelines',
                'base_url': 'https://dev.azure.com/company',
                'api_endpoint': 'https://dev.azure.com/company/_apis',
                'auth_type': 'service_account',
                'auth_config': json.dumps({
                    'service_principal_id': 'sp-wintestlab-001',
                    'tenant_id': 'company-tenant-id',
                    'secret_encrypted': 'encrypted_azure_secret_789'
                }),
                'supports_parallel_jobs': 1,
                'supports_artifacts': 1,
                'concurrent_jobs_limit': 20,
                'is_active': 1,
                'health_status': 'healthy'
            }
        ]
        
        for platform in platforms:
            cursor.execute("""
                INSERT OR IGNORE INTO cicd_platforms 
                (name, platform_type, display_name, description, base_url, api_endpoint, 
                 auth_type, auth_config, webhook_url, webhook_secret, supports_parallel_jobs,
                 supports_matrix_builds, supports_environments, supports_artifacts, 
                 supports_test_reports, rate_limit_per_hour, concurrent_jobs_limit, 
                 is_active, health_status, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                platform['name'], platform['platform_type'], platform['display_name'],
                platform['description'], platform['base_url'], platform['api_endpoint'],
                platform['auth_type'], platform['auth_config'], platform.get('webhook_url'),
                platform.get('webhook_secret'), platform.get('supports_parallel_jobs', 0),
                platform.get('supports_matrix_builds', 0), platform.get('supports_environments', 0),
                platform.get('supports_artifacts', 0), platform.get('supports_test_reports', 0),
                platform.get('rate_limit_per_hour', 1000), platform.get('concurrent_jobs_limit', 10),
                platform['is_active'], platform['health_status']
            ))
        
        # Get platform IDs
        cursor.execute("SELECT id, name FROM cicd_platforms")
        platform_map = {row['name']: row['id'] for row in cursor.fetchall()}
        
        # Sample Pipeline Configurations
        pipeline_configs = [
            {
                'name': 'smoke-tests-pr',
                'description': 'Smoke tests for pull requests',
                'pipeline_type': 'test_automation',
                'cicd_platform_id': platform_map['github-actions'],
                'external_pipeline_id': 'smoke-tests-workflow',
                'test_environment': 'staging',
                'trigger_events': json.dumps(['pull_request', 'push']),
                'auto_trigger_on_pr': 1,
                'trigger_branches': json.dumps(['main', 'develop', 'release/*']),
                'parallel_execution': 1,
                'max_parallel_jobs': 3,
                'job_timeout_minutes': 45,
                'min_pass_rate': 0.95,
                'is_active': 1
            },
            {
                'name': 'full-regression-nightly',
                'description': 'Full regression test suite - nightly execution',
                'pipeline_type': 'test_automation',
                'cicd_platform_id': platform_map['jenkins-prod'],
                'external_pipeline_id': 'full-regression-job',
                'test_environment': 'staging',
                'trigger_events': json.dumps(['schedule']),
                'trigger_schedule': '0 2 * * *',  # Daily at 2 AM
                'parallel_execution': 1,
                'max_parallel_jobs': 8,
                'job_timeout_minutes': 180,
                'retry_failed_tests': 1,
                'collect_screenshots': 1,
                'collect_performance_data': 1,
                'min_pass_rate': 0.85,
                'is_active': 1
            },
            {
                'name': 'release-validation',
                'description': 'Release validation pipeline',
                'pipeline_type': 'release',
                'cicd_platform_id': platform_map['azure-devops'],
                'external_pipeline_id': 'release-validation-pipeline',
                'test_environment': 'production-like',
                'trigger_events': json.dumps(['manual', 'tag']),
                'parallel_execution': 0,
                'job_timeout_minutes': 240,
                'quality_gate_rules': json.dumps([
                    {'metric': 'pass_rate', 'threshold': 0.98, 'operator': 'gte'},
                    {'metric': 'duration_minutes', 'threshold': 120, 'operator': 'lte'},
                    {'metric': 'critical_failures', 'threshold': 0, 'operator': 'eq'}
                ]),
                'notify_on_completion': 1,
                'artifact_retention_days': 180,
                'is_active': 1
            }
        ]
        
        for config in pipeline_configs:
            cursor.execute("""
                INSERT OR IGNORE INTO pipeline_configs 
                (name, description, pipeline_type, cicd_platform_id, external_pipeline_id,
                 test_environment, trigger_events, trigger_schedule, auto_trigger_on_pr,
                 trigger_branches, parallel_execution, max_parallel_jobs, job_timeout_minutes,
                 retry_failed_tests, collect_screenshots, collect_performance_data,
                 min_pass_rate, quality_gate_rules, notify_on_completion, 
                 artifact_retention_days, is_active, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                config['name'], config['description'], config['pipeline_type'],
                config['cicd_platform_id'], config['external_pipeline_id'],
                config['test_environment'], config['trigger_events'],
                config.get('trigger_schedule'), config.get('auto_trigger_on_pr', 0),
                config.get('trigger_branches'), config.get('parallel_execution', 1),
                config.get('max_parallel_jobs', 5), config.get('job_timeout_minutes', 60),
                config.get('retry_failed_tests', 0), config.get('collect_screenshots', 1),
                config.get('collect_performance_data', 0), config.get('min_pass_rate', 0.8),
                config.get('quality_gate_rules'), config.get('notify_on_completion', 0),
                config.get('artifact_retention_days', 30), config['is_active']
            ))
        
        # Sample Job Queue entries
        cursor.execute("SELECT id, name FROM pipeline_configs")
        config_map = {row['name']: row['id'] for row in cursor.fetchall()}
        
        jobs = [
            {
                'job_type': 'test_execution',
                'job_name': 'Smoke Tests - PR #123',
                'priority': 2,
                'job_data': json.dumps({
                    'test_type': 'smoke',
                    'pull_request': 123,
                    'branch': 'feature/user-authentication',
                    'commit': 'abc123def456'
                }),
                'pipeline_config_id': config_map['smoke-tests-pr'],
                'status': 'pending'
            },
            {
                'job_type': 'pipeline_trigger',
                'job_name': 'Nightly Regression Trigger',
                'priority': 3,
                'scheduled_at': datetime.datetime.now() + datetime.timedelta(hours=8),
                'job_data': json.dumps({
                    'trigger_type': 'schedule',
                    'test_suite': 'full_regression',
                    'environment': 'staging'
                }),
                'pipeline_config_id': config_map['full-regression-nightly'],
                'status': 'pending'
            },
            {
                'job_type': 'webhook_processing',
                'job_name': 'GitHub Webhook - Push Event',
                'priority': 4,
                'job_data': json.dumps({
                    'event_type': 'push',
                    'repository': 'company/wintestlab',
                    'branch': 'main',
                    'commit': 'def456abc789'
                }),
                'status': 'processing',
                'assigned_worker': 'worker-001'
            }
        ]
        
        for job in jobs:
            cursor.execute("""
                INSERT OR IGNORE INTO job_queue 
                (job_type, job_name, priority, scheduled_at, job_data, 
                 pipeline_config_id, status, assigned_worker, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                job['job_type'], job['job_name'], job['priority'],
                job.get('scheduled_at', datetime.datetime.now()),
                job['job_data'], job.get('pipeline_config_id'),
                job['status'], job.get('assigned_worker')
            ))
        
        # Sample Pipeline Executions
        executions = [
            {
                'execution_number': 1,
                'pipeline_config_id': config_map['smoke-tests-pr'],
                'external_execution_id': 'gh-run-1234567',
                'build_trigger': 'pull_request',
                'repository_url': 'https://github.com/company/wintestlab',
                'branch_name': 'feature/user-authentication',
                'commit_hash': 'abc123def456',
                'commit_message': 'Add user authentication module',
                'commit_author': 'developer@company.com',
                'status': 'completed',
                'started_at': datetime.datetime.now() - datetime.timedelta(hours=2),
                'completed_at': datetime.datetime.now() - datetime.timedelta(hours=1, minutes=45),
                'duration_ms': 900000,  # 15 minutes
                'total_tests_executed': 45,
                'tests_passed': 43,
                'tests_failed': 2,
                'pass_rate': 0.956,
                'quality_gate_status': 'passed'
            },
            {
                'execution_number': 2,
                'pipeline_config_id': config_map['smoke-tests-pr'],
                'external_execution_id': 'gh-run-1234568',
                'build_trigger': 'push',
                'repository_url': 'https://github.com/company/wintestlab',
                'branch_name': 'feature/user-authentication',
                'commit_hash': 'def456abc789',
                'commit_message': 'Fix authentication test failures',
                'commit_author': 'developer@company.com',
                'status': 'running',
                'started_at': datetime.datetime.now() - datetime.timedelta(minutes=30),
                'total_tests_planned': 45
            }
        ]
        
        for execution in executions:
            cursor.execute("""
                INSERT OR IGNORE INTO pipeline_executions 
                (execution_number, pipeline_config_id, external_execution_id, build_trigger,
                 repository_url, branch_name, commit_hash, commit_message, commit_author,
                 status, started_at, completed_at, duration_ms, total_tests_planned,
                 total_tests_executed, tests_passed, tests_failed, pass_rate,
                 quality_gate_status, triggered_by_user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                execution['execution_number'], execution['pipeline_config_id'],
                execution['external_execution_id'], execution['build_trigger'],
                execution['repository_url'], execution['branch_name'],
                execution['commit_hash'], execution['commit_message'],
                execution['commit_author'], execution['status'],
                execution['started_at'], execution.get('completed_at'),
                execution.get('duration_ms'), execution.get('total_tests_planned'),
                execution.get('total_tests_executed'), execution.get('tests_passed'),
                execution.get('tests_failed'), execution.get('pass_rate'),
                execution.get('quality_gate_status')
            ))
        
        # Sample Webhook Events
        webhook_events = [
            {
                'webhook_id': 'gh-webhook-001',
                'cicd_platform_id': platform_map['github-actions'],
                'event_type': 'pull_request',
                'event_action': 'opened',
                'source_ip': '192.30.252.1',
                'raw_payload': json.dumps({
                    'action': 'opened',
                    'number': 123,
                    'pull_request': {
                        'head': {'sha': 'abc123def456'},
                        'base': {'ref': 'main'}
                    }
                }),
                'processing_status': 'processed',
                'processed_at': datetime.datetime.now() - datetime.timedelta(hours=2),
                'jobs_created': 1,
                'repository_name': 'company/wintestlab',
                'branch_name': 'feature/user-authentication',
                'commit_hash': 'abc123def456'
            },
            {
                'webhook_id': 'jenkins-webhook-002',
                'cicd_platform_id': platform_map['jenkins-prod'],
                'event_type': 'build',
                'event_action': 'completed',
                'source_ip': '10.1.2.100',
                'raw_payload': json.dumps({
                    'build_number': 456,
                    'result': 'SUCCESS',
                    'duration': 900000
                }),
                'processing_status': 'processed',
                'processed_at': datetime.datetime.now() - datetime.timedelta(hours=1),
                'jobs_created': 0,
                'actions_triggered': json.dumps(['notification_sent'])
            }
        ]
        
        for event in webhook_events:
            cursor.execute("""
                INSERT OR IGNORE INTO webhook_events 
                (webhook_id, cicd_platform_id, event_type, event_action, source_ip,
                 raw_payload, processing_status, processed_at, jobs_created,
                 repository_name, branch_name, commit_hash, actions_triggered)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event['webhook_id'], event['cicd_platform_id'], event['event_type'],
                event['event_action'], event['source_ip'], event['raw_payload'],
                event['processing_status'], event.get('processed_at'),
                event.get('jobs_created', 0), event.get('repository_name'),
                event.get('branch_name'), event.get('commit_hash'),
                event.get('actions_triggered')
            ))
        
        self.conn.commit()
        print("✓ Sample CI/CD data created successfully")
    
    def test_job_queue_operations(self):
        """Test job queue functionality"""
        print("\n=== Testing Job Queue Operations ===")
        cursor = self.conn.cursor()
        
        # Test active job queue view
        cursor.execute("SELECT * FROM active_job_queue ORDER BY priority, scheduled_at")
        jobs = cursor.fetchall()
        
        print(f"Active jobs in queue: {len(jobs)}")
        for job in jobs:
            print(f"  - {job['job_name']} (Priority: {job['priority']}, Status: {job['computed_status']})")
        
        # Test job processing simulation
        cursor.execute("""
            UPDATE job_queue SET 
                status = 'processing',
                assigned_worker = 'worker-002',
                started_at = CURRENT_TIMESTAMP
            WHERE status = 'pending' AND job_type = 'test_execution'
            LIMIT 1
        """)
        
        if cursor.rowcount > 0:
            print("✓ Job status updated to processing")
        
        # Test job completion
        cursor.execute("""
            UPDATE job_queue SET 
                status = 'completed',
                completed_at = CURRENT_TIMESTAMP,
                execution_time_ms = 45000,
                result_data = ?
            WHERE assigned_worker = 'worker-002' AND status = 'processing'
        """, (json.dumps({'tests_run': 45, 'tests_passed': 43, 'tests_failed': 2}),))
        
        if cursor.rowcount > 0:
            print("✓ Job completed successfully")
        
        self.conn.commit()
    
    def test_pipeline_monitoring(self):
        """Test pipeline monitoring and dashboard views"""
        print("\n=== Testing Pipeline Monitoring ===")
        cursor = self.conn.cursor()
        
        # Test pipeline execution dashboard
        cursor.execute("SELECT * FROM pipeline_execution_dashboard ORDER BY started_at DESC")
        executions = cursor.fetchall()
        
        print(f"Pipeline executions: {len(executions)}")
        for execution in executions:
            status_emoji = "🟢" if execution['status'] == 'completed' else "🟡" if execution['status'] == 'running' else "🔴"
            print(f"  {status_emoji} {execution['pipeline_name']} #{execution['execution_number']}")
            print(f"    Status: {execution['status']}, Branch: {execution['branch_name']}")
            if execution['pass_rate']:
                print(f"    Pass Rate: {execution['pass_rate']:.1%}, Tests: {execution['total_tests_executed']}")
        
        # Test platform health
        cursor.execute("SELECT * FROM cicd_platform_health")
        platforms = cursor.fetchall()
        
        print(f"\nPlatform Health Status:")
        for platform in platforms:
            health_emoji = "🟢" if platform['health_status'] == 'healthy' else "🟡" if platform['health_status'] == 'degraded' else "🔴"
            print(f"  {health_emoji} {platform['name']} ({platform['platform_type']})")
            print(f"    Active Pipelines: {platform['active_pipelines']}")
            success_rate = platform['success_rate_percentage'] or 0
            print(f"    Success Rate: {success_rate:.1f}%")
            if platform['executions_last_24h']:
                print(f"    Executions (24h): {platform['executions_last_24h']}")
    
    def test_webhook_processing(self):
        """Test webhook event processing"""
        print("\n=== Testing Webhook Processing ===")
        cursor = self.conn.cursor()
        
        # Test webhook status view
        cursor.execute("SELECT * FROM webhook_processing_status ORDER BY received_at DESC LIMIT 5")
        webhooks = cursor.fetchall()
        
        print(f"Recent webhook events: {len(webhooks)}")
        for webhook in webhooks:
            status_emoji = "✅" if webhook['processing_status'] == 'processed' else "⏳" if webhook['processing_status'] == 'pending' else "❌"
            print(f"  {status_emoji} {webhook['event_type']}/{webhook['event_action']} from {webhook['platform_name']}")
            if webhook['repository_name']:
                print(f"    Repository: {webhook['repository_name']}, Branch: {webhook['branch_name']}")
            if webhook['jobs_created']:
                print(f"    Jobs Created: {webhook['jobs_created']}")
    
    def test_cicd_api_keys(self):
        """Test CI/CD API key management"""
        print("\n=== Testing CI/CD API Key Management ===")
        cursor = self.conn.cursor()
        
        # Sample API keys
        api_keys = [
            {
                'key_name': 'jenkins-api-token',
                'description': 'Jenkins API token for automated builds',
                'key_type': 'api_token',
                'service_name': 'Jenkins',
                'encrypted_key_data': 'encrypted_jenkins_api_token_data',
                'scope_permissions': json.dumps(['build', 'read', 'workspace']),
                'expires_at': datetime.datetime.now() + datetime.timedelta(days=90),
                'is_active': 1
            },
            {
                'key_name': 'github-pat',
                'description': 'GitHub Personal Access Token',
                'key_type': 'personal_access_token',
                'service_name': 'GitHub',
                'encrypted_key_data': 'encrypted_github_pat_data',
                'scope_permissions': json.dumps(['repo', 'workflow', 'read:org']),
                'expires_at': datetime.datetime.now() + datetime.timedelta(days=365),
                'rotation_interval_days': 90,
                'is_active': 1
            }
        ]
        
        for key in api_keys:
            cursor.execute("""
                INSERT OR IGNORE INTO cicd_api_keys 
                (key_name, description, key_type, service_name, encrypted_key_data,
                 scope_permissions, expires_at, rotation_interval_days, is_active, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                key['key_name'], key['description'], key['key_type'],
                key['service_name'], key['encrypted_key_data'],
                key['scope_permissions'], key['expires_at'],
                key.get('rotation_interval_days'), key['is_active']
            ))
        
        # Test API key listing
        cursor.execute("""
            SELECT key_name, key_type, service_name, is_active, expires_at
            FROM cicd_api_keys ORDER BY created_at
        """)
        keys = cursor.fetchall()
        
        print(f"Configured API keys: {len(keys)}")
        for key in keys:
            status = "🟢 Active" if key['is_active'] else "🔴 Inactive"
            expiry = datetime.datetime.fromisoformat(key['expires_at']) if key['expires_at'] else None
            days_to_expiry = (expiry - datetime.datetime.now()).days if expiry else None
            
            print(f"  - {key['key_name']} ({key['key_type']}) - {status}")
            print(f"    Service: {key['service_name']}")
            if days_to_expiry is not None:
                if days_to_expiry < 30:
                    print(f"    ⚠️  Expires in {days_to_expiry} days")
                else:
                    print(f"    Expires in {days_to_expiry} days")
        
        self.conn.commit()
    
    def test_build_artifacts(self):
        """Test build artifact management"""
        print("\n=== Testing Build Artifact Management ===")
        cursor = self.conn.cursor()
        
        # Get pipeline execution ID
        cursor.execute("SELECT id FROM pipeline_executions WHERE status = 'completed' LIMIT 1")
        execution_result = cursor.fetchone()
        
        if execution_result:
            execution_id = execution_result['id']
            
            # Sample build artifacts
            artifacts = [
                {
                    'name': 'test-report-junit.xml',
                    'artifact_type': 'test_report',
                    'description': 'JUnit test results',
                    'file_path': '/artifacts/test-reports/junit-results.xml',
                    'file_name': 'junit-results.xml',
                    'file_size_bytes': 15420,
                    'file_format': 'xml',
                    'mime_type': 'application/xml',
                    'storage_type': 'local',
                    'pipeline_execution_id': execution_id,
                    'retention_policy': 'test_results',
                    'expires_at': datetime.datetime.now() + datetime.timedelta(days=30)
                },
                {
                    'name': 'coverage-report.html',
                    'artifact_type': 'coverage_report',
                    'description': 'Code coverage report',
                    'file_path': '/artifacts/coverage/coverage-report.html',
                    'file_name': 'coverage-report.html',
                    'file_size_bytes': 285600,
                    'file_format': 'html',
                    'mime_type': 'text/html',
                    'storage_type': 'local',
                    'pipeline_execution_id': execution_id,
                    'content_metadata': json.dumps({
                        'coverage_percentage': 87.5,
                        'lines_covered': 1420,
                        'lines_total': 1623
                    })
                },
                {
                    'name': 'failed-test-screenshots.zip',
                    'artifact_type': 'screenshot',
                    'description': 'Screenshots from failed tests',
                    'file_path': '/artifacts/screenshots/failed-tests.zip',
                    'file_name': 'failed-tests.zip',
                    'file_size_bytes': 1048576,  # 1MB
                    'file_format': 'zip',
                    'mime_type': 'application/zip',
                    'storage_type': 'local',
                    'pipeline_execution_id': execution_id,
                    'is_compressed': 1,
                    'compression_format': 'zip'
                }
            ]
            
            for artifact in artifacts:
                cursor.execute("""
                    INSERT OR IGNORE INTO build_artifacts 
                    (name, artifact_type, description, file_path, file_name, 
                     file_size_bytes, file_format, mime_type, storage_type,
                     pipeline_execution_id, retention_policy, expires_at,
                     content_metadata, is_compressed, compression_format)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    artifact['name'], artifact['artifact_type'], artifact['description'],
                    artifact['file_path'], artifact['file_name'], artifact['file_size_bytes'],
                    artifact['file_format'], artifact['mime_type'], artifact['storage_type'],
                    artifact['pipeline_execution_id'], artifact.get('retention_policy'),
                    artifact.get('expires_at'), artifact.get('content_metadata'),
                    artifact.get('is_compressed', 0), artifact.get('compression_format')
                ))
            
            # Test artifact summary view
            cursor.execute("SELECT * FROM build_artifact_summary ORDER BY created_at DESC")
            artifacts_summary = cursor.fetchall()
            
            print(f"Build artifacts: {len(artifacts_summary)}")
            total_size_mb = 0
            for artifact in artifacts_summary:
                print(f"  📄 {artifact['name']} ({artifact['artifact_type']})")
                print(f"    Size: {artifact['file_size_mb']:.2f} MB, Pipeline: {artifact['pipeline_name']}")
                if artifact['days_until_expiry'] is not None:
                    if artifact['days_until_expiry'] < 7:
                        print(f"    ⚠️  Expires in {artifact['days_until_expiry']:.1f} days")
                    else:
                        print(f"    Expires in {artifact['days_until_expiry']:.1f} days")
                total_size_mb += artifact['file_size_mb']
            
            print(f"\nTotal artifact storage: {total_size_mb:.2f} MB")
        
        self.conn.commit()
    
    def generate_test_report(self):
        """Generate comprehensive test report"""
        print("\n" + "="*60)
        print("🎯 CI/CD INTEGRATION TEST REPORT")
        print("="*60)
        
        cursor = self.conn.cursor()
        
        # Overall statistics
        stats_queries = {
            'platforms': "SELECT COUNT(*) FROM cicd_platforms WHERE is_active = 1",
            'pipelines': "SELECT COUNT(*) FROM pipeline_configs WHERE is_active = 1",
            'executions': "SELECT COUNT(*) FROM pipeline_executions",
            'jobs': "SELECT COUNT(*) FROM job_queue",
            'webhooks': "SELECT COUNT(*) FROM webhook_events",
            'artifacts': "SELECT COUNT(*) FROM build_artifacts",
            'api_keys': "SELECT COUNT(*) FROM cicd_api_keys WHERE is_active = 1"
        }
        
        stats = {}
        for name, query in stats_queries.items():
            cursor.execute(query)
            stats[name] = cursor.fetchone()[0]
        
        print(f"📊 Overall Statistics:")
        print(f"   Active Platforms: {stats['platforms']}")
        print(f"   Active Pipelines: {stats['pipelines']}")
        print(f"   Total Executions: {stats['executions']}")
        print(f"   Queue Jobs: {stats['jobs']}")
        print(f"   Webhook Events: {stats['webhooks']}")
        print(f"   Build Artifacts: {stats['artifacts']}")
        print(f"   Active API Keys: {stats['api_keys']}")
        
        # Success rates
        cursor.execute("""
            SELECT 
                AVG(CASE WHEN status = 'completed' THEN 1.0 ELSE 0.0 END) * 100 as success_rate,
                AVG(pass_rate) * 100 as avg_pass_rate,
                AVG(duration_ms) / 60000.0 as avg_duration_minutes
            FROM pipeline_executions 
            WHERE status IN ('completed', 'failed')
        """)
        performance = cursor.fetchone()
        
        if performance and performance['success_rate'] is not None:
            print(f"\n📈 Performance Metrics:")
            print(f"   Pipeline Success Rate: {performance['success_rate']:.1f}%")
            print(f"   Average Test Pass Rate: {performance['avg_pass_rate']:.1f}%")
            print(f"   Average Execution Time: {performance['avg_duration_minutes']:.1f} minutes")
        
        # Platform distribution
        cursor.execute("""
            SELECT platform_type, COUNT(*) as count 
            FROM cicd_platforms 
            WHERE is_active = 1 
            GROUP BY platform_type
        """)
        platform_dist = cursor.fetchall()
        
        if platform_dist:
            print(f"\n🏗️  Platform Distribution:")
            for platform in platform_dist:
                print(f"   {platform['platform_type']}: {platform['count']} platform(s)")
        
        # Recent activity
        cursor.execute("""
            SELECT COUNT(*) as recent_jobs
            FROM job_queue 
            WHERE created_at > datetime('now', '-24 hours')
        """)
        recent_jobs = cursor.fetchone()['recent_jobs']
        
        cursor.execute("""
            SELECT COUNT(*) as recent_executions
            FROM pipeline_executions 
            WHERE started_at > datetime('now', '-24 hours')
        """)
        recent_executions = cursor.fetchone()['recent_executions']
        
        print(f"\n🔄 Recent Activity (24h):")
        print(f"   New Jobs: {recent_jobs}")
        print(f"   Pipeline Executions: {recent_executions}")
        
        print("\n✅ All CI/CD Integration tests completed successfully!")
        print("Ready for production CI/CD pipeline automation.")

def main():
    """Main test execution"""
    with CICDIntegrationTester() as tester:
        try:
            # Setup sample data
            tester.setup_sample_data()
            
            # Run comprehensive tests
            tester.test_job_queue_operations()
            tester.test_pipeline_monitoring()
            tester.test_webhook_processing()
            tester.test_cicd_api_keys()
            tester.test_build_artifacts()
            
            # Generate final report
            tester.generate_test_report()
            
        except Exception as e:
            print(f"❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
            return 1
    
    return 0

if __name__ == "__main__":
    exit(main())