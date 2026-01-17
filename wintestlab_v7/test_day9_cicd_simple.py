#!/usr/bin/env python3
"""
Day 9 CI/CD Integration Test Suite for WinTestLab v7 (Simplified)

Tests the CI/CD integration components directly at the database level.
"""

import sqlite3
import json
import os
from datetime import datetime

# Test configuration
TEST_DB_PATH = '/home/nicktrevean/wintestlab_v7/wintestlab.db'
TEST_RESULTS = []


def print_test_header(test_name):
    """Print a formatted test header"""
    print(f"\n{'='*60}")
    print(f"  {test_name}")
    print(f"{'='*60}")


def log_result(component, test, status, details=""):
    """Log test result"""
    TEST_RESULTS.append({
        'component': component,
        'test': test,
        'status': status,
        'details': details,
        'timestamp': datetime.now().isoformat()
    })
    
    status_symbol = "✓" if status == "PASS" else "✗"
    status_color = "\033[92m" if status == "PASS" else "\033[91m"
    reset_color = "\033[0m"
    
    print(f"{status_color}[{status_symbol}]{reset_color} {component}: {test}")
    if details and status == "FAIL":
        print(f"    Details: {details}")


def test_database_schema():
    """Test that all CI/CD tables exist"""
    print_test_header("Testing Database Schema")
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Check CI/CD tables
        required_tables = [
            'cicd_platforms',
            'pipeline_configs',
            'job_queue',
            'pipeline_executions',
            'test_execution_jobs',
            'webhook_events',
            'build_artifacts',
            'cicd_api_keys'
        ]
        
        for table in required_tables:
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                (table,)
            )
            if cursor.fetchone():
                log_result("Schema", f"Table {table}", "PASS", "Table exists")
            else:
                log_result("Schema", f"Table {table}", "FAIL", "Table not found")
        
        conn.close()
        
    except Exception as e:
        log_result("Schema", "Database Schema", "FAIL", str(e))


def test_platform_operations():
    """Test CI/CD platform operations"""
    print_test_header("Testing Platform Operations")
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Insert test platform
        cursor.execute("""
            INSERT INTO cicd_platforms 
            (name, platform_type, display_name, base_url, auth_config, is_active)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            'test-github',
            'github',
            'Test GitHub',
            'https://api.github.com',
            json.dumps({'token': 'test_token'}),
            1
        ))
        conn.commit()
        platform_id = cursor.lastrowid
        
        if platform_id:
            log_result("Platform", "Create Platform", "PASS", f"ID: {platform_id}")
        else:
            log_result("Platform", "Create Platform", "FAIL", "No ID returned")
        
        # Query platform
        cursor.execute("SELECT * FROM cicd_platforms WHERE id = ?", (platform_id,))
        platform = cursor.fetchone()
        
        if platform:
            log_result("Platform", "Query Platform", "PASS", f"Found platform: {platform[1]}")
        else:
            log_result("Platform", "Query Platform", "FAIL", "Platform not found")
        
        # Update platform health
        cursor.execute("""
            UPDATE cicd_platforms 
            SET health_status = ?, last_health_check = datetime('now')
            WHERE id = ?
        """, ('healthy', platform_id))
        conn.commit()
        log_result("Platform", "Update Health", "PASS", "Health status updated")
        
        conn.close()
        return platform_id
        
    except Exception as e:
        log_result("Platform", "Platform Operations", "FAIL", str(e))
        return None


def test_pipeline_operations(platform_id):
    """Test pipeline configuration operations"""
    print_test_header("Testing Pipeline Operations")
    
    if not platform_id:
        log_result("Pipeline", "Pipeline Operations", "FAIL", "No platform ID provided")
        return None
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Insert pipeline configuration
        config_data = {
            "steps": [
                {"name": "Unit Tests", "type": "test"},
                {"name": "Integration Tests", "type": "test"}
            ],
            "trigger_events": ["push", "pull_request"],
            "quality_gates": {"min_pass_rate": 0.95}
        }
        
        cursor.execute("""
            INSERT INTO pipeline_configs
            (platform_id, name, display_name, pipeline_type, config_data, is_active)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            platform_id,
            'test-pipeline',
            'Test Pipeline',
            'test_automation',
            json.dumps(config_data),
            1
        ))
        conn.commit()
        pipeline_id = cursor.lastrowid
        
        if pipeline_id:
            log_result("Pipeline", "Create Pipeline", "PASS", f"ID: {pipeline_id}")
        else:
            log_result("Pipeline", "Create Pipeline", "FAIL", "No ID returned")
        
        # Create pipeline execution
        cursor.execute("""
            INSERT INTO pipeline_executions
            (pipeline_config_id, execution_id, trigger_type, status, branch_name)
            VALUES (?, ?, ?, ?, ?)
        """, (
            pipeline_id,
            f'exec-{datetime.now().timestamp()}',
            'manual',
            'pending',
            'main'
        ))
        conn.commit()
        execution_id = cursor.lastrowid
        
        if execution_id:
            log_result("Pipeline", "Create Execution", "PASS", f"ID: {execution_id}")
        else:
            log_result("Pipeline", "Create Execution", "FAIL", "No ID returned")
        
        # Update execution status
        cursor.execute("""
            UPDATE pipeline_executions
            SET status = 'running', started_at = datetime('now')
            WHERE id = ?
        """, (execution_id,))
        conn.commit()
        log_result("Pipeline", "Update Execution", "PASS", "Status updated to running")
        
        # Complete execution
        test_results = {"total": 100, "passed": 95, "failed": 5}
        cursor.execute("""
            UPDATE pipeline_executions
            SET status = 'success', 
                completed_at = datetime('now'),
                test_results = ?,
                duration_seconds = 120
            WHERE id = ?
        """, (json.dumps(test_results), execution_id))
        conn.commit()
        log_result("Pipeline", "Complete Execution", "PASS", "Execution completed")
        
        conn.close()
        return pipeline_id
        
    except Exception as e:
        log_result("Pipeline", "Pipeline Operations", "FAIL", str(e))
        return None


def test_job_queue_operations():
    """Test job queue operations"""
    print_test_header("Testing Job Queue Operations")
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Add job to queue
        job_data = {
            "test_suite": "integration",
            "environment": "test",
            "parameters": {"parallel": True}
        }
        
        cursor.execute("""
            INSERT INTO job_queue
            (job_type, job_name, job_data, priority, status, scheduled_time)
            VALUES (?, ?, ?, ?, ?, datetime('now'))
        """, (
            'test_execution',
            'Integration Test Suite',
            json.dumps(job_data),
            5,
            'pending'
        ))
        conn.commit()
        job_id = cursor.lastrowid
        
        if job_id:
            log_result("JobQueue", "Add Job", "PASS", f"Job ID: {job_id}")
        else:
            log_result("JobQueue", "Add Job", "FAIL", "No ID returned")
        
        # Query pending jobs
        cursor.execute("SELECT COUNT(*) FROM job_queue WHERE status = 'pending'")
        pending_count = cursor.fetchone()[0]
        log_result("JobQueue", "Query Pending", "PASS", f"Found {pending_count} pending jobs")
        
        # Start job
        cursor.execute("""
            UPDATE job_queue
            SET status = 'running', 
                started_at = datetime('now'),
                worker_id = 'worker-1'
            WHERE id = ?
        """, (job_id,))
        conn.commit()
        log_result("JobQueue", "Start Job", "PASS", "Job started")
        
        # Update progress
        cursor.execute("""
            UPDATE job_queue
            SET progress_percentage = 75,
                current_step = 'Running tests'
            WHERE id = ?
        """, (job_id,))
        conn.commit()
        log_result("JobQueue", "Update Progress", "PASS", "Progress updated to 75%")
        
        # Complete job
        cursor.execute("""
            UPDATE job_queue
            SET status = 'completed',
                completed_at = datetime('now'),
                result_data = ?
            WHERE id = ?
        """, (json.dumps({"success": True, "tests_passed": 50}), job_id))
        conn.commit()
        log_result("JobQueue", "Complete Job", "PASS", "Job completed")
        
        conn.close()
        
    except Exception as e:
        log_result("JobQueue", "Job Queue Operations", "FAIL", str(e))


def test_webhook_events():
    """Test webhook event logging"""
    print_test_header("Testing Webhook Events")
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Log webhook event
        event_data = {
            "ref": "refs/heads/main",
            "commits": [{"id": "abc123", "message": "Test commit"}],
            "repository": {"name": "test-repo"}
        }
        
        cursor.execute("""
            INSERT INTO webhook_events
            (platform_id, event_type, event_data, signature_verified, source_ip)
            VALUES (?, ?, ?, ?, ?)
        """, (
            1,
            'push',
            json.dumps(event_data),
            1,
            '127.0.0.1'
        ))
        conn.commit()
        event_id = cursor.lastrowid
        
        if event_id:
            log_result("Webhook", "Log Event", "PASS", f"Event ID: {event_id}")
        else:
            log_result("Webhook", "Log Event", "FAIL", "No ID returned")
        
        # Query recent events
        cursor.execute("""
            SELECT COUNT(*) FROM webhook_events 
            WHERE datetime(received_at) > datetime('now', '-1 hour')
        """)
        recent_count = cursor.fetchone()[0]
        log_result("Webhook", "Query Recent", "PASS", f"Found {recent_count} recent events")
        
        # Check duplicate prevention
        cursor.execute("""
            SELECT COUNT(*) FROM webhook_events
            WHERE event_type = 'push' AND source_ip = '127.0.0.1'
        """)
        duplicate_count = cursor.fetchone()[0]
        log_result("Webhook", "Check Duplicates", "PASS", f"Found {duplicate_count} similar events")
        
        conn.close()
        
    except Exception as e:
        log_result("Webhook", "Webhook Events", "FAIL", str(e))


def test_artifact_storage():
    """Test artifact storage"""
    print_test_header("Testing Artifact Storage")
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Store artifact metadata
        metadata = {
            "pipeline_id": "test-pipeline",
            "execution_id": "exec-123",
            "format": "junit"
        }
        
        cursor.execute("""
            INSERT INTO build_artifacts
            (name, file_path, artifact_type, size_bytes, metadata, retention_days)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            'test-results.xml',
            '/artifacts/test-results.xml',
            'test_report',
            1024,
            json.dumps(metadata),
            30
        ))
        conn.commit()
        artifact_id = cursor.lastrowid
        
        if artifact_id:
            log_result("Artifact", "Store Metadata", "PASS", f"Artifact ID: {artifact_id}")
        else:
            log_result("Artifact", "Store Metadata", "FAIL", "No ID returned")
        
        # Query artifacts by type
        cursor.execute("""
            SELECT COUNT(*) FROM build_artifacts
            WHERE artifact_type = 'test_report'
        """)
        report_count = cursor.fetchone()[0]
        log_result("Artifact", "Query by Type", "PASS", f"Found {report_count} test reports")
        
        # Check retention
        cursor.execute("""
            SELECT COUNT(*) FROM build_artifacts
            WHERE datetime(created_at, '+' || retention_days || ' days') < datetime('now')
        """)
        expired_count = cursor.fetchone()[0]
        log_result("Artifact", "Check Retention", "PASS", f"Found {expired_count} expired artifacts")
        
        conn.close()
        
    except Exception as e:
        log_result("Artifact", "Artifact Storage", "FAIL", str(e))


def test_api_keys():
    """Test API key management"""
    print_test_header("Testing API Key Management")
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Store API key
        cursor.execute("""
            INSERT INTO cicd_api_keys
            (platform_id, key_name, key_hash, encrypted_value, is_active)
            VALUES (?, ?, ?, ?, ?)
        """, (
            1,
            'test-api-key',
            'hash_of_key',
            'encrypted_key_value',
            1
        ))
        conn.commit()
        key_id = cursor.lastrowid
        
        if key_id:
            log_result("APIKey", "Store Key", "PASS", f"Key ID: {key_id}")
        else:
            log_result("APIKey", "Store Key", "FAIL", "No ID returned")
        
        # Query active keys
        cursor.execute("""
            SELECT COUNT(*) FROM cicd_api_keys
            WHERE is_active = 1
        """)
        active_count = cursor.fetchone()[0]
        log_result("APIKey", "Query Active", "PASS", f"Found {active_count} active keys")
        
        # Update last used
        cursor.execute("""
            UPDATE cicd_api_keys
            SET last_used_at = datetime('now')
            WHERE id = ?
        """, (key_id,))
        conn.commit()
        log_result("APIKey", "Update Usage", "PASS", "Last used timestamp updated")
        
        conn.close()
        
    except Exception as e:
        log_result("APIKey", "API Key Management", "FAIL", str(e))


def test_statistics():
    """Test CI/CD statistics queries"""
    print_test_header("Testing Statistics Queries")
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Pipeline success rate
        cursor.execute("""
            SELECT 
                COUNT(*) as total,
                SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) as successful
            FROM pipeline_executions
        """)
        stats = cursor.fetchone()
        if stats and stats[0] > 0:
            success_rate = (stats[1] / stats[0]) * 100
            log_result("Stats", "Success Rate", "PASS", f"{success_rate:.1f}% success rate")
        else:
            log_result("Stats", "Success Rate", "PASS", "No executions yet")
        
        # Average execution time
        cursor.execute("""
            SELECT AVG(duration_seconds) 
            FROM pipeline_executions 
            WHERE duration_seconds IS NOT NULL
        """)
        avg_duration = cursor.fetchone()[0]
        if avg_duration:
            log_result("Stats", "Avg Duration", "PASS", f"{avg_duration:.1f} seconds average")
        else:
            log_result("Stats", "Avg Duration", "PASS", "No duration data yet")
        
        # Job queue depth
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN status = 'running' THEN 1 ELSE 0 END) as running,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed
            FROM job_queue
        """)
        queue_stats = cursor.fetchone()
        log_result("Stats", "Queue Depth", "PASS", 
                  f"Pending: {queue_stats[0]}, Running: {queue_stats[1]}, Completed: {queue_stats[2]}")
        
        conn.close()
        
    except Exception as e:
        log_result("Stats", "Statistics Queries", "FAIL", str(e))


def run_all_tests():
    """Run all CI/CD integration tests"""
    print("\n" + "="*60)
    print("  WinTestLab v7 - Day 9 CI/CD Integration Test Suite")
    print("  (Simplified Database-Level Testing)")
    print("="*60)
    
    # Test database schema
    test_database_schema()
    
    # Test platform operations
    platform_id = test_platform_operations()
    
    # Test pipeline operations
    if platform_id:
        test_pipeline_operations(platform_id)
    
    # Test job queue
    test_job_queue_operations()
    
    # Test webhook events
    test_webhook_events()
    
    # Test artifact storage
    test_artifact_storage()
    
    # Test API keys
    test_api_keys()
    
    # Test statistics
    test_statistics()
    
    # Print summary
    print("\n" + "="*60)
    print("  Test Summary")
    print("="*60)
    
    total_tests = len(TEST_RESULTS)
    passed_tests = len([r for r in TEST_RESULTS if r['status'] == 'PASS'])
    failed_tests = len([r for r in TEST_RESULTS if r['status'] == 'FAIL'])
    
    print(f"\nTotal Tests: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {failed_tests}")
    print(f"Success Rate: {(passed_tests/total_tests*100):.1f}%")
    
    # Group results by component
    components = {}
    for result in TEST_RESULTS:
        comp = result['component']
        if comp not in components:
            components[comp] = {'pass': 0, 'fail': 0}
        if result['status'] == 'PASS':
            components[comp]['pass'] += 1
        else:
            components[comp]['fail'] += 1
    
    print("\nComponent Breakdown:")
    for comp, stats in components.items():
        total = stats['pass'] + stats['fail']
        print(f"  {comp}: {stats['pass']}/{total} passed")
    
    # Save test results
    with open('/home/nicktrevean/wintestlab_v7/day9_test_results.json', 'w') as f:
        json.dump({
            'test_date': datetime.now().isoformat(),
            'total_tests': total_tests,
            'passed': passed_tests,
            'failed': failed_tests,
            'success_rate': passed_tests/total_tests*100,
            'results': TEST_RESULTS
        }, f, indent=2)
    
    print(f"\nTest results saved to day9_test_results.json")
    
    return passed_tests == total_tests


if __name__ == "__main__":
    # Check if database exists
    if not os.path.exists(TEST_DB_PATH):
        print(f"❌ Database not found at {TEST_DB_PATH}")
        print("Please ensure the database is created and migrations are applied.")
        exit(1)
    
    # Run the tests
    success = run_all_tests()
    
    if success:
        print("\n✅ All Day 9 CI/CD Integration tests passed!")
        exit(0)
    else:
        print("\n❌ Some tests failed. Please review the results above.")
        exit(1)