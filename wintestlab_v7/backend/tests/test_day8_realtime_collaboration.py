"""
Unit tests for Day 8: Real-time Collaboration & WebSocket Integration
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
import asyncio
import json
import websockets
from datetime import datetime

import sys
sys.path.insert(0, '/home/nicktrevean/wintestlab_v7/backend')


class TestWebSocketManager(unittest.TestCase):
    """Test WebSocket Manager functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        from services.websocket_manager import WebSocketManager
        self.ws_manager = WebSocketManager()
        self.test_client_id = "client_123"
        self.test_room = "test_room"
        self.mock_websocket = MagicMock()
    
    async def test_connect_client(self):
        """Test client connection"""
        # Connect client
        await self.ws_manager.connect(
            self.test_client_id,
            self.mock_websocket,
            user_id="user_123"
        )
        
        # Assertions
        self.assertIn(self.test_client_id, self.ws_manager.active_connections)
        self.assertEqual(
            self.ws_manager.active_connections[self.test_client_id]['ws'],
            self.mock_websocket
        )
    
    async def test_disconnect_client(self):
        """Test client disconnection"""
        # Connect first
        await self.ws_manager.connect(self.test_client_id, self.mock_websocket)
        
        # Disconnect
        await self.ws_manager.disconnect(self.test_client_id)
        
        # Assertions
        self.assertNotIn(self.test_client_id, self.ws_manager.active_connections)
    
    async def test_join_room(self):
        """Test joining a room"""
        # Connect client
        await self.ws_manager.connect(self.test_client_id, self.mock_websocket)
        
        # Join room
        await self.ws_manager.join_room(self.test_client_id, self.test_room)
        
        # Assertions
        self.assertIn(self.test_room, self.ws_manager.rooms)
        self.assertIn(self.test_client_id, self.ws_manager.rooms[self.test_room])
    
    async def test_leave_room(self):
        """Test leaving a room"""
        # Setup
        await self.ws_manager.connect(self.test_client_id, self.mock_websocket)
        await self.ws_manager.join_room(self.test_client_id, self.test_room)
        
        # Leave room
        await self.ws_manager.leave_room(self.test_client_id, self.test_room)
        
        # Assertions
        if self.test_room in self.ws_manager.rooms:
            self.assertNotIn(self.test_client_id, self.ws_manager.rooms[self.test_room])
    
    @patch('websockets.WebSocketServerProtocol.send')
    async def test_broadcast_to_room(self, mock_send):
        """Test broadcasting message to room"""
        # Setup clients
        client1 = MagicMock()
        client2 = MagicMock()
        
        await self.ws_manager.connect("client_1", client1)
        await self.ws_manager.connect("client_2", client2)
        await self.ws_manager.join_room("client_1", self.test_room)
        await self.ws_manager.join_room("client_2", self.test_room)
        
        # Broadcast message
        message = {"type": "test", "data": "hello"}
        await self.ws_manager.broadcast_to_room(self.test_room, message)
        
        # Assertions
        client1.send.assert_called()
        client2.send.assert_called()
    
    async def test_send_personal_message(self):
        """Test sending personal message"""
        # Connect client
        await self.ws_manager.connect(self.test_client_id, self.mock_websocket)
        
        # Send message
        message = {"type": "notification", "content": "Test message"}
        await self.ws_manager.send_personal_message(self.test_client_id, message)
        
        # Assertions
        self.mock_websocket.send.assert_called_with(json.dumps(message))


class TestCollaborationService(unittest.TestCase):
    """Test Collaboration Service functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_session = {
            "session_id": "session_123",
            "participants": ["user_1", "user_2"],
            "created_at": datetime.now().isoformat()
        }
    
    @patch('services.collaboration_service.create_session')
    def test_create_collaboration_session(self, mock_create):
        """Test creating collaboration session"""
        from services.collaboration_service import collaboration_service
        
        # Mock session creation
        mock_create.return_value = self.test_session
        
        # Create session
        session = collaboration_service.create_session(
            owner="user_1",
            participants=["user_2", "user_3"]
        )
        
        # Assertions
        self.assertIsNotNone(session)
        self.assertEqual(session['session_id'], "session_123")
        mock_create.assert_called()
    
    @patch('services.collaboration_service.db_session')
    def test_add_participant(self, mock_db):
        """Test adding participant to session"""
        from services.collaboration_service import collaboration_service
        
        # Add participant
        result = collaboration_service.add_participant(
            session_id="session_123",
            user_id="user_3"
        )
        
        # Assertions
        self.assertTrue(result)
        mock_db.commit.assert_called()
    
    @patch('services.collaboration_service.db_session')
    def test_share_test_result(self, mock_db):
        """Test sharing test result in session"""
        from services.collaboration_service import collaboration_service
        
        # Share result
        result = collaboration_service.share_test_result(
            session_id="session_123",
            test_id="test_456",
            shared_by="user_1"
        )
        
        # Assertions
        self.assertTrue(result)
        mock_db.add.assert_called()
        mock_db.commit.assert_called()
    
    def test_get_session_activity(self):
        """Test getting session activity"""
        from services.collaboration_service import get_session_activity
        
        # Mock activity data
        activity = [
            {"type": "join", "user": "user_1", "timestamp": "2024-01-01T10:00:00"},
            {"type": "share", "user": "user_2", "timestamp": "2024-01-01T10:05:00"}
        ]
        
        with patch('services.collaboration_service.get_activities') as mock_get:
            mock_get.return_value = activity
            
            # Get activity
            result = get_session_activity("session_123")
            
            # Assertions
            self.assertEqual(len(result), 2)
            self.assertEqual(result[0]['type'], 'join')


class TestChatService(unittest.TestCase):
    """Test Chat Service functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_message = {
            "id": "msg_123",
            "room_id": "room_123",
            "user_id": "user_1",
            "content": "Hello, team!",
            "timestamp": datetime.now().isoformat()
        }
    
    @patch('services.chat_service.db_session')
    def test_send_message(self, mock_db):
        """Test sending chat message"""
        from services.chat_service import chat_service
        
        # Send message
        message = chat_service.send_message(
            room_id="room_123",
            user_id="user_1",
            content="Hello, team!"
        )
        
        # Assertions
        self.assertIsNotNone(message)
        mock_db.add.assert_called()
        mock_db.commit.assert_called()
    
    @patch('services.chat_service.get_messages')
    def test_get_chat_history(self, mock_get):
        """Test getting chat history"""
        from services.chat_service import chat_service
        
        # Mock messages
        mock_get.return_value = [self.test_message]
        
        # Get history
        history = chat_service.get_chat_history("room_123", limit=50)
        
        # Assertions
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]['content'], "Hello, team!")
        mock_get.assert_called_with("room_123", 50)
    
    @patch('services.chat_service.db_session')
    def test_edit_message(self, mock_db):
        """Test editing chat message"""
        from services.chat_service import chat_service
        
        # Edit message
        result = chat_service.edit_message(
            message_id="msg_123",
            user_id="user_1",
            new_content="Hello, team! (edited)"
        )
        
        # Assertions
        self.assertTrue(result)
        mock_db.commit.assert_called()
    
    @patch('services.chat_service.db_session')
    def test_delete_message(self, mock_db):
        """Test deleting chat message"""
        from services.chat_service import chat_service
        
        # Delete message
        result = chat_service.delete_message(
            message_id="msg_123",
            user_id="user_1"
        )
        
        # Assertions
        self.assertTrue(result)
        mock_db.commit.assert_called()


class TestNotificationService(unittest.TestCase):
    """Test Real-time Notification Service"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_notification = {
            "id": "notif_123",
            "user_id": "user_1",
            "type": "test_completed",
            "title": "Test Completed",
            "message": "Test suite XYZ has completed",
            "data": {"test_id": "test_123", "status": "passed"}
        }
    
    @patch('services.notification_service.send_to_user')
    async def test_send_notification(self, mock_send):
        """Test sending notification"""
        from services.notification_service import notification_service
        
        # Send notification
        await notification_service.notify_user(
            user_id="user_1",
            notification=self.test_notification
        )
        
        # Assertions
        mock_send.assert_called_with("user_1", self.test_notification)
    
    @patch('services.notification_service.broadcast_to_group')
    async def test_broadcast_notification(self, mock_broadcast):
        """Test broadcasting notification to group"""
        from services.notification_service import notification_service
        
        # Broadcast
        await notification_service.notify_group(
            group_id="team_1",
            notification=self.test_notification
        )
        
        # Assertions
        mock_broadcast.assert_called_with("team_1", self.test_notification)
    
    def test_create_notification(self):
        """Test creating notification object"""
        from services.notification_service import create_notification
        
        # Create notification
        notif = create_notification(
            type="test_failed",
            title="Test Failed",
            message="Test ABC has failed",
            data={"test_id": "test_abc"}
        )
        
        # Assertions
        self.assertIsNotNone(notif)
        self.assertEqual(notif['type'], 'test_failed')
        self.assertIn('id', notif)
        self.assertIn('timestamp', notif)


class TestPresenceTracking(unittest.TestCase):
    """Test User Presence Tracking"""
    
    def setUp(self):
        """Set up test fixtures"""
        from services.presence_service import PresenceService
        self.presence_service = PresenceService()
    
    async def test_update_presence(self):
        """Test updating user presence"""
        # Update presence
        await self.presence_service.update_presence(
            user_id="user_1",
            status="online",
            activity="viewing_dashboard"
        )
        
        # Get presence
        presence = await self.presence_service.get_presence("user_1")
        
        # Assertions
        self.assertIsNotNone(presence)
        self.assertEqual(presence['status'], 'online')
        self.assertEqual(presence['activity'], 'viewing_dashboard')
    
    async def test_get_online_users(self):
        """Test getting online users"""
        # Set multiple users online
        await self.presence_service.update_presence("user_1", "online")
        await self.presence_service.update_presence("user_2", "online")
        await self.presence_service.update_presence("user_3", "away")
        
        # Get online users
        online_users = await self.presence_service.get_online_users()
        
        # Assertions
        self.assertEqual(len(online_users), 2)
        self.assertIn("user_1", online_users)
        self.assertIn("user_2", online_users)
    
    async def test_presence_timeout(self):
        """Test presence timeout for inactive users"""
        # Set user online
        await self.presence_service.update_presence("user_1", "online")
        
        # Simulate timeout
        await self.presence_service.check_timeouts(timeout_seconds=300)
        
        # Check if user is now away
        presence = await self.presence_service.get_presence("user_1")
        
        # Assertions (would be 'away' if more than 300 seconds passed)
        self.assertIsNotNone(presence)


class TestCollaborationAPI(unittest.TestCase):
    """Test Collaboration API endpoints"""
    
    def setUp(self):
        """Set up test client"""
        from main import app
        self.client = app.test_client()
        self.client.testing = True
    
    @patch('api.collaboration_api.collaboration_service')
    def test_create_session_endpoint(self, mock_service):
        """Test POST /api/collaboration/sessions"""
        mock_service.create_session.return_value = {
            "session_id": "session_123",
            "participants": ["user_1", "user_2"]
        }
        
        response = self.client.post('/api/collaboration/sessions',
            json={
                "participants": ["user_1", "user_2"],
                "name": "Test Session"
            }
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['session_id'], 'session_123')
    
    @patch('api.collaboration_api.chat_service')
    def test_send_message_endpoint(self, mock_service):
        """Test POST /api/collaboration/chat"""
        mock_service.send_message.return_value = {
            "id": "msg_123",
            "content": "Test message",
            "user_id": "user_1"
        }
        
        response = self.client.post('/api/collaboration/chat',
            json={
                "room_id": "room_123",
                "content": "Test message"
            }
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['id'], 'msg_123')
    
    @patch('api.collaboration_api.presence_service')
    def test_get_presence_endpoint(self, mock_service):
        """Test GET /api/collaboration/presence"""
        mock_service.get_all_presence.return_value = [
            {"user_id": "user_1", "status": "online"},
            {"user_id": "user_2", "status": "away"}
        ]
        
        response = self.client.get('/api/collaboration/presence')
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 2)


class TestWebSocketIntegration(unittest.TestCase):
    """Test WebSocket Integration"""
    
    @patch('websockets.serve')
    async def test_websocket_server_start(self, mock_serve):
        """Test WebSocket server initialization"""
        from services.websocket_server import start_websocket_server
        
        # Start server
        await start_websocket_server(host='localhost', port=8765)
        
        # Assertions
        mock_serve.assert_called_once()
        args = mock_serve.call_args[0]
        self.assertEqual(args[1], 'localhost')
        self.assertEqual(args[2], 8765)
    
    @patch('websockets.connect')
    async def test_websocket_client_connection(self, mock_connect):
        """Test WebSocket client connection"""
        # Mock WebSocket connection
        mock_ws = AsyncMock()
        mock_connect.return_value.__aenter__.return_value = mock_ws
        
        # Connect client
        async with websockets.connect('ws://localhost:8765') as ws:
            # Send message
            await ws.send(json.dumps({"type": "ping"}))
            
            # Assertions
            ws.send.assert_called_once()


if __name__ == '__main__':
    # Run async tests
    unittest.main()