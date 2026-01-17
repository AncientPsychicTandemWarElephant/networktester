"""
Unit tests for Day 6: Evidence Management & Shared Folder Integration
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, mock_open
import asyncio
import json
import os
from datetime import datetime
import tempfile
import shutil

# Mock the services before importing
import sys
sys.path.insert(0, '/home/nicktrevean/wintestlab_v7/backend')


class TestEvidenceService(unittest.TestCase):
    """Test Evidence Service functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_evidence_path = r"\\10.0.0.24\SharedFolder\WinTestLab\results"
        self.test_evidence_data = {
            "test_id": "test_123",
            "test_name": "Sample Test",
            "status": "passed",
            "evidence_type": "screenshot",
            "metadata": {"browser": "chrome", "resolution": "1920x1080"}
        }
    
    @patch('services.evidence_service.os.makedirs')
    @patch('services.evidence_service.shutil.copy2')
    def test_store_evidence(self, mock_copy, mock_makedirs):
        """Test storing evidence to shared folder"""
        from services.evidence_service import evidence_service
        
        # Mock file operations
        mock_makedirs.return_value = None
        mock_copy.return_value = None
        
        # Test store evidence
        result = evidence_service.store_evidence(
            test_id="test_123",
            evidence_type="screenshot",
            file_path="/tmp/screenshot.png",
            metadata={"browser": "chrome"}
        )
        
        # Assertions
        self.assertIsNotNone(result)
        self.assertEqual(result['test_id'], "test_123")
        self.assertEqual(result['evidence_type'], "screenshot")
        mock_makedirs.assert_called()
        
    @patch('services.evidence_service.os.path.exists')
    @patch('services.evidence_service.os.listdir')
    def test_get_evidence_list(self, mock_listdir, mock_exists):
        """Test retrieving evidence list"""
        from services.evidence_service import evidence_service
        
        # Mock file system
        mock_exists.return_value = True
        mock_listdir.return_value = ['evidence_1.json', 'evidence_2.json']
        
        # Test get evidence list
        result = evidence_service.get_evidence_by_test_id("test_123")
        
        # Assertions
        self.assertIsNotNone(result)
        mock_exists.assert_called()
        mock_listdir.assert_called()
    
    @patch('services.evidence_service.open', new_callable=mock_open, read_data='{"test": "data"}')
    @patch('services.evidence_service.os.path.exists')
    def test_load_evidence_metadata(self, mock_exists, mock_file):
        """Test loading evidence metadata"""
        from services.evidence_service import evidence_service
        
        mock_exists.return_value = True
        
        # Test load metadata
        result = evidence_service.get_evidence_metadata("evidence_123")
        
        # Assertions
        self.assertIsNotNone(result)
        mock_exists.assert_called()
        mock_file.assert_called()
    
    def test_evidence_path_validation(self):
        """Test evidence path validation"""
        from services.evidence_service import evidence_service
        
        # Test valid path
        valid_path = evidence_service.validate_evidence_path(self.test_evidence_path)
        self.assertTrue(valid_path)
        
        # Test invalid path
        with self.assertRaises(ValueError):
            evidence_service.validate_evidence_path("/invalid/local/path")
    
    @patch('services.evidence_service.os.remove')
    @patch('services.evidence_service.os.path.exists')
    def test_delete_evidence(self, mock_exists, mock_remove):
        """Test deleting evidence"""
        from services.evidence_service import evidence_service
        
        mock_exists.return_value = True
        mock_remove.return_value = None
        
        # Test delete
        result = evidence_service.delete_evidence("evidence_123")
        
        # Assertions
        self.assertTrue(result)
        mock_exists.assert_called()
        mock_remove.assert_called()


class TestRemoteAccessService(unittest.TestCase):
    """Test Remote Access Service functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.shared_path = r"\\10.0.0.24\SharedFolder\WinTestLab\results"
        self.test_session = {
            "session_id": "session_123",
            "user": "test_user",
            "started_at": datetime.now().isoformat()
        }
    
    @patch('services.remote_access_service.smb.SMBConnection')
    def test_connect_to_shared_folder(self, mock_smb):
        """Test connecting to shared folder"""
        from services.remote_access_service import remote_access_service
        
        # Mock SMB connection
        mock_connection = MagicMock()
        mock_smb.return_value = mock_connection
        mock_connection.connect.return_value = True
        
        # Test connection
        result = remote_access_service.connect_to_shared_folder(
            self.shared_path,
            username="test_user",
            password="test_pass"
        )
        
        # Assertions
        self.assertTrue(result)
        mock_connection.connect.assert_called()
    
    @patch('services.remote_access_service.os.access')
    def test_check_folder_permissions(self, mock_access):
        """Test checking folder permissions"""
        from services.remote_access_service import remote_access_service
        
        # Mock permissions
        mock_access.return_value = True
        
        # Test permissions
        result = remote_access_service.check_permissions(self.shared_path)
        
        # Assertions
        self.assertTrue(result['read'])
        self.assertTrue(result['write'])
        mock_access.assert_called()
    
    def test_generate_access_token(self):
        """Test generating access token"""
        from services.remote_access_service import remote_access_service
        
        # Generate token
        token = remote_access_service.generate_access_token("user_123")
        
        # Assertions
        self.assertIsNotNone(token)
        self.assertIsInstance(token, str)
        self.assertTrue(len(token) > 20)
    
    @patch('services.remote_access_service.redis_client')
    def test_cache_evidence_location(self, mock_redis):
        """Test caching evidence location"""
        from services.remote_access_service import remote_access_service
        
        # Mock Redis
        mock_redis.set.return_value = True
        mock_redis.get.return_value = json.dumps({"path": self.shared_path})
        
        # Test cache
        result = remote_access_service.cache_evidence_location(
            "evidence_123",
            self.shared_path
        )
        
        # Assertions
        self.assertTrue(result)
        mock_redis.set.assert_called()


class TestEvidenceValidation(unittest.TestCase):
    """Test Evidence Validation functionality"""
    
    def test_validate_evidence_metadata(self):
        """Test validating evidence metadata"""
        from services.evidence_service import validate_metadata
        
        # Valid metadata
        valid_metadata = {
            "test_id": "test_123",
            "evidence_type": "screenshot",
            "timestamp": datetime.now().isoformat(),
            "file_size": 1024
        }
        
        result = validate_metadata(valid_metadata)
        self.assertTrue(result)
        
        # Invalid metadata (missing required field)
        invalid_metadata = {
            "evidence_type": "screenshot"
        }
        
        with self.assertRaises(ValueError):
            validate_metadata(invalid_metadata)
    
    def test_validate_file_type(self):
        """Test validating file types"""
        from services.evidence_service import validate_file_type
        
        # Valid file types
        valid_types = ['.png', '.jpg', '.json', '.log', '.xml', '.html']
        for file_type in valid_types:
            result = validate_file_type(f"test{file_type}")
            self.assertTrue(result)
        
        # Invalid file types
        invalid_types = ['.exe', '.dll', '.bat']
        for file_type in invalid_types:
            with self.assertRaises(ValueError):
                validate_file_type(f"test{file_type}")
    
    def test_validate_file_size(self):
        """Test validating file size"""
        from services.evidence_service import validate_file_size
        
        # Valid size (under 100MB)
        result = validate_file_size(50 * 1024 * 1024)  # 50MB
        self.assertTrue(result)
        
        # Invalid size (over 100MB)
        with self.assertRaises(ValueError):
            validate_file_size(150 * 1024 * 1024)  # 150MB


class TestEvidenceIntegration(unittest.TestCase):
    """Test Evidence Integration with other services"""
    
    @patch('services.notification_service.send_notification')
    @patch('services.evidence_service.store_evidence')
    def test_evidence_with_notification(self, mock_store, mock_notify):
        """Test storing evidence with notification"""
        from services.evidence_service import store_evidence_with_notification
        
        # Mock operations
        mock_store.return_value = {"id": "evidence_123", "status": "stored"}
        mock_notify.return_value = True
        
        # Test integrated operation
        result = store_evidence_with_notification(
            test_id="test_123",
            evidence_type="screenshot",
            file_path="/tmp/test.png",
            notify_users=["user1", "user2"]
        )
        
        # Assertions
        self.assertIsNotNone(result)
        mock_store.assert_called()
        mock_notify.assert_called()
    
    @patch('services.test_execution_service.get_test_result')
    @patch('services.evidence_service.store_evidence')
    def test_auto_evidence_collection(self, mock_store, mock_test):
        """Test automatic evidence collection on test completion"""
        from services.evidence_service import auto_collect_evidence
        
        # Mock test result
        mock_test.return_value = {
            "test_id": "test_123",
            "status": "failed",
            "error_message": "Assertion failed"
        }
        mock_store.return_value = {"id": "evidence_123"}
        
        # Test auto collection
        result = auto_collect_evidence("test_123")
        
        # Assertions
        self.assertIsNotNone(result)
        mock_test.assert_called()
        mock_store.assert_called()


class TestEvidenceAPI(unittest.TestCase):
    """Test Evidence Management API endpoints"""
    
    def setUp(self):
        """Set up test client"""
        from main import app
        self.client = app.test_client()
        self.client.testing = True
    
    @patch('api.evidence_management_api.evidence_service')
    def test_upload_evidence_endpoint(self, mock_service):
        """Test POST /api/evidence/upload"""
        mock_service.store_evidence.return_value = {
            "id": "evidence_123",
            "status": "stored"
        }
        
        response = self.client.post('/api/evidence/upload',
            data={
                'test_id': 'test_123',
                'evidence_type': 'screenshot',
                'file': (io.BytesIO(b"test data"), 'test.png')
            },
            content_type='multipart/form-data'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['id'], 'evidence_123')
    
    @patch('api.evidence_management_api.evidence_service')
    def test_get_evidence_endpoint(self, mock_service):
        """Test GET /api/evidence/{test_id}"""
        mock_service.get_evidence_by_test_id.return_value = [
            {"id": "evidence_1", "type": "screenshot"},
            {"id": "evidence_2", "type": "log"}
        ]
        
        response = self.client.get('/api/evidence/test_123')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 2)
    
    @patch('api.evidence_management_api.evidence_service')
    def test_delete_evidence_endpoint(self, mock_service):
        """Test DELETE /api/evidence/{evidence_id}"""
        mock_service.delete_evidence.return_value = True
        
        response = self.client.delete('/api/evidence/evidence_123')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertTrue(data['success'])


if __name__ == '__main__':
    unittest.main()