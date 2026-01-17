#!/usr/bin/env python3
"""
Day 9 CI/CD Integration Test Suite for WinTestLab v7

Tests the CI/CD integration components including platforms, pipelines,
job queue, webhooks, and artifact management.
"""

import asyncio
import json
import sqlite3
import os
import sys
from datetime import datetime, timedelta
import hashlib
import hmac

# Add the backend directory to the path
sys.path.insert(0, '/home/nicktrevean/wintestlab_v7/backend')

# Import services
from services.cicd_integration_service import cicd_integration_service
from services.pipeline_service import pipeline_service
from services.job_queue_service import job_queue_service
from services.webhook_handlers import webhook_processor
from services.artifact_service import artifact_service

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


async def test_platform_management():
    """Test CI/CD platform management"""
    print_test_header("Testing CI/CD Platform Management")
    
    try:
        # Create a test platform
        platform_data = {
            "name": "github-test",
            "platform_type": "github",
            "display_name": "GitHub Test",
            "base_url": "https://api.github.com",
            "auth_config": {
                "token": "test_token_123",
                "username": "test_user"
            },
            "webhook_secret": "test_webhook_secret",
            "supports_parallel_jobs": True,
            "rate_limit_per_hour": 5000
        }
        
        platform = await cicd_integration_service.create_platform(**platform_data)
        
        if platform and platform.get('id'):
            log_result("Platform", "Create Platform", "PASS", f"ID: {platform['id']}")
        else:
            log_result("Platform", "Create Platform", "FAIL", "No platform created")
            return
        
        # Get platforms
        platforms = await cicd_integration_service.get_platforms(active_only=True)
        if platforms and len(platforms) > 0:
            log_result("Platform", "Get Platforms", "PASS", f"Found {len(platforms)} platforms")
        else:
            log_result("Platform", "Get Platforms", "FAIL", "No platforms found")
        
        # Test health check
        health_result = await cicd_integration_service.check_platform_health(platform['id'])
        if health_result:
            log_result("Platform", "Health Check", "PASS", f"Status: {health_result.get('status')}")
        else:
            log_result("Platform", "Health Check", "FAIL", "Health check failed")
        
        return platform
        
    except Exception as e:
        log_result("Platform", "Platform Management", "FAIL", str(e))
        return None


async def test_pipeline_configuration(platform_id):
    """Test pipeline configuration"""
    print_test_header("Testing Pipeline Configuration")
    
    try:
        # Create pipeline configuration
        pipeline_data = {
            "platform_id": platform_id,
            "name": "test-pipeline",
            "display_name": "Test Pipeline",
            "pipeline_type": "test_automation",
            "config_data": {
                "steps": [
                    {
                        "name": "Unit Tests",
                        "type": "test_execution",
                        "test_suite": "unit_tests",
                        "parameters": {"timeout": 300}
                    },
                    {
                        "name": "Integration Tests",
                        "type": "test_execution",
                        "test_suite": "integration_tests",
                        "parameters": {"timeout": 600}
                    }
                ]
            },
            "trigger_events": ["push", "pull_request"],
            "trigger_branches": ["main", "develop"],
            "quality_gates": {
                "min_pass_rate": 0.95,
                "max_execution_time": 45
            },
            "environments": ["test", "staging"],
            "notification_config": {
                "on_success": True,
                "on_failure": True,
                "channels": ["email", "slack"]
            }
        }
        
        pipeline = await pipeline_service.create_pipeline_config(**pipeline_data)
        
        if pipeline and pipeline.get('id'):
            log_result("Pipeline", "Create Pipeline", "PASS", f"ID: {pipeline['id']}")
        else:
            log_result("Pipeline", "Create Pipeline", "FAIL", "No pipeline created")
            return None
        
        # Get pipeline configurations
        configs = await pipeline_service.get_pipeline_configs(platform_id=platform_id)
        if configs and len(configs) > 0:
            log_result("Pipeline", "Get Configurations", "PASS", f"Found {len(configs)} configs")
        else:
            log_result("Pipeline", "Get Configurations", "FAIL", "No configs found")
        
        return pipeline
        
    except Exception as e:
        log_result("Pipeline", "Pipeline Configuration", "FAIL", str(e))
        return None


async def test_pipeline_execution(pipeline_config_id):
    """Test pipeline execution"""
    print_test_header("Testing Pipeline Execution")
    
    try:
        # Trigger pipeline
        trigger_data = {
            "branch": "main",
            "commit_hash": "abc123def456",
            "commit_message": "Test commit for CI/CD",
            "author": "test_user",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        execution = await pipeline_service.trigger_pipeline(
            pipeline_config_id=pipeline_config_id,
            trigger_type="manual",
            trigger_data=trigger_data,
            environment="test"
        )
        
        if execution and execution.get('execution_id'):
            log_result("Execution", "Trigger Pipeline", "PASS", f"ID: {execution['execution_id']}")
        else:
            log_result("Execution", "Trigger Pipeline", "FAIL", "No execution created")
            return None
        
        # Get execution status
        status = await pipeline_service.get_pipeline_execution(execution['execution_id'])
        if status:
            log_result("Execution", "Get Status", "PASS", f"Status: {status.get('status')}")
        else:
            log_result("Execution", "Get Status", "FAIL", "Status not found")
        
        # Update execution progress
        await pipeline_service.update_execution_progress(
            execution_id=execution['execution_id'],
            status="running",
            current_step="Running unit tests",
            progress_percentage=50
        )
        log_result("Execution", "Update Progress", "PASS", "Progress updated")
        
        # Complete execution
        test_results = {
            "total": 100,
            "passed": 95,
            "failed": 5,
            "skipped": 0,
            "duration": 120
        }
        
        await pipeline_service.complete_pipeline_execution(
            execution_id=execution['execution_id'],
            status="success",
            test_results=test_results
        )
        log_result("Execution", "Complete Execution", "PASS", "Execution completed")
        
        return execution
        
    except Exception as e:
        log_result("Execution", "Pipeline Execution", "FAIL", str(e))
        return None


async def test_job_queue():
    """Test job queue operations"""
    print_test_header("Testing Job Queue Operations")
    
    try:
        # Add job to queue
        job_data = {
            "job_type": "test_execution",
            "job_name": "Integration Test Suite",
            "job_data": {
                "test_suite": "integration",
                "environment": "test",
                "parameters": {"parallel": True}
            },
            "priority": 5
        }
        
        job = await job_queue_service.add_job(**job_data)
        
        if job and job.get('id'):
            log_result("JobQueue", "Add Job", "PASS", f"Job ID: {job['id']}")
        else:
            log_result("JobQueue", "Add Job", "FAIL", "No job created")
            return
        
        # Get queue status
        status = await job_queue_service.get_queue_status()
        if status:
            log_result("JobQueue", "Queue Status", "PASS", 
                      f"Depth: {status.get('queue_depth', {}).get('total', 0)}")
        else:
            log_result("JobQueue", "Queue Status", "FAIL", "No status returned")
        
        # Process job (simulate)
        jobs = await job_queue_service.get_jobs(status="pending", limit=1)
        if jobs and len(jobs) > 0:
            test_job = jobs[0]
            
            # Start job
            await job_queue_service.update_job_status(
                job_id=test_job['id'],
                status="running",
                worker_id="worker-1"
            )
            log_result("JobQueue", "Start Job", "PASS", "Job started")
            
            # Update progress
            await job_queue_service.update_job_progress(
                job_id=test_job['id'],
                progress_percentage=75,
                current_step="Running tests"
            )
            log_result("JobQueue", "Update Progress", "PASS", "Progress updated")
            
            # Complete job
            await job_queue_service.complete_job(
                job_id=test_job['id'],
                status="completed",
                result_data={"success": True, "tests_passed": 50}
            )
            log_result("JobQueue", "Complete Job", "PASS", "Job completed")
        
    except Exception as e:
        log_result("JobQueue", "Job Queue Operations", "FAIL", str(e))


async def test_webhook_processing():
    """Test webhook processing"""
    print_test_header("Testing Webhook Processing")
    
    try:
        # GitHub webhook payload
        github_payload = {
            "ref": "refs/heads/main",
            "commits": [{
                "id": "test123",
                "message": "Test commit",
                "author": {"name": "Test User"}
            }],
            "repository": {
                "name": "test-repo",
                "full_name": "org/test-repo"
            },
            "pusher": {"name": "test_user"}
        }
        
        # Create signature for GitHub webhook
        secret = "test_webhook_secret"
        body = json.dumps(github_payload).encode()
        signature = "sha256=" + hmac.new(
            secret.encode(),
            body,
            hashlib.sha256
        ).hexdigest()
        
        headers = {
            "x-github-event": "push",
            "x-hub-signature-256": signature,
            "x-github-delivery": "12345-67890"
        }
        
        # Process webhook
        result = await webhook_processor.process_webhook(
            platform_type="github",
            headers=headers,
            payload=github_payload
        )
        
        if result and result.get('should_process'):
            log_result("Webhook", "GitHub Push", "PASS", 
                      f"Event: {result.get('event_type')}")
        else:
            log_result("Webhook", "GitHub Push", "FAIL", "Webhook not processed")
        
        # Test GitLab webhook
        gitlab_payload = {
            "object_kind": "merge_request",
            "project": {
                "name": "test-project",
                "namespace": "test-group"
            },
            "object_attributes": {
                "state": "opened",
                "title": "Test MR",
                "source_branch": "feature",
                "target_branch": "main"
            }
        }
        
        gitlab_headers = {
            "x-gitlab-event": "Merge Request Hook",
            "x-gitlab-token": "test_token"
        }
        
        gitlab_result = await webhook_processor.process_webhook(
            platform_type="gitlab",
            headers=gitlab_headers,
            payload=gitlab_payload
        )
        
        if gitlab_result:
            log_result("Webhook", "GitLab MR", "PASS", 
                      f"Event: {gitlab_result.get('event_type')}")
        else:
            log_result("Webhook", "GitLab MR", "FAIL", "Webhook not processed")
        
    except Exception as e:
        log_result("Webhook", "Webhook Processing", "FAIL", str(e))


async def test_artifact_management():
    """Test artifact management"""
    print_test_header("Testing Artifact Management")
    
    try:
        # Store artifact
        artifact_data = {
            "name": "test-results.xml",
            "file_path": "test-results.xml",
            "content": b"<testsuites><testsuite name='test'/></testsuites>",
            "artifact_type": "test_report",
            "metadata": {
                "pipeline_id": "test-pipeline",
                "execution_id": "exec-123",
                "format": "junit"
            },
            "retention_days": 30
        }
        
        artifact = await artifact_service.store_artifact(**artifact_data)
        
        if artifact and artifact.get('id'):
            log_result("Artifact", "Store Artifact", "PASS", 
                      f"ID: {artifact['id']}, Size: {artifact.get('size_bytes')}")
        else:
            log_result("Artifact", "Store Artifact", "FAIL", "No artifact stored")
            return
        
        # Get artifact
        retrieved = await artifact_service.get_artifact(artifact['id'])
        if retrieved:
            log_result("Artifact", "Get Artifact", "PASS", 
                      f"Retrieved: {retrieved['name']}")
        else:
            log_result("Artifact", "Get Artifact", "FAIL", "Artifact not found")
        
        # List artifacts
        artifacts = await artifact_service.list_artifacts(
            artifact_type="test_report",
            limit=10
        )
        if artifacts:
            log_result("Artifact", "List Artifacts", "PASS", 
                      f"Found {len(artifacts)} artifacts")
        else:
            log_result("Artifact", "List Artifacts", "FAIL", "No artifacts found")
        
        # Test retention cleanup (simulate)
        cleanup_result = await artifact_service.cleanup_expired_artifacts()
        log_result("Artifact", "Retention Cleanup", "PASS", 
                  f"Cleaned: {cleanup_result.get('deleted_count', 0)} artifacts")
        
    except Exception as e:
        log_result("Artifact", "Artifact Management", "FAIL", str(e))


async def test_database_integration():
    """Test database schema and operations"""
    print_test_header("Testing Database Integration")
    
    try:
        conn = sqlite3.connect(TEST_DB_PATH)
        cursor = conn.cursor()
        
        # Check CI/CD tables exist
        tables = [
            'cicd_platforms',
            'pipeline_configs',
            'job_queue',
            'pipeline_executions',
            'test_execution_jobs',
            'webhook_events',
            'build_artifacts',
            'cicd_api_keys'
        ]
        
        for table in tables:
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{table}'")
            if cursor.fetchone():
                log_result("Database", f"Table {table}", "PASS", "Table exists")
            else:
                log_result("Database", f"Table {table}", "FAIL", "Table not found")
        
        # Test data insertion and retrieval
        cursor.execute("""
            INSERT INTO webhook_events (platform_id, event_type, event_data, signature_verified)
            VALUES (1, 'push', '{"test": true}', 1)
        """)
        conn.commit()
        
        cursor.execute("SELECT COUNT(*) FROM webhook_events WHERE event_type = 'push'")
        count = cursor.fetchone()[0]
        
        if count > 0:
            log_result("Database", "Data Operations", "PASS", f"Found {count} webhook events")
        else:
            log_result("Database", "Data Operations", "FAIL", "No data found")
        
        conn.close()
        
    except Exception as e:
        log_result("Database", "Database Integration", "FAIL", str(e))


async def run_all_tests():
    """Run all CI/CD integration tests"""
    print("\n" + "="*60)
    print("  WinTestLab v7 - Day 9 CI/CD Integration Test Suite")
    print("="*60)
    
    # Test platform management
    platform = await test_platform_management()
    
    if platform:
        # Test pipeline configuration
        pipeline = await test_pipeline_configuration(platform['id'])
        
        if pipeline:
            # Test pipeline execution
            await test_pipeline_execution(pipeline['id'])
    
    # Test job queue
    await test_job_queue()
    
    # Test webhook processing
    await test_webhook_processing()
    
    # Test artifact management
    await test_artifact_management()
    
    # Test database integration
    await test_database_integration()
    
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
    # Run the tests
    success = asyncio.run(run_all_tests())
    
    if success:
        print("\n✅ All Day 9 CI/CD Integration tests passed!")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed. Please review the results above.")
        sys.exit(1)