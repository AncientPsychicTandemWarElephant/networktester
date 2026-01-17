"""
Unit tests for Day 9: CI/CD Integration & Automated Testing Pipelines
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
import asyncio
import json
import hashlib
import hmac
from datetime import datetime

import sys
sys.path.insert(0, '/home/nicktrevean/wintestlab_v7/backend')


class TestCICDIntegrationService(unittest.TestCase):
    """Test CI/CD Integration Service"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.platform_config = {
            "name": "github-test",
            "platform_type": "github",
            "base_url": "https://api.github.com",
            "auth_config": {"token": "test_token"},
            "webhook_secret": "test_secret"
        }
        
        self.webhook_payload = {
            "ref": "refs/heads/main",
            "commits": [{"id": "abc123", "message": "Test commit"}],
            "repository": {"name": "test-repo"}
        }
    
    @patch('services.cicd_integration_service.db_session')
    async def test_create_platform(self, mock_db):
        """Test creating CI/CD platform"""
        from services.cicd_integration_service import cicd_integration_service
        
        # Create platform
        platform = await cicd_integration_service.create_platform(**self.platform_config)
        
        # Assertions
        self.assertIsNotNone(platform)
        self.assertEqual(platform['name'], 'github-test')
        mock_db.add.assert_called()
        mock_db.commit.assert_called()
    
    @patch('services.cicd_integration_service.requests.get')
    async def test_check_platform_health(self, mock_get):
        """Test checking platform health"""
        from services.cicd_integration_service import cicd_integration_service
        
        # Mock API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "healthy"}
        mock_get.return_value = mock_response
        
        # Check health
        health = await cicd_integration_service.check_platform_health(1)
        
        # Assertions
        self.assertIsNotNone(health)
        self.assertEqual(health['status'], 'healthy')
        mock_get.assert_called()
    
    def test_verify_webhook_signature(self):
        """Test webhook signature verification"""
        from services.cicd_integration_service import verify_github_signature
        
        # Create valid signature
        secret = "test_secret"
        payload = json.dumps(self.webhook_payload).encode()
        signature = "sha256=" + hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        # Verify signature
        is_valid = verify_github_signature(payload, signature, secret)
        
        # Assertions
        self.assertTrue(is_valid)
        
        # Test invalid signature
        invalid_signature = "sha256=invalid"
        is_invalid = verify_github_signature(payload, invalid_signature, secret)
        self.assertFalse(is_invalid)
    
    @patch('services.cicd_integration_service.encrypt_api_key')
    def test_store_api_key(self, mock_encrypt):
        """Test storing encrypted API key"""
        from services.cicd_integration_service import cicd_integration_service
        
        # Mock encryption
        mock_encrypt.return_value = "encrypted_key"
        
        # Store key
        result = cicd_integration_service.store_api_key(
            platform_id=1,
            key_name="github_token",
            key_value="ghp_test123"
        )
        
        # Assertions
        self.assertTrue(result)
        mock_encrypt.assert_called_with("ghp_test123")


class TestPipelineService(unittest.TestCase):
    """Test Pipeline Service"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.pipeline_config = {
            "platform_id": 1,
            "name": "test-pipeline",
            "pipeline_type": "test_automation",
            "config_data": {
                "steps": [
                    {"name": "Unit Tests", "type": "test"},
                    {"name": "Integration Tests", "type": "test"}
                ]
            },
            "trigger_events": ["push", "pull_request"]
        }
        
        self.trigger_data = {
            "branch": "main",
            "commit_hash": "abc123",
            "commit_message": "Test commit"
        }
    
    @patch('services.pipeline_service.db_session')
    async def test_create_pipeline_config(self, mock_db):
        """Test creating pipeline configuration"""
        from services.pipeline_service import pipeline_service
        
        # Create pipeline
        pipeline = await pipeline_service.create_pipeline_config(**self.pipeline_config)
        
        # Assertions
        self.assertIsNotNone(pipeline)
        self.assertEqual(pipeline['name'], 'test-pipeline')
        mock_db.add.assert_called()
        mock_db.commit.assert_called()
    
    @patch('services.pipeline_service.job_queue_service')
    @patch('services.pipeline_service.db_session')
    async def test_trigger_pipeline(self, mock_db, mock_queue):
        """Test triggering pipeline execution"""
        from services.pipeline_service import pipeline_service
        
        # Mock job queue
        mock_queue.add_job.return_value = {"id": 1, "status": "queued"}
        
        # Trigger pipeline
        execution = await pipeline_service.trigger_pipeline(
            pipeline_config_id=1,
            trigger_type="manual",
            trigger_data=self.trigger_data
        )
        
        # Assertions
        self.assertIsNotNone(execution)
        self.assertIn('execution_id', execution)
        mock_queue.add_job.assert_called()
        mock_db.add.assert_called()
    
    @patch('services.pipeline_service.db_session')
    async def test_update_execution_progress(self, mock_db):
        """Test updating pipeline execution progress"""
        from services.pipeline_service import pipeline_service
        
        # Update progress
        result = await pipeline_service.update_execution_progress(
            execution_id="exec_123",
            status="running",
            current_step="Running unit tests",
            progress_percentage=50
        )
        
        # Assertions
        self.assertTrue(result)
        mock_db.commit.assert_called()
    
    async def test_check_quality_gates(self):
        """Test quality gate evaluation"""
        from services.pipeline_service import check_quality_gates
        
        # Test results
        test_results = {
            "total": 100,
            "passed": 95,
            "failed": 5
        }
        
        quality_gates = {
            "min_pass_rate": 0.90,
            "max_failures": 10
        }
        
        # Check gates
        passed = check_quality_gates(test_results, quality_gates)
        
        # Assertions
        self.assertTrue(passed)  # 95% pass rate > 90% requirement
        
        # Test failure case
        test_results['passed'] = 85
        test_results['failed'] = 15
        failed = check_quality_gates(test_results, quality_gates)
        self.assertFalse(failed)


class TestJobQueueService(unittest.TestCase):
    """Test Job Queue Service"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.job_data = {
            "job_type": "pipeline_execution",
            "job_name": "Test Pipeline",
            "job_data": {"pipeline_id": 1, "execution_id": "exec_123"},
            "priority": 5
        }
    
    @patch('services.job_queue_service.db_session')
    async def test_add_job(self, mock_db):
        """Test adding job to queue"""
        from services.job_queue_service import job_queue_service
        
        # Add job
        job = await job_queue_service.add_job(**self.job_data)
        
        # Assertions
        self.assertIsNotNone(job)
        self.assertEqual(job['job_type'], 'pipeline_execution')
        self.assertEqual(job['priority'], 5)
        mock_db.add.assert_called()
        mock_db.commit.assert_called()
    
    @patch('services.job_queue_service.get_pending_jobs')
    async def test_get_next_job(self, mock_get):
        """Test getting next job from queue"""
        from services.job_queue_service import job_queue_service
        
        # Mock pending jobs
        mock_get.return_value = [
            {"id": 1, "priority": 3, "job_type": "test"},
            {"id": 2, "priority": 8, "job_type": "pipeline"}
        ]
        
        # Get next job (should be highest priority)
        job = await job_queue_service.get_next_job()
        
        # Assertions
        self.assertIsNotNone(job)
        self.assertEqual(job['id'], 2)  # Higher priority job
        self.assertEqual(job['priority'], 8)
    
    @patch('services.job_queue_service.db_session')
    async def test_update_job_status(self, mock_db):
        """Test updating job status"""
        from services.job_queue_service import job_queue_service
        
        # Update status
        result = await job_queue_service.update_job_status(
            job_id=1,
            status="running",
            worker_id="worker_1"
        )
        
        # Assertions
        self.assertTrue(result)
        mock_db.commit.assert_called()
    
    async def test_retry_mechanism(self):
        """Test job retry mechanism"""
        from services.job_queue_service import should_retry_job
        
        # Job with retries left
        job = {
            "attempts": 2,
            "max_attempts": 3,
            "last_error": "Temporary failure"
        }
        
        should_retry = should_retry_job(job)
        self.assertTrue(should_retry)
        
        # Job with no retries left
        job['attempts'] = 3
        should_not_retry = should_retry_job(job)
        self.assertFalse(should_not_retry)


class TestWebhookHandlers(unittest.TestCase):
    """Test Webhook Handlers"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.github_payload = {
            "ref": "refs/heads/main",
            "commits": [{"id": "abc123"}],
            "repository": {"name": "test-repo"},
            "pusher": {"name": "test_user"}
        }
        
        self.gitlab_payload = {
            "object_kind": "merge_request",
            "project": {"name": "test-project"},
            "object_attributes": {"state": "opened"}
        }
    
    async def test_process_github_webhook(self):
        """Test processing GitHub webhook"""
        from services.webhook_handlers import process_github_webhook
        
        headers = {
            "x-github-event": "push",
            "x-github-delivery": "12345"
        }
        
        # Process webhook
        result = await process_github_webhook(headers, self.github_payload)
        
        # Assertions
        self.assertIsNotNone(result)
        self.assertEqual(result['platform_type'], 'github')
        self.assertEqual(result['event_type'], 'push')
        self.assertTrue(result['should_process'])
    
    async def test_process_gitlab_webhook(self):
        """Test processing GitLab webhook"""
        from services.webhook_handlers import process_gitlab_webhook
        
        headers = {
            "x-gitlab-event": "Merge Request Hook",
            "x-gitlab-token": "test_token"
        }
        
        # Process webhook
        result = await process_gitlab_webhook(headers, self.gitlab_payload)
        
        # Assertions
        self.assertIsNotNone(result)
        self.assertEqual(result['platform_type'], 'gitlab')
        self.assertEqual(result['event_type'], 'merge_request')
    
    def test_extract_commit_info(self):
        """Test extracting commit information from webhook"""
        from services.webhook_handlers import extract_commit_info
        
        # Extract from GitHub payload
        commit_info = extract_commit_info(self.github_payload, 'github')
        
        # Assertions
        self.assertIsNotNone(commit_info)
        self.assertEqual(commit_info['branch'], 'main')
        self.assertEqual(len(commit_info['commits']), 1)
        self.assertEqual(commit_info['commits'][0]['id'], 'abc123')


class TestArtifactService(unittest.TestCase):
    """Test Artifact Service"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.artifact_data = {
            "name": "test-results.xml",
            "file_path": "/artifacts/test-results.xml",
            "artifact_type": "test_report",
            "metadata": {"format": "junit"},
            "retention_days": 30
        }
    
    @patch('services.artifact_service.storage_backend')
    @patch('services.artifact_service.db_session')
    async def test_store_artifact(self, mock_db, mock_storage):
        """Test storing artifact"""
        from services.artifact_service import artifact_service
        
        # Mock storage
        mock_storage.store.return_value = "/storage/artifact_123"
        
        # Store artifact
        artifact = await artifact_service.store_artifact(
            **self.artifact_data,
            content=b"<testsuites></testsuites>"
        )
        
        # Assertions
        self.assertIsNotNone(artifact)
        self.assertEqual(artifact['name'], 'test-results.xml')
        mock_storage.store.assert_called()
        mock_db.add.assert_called()
    
    @patch('services.artifact_service.storage_backend')
    async def test_retrieve_artifact(self, mock_storage):
        """Test retrieving artifact"""
        from services.artifact_service import artifact_service
        
        # Mock storage
        mock_storage.retrieve.return_value = b"<testsuites></testsuites>"
        
        # Retrieve artifact
        content = await artifact_service.get_artifact_content(1)
        
        # Assertions
        self.assertIsNotNone(content)
        self.assertEqual(content, b"<testsuites></testsuites>")
        mock_storage.retrieve.assert_called()
    
    @patch('services.artifact_service.db_session')
    async def test_cleanup_expired_artifacts(self, mock_db):
        """Test cleaning up expired artifacts"""
        from services.artifact_service import artifact_service
        
        # Mock query result
        mock_query = MagicMock()
        mock_query.filter.return_value.all.return_value = [
            {"id": 1, "file_path": "/old/artifact1"},
            {"id": 2, "file_path": "/old/artifact2"}
        ]
        mock_db.query.return_value = mock_query
        
        # Cleanup
        result = await artifact_service.cleanup_expired_artifacts()
        
        # Assertions
        self.assertIsNotNone(result)
        self.assertEqual(result['deleted_count'], 2)
        mock_db.commit.assert_called()
    
    def test_calculate_checksum(self):
        """Test calculating artifact checksum"""
        from services.artifact_service import calculate_checksum
        
        # Calculate checksum
        content = b"test content"
        checksum = calculate_checksum(content)
        
        # Assertions
        self.assertIsNotNone(checksum)
        self.assertEqual(len(checksum), 64)  # SHA256 hex length


class TestCICDAPI(unittest.TestCase):
    """Test CI/CD API endpoints"""
    
    def setUp(self):
        """Set up test client"""
        from main import app
        self.client = app.test_client()
        self.client.testing = True
    
    @patch('api.cicd_api.cicd_integration_service')
    def test_create_platform_endpoint(self, mock_service):
        """Test POST /api/cicd/platforms"""
        mock_service.create_platform.return_value = {
            "id": 1,
            "name": "github-test",
            "platform_type": "github"
        }
        
        response = self.client.post('/api/cicd/platforms',
            json={
                "name": "github-test",
                "platform_type": "github",
                "base_url": "https://api.github.com"
            }
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['name'], 'github-test')
    
    @patch('api.cicd_api.pipeline_service')
    def test_trigger_pipeline_endpoint(self, mock_service):
        """Test POST /api/cicd/pipelines/{id}/trigger"""
        mock_service.trigger_pipeline.return_value = {
            "execution_id": "exec_123",
            "status": "queued"
        }
        
        response = self.client.post('/api/cicd/pipelines/1/trigger',
            json={
                "branch": "main",
                "commit_hash": "abc123"
            }
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['execution_id'], 'exec_123')
    
    @patch('api.cicd_api.job_queue_service')
    def test_get_queue_status_endpoint(self, mock_service):
        """Test GET /api/cicd/queue/status"""
        mock_service.get_queue_status.return_value = {
            "pending": 5,
            "running": 2,
            "completed": 10
        }
        
        response = self.client.get('/api/cicd/queue/status')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['pending'], 5)


class TestExternalTriggerAPI(unittest.TestCase):
    """Test External Trigger API"""
    
    def setUp(self):
        """Set up test client"""
        from main import app
        self.client = app.test_client()
        self.client.testing = True
        self.headers = {"Authorization": "Bearer test-api-key"}
    
    @patch('api.external_trigger_api.cicd_integration_service')
    async def test_webhook_receiver(self, mock_service):
        """Test POST /api/external/webhooks/{platform}"""
        mock_service.process_webhook.return_value = {
            "event_id": "evt_123",
            "event_type": "push",
            "signature_verified": True
        }
        
        response = self.client.post('/api/external/webhooks/github',
            json={
                "ref": "refs/heads/main",
                "commits": []
            },
            headers={"x-github-event": "push"}
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['platform'], 'github')
        self.assertTrue(data['signature_verified'])
    
    @patch('api.external_trigger_api.pipeline_service')
    def test_external_pipeline_trigger(self, mock_service):
        """Test POST /api/external/trigger/pipeline"""
        mock_service.trigger_pipeline.return_value = {
            "execution_id": "exec_456",
            "pipeline_name": "test-pipeline"
        }
        
        response = self.client.post('/api/external/trigger/pipeline',
            json={
                "pipeline_name": "test-pipeline",
                "platform_name": "github",
                "trigger_data": {"branch": "main"}
            },
            headers=self.headers
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['execution_id'], 'exec_456')


if __name__ == '__main__':
    unittest.main()