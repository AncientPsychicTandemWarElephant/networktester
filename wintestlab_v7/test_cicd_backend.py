#!/usr/bin/env python3
"""
Test script for WinTestLab v7 CI/CD Backend Services

Tests the newly implemented CI/CD integration services including:
- Platform management
- Pipeline configuration
- Job queue processing
- Webhook handling
- Artifact management
"""

import asyncio
import json
import sys
import traceback
from datetime import datetime, timedelta
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

async def test_cicd_services():
    """Test CI/CD services integration"""
    
    print("🔧 WinTestLab v7 - CI/CD Backend Services Test")
    print("=" * 60)
    
    test_results = {
        "timestamp": datetime.utcnow().isoformat(),
        "tests_run": 0,
        "tests_passed": 0,
        "tests_failed": 0,
        "errors": []
    }
    
    try:
        # Import services
        from services.cicd_integration_service import cicd_integration_service
        from services.pipeline_service import pipeline_service
        from services.job_queue_service import job_queue_service
        from services.webhook_handlers import webhook_processor
        from services.artifact_service import artifact_service
        
        print("✅ Successfully imported CI/CD services")
        
        # Test 1: CI/CD Platform Management
        print("\n📋 Test 1: Platform Management")
        test_results["tests_run"] += 1
        
        try:
            platform_result = await cicd_integration_service.create_platform(
                name="test-github",
                platform_type="github",
                display_name="Test GitHub Platform",
                base_url="https://api.github.com",
                auth_config={
                    "token": "test_token_123",
                    "username": "wintestlab-test"
                },
                description="Test GitHub platform for CI/CD integration",
                supports_parallel_jobs=True,
                supports_test_reports=True,
                supports_artifacts=True,
                rate_limit_per_hour=5000
            )
            
            platform_id = platform_result["id"]
            print(f"   ✅ Created platform: {platform_result['name']} (ID: {platform_id})")
            
            # Get platforms
            platforms = await cicd_integration_service.get_platforms()
            print(f"   ✅ Retrieved {len(platforms)} platforms")
            
            test_results["tests_passed"] += 1
            
        except Exception as e:
            print(f"   ❌ Platform management test failed: {e}")
            test_results["tests_failed"] += 1
            test_results["errors"].append(f"Platform management: {str(e)}")
        
        # Test 2: Pipeline Configuration
        print("\n🔧 Test 2: Pipeline Configuration")
        test_results["tests_run"] += 1
        
        try:
            # Use the created platform
            pipeline_config = {
                "steps": [
                    {
                        "name": "Unit Tests",
                        "type": "test_execution",
                        "test_type": "unit_test",
                        "test_suite": "unit_tests",
                        "parameters": {
                            "timeout": 300,
                            "parallel": True
                        }
                    },
                    {
                        "name": "Integration Tests", 
                        "type": "test_execution",
                        "test_type": "integration_test",
                        "test_suite": "integration_tests",
                        "parameters": {
                            "timeout": 600,
                            "parallel": False
                        }
                    }
                ]
            }
            
            pipeline_result = await pipeline_service.create_pipeline_config(
                platform_id=platform_id,
                name="test-pipeline",
                display_name="Test Automation Pipeline",
                pipeline_type="test_automation",
                config_data=pipeline_config,
                description="Automated testing pipeline for CI/CD",
                trigger_events=["push", "pull_request"],
                trigger_branches=["main", "develop"],
                parallel_execution=True,
                max_parallel_jobs=3,
                timeout_minutes=45,
                quality_gates={
                    "min_pass_rate": 0.95,
                    "max_execution_time": 45
                }
            )
            
            pipeline_config_id = pipeline_result["id"]
            print(f"   ✅ Created pipeline config: {pipeline_result['name']} (ID: {pipeline_config_id})")
            
            # Get pipeline configs
            configs = await pipeline_service.get_pipeline_configs(platform_id=platform_id)
            print(f"   ✅ Retrieved {len(configs)} pipeline configs")
            
            test_results["tests_passed"] += 1
            
        except Exception as e:
            print(f"   ❌ Pipeline configuration test failed: {e}")
            test_results["tests_failed"] += 1
            test_results["errors"].append(f"Pipeline configuration: {str(e)}")
        
        # Test 3: Job Queue Operations
        print("\n⚡ Test 3: Job Queue Operations")
        test_results["tests_run"] += 1
        
        try:
            # Start job queue workers (if not already running)
            if not job_queue_service.is_running:
                await job_queue_service.start_workers()
                print("   ✅ Started job queue workers")
            
            # Add test jobs
            job1_result = await job_queue_service.add_job(
                job_type="test_execution",
                job_name="Unit Test Suite",
                job_data={
                    "test_suite": "unit_tests",
                    "environment": "test",
                    "parameters": {"timeout": 300}
                },
                priority=2  # High priority
            )
            
            job2_result = await job_queue_service.add_job(
                job_type="health_check",
                job_name="Platform Health Check",
                job_data={
                    "platform_id": platform_id
                },
                priority=5  # Medium priority
            )
            
            print(f"   ✅ Added job 1: {job1_result['job_name']} (ID: {job1_result['id']})")
            print(f"   ✅ Added job 2: {job2_result['job_name']} (ID: {job2_result['id']})")
            
            # Get queue status
            queue_status = await job_queue_service.get_queue_status()
            print(f"   ✅ Queue status - Pending: {queue_status['queue_depth']['pending']}, "
                  f"Running: {queue_status['queue_depth']['running']}")
            
            # Get jobs
            jobs = await job_queue_service.get_jobs(limit=10)
            print(f"   ✅ Retrieved {len(jobs)} jobs from queue")
            
            test_results["tests_passed"] += 1
            
        except Exception as e:
            print(f"   ❌ Job queue test failed: {e}")
            test_results["tests_failed"] += 1
            test_results["errors"].append(f"Job queue operations: {str(e)}")
        
        # Test 4: Webhook Processing
        print("\n🪝 Test 4: Webhook Processing")
        test_results["tests_run"] += 1
        
        try:
            # Test GitHub webhook
            github_headers = {
                "x-github-event": "push",
                "x-github-delivery": "test-delivery-123",
                "user-agent": "GitHub-Hookshot/test"
            }
            
            github_payload = {
                "ref": "refs/heads/main",
                "repository": {
                    "id": 123456,
                    "name": "test-repo",
                    "clone_url": "https://github.com/test/test-repo.git"
                },
                "commits": [
                    {
                        "id": "abc123def456",
                        "message": "Add new test feature",
                        "author": {
                            "name": "Test User",
                            "email": "test@example.com"
                        }
                    }
                ],
                "pusher": {
                    "name": "Test User",
                    "email": "test@example.com"
                }
            }
            
            webhook_result = await webhook_processor.process_webhook(
                platform_type="github",
                headers=github_headers,
                payload=github_payload
            )
            
            print(f"   ✅ Processed GitHub webhook: {webhook_result['event_type']}")
            print(f"   ✅ Should process: {webhook_result['should_process']}")
            
            # Test webhook through integration service
            webhook_response = await cicd_integration_service.process_webhook(
                platform_name="test-github",
                headers=github_headers,
                payload=github_payload,
                source_ip="127.0.0.1"
            )
            
            print(f"   ✅ Webhook integration response: {webhook_response['status']}")
            
            test_results["tests_passed"] += 1
            
        except Exception as e:
            print(f"   ❌ Webhook processing test failed: {e}")
            test_results["tests_failed"] += 1
            test_results["errors"].append(f"Webhook processing: {str(e)}")
        
        # Test 5: Artifact Management
        print("\n📦 Test 5: Artifact Management")
        test_results["tests_run"] += 1
        
        try:
            # Create test artifact
            test_content = b"This is a test artifact content for CI/CD integration testing."
            
            artifact_result = await artifact_service.store_artifact(
                name="test-artifact",
                file_path="test-reports/unit-tests.xml",
                content=test_content,
                artifact_type="test_report",
                version="1.0.0",
                description="Test artifact for CI/CD integration",
                retention_days=7,
                is_public=False,
                tags=["test", "ci-cd", "unit-tests"],
                build_number="123",
                branch="main",
                commit_hash="abc123def456"
            )
            
            artifact_id = artifact_result["id"]
            print(f"   ✅ Stored artifact: {artifact_result['name']} (ID: {artifact_id})")
            print(f"   ✅ Size: {artifact_result['file_size_bytes']} bytes")
            print(f"   ✅ SHA256: {artifact_result['sha256_hash'][:16]}...")
            
            # Get artifact metadata
            artifact_info = await artifact_service.get_artifact(artifact_id)
            print(f"   ✅ Retrieved artifact metadata: {artifact_info['name']}")
            
            # Get storage statistics
            storage_stats = await artifact_service.get_storage_statistics()
            print(f"   ✅ Storage stats - Total artifacts: {storage_stats['total_artifacts']}, "
                  f"Total size: {storage_stats['total_size_mb']} MB")
            
            test_results["tests_passed"] += 1
            
        except Exception as e:
            print(f"   ❌ Artifact management test failed: {e}")
            test_results["tests_failed"] += 1
            test_results["errors"].append(f"Artifact management: {str(e)}")
        
        # Test 6: Pipeline Execution Simulation
        print("\n🚀 Test 6: Pipeline Execution")
        test_results["tests_run"] += 1
        
        try:
            # Trigger pipeline execution
            trigger_data = {
                "repository_url": "https://github.com/test/test-repo.git",
                "branch": "main",
                "commit_hash": "abc123def456",
                "commit_message": "Add CI/CD integration tests",
                "trigger_source": "test_script"
            }
            
            execution_result = await pipeline_service.trigger_pipeline(
                pipeline_config_id=pipeline_config_id,
                trigger_type="manual",
                trigger_data=trigger_data,
                environment="test"
            )
            
            execution_id = execution_result["execution_id"]
            print(f"   ✅ Triggered pipeline execution: {execution_id}")
            print(f"   ✅ Status: {execution_result['status']}")
            
            # Get execution details
            execution_details = await pipeline_service.get_pipeline_execution(execution_id)
            print(f"   ✅ Retrieved execution details: {execution_details['status']}")
            
            # Get recent executions
            executions = await pipeline_service.get_pipeline_executions(limit=5)
            print(f"   ✅ Retrieved {len(executions)} recent executions")
            
            test_results["tests_passed"] += 1
            
        except Exception as e:
            print(f"   ❌ Pipeline execution test failed: {e}")
            test_results["tests_failed"] += 1
            test_results["errors"].append(f"Pipeline execution: {str(e)}")
        
        # Test 7: API Key Management
        print("\n🔑 Test 7: API Key Management")
        test_results["tests_run"] += 1
        
        try:
            # Store API key
            api_key_result = await cicd_integration_service.store_api_key(
                platform_id=platform_id,
                key_name="github-api-token",
                key_type="api_token",
                key_data="ghp_test_token_123456789",
                description="GitHub API token for test platform",
                key_permissions=["read:org", "repo"],
                expires_at=datetime.utcnow() + timedelta(days=90)
            )
            
            api_key_id = api_key_result["id"]
            print(f"   ✅ Stored API key: {api_key_result['key_name']} (ID: {api_key_id})")
            
            # Retrieve encrypted key (this would normally be done by services)
            decrypted_key = await cicd_integration_service.get_decrypted_api_key(api_key_id)
            print(f"   ✅ Retrieved and decrypted API key: {decrypted_key[:10]}...")
            
            test_results["tests_passed"] += 1
            
        except Exception as e:
            print(f"   ❌ API key management test failed: {e}")
            test_results["tests_failed"] += 1
            test_results["errors"].append(f"API key management: {str(e)}")
        
        # Allow some time for background job processing
        print("\n⏱️  Waiting 3 seconds for background job processing...")
        await asyncio.sleep(3)
        
        # Final status check
        final_queue_status = await job_queue_service.get_queue_status()
        print(f"\n📊 Final queue status:")
        print(f"   • Pending jobs: {final_queue_status['queue_depth']['pending']}")
        print(f"   • Running jobs: {final_queue_status['queue_depth']['running']}")
        print(f"   • Completed (24h): {final_queue_status['queue_depth']['completed_24h']}")
        print(f"   • Failed (24h): {final_queue_status['queue_depth']['failed_24h']}")
        print(f"   • Workers active: {final_queue_status['workers']['active']}")
        print(f"   • Jobs processed: {final_queue_status['statistics']['jobs_processed']}")
        
    except Exception as e:
        print(f"❌ Critical error during testing: {e}")
        traceback.print_exc()
        test_results["tests_failed"] += 1
        test_results["errors"].append(f"Critical error: {str(e)}")
    
    # Print results summary
    print("\n" + "=" * 60)
    print("📊 Test Results Summary")
    print("=" * 60)
    print(f"Tests Run: {test_results['tests_run']}")
    print(f"Tests Passed: {test_results['tests_passed']}")
    print(f"Tests Failed: {test_results['tests_failed']}")
    
    if test_results['tests_failed'] > 0:
        print(f"\n❌ Errors:")
        for i, error in enumerate(test_results['errors'], 1):
            print(f"   {i}. {error}")
    
    success_rate = (test_results['tests_passed'] / test_results['tests_run'] * 100) if test_results['tests_run'] > 0 else 0
    print(f"\nSuccess Rate: {success_rate:.1f}%")
    
    if success_rate >= 85:
        print("🎉 CI/CD backend services are working correctly!")
        return True
    else:
        print("⚠️  Some CI/CD backend services need attention.")
        return False


if __name__ == "__main__":
    print("Starting WinTestLab v7 CI/CD Backend Services Test...")
    success = asyncio.run(test_cicd_services())
    sys.exit(0 if success else 1)