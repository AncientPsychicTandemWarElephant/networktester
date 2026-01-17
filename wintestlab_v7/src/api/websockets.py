"""
WinTestLab v7.0 - WebSocket Implementation
Real-time communication for test execution updates, validation progress, and browser events
"""

import logging
import json
import asyncio
from datetime import datetime
from typing import Dict, Set, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.routing import APIRouter

from .dependencies import get_database
from .models.responses import (
    WebSocketMessage,
    ExecutionUpdateMessage,
    ValidationProgressMessage,
    BrowserEventMessage,
    SystemStatusMessage
)
from ..database import DatabaseManager

logger = logging.getLogger(__name__)

# WebSocket connection manager
class WebSocketManager:
    """Manages WebSocket connections and message broadcasting"""
    
    def __init__(self):
        # Active connections by user_id
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        
        # Subscription-based connections
        self.execution_subscribers: Dict[int, Set[WebSocket]] = {}  # execution_id -> websockets
        self.session_subscribers: Dict[int, Set[WebSocket]] = {}    # session_id -> websockets
        self.system_subscribers: Set[WebSocket] = set()
        
        # Connection metadata
        self.connection_metadata: Dict[WebSocket, Dict[str, Any]] = {}

    async def connect(self, websocket: WebSocket, user_id: int, connection_type: str = "general", resource_id: Optional[int] = None):
        """Accept a WebSocket connection and register it"""
        await websocket.accept()
        
        # Add to user connections
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        
        # Store connection metadata
        self.connection_metadata[websocket] = {
            "user_id": user_id,
            "connection_type": connection_type,
            "resource_id": resource_id,
            "connected_at": datetime.now().isoformat()
        }
        
        # Add to specific subscriptions
        if connection_type == "execution" and resource_id:
            if resource_id not in self.execution_subscribers:
                self.execution_subscribers[resource_id] = set()
            self.execution_subscribers[resource_id].add(websocket)
            
        elif connection_type == "browser_session" and resource_id:
            if resource_id not in self.session_subscribers:
                self.session_subscribers[resource_id] = set()
            self.session_subscribers[resource_id].add(websocket)
            
        elif connection_type == "system":
            self.system_subscribers.add(websocket)
        
        logger.info(f"WebSocket connected: user {user_id}, type {connection_type}, resource {resource_id}")

    async def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        metadata = self.connection_metadata.get(websocket, {})
        user_id = metadata.get("user_id")
        connection_type = metadata.get("connection_type")
        resource_id = metadata.get("resource_id")
        
        # Remove from user connections
        if user_id and user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        
        # Remove from specific subscriptions
        if connection_type == "execution" and resource_id:
            if resource_id in self.execution_subscribers:
                self.execution_subscribers[resource_id].discard(websocket)
                if not self.execution_subscribers[resource_id]:
                    del self.execution_subscribers[resource_id]
                    
        elif connection_type == "browser_session" and resource_id:
            if resource_id in self.session_subscribers:
                self.session_subscribers[resource_id].discard(websocket)
                if not self.session_subscribers[resource_id]:
                    del self.session_subscribers[resource_id]
                    
        elif connection_type == "system":
            self.system_subscribers.discard(websocket)
        
        # Remove metadata
        self.connection_metadata.pop(websocket, None)
        
        logger.info(f"WebSocket disconnected: user {user_id}, type {connection_type}, resource {resource_id}")

    async def send_personal_message(self, websocket: WebSocket, message: Dict[str, Any]):
        """Send message to a specific WebSocket"""
        try:
            message_with_timestamp = {
                **message,
                "timestamp": datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(message_with_timestamp))
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            await self.disconnect(websocket)

    async def broadcast_execution_update(self, execution_id: int, message: Dict[str, Any]):
        """Broadcast execution update to all subscribers"""
        if execution_id not in self.execution_subscribers:
            return
        
        message_with_timestamp = {
            **message,
            "timestamp": datetime.now().isoformat()
        }
        
        disconnected_sockets = set()
        for websocket in self.execution_subscribers[execution_id]:
            try:
                await websocket.send_text(json.dumps(message_with_timestamp))
            except Exception as e:
                logger.error(f"Error broadcasting execution update: {e}")
                disconnected_sockets.add(websocket)
        
        # Clean up disconnected sockets
        for websocket in disconnected_sockets:
            await self.disconnect(websocket)

    def get_connection_stats(self) -> Dict[str, Any]:
        """Get WebSocket connection statistics"""
        return {
            "total_connections": sum(len(connections) for connections in self.active_connections.values()),
            "users_connected": len(self.active_connections),
            "execution_subscriptions": len(self.execution_subscribers),
            "session_subscriptions": len(self.session_subscribers),
            "system_subscriptions": len(self.system_subscribers),
        }


# Global WebSocket manager instance
websocket_manager = WebSocketManager()

# WebSocket router
router = APIRouter()


@router.websocket("/general")
async def websocket_general(websocket: WebSocket, user_id: int, db: DatabaseManager = Depends(get_database)):
    """General WebSocket connection for user notifications and updates"""
    try:
        # Validate user (simplified authentication for WebSocket)
        user_query = "SELECT * FROM users WHERE id = ? AND is_active = 1"
        user_row = await db.execute_query(user_query, [user_id], fetch_all=False)
        
        if not user_row:
            await websocket.close(code=4001, reason="Invalid user")
            return
        
        await websocket_manager.connect(websocket, user_id, "general")
        
        # Send welcome message
        welcome_message = {
            "type": "connection_established",
            "data": {
                "user_id": user_id,
                "connection_type": "general",
                "server_time": datetime.now().isoformat(),
                "features": ["notifications", "system_updates", "real_time_status"]
            }
        }
        await websocket_manager.send_personal_message(websocket, welcome_message)
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Receive messages (for ping/pong or client commands)
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle ping/pong
                if message.get("type") == "ping":
                    pong_response = {
                        "type": "pong",
                        "data": {"server_time": datetime.now().isoformat()}
                    }
                    await websocket_manager.send_personal_message(websocket, pong_response)
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"Error handling WebSocket message: {e}")
                break
                
    except Exception as e:
        logger.error(f"WebSocket general connection error: {e}")
    finally:
        await websocket_manager.disconnect(websocket)


@router.websocket("/executions/{execution_id}")
async def websocket_execution(websocket: WebSocket, execution_id: int, user_id: int, db: DatabaseManager = Depends(get_database)):
    """WebSocket connection for specific test execution updates"""
    try:
        # Validate user and execution access
        user_query = "SELECT * FROM users WHERE id = ? AND is_active = 1"
        user_row = await db.execute_query(user_query, [user_id], fetch_all=False)
        
        if not user_row:
            await websocket.close(code=4001, reason="Invalid user")
            return
        
        # Check if execution exists
        execution_query = "SELECT * FROM test_executions WHERE id = ?"
        execution_row = await db.execute_query(execution_query, [execution_id], fetch_all=False)
        
        if not execution_row:
            await websocket.close(code=4004, reason="Execution not found")
            return
        
        await websocket_manager.connect(websocket, user_id, "execution", execution_id)
        
        # Send connection confirmation with execution status
        execution_status = {
            "type": "execution_connection_established",
            "data": {
                "execution_id": execution_id,
                "user_id": user_id,
                "execution_status": execution_row[3],  # status column
                "connected_at": datetime.now().isoformat()
            }
        }
        await websocket_manager.send_personal_message(websocket, execution_status)
        
        # Keep connection alive
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                if message.get("type") == "ping":
                    pong_response = {
                        "type": "pong",
                        "data": {
                            "execution_id": execution_id,
                            "server_time": datetime.now().isoformat()
                        }
                    }
                    await websocket_manager.send_personal_message(websocket, pong_response)
                    
            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"Error in execution WebSocket: {e}")
                break
                
    except Exception as e:
        logger.error(f"WebSocket execution connection error: {e}")
    finally:
        await websocket_manager.disconnect(websocket)


# Utility functions for broadcasting messages from other parts of the application

async def notify_execution_update(execution_id: int, status: str, progress: Optional[Dict[str, Any]] = None):
    """Send execution update to subscribers"""
    message = {
        "type": "execution_update",
        "data": {
            "execution_id": execution_id,
            "status": status,
            "progress": progress,
        }
    }
    
    await websocket_manager.broadcast_execution_update(execution_id, message)


async def notify_validation_progress(rule_id: int, rule_name: str, status: str, progress_percent: float):
    """Send validation progress update"""
    message = {
        "type": "validation_progress",
        "data": {
            "rule_id": rule_id,
            "rule_name": rule_name,
            "status": status,
            "progress_percent": progress_percent,
        }
    }
    
    # Would broadcast to appropriate subscribers
    logger.info(f"Validation progress: {rule_name} - {status} ({progress_percent}%)")


# Export the manager for use in other modules
__all__ = [
    "websocket_manager", 
    "router", 
    "notify_execution_update", 
    "notify_validation_progress"
]